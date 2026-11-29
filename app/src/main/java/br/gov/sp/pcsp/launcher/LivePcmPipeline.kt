package br.gov.sp.pcsp.launcher

import java.io.File
import java.io.FileOutputStream
import java.io.RandomAccessFile
import java.util.concurrent.atomic.AtomicBoolean

/**
 * R3/C1 — coordenador PURO (sem Android) do caminho ao vivo:
 * leitor (thread de captura) -> SPOOL TEMPORÁRIO SEQUENCIAL (um arquivo por
 * chunk; índice leve em RAM) -> worker de inferência, em ordem.
 *
 * Por que spool em vez de "descartar o mais antigo": a política antiga perdia
 * PCM ACEITO quando o backlog passava da fila. Agora TODO aceito é preservado
 * em disco (spoolDir) até ser processado; o leitor NUNCA espera a inferência —
 * se a inferência atrasa, o dado fica no spool, não some. Os limites são
 * explícitos e CONTADOS: [maxSpoolBytes] (armazenamento; ao estourar/IO falhar
 * o pipeline para de aceitar, marca a falha e QUANTIFICA o perdido em
 * [LivePcmCounters.lostSamples]).
 *
 * Contrato de contabilidade (amostras PCM16; nada some sem contador):
 * - `producedSamples` = amostras apresentadas a [feed] enquanto aceitando.
 * - `capturedSamples` ("aceitos") = amostras aceitas (RAM+spool) — produzido =
 *   capturado + perdido, sempre.
 * - `processedSamples` = capturado que o worker terminou (subdividido em
 *   ok/silêncio/falha; chunk com exceção do worker é FALHA de tentativa, não
 *   áudio transcrito).
 * - `cancelledSamples` = aceito descartado por [cancel] (pendente no spool/RAM).
 * - `lostSamples` = produzido que NÃO entrou no spool (falha de
 *   armazenamento/limite) — quantificado, nunca silencioso.
 * - Terminal: produzido == capturado + perdido e capturado == processado + cancelado.
 *
 * Contrato da fonte ([LivePcmSource.read]): >0 bytes lidos; 0 = nada agora
 * (limitado por [maxConsecutiveZeroReads] — sem loop infinito); <0 = fim/erro
 * (o leitor encerra e o pipeline drena e FINALIZA sozinho). Leitura ímpar: o
 * prefixo par É processado e o byte ímpar é contado
 * ([LivePcmCounters.oddBytesDropped]) — nunca ignorado em silêncio.
 *
 * Listener: os callbacks são entregues DENTRO da seção crítica em relação a
 * [cancel] (teste-e-chamada atômico) e exceções do listener NÃO derrubam o
 * worker ([LivePcmCounters.listenerErrors]); o terminal é garantido mesmo com
 * listener/fonte/worker lançando.
 */
class LivePcmPipeline<T>(
    private val chunkSamples: Int,
    private val worker: Worker<T>,
    /** Diretório-base do spool (cacheDir em produção; TMP nos testes). */
    private val spoolDir: File,
    private val maxSpoolBytes: Long = 256L * 1024 * 1024,
    /** Teto de leituras consecutivas devolvendo 0 antes de declarar estagnação. */
    val maxConsecutiveZeroReads: Int = 4000,
    private val listener: Listener<T>? = null,
    /**
     * R6/D2 (+R8/C) — CONTEXTO ANTERIOR LIMITADO (janela deslizante). 0
     * (default) = modo clássico: cada chunk é um bloco fixo não sobreposto (só
     * amostras únicas). >0 = cada chunk é UMA JANELA de decodificação
     * [contexto][único]: o prefixo é ÁUDIO REAL de até [contextSamples]
     * amostras imediatamente anteriores no fluxo aceito (com planejador,
     * inclusive lacunas puladas — nunca um tail distante rotulado de
     * adjacente), e só o trecho único tem dono exclusivo
     * ([Chunk.uniqueStartSample]/[Chunk.uniqueEndSample]).
     * A contabilidade não infla: `capturedSamples` continua contando SÓ o
     * áudio único aceito; o contexto repetido entra em
     * [LivePcmCounters.contextualSamples] e o volume de decode em
     * [LivePcmCounters.enqueuedSamples].
     */
    private val contextSamples: Int = 0,
    /**
     * R7/E3 — PLANEJADOR de janelas (VAD segmentando intervalos). null = modo
     * clássico (blocos fixos em [chunkSamples]). Com planejador, o corte é
     * decisão dele: o que não vira janela é contabilizado em
     * [LivePcmCounters.silenceSkippedSamples] (nunca descarte silencioso).
     */
    private val planner: LiveWindowPlanner? = null,
    /**
     * R03/Frente B — suporte opcional a prévia *latest-only* fora do spool.
     * Objeto de opções explícito (não lambda opcional por último — vacina
     * R02 contra trailing-lambda silencioso). `null` = prévia desligada
     * (comportamento idêntico à R02).
     */
    @Volatile var previewConfig: PreviewConfig? = null,
) {

    /**
     * R03/Frente B — pedido de prévia *latest-only* fora do spool.
     * `pcm` = `[contexto][trecho-aberto]` (s16le); só o sufixo a partir de
     * `openStartSample` é fala aberta nova — o prefixo de `contextSamples`
     * é áudio REAL imediatamente anterior (até 1 s do anel do planejador).
     */
    class PreviewRequest internal constructor(
        val pcm: ByteArray,
        val openStartSample: Long,
        val pcmStartSample: Long,
        val snapshotEndSample: Long,
        val contextSamples: Int,
        val lastSpeechEndSample: Long,
        val quietRunMs: Long,
        val remainingToMaxMs: Long,
    )

    /**
     * R03/Frente B — executor de prévia fora do spool.
     * `runPreview` roda FORA do `lock` do pipeline (o `feed()` nunca bloqueia
     * por causa da prévia); `isPreempted()` é o `previewPreempted` dedicado.
     * `shouldRunPreview` avalia a cadência (normalmente delegando ao
     * [LivePreviewPolicy] injetado no runner).
     */
    interface PreviewRunner {
        fun runPreview(request: PreviewRequest, isPreempted: () -> Boolean)

        fun shouldRunPreview(snapshot: LiveOpenSpeechSnapshot, queueSize: Int): LivePreviewPolicy.Decision
    }

    /**
     * R03/Frente B — opções explícitas da prévia (sem lambda opcional).
     * @param runner executa e avalia a cadência (detém o [LivePreviewPolicy]).
     * @param maxAudioSamples teto do recorte aberto (ex.: 8 s = 128_000).
     * @param contextMs contexto real anteposto ao recorte (até 1 s).
     */
    class PreviewConfig(
        val runner: PreviewRunner,
        val maxAudioSamples: Int = 8 * 16_000,
        val contextMs: Int = 1_000,
    )

    init {
        require(chunkSamples > 0) { "chunkSamples deve ser > 0" }
        require(contextSamples >= 0) { "contextSamples deve ser >= 0" }
    }

    /** Processador de chunks — roda SEMPRE na thread do worker, em ordem. */
    interface Worker<T> {
        fun process(chunk: Chunk): T

        /** Classificação do resultado: silêncio é processado, não falha. */
        fun isSilence(result: T?): Boolean = result == null

        /** R4/C1: resultado TIPADO de FALHA (erro de transcrição/IO de chunk) —
         * conta em failedSamples e NÃO é confundido com silêncio nem sucesso
         * (exceção do worker continua contando como falha também). */
        fun isFailure(result: T?): Boolean = false
    }

    interface Listener<T> {
        /** Resultado de um chunk processado (suprimido após cancel; o cancel
         * entre o processamento e a entrega é fechado pela seção crítica). */
        fun onChunkProcessed(chunk: Chunk, result: T?, ok: Boolean)

        /** Worker terminou (uma vez; depois de drenar no stop ou cancelar). */
        fun onFinished(cancelled: Boolean)
    }

    class Chunk internal constructor(
        val index: Int,
        val pcm: ByteArray,
        /** R6/D2 (+R8/C) — intervalo ÚNICO desta janela (amostras absolutas do
         * fluxo). Só este intervalo é propriedade NOVA; o prefixo
         * [0, contextSamplesInChunk) do PCM é ÁUDIO REAL imediatamente anterior
         * no fluxo ACEITO (inclusive lacunas puladas pelo planejador): pode
         * repetir janelas anteriores ou zeros contados como silêncio — nunca um
         * tail antigo de janela distante colado como se fosse adjacente. */
        val uniqueStartSample: Long = 0L,
        val uniqueEndSample: Long = 0L,
    ) {
        /** Amostras DECODIFICADAS da janela (contexto + único). */
        val sampleCount: Int get() = pcm.size / 2

        /** Amostras ÚNICAS (dono exclusivo desta janela). */
        val uniqueSampleCount: Int get() = (uniqueEndSample - uniqueStartSample).toInt()

        /** Amostras de CONTEXTO repetido no prefixo do PCM. */
        val contextSamplesInChunk: Int get() = sampleCount - uniqueSampleCount
    }

    enum class State { RUNNING, STOPPING, CANCELLED, FINISHED }

    private val lock = Object()
    private val queue = ArrayDeque<ChunkRef>()
    private val acc = ByteArray(if (planner == null) chunkSamples * 2 else 0)
    private var accSize = 0
    private var nextChunkIndex = 0
    // R6/D2 — janela deslizante: tail do fluxo ACEITO (contexto anterior das
    // próximas janelas) e contadores separados de único × contexto.
    private val history = ByteArray(contextSamples * 2)
    private var historySize = 0
    // R8/C — caminho por PLANEJADOR: anel de TODOS os bytes aceitos (inclusive
    // o que o planejador pulou) para o prefixo das janelas ser áudio REAL
    // imediatamente anterior — nunca tail antigo de janela distante colado
    // quando há lacuna. Poda: nada antes de [bufStart−contextSamples] pode virar
    // prefixo (o buffer do planejador só avança), então a RAM fica limitada a
    // contexto + pendente.
    private var plannerHistory = ByteArray(if (planner != null && contextSamples > 0) contextSamples * 2 else 0)
    private var plannerHistoryBytes = 0
    private var plannerHistoryStart = 0L
    private var plannerAcceptedSamples = 0L
    private var uniqueStoredSamples = 0L
    private var contextualStoredSamples = 0L
    /** R7/E3 — silêncio NÃO decodificado decidido pelo planejador (contado). */
    private var silenceSkippedSamples = 0L

    private var producedSamples = 0L
    private var capturedSamples = 0L
    private var enqueuedSamples = 0L
    private var processedSamples = 0L
    private var okSamples = 0L
    private var silenceSamples = 0L
    private var failedSamples = 0L
    private var cancelledSamples = 0L
    private var lostSamples = 0L
    private var lateLostSamples = 0L
    private var oddBytesDropped = 0L
    private var listenerErrors = 0
    private var storageFailure: String? = null
    private var sourceFailure: String? = null
    private var sourceEof = false
    private var sourceStalled = false
    private var accepting = true
    private var indexHighWatermark = 0
    private var spoolBytesLive = 0L
    private var spoolBytesPeak = 0L

    private var workerStarted = false
    private var workerShouldExit = false
    private var stopping = false
    private var cancelled = false
    private var finished = false
    private var lastWorkerError: Throwable? = null
    @Volatile private var workerThread: Thread? = null
    @Volatile private var runDir: File? = null
    /**
     * R03/Frente B — preempção dedicada da prévia em voo. Setada sempre que
     * um chunk definitivo é enfileirado ([storeWindowCoreLocked]), [requestStop]
     * ou [cancel] são chamados; zerada antes de cada prévia. Prévias nunca
     * alteram contadores nem o spool — só leem este flag via `isPreempted()`.
     */
    private val previewPreempted = AtomicBoolean(false)

    /** R03/Frente B — última leitura de `isInSpeech()` (transição acorda o worker). */
    private var wasInSpeechForPreview = false

    private class ChunkRef(
        val index: Int,
        val file: File,
        /** Bytes TOTAIS da janela no spool (contexto + único). */
        val bytes: Int,
        /** Bytes do trecho ÚNICO (dono da janela). */
        val uniqueBytes: Int,
        val uniqueStartSample: Long,
    ) {
        val sampleCount: Int get() = bytes / 2
        val uniqueSampleCount: Int get() = uniqueBytes / 2
    }

    fun start() {
        synchronized(lock) {
            check(!workerStarted) { "LivePcmPipeline já iniciado" }
            workerStarted = true
        }
        ensureRunDir()
        workerThread = Thread({ workerLoop() }, "LivePcmWorker").apply {
            isDaemon = true
            start()
        }
    }

    /**
     * Alimenta o pipeline com PCM16 (bytes pares). Devolve os BYTES aceitos
     * (0 quando parou de aceitar — stop/cancel/falha de armazenamento; o leitor
     * deve encerrar em seguida).
     */
    fun feed(bytes: ByteArray, length: Int): Int {
        require(length % 2 == 0) { "PCM16 exige um número par de bytes" }
        require(length <= bytes.size) { "length além do buffer" }
        synchronized(lock) {
            if (!accepting || stopping || cancelled) return 0
            val totalSamples = (length / 2).toLong()
            producedSamples += totalSamples
            capturedSamples += totalSamples
            if (planner != null) {
                return feedPlannedLocked(bytes, 0, length, totalSamples)
            }
            var offset = 0
            while (offset < length) {
                val space = acc.size - accSize
                val take = minOf(space, length - offset)
                System.arraycopy(bytes, offset, acc, accSize, take)
                accSize += take
                offset += take
                if (accSize == acc.size) {
                    val stored = storeWindowLocked(acc, accSize, uniqueStoredSamples)
                    if (!stored) {
                        // Falha de armazenamento: para de aceitar; o chunk que
                        // falhou + o resto desta chamada viram PERDIDO contado
                        // (nunca silencioso). Devolve os bytes ACEITOS.
                        val acceptedBytes = offset - acc.size
                        val acceptedInThisCall = acceptedBytes.toLong() / 2
                        val remaining = totalSamples - acceptedInThisCall
                        capturedSamples -= remaining
                        lostSamples += remaining
                        accepting = false
                        accSize = 0
                        lock.notifyAll()
                        return acceptedBytes
                    }
                    accSize = 0
                }
            }
            lock.notifyAll()
            return length
        }
    }

    /**
     * R7/E3 — caminho por PLANEJADOR (VAD segmentando intervalos). O corte é
     * decisão do planejador; cada janela emitida vira um chunk do spool. Falha
     * de armazenamento vira PERDA CONTADA do que ainda tem sinal (janela +
     * pendente) — nunca pendência silenciosa. Devolve os bytes ACEITOS.
     */
    private fun feedPlannedLocked(bytes: ByteArray, offset: Int, length: Int, totalSamples: Long): Int {
        // R8/C: o anel de contexto recebe TODO o fluxo aceito ANTES das
        // emissões — o prefixo de cada janela tem de ser áudio real precedente
        // (inclusive o que o planejador pulou entre janelas).
        appendPlannerHistoryLocked(bytes, offset, length)
        plannerAcceptedSamples += totalSamples
        val emissions = try {
            planner!!.accept(bytes, offset, length)
        } catch (t: Throwable) {
            storageFailure = storageFailure ?: "planejador falhou: ${t.message ?: t.javaClass.simpleName}"
            capturedSamples -= totalSamples
            lostSamples += totalSamples
            accepting = false
            lock.notifyAll()
            return 0
        }
        silenceSkippedSamples = planner!!.skippedSilenceSamples
        val lost = storePlannedLocked(emissions)
        trimPlannerHistoryLocked()
        if (lost > 0) {
            capturedSamples -= lost
            lostSamples += lost
            accepting = false
            val acceptedSamples = totalSamples - lost
            lock.notifyAll()
            return (acceptedSamples.coerceAtLeast(0L) * 2L).toInt()
        }
        // R03/Frente B — acorda o worker sem tempestade: chunk definitivo
        // (emissões) sempre acorda; fala nova só na transição
        // `inSpeech:false -> true` (o worker em fala usa `wait(250ms)` e se
        // reavalia por timeout — não precisa de notify a cada `feed()`).
        val nowInSpeech = runCatching { planner!!.isInSpeech() }.getOrDefault(false)
        val hadEmissions = emissions.isNotEmpty()
        val transition = nowInSpeech && !wasInSpeechForPreview
        wasInSpeechForPreview = nowInSpeech
        if (hadEmissions || transition) lock.notifyAll()
        return length
    }

    /** Grava as janelas do planejador; devolve as AMOSTRAS sem destino (spool
     * recusou) — incluindo o que ficou pendente na RAM do planejador. */
    private fun storePlannedLocked(emissions: List<PlannedWindow>): Long {
        var lost = 0L
        var failed = false
        for (w in emissions) {
            if (failed) {
                lost += w.sampleCount.toLong()
                continue
            }
            if (!storePlannedWindowLocked(w)) {
                failed = true
                lost += w.sampleCount.toLong()
            }
        }
        if (failed && planner != null) {
            lost += planner!!.pendingSamples
            planner!!.abandonPending()
        }
        return lost
    }

    /** Byte ímpar lido da fonte: contado; o prefixo par do read é processado. */
    fun noteOddBytesDropped(count: Long) {
        if (count <= 0L) return
        synchronized(lock) { oddBytesDropped += count }
    }

    fun markSourceEof() = synchronized(lock) { sourceEof = true }

    fun markSourceFailure(message: String) = synchronized(lock) {
        sourceFailure = message
        if (!stopping && !cancelled) {
            // Terminal por FALHA DA FONTE (rodada 3, gap sourcefail/device): o
            // trecho parcial ACEITO ainda em RAM tem de virar chunk final —
            // mesma regra do stop normal ([requestStop] faz esse flush; aqui o
            // estado de stop era marcado ANTES e o guard de requestStop pulava
            // o flush => amostras aceitas ficavam pendentes sem rosto no
            // terminal, isBalanced()=false). Se o spool recusar, vira PERDIDO
            // contado (flushAccLocked), nunca pendente silencioso.
            flushAccLocked()
        }
        accepting = false
        stopping = true
        workerShouldExit = true
        lock.notifyAll()
    }

    fun markSourceStalled() = synchronized(lock) { sourceStalled = true }

    /**
     * Stop NORMAL: para de aceitar, faz flush do trecho final parcial (ele
     * vira um chunk) e o worker termina quando drenar tudo. Só então [State.FINISHED].
     */
    fun requestStop() {
        synchronized(lock) {
            if (stopping || cancelled) return
            stopping = true
            accepting = false
            flushAccLocked()
            workerShouldExit = true
            // R03/Frente B — preempção imediata da prévia em voo.
            previewPreempted.set(true)
            lock.notifyAll()
        }
    }

    /**
     * CANCEL: invalida callbacks (nem o resultado do chunk em voo é entregue) e
     * os pendentes (fila + trecho em RAM) contam como cancelados. Idempotente;
     * pode ser chamado antes de [start] (o worker sai imediatamente).
     */
    fun cancel() {
        synchronized(lock) {
            if (cancelled) return
            cancelled = true
            stopping = true
            accepting = false
            // R03/Frente B — preempção imediata da prévia em voo.
            previewPreempted.set(true)
            if (planner != null) {
                // R7/E3: o plano perdeu o destino — o pendente conta como
                // CANCELADO (o silêncio já contabilizado permanece contado).
                val n = planner!!.pendingSamples
                planner!!.abandonPending()
                cancelledSamples += n
                silenceSkippedSamples = planner!!.skippedSilenceSamples
            } else if (accSize > 0) {
                val n = (accSize / 2).toLong()
                cancelledSamples += n
                accSize = 0
            }
            while (queue.isNotEmpty()) {
                val ref = queue.removeFirst()
                // R6/D2: cancel conta SOMENTE amostras únicas pendentes (o
                // contexto repetido de uma janela pendente não é áudio novo).
                cancelledSamples += ref.uniqueSampleCount
                spoolBytesLive -= ref.bytes
                try { ref.file.delete() } catch (_: Throwable) {}
            }
            workerShouldExit = true
            lock.notifyAll()
        }
    }

    /** Cancel + limpeza do spool. Idempotente, inclusive antes de [start]. */
    fun close() {
        cancel()
        try { runDir?.deleteRecursively() } catch (_: Throwable) {}
    }

    /** Espera a finalização (worker terminou). false no timeout; deadline monotônico. */
    fun awaitFinished(timeoutMs: Long): Boolean {
        val deadline = System.nanoTime() + timeoutMs * 1_000_000L
        synchronized(lock) {
            while (!finished) {
                val remainingNs = deadline - System.nanoTime()
                if (remainingNs <= 0) return false
                try {
                    lock.wait(maxOf(1L, remainingNs / 1_000_000L))
                } catch (_: InterruptedException) {
                    Thread.currentThread().interrupt()
                    return false
                }
            }
            return true
        }
    }

    fun state(): State = synchronized(lock) {
        when {
            finished -> State.FINISHED
            cancelled -> State.CANCELLED
            stopping -> State.STOPPING
            else -> State.RUNNING
        }
    }

    fun isFinished(): Boolean = synchronized(lock) { finished }

    /** A thread do worker AINDA está viva? (observação do coordenador inteiro) */
    fun workerAlive(): Boolean = workerThread?.isAlive == true

    fun isAccepting(): Boolean = synchronized(lock) { accepting && !stopping && !cancelled }

    fun lastWorkerError(): Throwable? = synchronized(lock) { lastWorkerError }

    fun sourceFailureMessage(): String? = synchronized(lock) { sourceFailure }

    fun storageFailureMessage(): String? = synchronized(lock) { storageFailure }

    fun counters(): LivePcmCounters = synchronized(lock) {
        LivePcmCounters(
            producedSamples = producedSamples,
            capturedSamples = capturedSamples,
            enqueuedSamples = enqueuedSamples,
            processedSamples = processedSamples,
            okSamples = okSamples,
            silenceSamples = silenceSamples,
            failedSamples = failedSamples,
            cancelledSamples = cancelledSamples,
            lostSamples = lostSamples,
            lateLostSamples = lateLostSamples,
            oddBytesDropped = oddBytesDropped,
            listenerErrors = listenerErrors,
            expectedSamples = producedSamples,
            spoolBytesPeak = spoolBytesPeak,
            indexHighWatermark = indexHighWatermark,
            sourceEof = sourceEof,
            sourceStalled = sourceStalled,
            storageFailure = storageFailure,
            sourceFailure = sourceFailure,
            workerError = lastWorkerError?.let { it.message ?: it.javaClass.simpleName },
            uniqueSamples = uniqueStoredSamples,
            contextualSamples = contextualStoredSamples,
            silenceSkippedSamples = silenceSkippedSamples,
        )
    }

    /** R7/E3 — estatística do PLANO (VAD) para o terminal/evidência; null no
     * modo clássico (blocos fixos). */
    fun planStats(): LivePlanStats? = synchronized(lock) { planner?.stats() }

    // ------------------------------------------------------------------ internos

    private fun ensureRunDir(): File {
        runDir?.let { return it }
        synchronized(lock) {
            runDir?.let { return it }
            val dir = File(spoolDir, "live-${System.nanoTime()}")
            dir.mkdirs()
            runDir = dir
            return dir
        }
    }

    /** Grava UMA janela no spool: [contexto pendente][único em pcm[0,uniqueLen)].
     * Devolve false em falha/limite — nunca lança. O histórico é atualizado
     * SÓ em sucesso (o contexto da próxima janela é o tail do fluxo aceito). */
    private fun storeWindowLocked(pcm: ByteArray, uniqueLen: Int, startSample: Long): Boolean {
        val contextLen = if (contextSamples > 0) minOf(historySize, contextSamples * 2) else 0
        return storeWindowCoreLocked(
            prefixSrc = history,
            prefixOff = historySize - contextLen,
            contextLen = contextLen,
            pcm = pcm,
            uniqueLen = uniqueLen,
            startSample = startSample,
            updateChain = true,
        )
    }

    /**
     * R8/C — janela do caminho por PLANEJADOR: o prefixo de contexto é o ÁUDIO
     * REAL imediatamente anterior no fluxo aceito
     * ([startSample−contextSamples, startSample) do anel), encurtado só no
     * começo do fluxo/disponibilidade — NUNCA um tail de janela distante
     * colado como se fosse adjacente quando o planejador pulou uma lacuna.
     */
    private fun storePlannedWindowLocked(w: PlannedWindow): Boolean {
        var contextLen = 0
        var prefixOff = 0
        if (contextSamples > 0) {
            val endAbs = w.startSample
            val historyEnd = plannerHistoryStart + plannerHistoryBytes / 2
            val fromAbs = maxOf(plannerHistoryStart, endAbs - contextSamples)
            val toAbs = minOf(endAbs, historyEnd)
            if (toAbs > fromAbs) {
                contextLen = ((toAbs - fromAbs) * 2).toInt()
                prefixOff = ((fromAbs - plannerHistoryStart) * 2).toInt()
            }
        }
        return storeWindowCoreLocked(
            prefixSrc = plannerHistory,
            prefixOff = prefixOff,
            contextLen = contextLen,
            pcm = w.pcm,
            uniqueLen = w.pcm.size,
            startSample = w.startSample,
            updateChain = false,
        )
    }

    private fun storeWindowCoreLocked(
        prefixSrc: ByteArray,
        prefixOff: Int,
        contextLen: Int,
        pcm: ByteArray,
        uniqueLen: Int,
        startSample: Long,
        updateChain: Boolean,
    ): Boolean {
        val windowLen = contextLen + uniqueLen
        if (spoolBytesLive + windowLen > maxSpoolBytes) {
            storageFailure = storageFailure ?: "spool cheio (${spoolBytesLive + windowLen} > $maxSpoolBytes bytes)"
            return false
        }
        val dir = ensureRunDir()
        val file = File(dir, "chunk-${nextChunkIndex}.pcm")
        return try {
            FileOutputStream(file).use { out ->
                if (contextLen > 0) out.write(prefixSrc, prefixOff, contextLen)
                out.write(pcm, 0, uniqueLen)
            }
            queue.addLast(ChunkRef(nextChunkIndex, file, windowLen, uniqueLen, startSample))
            // R03/Frente B — preempção imediata da prévia em voo: um chunk
            // definitivo novo sempre vence a prévia especulativa.
            previewPreempted.set(true)
            // R8/D — clock de ENFILEIRAMENTO (lab; no APK normal é no-op): a
            // chegada ao worker é medida contra este instante (backlog/fila).
            if (WhisperLabSeams.feedClockEnabled()) {
                WhisperLabSeams.event(
                    "clock_enqueue",
                    "{\"chunk\":$nextChunkIndex,\"unique_start\":$startSample,\"bytes\":$windowLen," +
                        "\"queue\":${queue.size},\"spool_bytes\":${spoolBytesLive + windowLen}}"
                )
            }
            nextChunkIndex++
            uniqueStoredSamples += uniqueLen / 2
            contextualStoredSamples += contextLen / 2
            enqueuedSamples += windowLen / 2
            if (updateChain && contextSamples > 0) {
                // histórico = tail do fluxo ACEITO (contexto+único da janela
                // recém-armazenada) — usado como contexto da próxima janela.
                val keep = minOf(contextLen + uniqueLen, contextSamples * 2)
                if (uniqueLen >= keep) {
                    System.arraycopy(pcm, uniqueLen - keep, history, 0, keep)
                } else {
                    val fromHist = keep - uniqueLen
                    System.arraycopy(history, historySize - fromHist, history, 0, fromHist)
                    System.arraycopy(pcm, 0, history, fromHist, uniqueLen)
                }
                historySize = keep
            }
            spoolBytesLive += windowLen
            if (spoolBytesLive > spoolBytesPeak) spoolBytesPeak = spoolBytesLive
            if (queue.size > indexHighWatermark) indexHighWatermark = queue.size
            lock.notifyAll()
            true
        } catch (t: Throwable) {
            storageFailure = storageFailure ?: "falha ao gravar spool: ${t.message}"
            try { file.delete() } catch (_: Throwable) {}
            false
        }
    }

    /** R8/C — anexa bytes ACEITOS ao anel de contexto (antes das emissões). */
    private fun appendPlannerHistoryLocked(bytes: ByteArray, offset: Int, length: Int) {
        if (length <= 0) return
        val need = plannerHistoryBytes + length
        if (need > plannerHistory.size) {
            var cap = if (plannerHistory.size == 0) 1 shl 16 else plannerHistory.size
            while (cap < need) cap = cap shl 1
            plannerHistory = plannerHistory.copyOf(cap)
        }
        System.arraycopy(bytes, offset, plannerHistory, plannerHistoryBytes, length)
        plannerHistoryBytes += length
    }

    /** R8/C — poda o anel: nada antes de [bufStart−contextSamples] do fluxo
     * aceito pode virar prefixo de janela futura (o buffer do planejador só
     * avança), então o excedente é solto — RAM limitada a contexto + pendente. */
    private fun trimPlannerHistoryLocked() {
        val p = planner ?: return
        if (plannerHistoryBytes <= 0) return
        val bufStartAbs = (plannerAcceptedSamples - p.pendingSamples).coerceAtLeast(0L)
        val keepFrom = (bufStartAbs - contextSamples).coerceAtLeast(0L)
        if (keepFrom > plannerHistoryStart) {
            val dropBytes = minOf(((keepFrom - plannerHistoryStart) * 2).toInt(), plannerHistoryBytes)
            if (dropBytes > 0) {
                System.arraycopy(plannerHistory, dropBytes, plannerHistory, 0, plannerHistoryBytes - dropBytes)
                plannerHistoryBytes -= dropBytes
                plannerHistoryStart += dropBytes / 2
            }
        }
    }

    private fun flushAccLocked() {
        // R7/E3: com planejador, o flush é do PLANEJADOR (cauda com sinal vira
        // janela; o resto é contabilizado) — o que não couber no spool é perda
        // CONTADA, nunca pendência silenciosa.
        if (planner != null) {
            val emissions = try {
                planner!!.flush()
            } catch (t: Throwable) {
                storageFailure = storageFailure ?: "planejador falhou no flush: ${t.message ?: t.javaClass.simpleName}"
                emptyList()
            }
            silenceSkippedSamples = planner!!.skippedSilenceSamples
            val lost = storePlannedLocked(emissions)
            if (lost > 0) {
                capturedSamples -= lost
                lostSamples += lost
            }
            return
        }
        if (accSize > 0) {
            val stored = storeWindowLocked(acc, accSize, uniqueStoredSamples)
            if (!stored) {
                val n = (accSize / 2).toLong()
                capturedSamples -= n
                lostSamples += n
            }
            accSize = 0
        }
    }

    /**
     * R03/Frente B — `true` quando há prévia em voo preemptada (observação
     * para testes/runner; o runner recebe o mesmo via `isPreempted()`).
     */
    fun isPreviewPreempted(): Boolean = previewPreempted.get()

    /**
     * R03/Frente B — monta o [PreviewRequest] sob o `lock` (cópia read-only
     * do trecho aberto + até `contextMs` de contexto real do anel do
     * planejador imediatamente anterior a `pcmStartSample`). Chamar COM o
     * `lock` adquirido. Nunca toca em contadores nem no spool.
     */
    private fun buildPreviewRequestLocked(
        snap: LiveOpenSpeechSnapshot,
        contextMs: Int,
    ): PreviewRequest {
        val wantSamples = if (contextMs > 0) (contextMs.toLong() * 16L).toInt().coerceAtLeast(0) else 0
        var prefixLen = 0
        var prefixOff = 0
        var prefixSrc: ByteArray = snap.pcm
        if (wantSamples > 0 && plannerHistoryBytes > 0) {
            val endAbs = snap.pcmStartSample
            val historyEnd = plannerHistoryStart + plannerHistoryBytes / 2
            val fromAbs = maxOf(plannerHistoryStart, endAbs - wantSamples)
            val toAbs = minOf(endAbs, historyEnd)
            if (toAbs > fromAbs) {
                prefixLen = ((toAbs - fromAbs) * 2L).toInt()
                prefixOff = ((fromAbs - plannerHistoryStart) * 2L).toInt()
                prefixSrc = plannerHistory
            }
        }
        val combined: ByteArray
        val contextSamples: Int
        val combinedStart: Long
        if (prefixLen > 0) {
            combined = ByteArray(prefixLen + snap.pcm.size)
            System.arraycopy(prefixSrc, prefixOff, combined, 0, prefixLen)
            System.arraycopy(snap.pcm, 0, combined, prefixLen, snap.pcm.size)
            contextSamples = prefixLen / 2
            combinedStart = snap.pcmStartSample - contextSamples
        } else {
            combined = snap.pcm.copyOf()
            contextSamples = 0
            combinedStart = snap.pcmStartSample
        }
        return PreviewRequest(
            pcm = combined,
            openStartSample = snap.openStartSample,
            pcmStartSample = combinedStart,
            snapshotEndSample = snap.snapshotEndSample,
            contextSamples = contextSamples,
            lastSpeechEndSample = snap.lastSpeechEndSample,
            quietRunMs = snap.quietRunMs,
            remainingToMaxMs = snap.remainingToMaxMs,
        )
    }

    private fun workerLoop() {
        while (true) {
            var ref: ChunkRef? = null
            var previewReq: PreviewRequest? = null
            var previewRunnerLocal: PreviewRunner? = null
            synchronized(lock) {
                // 1. Prioridade estrita para a `queue`: prévia nunca entra na
                // fila e nunca grava arquivo no spool.
                if (queue.isNotEmpty()) {
                    ref = queue.removeFirst()
                } else if (workerShouldExit || stopping || cancelled) {
                    // Sem fila e em teardown: nada de prévia; o laço termina
                    // quando `workerShouldExit` (stop/cancel marcam os dois).
                    if (workerShouldExit) {
                        // sai do `synchronized`; o `break` vem fora.
                    } else {
                        try {
                            lock.wait()
                        } catch (_: InterruptedException) {
                            Thread.currentThread().interrupt()
                            workerShouldExit = true
                        }
                    }
                } else {
                    val cfg = previewConfig
                    val pl = planner
                    if (cfg != null && pl != null && pl.isInSpeech()) {
                        val snap = pl.openSpeechSnapshot(cfg.maxAudioSamples)
                        if (snap != null) {
                            val decision = try {
                                cfg.runner.shouldRunPreview(snap, queue.size)
                            } catch (_: Throwable) {
                                LivePreviewPolicy.Decision.Skip(LivePreviewPolicy.SkipReason.DISABLED, 2_000L)
                            }
                            if (decision is LivePreviewPolicy.Decision.Run) {
                                // 4. Execução fora do lock: monta o request sob
                                // o lock, libera, e executa fora.
                                previewReq = buildPreviewRequestLocked(snap, cfg.contextMs)
                                previewRunnerLocal = cfg.runner
                                previewPreempted.set(false)
                            } else {
                                // 5. Espera sem busy-wait: reavalia a cadência
                                // em até 250 ms (ou o menor tempo elegível).
                                try {
                                    lock.wait(250L)
                                } catch (_: InterruptedException) {
                                    Thread.currentThread().interrupt()
                                    workerShouldExit = true
                                }
                            }
                        } else {
                            try {
                                lock.wait(250L)
                            } catch (_: InterruptedException) {
                                Thread.currentThread().interrupt()
                                workerShouldExit = true
                            }
                        }
                    } else {
                        // Prévia desligada ou fora de fala: `wait()` normal
                        // (acordado por `feed()` quando chunk chega ou na
                        // transição `inSpeech:false -> true`).
                        try {
                            lock.wait()
                        } catch (_: InterruptedException) {
                            Thread.currentThread().interrupt()
                            workerShouldExit = true
                        }
                    }
                }
            }
            // Prévia *latest-only* fora do spool: nunca altera contadores,
            // `spoolBytesLive/Peak`, `indexHighWatermark` nem `isBalanced()`.
            if (previewReq != null && previewRunnerLocal != null) {
                try {
                    val req = previewReq
                    val runner = previewRunnerLocal
                    runner.runPreview(req) { previewPreempted.get() }
                } catch (_: Throwable) {
                    // Prévia nunca derruba o worker nem contamina o terminal:
                    // exceção do runner é descartada (o definitivo segue).
                }
                continue
            }
            if (ref == null) {
                val shouldBreak = synchronized(lock) { workerShouldExit && queue.isEmpty() }
                if (shouldBreak) break
                continue
            }

            val taken = ref
            val chunk: Chunk? = try {
                val bytes = ByteArray(taken.bytes)
                RandomAccessFile(taken.file, "r").use { raf -> raf.readFully(bytes) }
                Chunk(taken.index, bytes, taken.uniqueStartSample, taken.uniqueStartSample + taken.uniqueSampleCount)
            } catch (t: Throwable) {
                synchronized(lock) {
                    lastWorkerError = t
                    // Aceito, mas o spool ficou ilegível: perda PÓS-aceite do
                    // trecho ÚNICO (o contexto repetido não é áudio novo), contada
                    // separadamente (o balanço continua fechando).
                    lateLostSamples += taken.uniqueSampleCount.toLong()
                    spoolBytesLive -= taken.bytes
                }
                try { taken.file.delete() } catch (_: Throwable) {}
                null
            }

            if (chunk != null) {
                var result: T? = null
                var ok = true
                try {
                    result = worker.process(chunk)
                } catch (t: Throwable) {
                    ok = false
                    synchronized(lock) { lastWorkerError = t }
                }
                try { taken.file.delete() } catch (_: Throwable) {}
                synchronized(lock) {
                    spoolBytesLive -= taken.bytes
                    // R6/D2: a contabilidade de PROCESSADO é por amostra ÚNICA
                    // (o contexto repetido não infla ok/silêncio/falha).
                    processedSamples += chunk.uniqueSampleCount.toLong()
                    if (!ok) {
                        failedSamples += chunk.uniqueSampleCount.toLong()
                    } else if (worker.isFailure(result)) {
                        failedSamples += chunk.uniqueSampleCount.toLong()
                    } else if (worker.isSilence(result)) {
                        silenceSamples += chunk.uniqueSampleCount.toLong()
                    } else {
                        okSamples += chunk.uniqueSampleCount.toLong()
                    }
                    // Entrega TESTE-E-CHAMADA atômica em relação a cancel();
                    // exceção do listener não pode derrubar o worker.
                    if (!cancelled && listener != null) {
                        try {
                            listener.onChunkProcessed(chunk, result, ok)
                        } catch (_: Throwable) {
                            listenerErrors++
                        }
                    }
                    lock.notifyAll()
                }
            }
        }
        val wasCancelled: Boolean
        // R11/G-fix (corrida do TERMINAL) — o callback do listener é entregue
        // ANTES de publicar `finished`. Contrato agora garantido: quem observa o
        // terminal ([awaitFinished]/[isFinished]/[state] == FINISHED) já recebeu
        // [Listener.onFinished]. Antes, `finished = true` era publicado primeiro
        // e o callback vinha depois: quem espera o terminal (o `stopAndAwait` da
        // rota de produção, e o retrato terminal de counters/export logo em
        // seguida) podia ver o pipeline "terminado" ANTES de o callback publicar
        // o último texto/reparo deferido (`WhisperActivity` terminal = finalize
        // do committer) — o retrato terminal saía cedo. O callback corre FORA do
        // lock (não há reentrância: nenhum listener do produto chama de volta
        // métodos sincronizados do pipeline).
        synchronized(lock) { wasCancelled = cancelled }
        try {
            listener?.onFinished(wasCancelled)
        } catch (_: Throwable) {
            synchronized(lock) { listenerErrors++ }
        }
        synchronized(lock) {
            finished = true
            lock.notifyAll()
        }
    }
}

/**
 * Contadores do caminho ao vivo em AMOSTRAS (PCM16). Invariantes terminais:
 * produzido == capturado + perdido; capturado == processado + cancelado;
 * processado == ok + silêncio + falha. [isBalanced] confere tudo; [summary]
 * imprime inclusive perdidos/cancelados (nunca um descarte invisível).
 */
data class LivePcmCounters(
    val producedSamples: Long,
    val capturedSamples: Long,
    val enqueuedSamples: Long,
    val processedSamples: Long,
    val okSamples: Long,
    val silenceSamples: Long,
    val failedSamples: Long,
    val cancelledSamples: Long,
    val lostSamples: Long,
    /** Aceito que ficou ilegível no spool (perda pós-aceite). */
    val lateLostSamples: Long,
    val oddBytesDropped: Long,
    val listenerErrors: Int,
    val expectedSamples: Long,
    val spoolBytesPeak: Long,
    val indexHighWatermark: Int,
    val sourceEof: Boolean,
    val sourceStalled: Boolean,
    val storageFailure: String?,
    val sourceFailure: String?,
    /** R4/C2: último erro do worker (transcrição/IO) — entra no terminal. */
    val workerError: String? = null,
    /** R6/D2 — amostras ÚNICAS já emitidas ao spool (dono exclusivo; não conta
     * contexto repetido). No terminal sem cancelamento == processado+lateLost;
     * durante o run, o que falta está pendente em RAM. */
    val uniqueSamples: Long = 0L,
    /** R6/D2 — amostras de CONTEXTO repetido emitidas (decode extra, nenhum
     * áudio novo). 0 no modo clássico. */
    val contextualSamples: Long = 0L,
    /** R7/E3 — amostras decididas como SILÊNCIO pelo planejador (VAD): não
     * decodificadas, contabilizadas e mapeadas em intervalos — nunca descarte
     * silencioso. 0 no modo clássico. */
    val silenceSkippedSamples: Long = 0L,
) {
    fun isBalanced(): Boolean =
        producedSamples == capturedSamples + lostSamples &&
            capturedSamples == processedSamples + cancelledSamples + lateLostSamples + silenceSkippedSamples &&
            processedSamples == okSamples + silenceSamples + failedSamples &&
            expectedSamples == producedSamples

    /** Invariantes que valem A QUALQUER momento (durante o run ainda pode haver
     * aceito pendente): produzido == capturado+perdido e subcontadores fecham. */
    fun isConsistent(): Boolean =
        producedSamples == capturedSamples + lostSamples &&
            processedSamples == okSamples + silenceSamples + failedSamples &&
            capturedSamples >= processedSamples + cancelledSamples + lateLostSamples + silenceSkippedSamples &&
            // R6/D2: o volume de decode é exatamente único + contexto repetido.
            (uniqueSamples == 0L || enqueuedSamples == uniqueSamples + contextualSamples)

    /** Sobra aceita ainda não resolvida (fila/em processamento/silêncio pendente). */
    fun pendingSamples(): Long =
        capturedSamples - processedSamples - cancelledSamples - lateLostSamples - silenceSkippedSamples

    fun lossVisible(): Boolean =
        lostSamples > 0 || lateLostSamples > 0 || cancelledSamples > 0 || failedSamples > 0 || sourceStalled ||
            // R4/C2: falha de fonte/storage sem contadores de perda AINDA é
            // interrupção; byte ímpar descartado é perda EXPLÍCITA.
            sourceFailure != null || storageFailure != null || oddBytesDropped > 0

    fun summary(): String =
        "produced=$producedSamples captured=$capturedSamples enqueued=$enqueuedSamples " +
            "unique=$uniqueSamples contextual=$contextualSamples " +
            "processed=$processedSamples ok=$okSamples silence=$silenceSamples failed=$failedSamples " +
            "cancelled=$cancelledSamples lost=$lostSamples lateLost=$lateLostSamples oddBytes=$oddBytesDropped " +
            "silenceSkipped=$silenceSkippedSamples " +
            "listenerErrors=$listenerErrors eof=$sourceEof stalled=$sourceStalled " +
            "spoolPeak=$spoolBytesPeak idxPeak=$indexHighWatermark" +
            (storageFailure?.let { " storageFailure=[$it]" } ?: "") +
            (sourceFailure?.let { " sourceFailure=[$it]" } ?: "")
}

/** Fonte de PCM16 mono — AudioRecord em produção; fake/arquivo nos testes. */
interface LivePcmSource {
    /** Lê até buffer.size bytes; devolve >0 lidos, 0 se nada agora, <0 em fim/erro. */
    fun read(buffer: ByteArray): Int

    /** Encerra a fonte (idempotente; nunca lança). */
    fun close()
}
