package br.gov.sp.pcsp.launcher

/**
 * R03/Frente A — política PURA da prévia revisável adaptativa (`C2`).
 *
 * Seam puro: sem Android, sem I/O. Decide quando disparar uma prévia
 * especulativa *latest-only* fora do spool, com cadência adaptativa por EMA,
 * disjuntor com histerese e guardas de proximidade do teto e fala nova
 * mínima. A reconciliação de texto vive em [LivePreviewTextStabilizer]
 * (mesmo arquivo, também puro).
 *
 * Cadência: `emaPreviewMs` (EMA do `wallMs` das prévias, `alpha = 0.35`) e
 * `emaDefinitiveRtf` (EMA de `wallMs / uniqueAudioMs` dos chunks definitivos,
 * `alpha = 0.35`). Intervalo dinâmico entre prévias:
 * `clamp(max(2000, 2.5 × emaPreviewMs), 2000, 6000)`.
 *
 * Disjuntor: pausa quando `queueSize >= 1` OU `emaDefinitiveRtf > 0.80` OU
 * `emaPreviewMs > 2_500`; retoma somente quando `queueSize == 0` E
 * `emaDefinitiveRtf < 0.65` (e `emaPreviewMs <= 2_200` ou após recuperação /
 * novo chunk definitivo rápido). Quando uma prévia é pulada, [decide]
 * devolve um [SkipReason] explícito para telemetria.
 *
 * Disparo ([decide]): exige `inSpeech == true`, `queueSize == 0`,
 * `!stopping && !cancelled`; guarda de proximidade do teto
 * (`remainingToMaxMs <= 1_500` → `NEAR_MAX_SEGMENT`); fala nova mínima
 * (`>= 1_000 ms` desde a última prévia do mesmo `openStartSample`, ou
 * `>= 800 ms` com micro-pausa `quietRunMs in 300..500`); senão
 * `MIN_NEW_SPEECH`. Sem fala nova suficiente, a prévia não re-dispara.
 */
class LivePreviewPolicy(
    /** `false` = prévia totalmente desligada (perfis `B0`/`C1`). */
    var enabled: Boolean = true,
    private val alpha: Double = DEFAULT_ALPHA,
) {
    /** Motivo explícito de pulo de prévia (telemetria `live_preview_skipped`). */
    enum class SkipReason {
        DISABLED,
        QUEUE_NON_EMPTY,
        RTF_HIGH,
        PREVIEW_SLOW,
        /** R06a — disjuntor de falhas consecutivas de prévia (≥ 3, não preemptadas). */
        PREVIEW_FAILURES,
        NEAR_MAX_SEGMENT,
        MIN_NEW_SPEECH,
        COOLDOWN,
        NOT_IN_SPEECH,
    }

    /** Decisão de disparo: executar ou pular com motivo. */
    sealed class Decision {
        /** Executar a prévia agora; [intervalMs] = cadência vigente. */
        data class Run(val intervalMs: Long) : Decision()

        /** Pular a prévia; [reason] vai na telemetria. */
        data class Skip(val reason: SkipReason, val intervalMs: Long) : Decision()
    }

    private val lock = Any()
    private var emaPreviewMs: Double? = null
    private var emaDefinitiveRtf: Double? = null
    private var lastSingleDefinitiveRtf: Double? = null
    private var lastPreviewTimeMs: Long? = null
    private var lastPreviewOpenStart: Long? = null
    private var lastPreviewEndSample: Long? = null
    private var paused = false
    private var pausedSinceMs: Long? = null
    /**
     * R06a — falhas consecutivas de prévia (não preemptadas: `NoSpeech`,
     * texto vazio ou `Failed`). Ao atingir [MAX_PREVIEW_FAILURES] o disjuntor
     * [SkipReason.PREVIEW_FAILURES] pausa prévias até o próximo
     * [recordDefinitiveChunk] ou [resetPreviewHistory]. Sucesso zera.
     */
    private var consecutivePreviewFailures = 0

    /**
     * Intervalo dinâmico vigente entre prévias (ms).
     * Sem histórico de prévia: 2 s (mínimo).
     */
    fun nextIntervalMs(): Long = synchronized(lock) { intervalLocked() }

    /** EMA do `wallMs` das prévias (`null` = sem amostra ainda). */
    fun emaPreviewMsOrNull(): Double? = synchronized(lock) { emaPreviewMs }

    /** EMA do RTF definitivo (`null` = sem amostra ainda). */
    fun emaDefinitiveRtfOrNull(): Double? = synchronized(lock) { emaDefinitiveRtf }

    /** `true` quando o disjuntor está pausando prévias (histerese). */
    fun isPaused(): Boolean = synchronized(lock) { paused }

    /**
     * Alimenta a EMA do RTF definitivo ao fim de cada chunk definitivo.
     * `uniqueAudioMs <= 0` é ignorado (sem áudio único, sem RTF).
     *
     * R06a — protege o `ema_rtf` contra a janela 0 curta/fria: janelas muito
     * curtas (`uniqueAudioMs < MIN_DEFINITIVE_MS_FOR_RTF`) NÃO alimentam a EMA
     * (o overhead fixo da 1ª janela travaria `rtf_high` por ~45 s com regime
     * estacionário em RTF ≈ 0,30). Na inicialização (`ema == null`), a janela
     * 0 (`windowIndex == 0`) também é ignorada mesmo quando longa (fria).
     * O disjuntor `rtf_high` (> 0,80 / histerese < 0,65) segue totalmente
     * ativo a partir das janelas normais (≥ 3 s).
     */
    fun recordDefinitiveChunk(uniqueAudioMs: Long, wallMs: Long, windowIndex: Int = WINDOW_INDEX_UNKNOWN) =
        synchronized(lock) {
            if (uniqueAudioMs <= 0L) return@synchronized
            // R06a — qualquer chunk definitivo válido destrava o disjuntor de
            // falhas de prévia (mesmo janela curta: o worker definitivo fluiu).
            consecutivePreviewFailures = 0
            if (uniqueAudioMs < MIN_DEFINITIVE_MS_FOR_RTF) return@synchronized
            if (windowIndex == 0 && emaDefinitiveRtf == null) return@synchronized
            val rtf = wallMs.toDouble() / uniqueAudioMs.toDouble()
            if (!rtf.isFinite() || rtf < 0.0) return@synchronized
            lastSingleDefinitiveRtf = rtf
            emaDefinitiveRtf = if (emaDefinitiveRtf == null) rtf
            else alpha * rtf + (1.0 - alpha) * emaDefinitiveRtf!!
        }

    /**
     * Registra uma prévia executada e exibida (para EMA + cooldown + fala nova).
     * Chamar uma vez por prévia cujo texto foi publicado; preemptadas/descartadas
     * usam [recordPreviewWall] (só EMA, sem mover a régua de fala nova).
     */
    fun recordPreview(wallMs: Long, openStartSample: Long, snapshotEndSample: Long, nowMs: Long) =
        synchronized(lock) {
            recordPreviewWallLocked(wallMs.coerceAtLeast(0L).toDouble())
            lastPreviewTimeMs = nowMs
            lastPreviewOpenStart = openStartSample
            lastPreviewEndSample = snapshotEndSample
            // R06a — sucesso zera as falhas consecutivas.
            consecutivePreviewFailures = 0
        }

    /**
     * R06a — registra prévia concluída SEM texto útil (`NoSpeech`, texto vazio
     * ou `Failed`, NÃO preemptada): avança `lastPreviewTimeMs` e
     * `lastPreviewEndSample` (respeito estrito a `COOLDOWN` + `MIN_NEW_SPEECH`,
     * zero spin-loop), atualiza a EMA e incrementa as falhas consecutivas.
     * Preempção usa [recordPreviewWall] (não avança, não conta).
     */
    fun recordPreviewFailure(
        wallMs: Long,
        openStartSample: Long,
        snapshotEndSample: Long,
        nowMs: Long,
    ) = synchronized(lock) {
        recordPreviewWallLocked(wallMs.coerceAtLeast(0L).toDouble())
        lastPreviewTimeMs = nowMs
        lastPreviewOpenStart = openStartSample
        lastPreviewEndSample = snapshotEndSample
        consecutivePreviewFailures += 1
    }

    /** R06a — falhas consecutivas de prévia (observação p/ testes/telemetria). */
    fun previewFailureCount(): Int = synchronized(lock) { consecutivePreviewFailures }

    /**
     * Registra só o `wallMs` na EMA (prévia preemptada/descartada/falha).
     * Não move cooldown nem fala nova — a próxima prévia segue devendo
     * `MIN_NEW_SPEECH` desde a última exibida.
     */
    fun recordPreviewWall(wallMs: Long) = synchronized(lock) {
        recordPreviewWallLocked(wallMs.coerceAtLeast(0L).toDouble())
    }

    private fun recordPreviewWallLocked(w: Double) {
        if (!w.isFinite() || w < 0.0) return
        emaPreviewMs = if (emaPreviewMs == null) w else alpha * w + (1.0 - alpha) * emaPreviewMs!!
    }

    /** Limpa o histórico de prévia (troca de segmento / commit definitivo). */
    fun resetPreviewHistory() = synchronized(lock) {
        lastPreviewTimeMs = null
        lastPreviewOpenStart = null
        lastPreviewEndSample = null
        // R06a — reset também destrava o disjuntor de falhas de prévia.
        consecutivePreviewFailures = 0
    }

    /**
     * Decide se dispara a prévia agora.
     *
     * @param nowMs relógio monotônico do chamador (ms; o pipeline usa
     *   `System.currentTimeMillis()` — a política nunca lê relógio sozinha,
     *   para ser determinística em teste JVM).
     * @param inSpeech planejador está em fala aberta.
     * @param queueSize itens definitivos pendentes no spool (`>= 1` pausa).
     * @param stopping `requestStop()` pedido; @param cancelled `cancel()` pedido.
     * @param remainingToMaxMs quanto falta para o teto do segmento aberto.
     * @param openStartSample início absoluto do segmento aberto (`coreStart`).
     * @param snapshotEndSample posição atual (`pos`) — fim do recorte da prévia.
     * @param quietRunMs duração de não-fala em andamento (`quietRun × 20`).
     */
    fun decide(
        nowMs: Long,
        inSpeech: Boolean,
        queueSize: Int,
        stopping: Boolean,
        cancelled: Boolean,
        remainingToMaxMs: Long,
        openStartSample: Long,
        snapshotEndSample: Long,
        quietRunMs: Long,
    ): Decision = synchronized(lock) {
        val interval = intervalLocked()
        if (!enabled || stopping || cancelled) {
            return@synchronized Decision.Skip(SkipReason.DISABLED, interval)
        }
        if (!inSpeech) {
            return@synchronized Decision.Skip(SkipReason.NOT_IN_SPEECH, interval)
        }
        // Disjuntor com histerese (auto-throttling).
        if (!paused) {
            val block = pauseReasonLocked(queueSize)
            if (block != null) {
                paused = true
                pausedSinceMs = nowMs
                return@synchronized Decision.Skip(block, interval)
            }
        } else {
            if (resumeReadyLocked(queueSize, nowMs)) {
                paused = false
                pausedSinceMs = null
            } else {
                val block = pauseReasonLocked(queueSize)
                    ?: SkipReason.RTF_HIGH
                return@synchronized Decision.Skip(block, interval)
            }
        }
        if (queueSize >= 1) {
            return@synchronized Decision.Skip(SkipReason.QUEUE_NON_EMPTY, interval)
        }
        if (remainingToMaxMs <= NEAR_MAX_SEGMENT_MS) {
            return@synchronized Decision.Skip(SkipReason.NEAR_MAX_SEGMENT, interval)
        }
        val lastT = lastPreviewTimeMs
        if (lastT != null && nowMs - lastT < interval) {
            return@synchronized Decision.Skip(SkipReason.COOLDOWN, interval)
        }
        val newSpeechMs = newSpeechMsLocked(openStartSample, snapshotEndSample)
        val needMs = if (quietRunMs in QUIET_MIN_MS..QUIET_MAX_MS) ANTICIPATE_NEW_SPEECH_MS
        else MIN_NEW_SPEECH_MS
        if (newSpeechMs < needMs) {
            return@synchronized Decision.Skip(SkipReason.MIN_NEW_SPEECH, interval)
        }
        return@synchronized Decision.Run(interval)
    }

    // ------------------------------------------------------------- internos

    private fun intervalLocked(): Long {
        val ema = emaPreviewMs
        if (ema == null || !ema.isFinite()) return MIN_INTERVAL_MS
        val raw = maxOf(MIN_INTERVAL_MS.toDouble(), 2.5 * ema)
        return raw.coerceIn(MIN_INTERVAL_MS.toDouble(), MAX_INTERVAL_MS.toDouble()).toLong()
    }

    private fun pauseReasonLocked(queueSize: Int): SkipReason? {
        if (queueSize >= 1) return SkipReason.QUEUE_NON_EMPTY
        // R06a — disjuntor de falhas consecutivas tem prioridade descritiva:
        // 3+ prévias seguidas sem texto útil pausam até definitivo/reset.
        if (consecutivePreviewFailures >= MAX_PREVIEW_FAILURES) return SkipReason.PREVIEW_FAILURES
        val rtf = emaDefinitiveRtf
        if (rtf != null && rtf.isFinite() && rtf > PAUSE_RTF) return SkipReason.RTF_HIGH
        val pm = emaPreviewMs
        if (pm != null && pm.isFinite() && pm > PAUSE_PREVIEW_MS) return SkipReason.PREVIEW_SLOW
        return null
    }

    private fun resumeReadyLocked(queueSize: Int, nowMs: Long): Boolean {
        if (queueSize != 0) return false
        // R06a — com 3+ falhas consecutivas, só definitivo/reset destrava
        // (nem tempo nem EMA rápida bastam).
        if (consecutivePreviewFailures >= MAX_PREVIEW_FAILURES) return false
        val rtf = emaDefinitiveRtf ?: return true
        if (!rtf.isFinite() || rtf >= RESUME_RTF) return false
        val pm = emaPreviewMs
        if (pm == null || !pm.isFinite() || pm <= RESUME_PREVIEW_MS) return true
        // Recuperação: novo chunk definitivo rápido prova que o worker
        // destravou, mesmo com a EMA de prévia ainda alta.
        val single = lastSingleDefinitiveRtf
        if (single != null && single.isFinite() && single < RESUME_RTF) return true
        // Recuperação por tempo: pausado há bastante tempo sem piora.
        val since = pausedSinceMs
        if (since != null && nowMs - since > RECOVERY_MS) return true
        return false
    }

    private fun newSpeechMsLocked(openStartSample: Long, snapshotEndSample: Long): Long {
        val lastOpen = lastPreviewOpenStart
        val lastEnd = lastPreviewEndSample
        val totalOpenSamples = (snapshotEndSample - openStartSample).coerceAtLeast(0L)
        if (lastOpen == null || lastOpen != openStartSample || lastEnd == null) {
            return totalOpenSamples * 1000L / 16_000L
        }
        return (snapshotEndSample - lastEnd).coerceAtLeast(0L) * 1000L / 16_000L
    }

    companion object {
        /** `alpha` das duas EMAs (prévia e RTF definitivo). */
        const val DEFAULT_ALPHA = 0.35

        /** Intervalo mínimo/máximo entre prévias (ms). */
        const val MIN_INTERVAL_MS = 2_000L

        /** Intervalo mínimo/máximo entre prévias (ms). */
        const val MAX_INTERVAL_MS = 6_000L

        /** Pausa quando `emaDefinitiveRtf > 0.80`. */
        const val PAUSE_RTF = 0.80

        /** Retoma quando `emaDefinitiveRtf < 0.65` (e `queue == 0`). */
        const val RESUME_RTF = 0.65

        /** Pausa quando `emaPreviewMs > 2_500`. */
        const val PAUSE_PREVIEW_MS = 2_500L

        /** Retoma quando `emaPreviewMs <= 2_200` (ou recuperação). */
        const val RESUME_PREVIEW_MS = 2_200L

        /** Guarda de proximidade do teto: `remaining <= 1_500` espera o definitivo. */
        const val NEAR_MAX_SEGMENT_MS = 1_500L

        /** Fala nova mínima desde a última prévia do mesmo segmento (ms). */
        const val MIN_NEW_SPEECH_MS = 1_000L

        /** Com micro-pausa (`quietRunMs in 300..500`), antecipa com `>= 800 ms`. */
        const val ANTICIPATE_NEW_SPEECH_MS = 800L

        /** Janela de micro-pausa que autoriza antecipação (ms). */
        const val QUIET_MIN_MS = 300L

        /** Janela de micro-pausa que autoriza antecipação (ms). */
        const val QUIET_MAX_MS = 500L

        /** Recuperação por tempo: pausado há mais de 10 s sem piora. */
        const val RECOVERY_MS = 10_000L

        /**
         * R06a — 3 falhas consecutivas de prévia (não preemptadas) abrem o
         * disjuntor [SkipReason.PREVIEW_FAILURES].
         */
        const val MAX_PREVIEW_FAILURES = 3

        /**
         * R06a — janela definitiva mínima p/ alimentar o `ema_rtf` (ms de áudio
         * único). Janelas mais curtas são ignoradas (frias/não representativas).
         */
        const val MIN_DEFINITIVE_MS_FOR_RTF = 3_000L

        /** R06a — `windowIndex` desconhecido (chamador legado sem índice). */
        const val WINDOW_INDEX_UNKNOWN = -1
    }
}

/**
 * R03/Frente A — estabilizador PURO do texto de prévia (LocalAgreement-2 leve).
 *
 * Recebe `(rawText, segments, contextMs, officialDisplayText, openStartSample)`:
 * 1. se `segments` não vazio e `contextMs > 0`, descarta segmentos que terminam
 *    inteiramente dentro do contexto (`endMs <= contextMs`);
 * 2. aplica `LiveTransientPartial.stripPrefixOverlap(officialDisplayText, …)`
 *    como fallback para remover repetição na fronteira com o `committer`;
 * 3. LocalAgreement-2 leve: dentro do mesmo `openStartSample`, compara as
 *    palavras normalizadas da prévia anterior com a atual, preserva o maior
 *    prefixo comum (`stablePrefix`, na redação anterior para não oscilar
 *    caixa/pontuação) e anexa a cauda divergente (`volatileTail`);
 * 4. reseta quando `openStartSample` muda ou no `reset()` (chunk definitivo).
 *
 * Sem Android, sem I/O. A publicação continua fora do `committer`
 * (cauda transitória, nunca `COMMITTED`).
 */
class LivePreviewTextStabilizer {
    private val lock = Any()
    private var lastOpenStart: Long? = null
    private var prevWords: List<String> = emptyList()

    /**
     * Estabiliza o texto da prévia para exibição como cauda transitória.
     * `""` = nada novo a exibir (a UI mantém o último publicado).
     */
    fun stabilize(
        rawText: String,
        segments: List<LiveSegmentTime>?,
        contextMs: Long,
        officialDisplayText: String,
        openStartSample: Long,
    ): String = synchronized(lock) {
        val filtered = if (!segments.isNullOrEmpty() && contextMs > 0L) {
            segments.filter { it.t1Ms > contextMs }
                .joinToString(" ") { it.text.trim() }.trim()
        } else {
            rawText.trim()
        }
        if (filtered.isEmpty()) {
            if (lastOpenStart == null || lastOpenStart != openStartSample) {
                lastOpenStart = openStartSample
            }
            prevWords = emptyList()
            return@synchronized ""
        }
        val stripped = LiveTransientPartial.stripPrefixOverlap(officialDisplayText, filtered).trim()
        if (stripped.isEmpty()) {
            lastOpenStart = openStartSample
            prevWords = emptyList()
            return@synchronized ""
        }
        if (lastOpenStart == null || lastOpenStart != openStartSample) {
            lastOpenStart = openStartSample
            prevWords = splitWords(stripped)
            return@synchronized stripped
        }
        val currWords = splitWords(stripped)
        val k = commonPrefixLen(prevWords, currWords)
        val stable = prevWords.take(k)
        val tail = currWords.drop(k)
        val out = (stable + tail).joinToString(" ").trim()
        prevWords = splitWords(out.ifEmpty { stripped })
        return@synchronized out
    }

    /** Reseta o estado (chunk definitivo entregue, terminal ou cancel). */
    fun reset() = synchronized(lock) {
        lastOpenStart = null
        prevWords = emptyList()
    }

    /** Palavras da última saída (observação para testes/telemetria). */
    fun prevText(): String = synchronized(lock) { prevWords.joinToString(" ") }

    private fun splitWords(s: String): List<String> =
        s.trim().split(Regex("\\s+")).filter { it.isNotBlank() }

    private fun norm(w: String): String =
        w.lowercase().trim('.', ',', ';', ':', '!', '?', '"', '\'', '«', '»', '(', ')')

    private fun commonPrefixLen(a: List<String>, b: List<String>): Int {
        val n = minOf(a.size, b.size)
        var k = 0
        while (k < n && norm(a[k]) == norm(b[k])) k++
        return k
    }
}
