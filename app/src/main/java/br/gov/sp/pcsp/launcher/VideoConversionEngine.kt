package br.gov.sp.pcsp.launcher

import android.content.Context
import android.media.MediaExtractor
import android.media.MediaFormat
import android.media.MediaMetadataRetriever
import android.net.Uri
import android.os.CancellationSignal
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import android.system.Os
import android.system.OsConstants
import com.arthenica.ffmpegkit.FFmpegKitConfig
import com.arthenica.ffmpegkit.FFmpegSession
import com.arthenica.ffmpegkit.MediaInformationSession
import com.arthenica.ffmpegkit.ReturnCode
import com.arthenica.ffmpegkit.Session
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.IOException
import java.util.Collections
import java.util.Locale
import java.util.UUID
import java.util.concurrent.CancellationException
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.Executors
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicInteger
import java.util.concurrent.atomic.AtomicLong
import kotlin.math.roundToInt
import kotlin.math.roundToLong

/** Sonda e converte documentos SAF com o FFmpegKit do pacote nativo do SIG.
 * Chamar a API na main thread. Cada instância tem um worker e uma operação corrente;
 * uma nova operação substitui a anterior. O arquivo só passa ao chamador no callback de sucesso.
 */
class VideoConversionEngine(context: Context) : AutoCloseable {
    data class Source(
        val uri: Uri,
        val name: String,
        val meta: VideoConversion.Meta,
        val caps: VideoConversion.Caps,
        val inputProtocol: String = "saf"
    )

    data class KeyframeScanResult(
        val keyframesMs: List<Long>,
        val scanned: Boolean
    )

    data class ConversionOutput(
        val file: File,
        val encoderUsed: String?,
        val usedCpuFallback: Boolean,
        val elapsedMs: Long = 0L,
        val outputMeta: VideoConversion.Meta? = null,
        val ffmpegSpeed: Double? = null,
        val parallelSegments: Int? = null,
        val parallelWorkers: Int? = null,
        val usedSequentialFallback: Boolean = false
    )

    /** Eventos reais do ciclo de conversão entregues na main thread. */
    interface ConversionListener {
        fun onPrepareProgress(percent: Int) {}
        fun onInputReady(encoderName: String?, fallbackToCpu: Boolean) {}
        fun onCommandStarted(displayArguments: List<String>) {}
        fun onEncodeProgress(percent: Int, detail: String = "") {}
        fun onCommandFinished(succeeded: Boolean) {}
        fun onValidatingOutput() {}
        fun onSplitStarted(displayArguments: List<String>) {}
        fun onSplitProgress(percent: Int) {}
        fun onSplitFinished(segmentCount: Int, targetSegments: Int, workerCount: Int, encoderName: String?) {}
        fun onParallelEncodeStarted(displayArguments: List<String>, repetitions: Int) {}
        fun onSegmentStarted(segmentIndex: Int) {}
        fun onSegmentProgress(segmentIndex: Int, percent: Int, speedDetail: String, combinedSpeed: Double) {}
        fun onSegmentCompleted(segmentIndex: Int) {}
        fun onParallelEncodeFinished(succeeded: Boolean) {}
        fun onJoinStarted(displayArguments: List<String>) {}
        fun onJoinProgress(percent: Int) {}
        fun onFallbackToSequential(encoderName: String?, reason: String? = null) {}
    }

    private data class AttemptResult(
        val outputMeta: VideoConversion.Meta,
        val lastSpeed: Double?
    )

    private data class ParallelAttemptResult(
        val outputMeta: VideoConversion.Meta,
        val segmentCount: Int,
        val workerCount: Int
    )

    private class NoInternalKeyframesException : Exception("Vídeo sem keyframes internos para dividir em trechos.")

    private class ReusableInput(
        private val app: Context,
        val uri: Uri,
        val localFile: File?
    ) {
        val protocol: String get() = if (localFile != null) "file" else "saf"
        fun openPath(): String {
            if (localFile != null) return localFile.absolutePath
            return requireNotNull(
                runCatching { FFmpegKitConfig.getSafParameterForRead(app, uri) }.getOrNull()?.takeIf { it.isNotEmpty() }
            ) { "Não foi possível abrir o vídeo selecionado para leitura." }
        }
    }

    private val app = context.applicationContext
    private val worker = Executors.newSingleThreadExecutor()
    private val main = Handler(Looper.getMainLooper())
    private var active: Operation? = null // main thread
    private var closed = false
    private var cachedCaps: VideoConversion.Caps? = null // worker
    @Volatile private var keyframeScanThread: Thread? = null

    private class Operation {
        val signal = CancellationSignal()
        val sessions: MutableSet<Session> = ConcurrentHashMap.newKeySet()
        fun check() { if (signal.isCanceled) throw CancellationException("Operação cancelada.") }
        fun <T> runSession(next: Session, execute: () -> T): T {
            check()
            sessions.add(next)
            try { check(); return execute().also { check() } } finally { sessions.remove(next) }
        }
    }

    fun probe(uri: Uri, onDone: (Result<Source>) -> Unit) = launch(onDone) { op ->
        check(NativeDependencyManager.activateIfInstalled(app)) {
            "Componentes de vídeo ausentes. Abra novamente a ferramenta pelo menu FFmpeg para instalá-los."
        }
        val name = runCatching { MediaUriSupport.queryDisplayName(app.contentResolver, uri) }.getOrNull() ?: "Vídeo"
        var protocol = "saf"
        val meta = withInput(op, uri) { path, length ->
            protocol = if (path.startsWith("saf:")) "saf" else "file"
            val info = inspect(op, path)
            info.copy(sizeBytes = length?.takeIf { it > 0 } ?: info.sizeBytes)
        }
        Source(uri, name, meta, cachedCaps ?: capabilities(op).also { cachedCaps = it }, protocol)
    }

    /** Varre keyframes em segundo plano para a prévia do comando paralelo e reaproveitamento na execução. */
    fun scanKeyframes(uri: Uri, onDone: (KeyframeScanResult) -> Unit) {
        check(Looper.myLooper() == Looper.getMainLooper() && !closed)
        cancelKeyframeScan()
        lateinit var thread: Thread
        thread = Thread {
            val result = extractKeyframes(uri, localFile = null) { Thread.currentThread().isInterrupted }
            if (!Thread.currentThread().isInterrupted) {
                main.post {
                    if (!closed && keyframeScanThread === thread) {
                        keyframeScanThread = null
                        onDone(result)
                    }
                }
            }
        }.apply { name = "sig-convert-keyframes"; isDaemon = true }
        keyframeScanThread = thread
        thread.start()
    }

    fun cancelKeyframeScan() {
        keyframeScanThread?.interrupt()
        keyframeScanThread = null
    }

    fun convert(
        source: Source,
        config: VideoConversion.Config,
        onProgress: (Int) -> Unit = {},
        onDone: (Result<ConversionOutput>) -> Unit
    ) = convert(source, config, onProgress, null, VideoConversion.ParallelConfig(), null, onDone)

    fun convert(
        source: Source,
        config: VideoConversion.Config,
        onProgress: (Int) -> Unit = {},
        listener: ConversionListener? = null,
        onDone: (Result<ConversionOutput>) -> Unit
    ) = convert(source, config, onProgress, listener, VideoConversion.ParallelConfig(), null, onDone)

    fun convert(
        source: Source,
        config: VideoConversion.Config,
        onProgress: (Int) -> Unit = {},
        listener: ConversionListener? = null,
        parallel: VideoConversion.ParallelConfig = VideoConversion.ParallelConfig(),
        precomputedKeyframes: KeyframeScanResult? = null,
        onDone: (Result<ConversionOutput>) -> Unit
    ) {
        cancelKeyframeScan()
        launch(onDone, discard = { it.file.delete() }) { op ->
            val output = File(app.cacheDir, "sig-conversao-${UUID.randomUUID()}.mp4")
            check(!output.exists()) { "Não foi possível reservar um nome para a saída temporária." }
            val startedAt = SystemClock.elapsedRealtime()
            var ready = false
            try {
                val availableProcessors = Runtime.getRuntime().availableProcessors().coerceAtLeast(1)
                val isCopy = VideoConversion.copiesVideo(source.meta, config)
                val useParallel = VideoConversion.canUseParallel(source.meta, source.caps, config, parallel, availableProcessors)
                val outcome = if (useParallel) {
                    withReusableInput(
                        op = op,
                        uri = source.uri,
                        preferredProtocol = source.inputProtocol,
                        onStageProgress = { pct ->
                            if (listener != null) {
                                main.post { if (active === op && !op.signal.isCanceled) listener.onPrepareProgress(pct) }
                            }
                        }
                    ) { reusableInput ->
                        try {
                            val parallelAttempt = runParallelAttempt(
                                op = op,
                                source = source,
                                config = config,
                                caps = source.caps,
                                parallel = parallel,
                                availableProcessors = availableProcessors,
                                reusableInput = reusableInput,
                                precomputedKeyframes = precomputedKeyframes,
                                output = output,
                                onProgress = onProgress,
                                listener = listener
                            )
                            ConversionOutput(
                                file = output,
                                encoderUsed = source.caps.encoder(config.codec),
                                usedCpuFallback = false,
                                elapsedMs = (SystemClock.elapsedRealtime() - startedAt).coerceAtLeast(1L),
                                outputMeta = parallelAttempt.outputMeta,
                                ffmpegSpeed = null,
                                parallelSegments = parallelAttempt.segmentCount,
                                parallelWorkers = parallelAttempt.workerCount,
                                usedSequentialFallback = false
                            )
                        } catch (parallelError: Exception) {
                            if (op.signal.isCanceled || parallelError is CancellationException) throw parallelError
                            output.delete()
                            val primaryEncoder = source.caps.encoder(config.codec)
                            main.post {
                                if (active === op && !op.signal.isCanceled) {
                                    listener?.onFallbackToSequential(primaryEncoder, parallelError.message)
                                }
                            }
                            runSequentialWithCpuFallback(
                                op = op,
                                source = source,
                                config = config,
                                output = output,
                                startedAt = startedAt,
                                isCopy = isCopy,
                                usedSequentialFallback = true,
                                reusableInput = reusableInput,
                                onProgress = onProgress,
                                listener = listener
                            )
                        }
                    }
                } else {
                    runSequentialWithCpuFallback(
                        op = op,
                        source = source,
                        config = config,
                        output = output,
                        startedAt = startedAt,
                        isCopy = isCopy,
                        usedSequentialFallback = false,
                        reusableInput = null,
                        onProgress = onProgress,
                        listener = listener
                    )
                }
                op.check()
                ready = true
                outcome
            } finally { if (!ready) output.delete() }
        }
    }

    private fun runSequentialWithCpuFallback(
        op: Operation,
        source: Source,
        config: VideoConversion.Config,
        output: File,
        startedAt: Long,
        isCopy: Boolean,
        usedSequentialFallback: Boolean,
        reusableInput: ReusableInput?,
        onProgress: (Int) -> Unit,
        listener: ConversionListener?
    ): ConversionOutput = try {
        val attempt = runAttempt(
            op = op,
            source = source,
            config = config,
            caps = source.caps,
            output = output,
            isFallback = false,
            reusableInput = reusableInput,
            onProgress = onProgress,
            listener = listener
        )
        ConversionOutput(
            file = output,
            encoderUsed = if (isCopy) "copy" else source.caps.encoder(config.codec),
            usedCpuFallback = false,
            elapsedMs = (SystemClock.elapsedRealtime() - startedAt).coerceAtLeast(1L),
            outputMeta = attempt.outputMeta,
            ffmpegSpeed = attempt.lastSpeed,
            usedSequentialFallback = usedSequentialFallback
        )
    } catch (primaryError: Exception) {
        val fallbackCaps = if (!op.signal.isCanceled && !isCopy) source.caps.withFallback(config.codec) else null
        if (fallbackCaps == null) throw primaryError
        output.delete()
        val attempt = runAttempt(
            op = op,
            source = source,
            config = config,
            caps = fallbackCaps,
            output = output,
            isFallback = true,
            reusableInput = reusableInput,
            onProgress = onProgress,
            listener = listener
        )
        ConversionOutput(
            file = output,
            encoderUsed = fallbackCaps.encoder(config.codec),
            usedCpuFallback = true,
            elapsedMs = (SystemClock.elapsedRealtime() - startedAt).coerceAtLeast(1L),
            outputMeta = attempt.outputMeta,
            ffmpegSpeed = attempt.lastSpeed,
            usedSequentialFallback = usedSequentialFallback
        )
    }

    private fun runParallelAttempt(
        op: Operation,
        source: Source,
        config: VideoConversion.Config,
        caps: VideoConversion.Caps,
        parallel: VideoConversion.ParallelConfig,
        availableProcessors: Int,
        reusableInput: ReusableInput,
        precomputedKeyframes: KeyframeScanResult?,
        output: File,
        onProgress: (Int) -> Unit,
        listener: ConversionListener?
    ): ParallelAttemptResult {
        val durationMs = requireNotNull(source.meta.durationMs?.takeIf { it > 0L }) {
            "Duração desconhecida para processamento paralelo."
        }
        val encoder = requireNotNull(caps.encoder(config.codec)) {
            "Recodificação indisponível para este codec."
        }
        val targetSegments = VideoConversion.resolveTargetSegments(parallel, availableProcessors)
        val keyframes = if (precomputedKeyframes != null && precomputedKeyframes.scanned) {
            precomputedKeyframes
        } else {
            extractKeyframes(source.uri, reusableInput.localFile) { op.signal.isCanceled }
        }
        op.check()
        val splitPoints = VideoConversion.selectKeyframeSplitPoints(keyframes.keyframesMs, durationMs, targetSegments)
        if (keyframes.scanned && splitPoints.isEmpty()) {
            throw NoInternalKeyframesException()
        }

        val workDir = File(app.cacheDir, "sig-conversao-paralela-${UUID.randomUUID()}")
        val segmentsDir = File(workDir, "segments").apply { mkdirs() }
        val encodedDir = File(workDir, "encoded").apply { mkdirs() }
        var previousSessionHistorySize: Int? = null
        try {
            // Etapa 1: segmentar a faixa de vídeo nos keyframes sem recodificar.
            val splitInput = reusableInput.openPath()
            val segmentPattern = File(segmentsDir, "part_%05d.mkv").absolutePath
            val splitArgs = VideoConversion.parallelSplitArguments(
                meta = source.meta,
                input = splitInput,
                outputPattern = segmentPattern,
                splitPointsSec = splitPoints,
                targetSegments = targetSegments,
                protocolWhitelist = reusableInput.protocol
            )
            val splitDisplayArgs = VideoConversion.displayArguments(splitArgs, source.name)
            op.check()
            main.post {
                if (active === op && !op.signal.isCanceled) {
                    listener?.onSplitStarted(splitDisplayArgs)
                }
            }
            var lastSplitPct = -1
            val splitSession = FFmpegSession.create(splitArgs.toTypedArray(), null, null, { stats ->
                val pct = ((stats.time / durationMs.toDouble()) * 100.0).coerceIn(0.0, 99.0).toInt()
                if (pct != lastSplitPct) {
                    lastSplitPct = pct
                    main.post {
                        if (active === op && !op.signal.isCanceled) listener?.onSplitProgress(pct)
                    }
                }
            })
            var splitOk = false
            try {
                op.runSession(splitSession) { FFmpegKitConfig.ffmpegExecute(splitSession) }
                splitOk = ReturnCode.isSuccess(splitSession.returnCode) && !op.signal.isCanceled
            } finally {
                val finalSplitOk = splitOk
                main.post { if (active === op) listener?.onCommandFinished(finalSplitOk) }
            }
            requireSuccess(splitSession, "Não foi possível dividir o vídeo em trechos")

            val segments = segmentsDir.listFiles { file ->
                file.extension.equals("mkv", ignoreCase = true) && file.length() > 0L
            }?.sortedBy { it.name }.orEmpty()
            check(segments.isNotEmpty()) { "Nenhum trecho foi gerado na divisão por keyframes." }

            val workerCount = minOf(targetSegments, segments.size).coerceAtLeast(1)
            val workerThreads = VideoConversion.parallelWorkerThreads(encoder, availableProcessors, workerCount)
            val representativeArgs = VideoConversion.parallelSegmentArguments(
                meta = source.meta,
                caps = caps,
                config = config,
                input = segments.first().absolutePath,
                output = File(encodedDir, "chunk_00000.mp4").absolutePath,
                workerThreads = workerThreads
            )
            main.post {
                if (active === op && !op.signal.isCanceled) {
                    listener?.onSplitFinished(segments.size, targetSegments, workerCount, encoder)
                    listener?.onParallelEncodeStarted(representativeArgs, segments.size)
                }
            }

            // Etapa 2: converter os N trechos em paralelo (mesmo ajuste de histórico da ferramenta Girar vídeo).
            previousSessionHistorySize = FFmpegKitConfig.getSessionHistorySize()
            FFmpegKitConfig.setSessionHistorySize((workerCount + 8).coerceAtMost(999))
            val executor = Executors.newFixedThreadPool(workerCount)
            val abortParallel = AtomicBoolean(false)
            val parallelSessions = ConcurrentHashMap.newKeySet<Session>()
            val failures = Collections.synchronizedList(mutableListOf<String>())
            val activeSpeeds = ConcurrentHashMap<Int, Double>()
            val chunkPercents = ConcurrentHashMap<Int, Int>()
            var parallelSucceeded = false
            try {
                val futures = segments.mapIndexed { index, segment ->
                    val chunkOutput = File(encodedDir, "chunk_${index.toString().padStart(5, '0')}.mp4")
                    executor.submit {
                        if (op.signal.isCanceled || abortParallel.get()) return@submit
                        try {
                            main.post {
                                if (active === op && !op.signal.isCanceled && !abortParallel.get()) {
                                    listener?.onSegmentStarted(index)
                                }
                            }
                            val segDurationMs = detectSegmentDurationMs(segment)
                                .takeIf { it > 0L }
                                ?: (durationMs / segments.size.coerceAtLeast(1)).coerceAtLeast(1_000L)
                            val segmentStartedAt = SystemClock.elapsedRealtime()
                            val reportedMs = AtomicLong(0L)
                            val lastPostedPct = AtomicInteger(-1)
                            val lastPostedAt = AtomicLong(0L)

                            fun publishSegmentProgress(processedMs: Long) {
                                if (op.signal.isCanceled || abortParallel.get()) return
                                val safeMs = processedMs.coerceIn(0L, segDurationMs)
                                while (true) {
                                    val prev = reportedMs.get()
                                    if (safeMs < prev) return
                                    if (reportedMs.compareAndSet(prev, safeMs)) break
                                }
                                val pct = ((safeMs / segDurationMs.toDouble()) * 100.0).toInt().coerceIn(0, 99)
                                val elapsed = (SystemClock.elapsedRealtime() - segmentStartedAt).coerceAtLeast(1L)
                                val relSpeed = safeMs.toDouble() / elapsed.toDouble()
                                activeSpeeds[index] = relSpeed
                                chunkPercents[index] = pct
                                val now = SystemClock.elapsedRealtime()
                                val prevPct = lastPostedPct.get()
                                val prevAt = lastPostedAt.get()
                                if (pct != prevPct || now - prevAt >= 250L) {
                                    lastPostedPct.set(pct)
                                    lastPostedAt.set(now)
                                    val combinedSpeed = activeSpeeds.values.sum()
                                    val speedDetail = String.format(Locale.US, "%.1fx", relSpeed)
                                    val overallPct = (chunkPercents.values.sum() / segments.size.coerceAtLeast(1)).coerceIn(0, 99)
                                    main.post {
                                        if (active === op && !op.signal.isCanceled && !abortParallel.get()) {
                                            onProgress(overallPct)
                                            listener?.onSegmentProgress(index, pct, speedDetail, combinedSpeed)
                                        }
                                    }
                                }
                            }

                            val segArgs = VideoConversion.parallelSegmentArguments(
                                meta = source.meta,
                                caps = caps,
                                config = config,
                                input = segment.absolutePath,
                                output = chunkOutput.absolutePath,
                                workerThreads = workerThreads
                            )
                            val session = FFmpegSession.create(
                                segArgs.toTypedArray(),
                                null,
                                { log -> VideoConversion.parseFfmpegProgressTimeMs(log.message)?.let(::publishSegmentProgress) },
                                { stats -> publishSegmentProgress(stats.time.toLong()) }
                            )
                            parallelSessions.add(session)
                            try {
                                op.runSession(session) { FFmpegKitConfig.ffmpegExecute(session) }
                            } finally {
                                parallelSessions.remove(session)
                            }

                            activeSpeeds.remove(index)
                            if (ReturnCode.isSuccess(session.returnCode) && chunkOutput.exists() && chunkOutput.length() > 0L) {
                                chunkPercents[index] = 100
                                main.post {
                                    if (active === op && !op.signal.isCanceled && !abortParallel.get()) {
                                        listener?.onSegmentCompleted(index)
                                    }
                                }
                            } else if (!op.signal.isCanceled && !ReturnCode.isCancel(session.returnCode)) {
                                val detail = session.allLogsAsString.lineSequence()
                                    .filter { it.isNotBlank() }
                                    .lastOrNull()
                                    ?.takeLast(200)
                                    ?: "falha no trecho ${index + 1}"
                                failures += detail
                                if (abortParallel.compareAndSet(false, true)) {
                                    parallelSessions.forEach { runCatching { it.cancel() } }
                                }
                            }
                        } catch (e: CancellationException) {
                            activeSpeeds.remove(index)
                        } catch (e: Throwable) {
                            activeSpeeds.remove(index)
                            if (!op.signal.isCanceled) {
                                failures += (e.message ?: "falha ao converter trecho ${index + 1}")
                                if (abortParallel.compareAndSet(false, true)) {
                                    parallelSessions.forEach { runCatching { it.cancel() } }
                                }
                            }
                        }
                    }
                }
                futures.forEach { runCatching { it.get() } }
                op.check()
                parallelSucceeded = failures.isEmpty() && !abortParallel.get()
            } finally {
                executor.shutdownNow()
                previousSessionHistorySize?.let { FFmpegKitConfig.setSessionHistorySize(it) }
                previousSessionHistorySize = null
                val finalParallelOk = parallelSucceeded
                main.post { if (active === op) listener?.onParallelEncodeFinished(finalParallelOk) }
            }

            if (!parallelSucceeded) {
                throw IOException(failures.firstOrNull() ?: "Falha ao converter trechos em paralelo.")
            }

            val encodedSegments = encodedDir.listFiles { file ->
                file.extension.equals("mp4", ignoreCase = true) && file.length() > 0L
            }?.sortedBy { it.name }.orEmpty()
            check(encodedSegments.size == segments.size) { "Nem todos os trechos foram convertidos." }

            // Libera o espaço dos segmentos originais antes da montagem do MP4 final.
            segmentsDir.deleteRecursively()

            // Etapa 3: concatenar os trechos convertidos e muxar o áudio contínuo da origem (se selecionado).
            val listFile = File(workDir, "convert_list.txt")
            listFile.writeText(
                encodedSegments.joinToString("\n") {
                    "file '${it.absolutePath.replace("\\", "/").replace("'", "'\\''")}'"
                },
                Charsets.UTF_8
            )
            val includeAudio = config.audio != VideoConversion.Audio.NONE
            val audioInput = if (includeAudio) reusableInput.openPath() else null
            val audioProtocol = if (includeAudio) reusableInput.protocol else null
            val concatArgs = VideoConversion.parallelConcatArguments(
                meta = source.meta,
                caps = caps,
                config = config,
                concatListPath = listFile.absolutePath,
                audioSourceInput = audioInput,
                output = output.absolutePath,
                audioProtocolWhitelist = audioProtocol
            )
            val concatDisplayArgs = if (includeAudio) {
                VideoConversion.displayArguments(concatArgs, source.name, inputOrdinal = 1)
            } else {
                concatArgs
            }
            op.check()
            main.post {
                if (active === op && !op.signal.isCanceled) {
                    listener?.onJoinStarted(concatDisplayArgs)
                }
            }
            var lastJoinPct = -1
            val concatSession = FFmpegSession.create(concatArgs.toTypedArray(), null, null, { stats ->
                val pct = ((stats.time / durationMs.toDouble()) * 100.0).coerceIn(0.0, 99.0).toInt()
                if (pct != lastJoinPct) {
                    lastJoinPct = pct
                    main.post {
                        if (active === op && !op.signal.isCanceled) listener?.onJoinProgress(pct)
                    }
                }
            })
            var concatOk = false
            try {
                op.runSession(concatSession) { FFmpegKitConfig.ffmpegExecute(concatSession) }
                concatOk = ReturnCode.isSuccess(concatSession.returnCode) && !op.signal.isCanceled
            } finally {
                val finalConcatOk = concatOk
                main.post { if (active === op) listener?.onCommandFinished(finalConcatOk) }
            }
            requireSuccess(concatSession, "Não foi possível juntar os trechos convertidos")

            encodedDir.deleteRecursively()
            main.post { if (active === op && !op.signal.isCanceled) listener?.onValidatingOutput() }
            check(output.length() > 0L) { "A conversão paralela não produziu um arquivo." }
            val result = inspect(op, output.absolutePath)
            check("mp4" in result.format.split(',') && (result.durationMs ?: 0L) > 0L) {
                "A saída não é um vídeo MP4 válido."
            }
            if (includeAudio) {
                check(result.audioIndex != null) { "A saída não contém a faixa de áudio esperada." }
            }
            return ParallelAttemptResult(outputMeta = result, segmentCount = segments.size, workerCount = workerCount)
        } finally {
            previousSessionHistorySize?.let { FFmpegKitConfig.setSessionHistorySize(it) }
            workDir.deleteRecursively()
        }
    }

    private fun runAttempt(
        op: Operation,
        source: Source,
        config: VideoConversion.Config,
        caps: VideoConversion.Caps,
        output: File,
        isFallback: Boolean,
        reusableInput: ReusableInput?,
        onProgress: (Int) -> Unit,
        listener: ConversionListener?
    ): AttemptResult {
        var lastSpeed: Double? = null
        fun executeWithInput(input: String) {
            val protocol = if (input.startsWith("saf:")) "saf" else "file"
            val args = VideoConversion.executionArguments(source.meta, caps, config, input, output.absolutePath, protocol)
            val displayArgs = VideoConversion.displayArguments(args, source.name)
            val isCopy = VideoConversion.copiesVideo(source.meta, config)
            val activeEncoder = if (isCopy) "copy" else caps.encoder(config.codec)
            val duration = source.meta.durationMs?.takeIf { it > 0 }
            val fallbackDetail = if (isFallback) "fallback CPU" else ""
            var last = -2
            var lastDetail = ""
            fun progress(value: Int, detail: String = fallbackDetail) {
                if (value != last || detail != lastDetail) {
                    last = value
                    lastDetail = detail
                    main.post {
                        if (active === op && !op.signal.isCanceled) {
                            onProgress(value)
                            if (value >= 0) {
                                listener?.onEncodeProgress(value, detail)
                            } else if (detail.isNotBlank()) {
                                listener?.onEncodeProgress(0, detail)
                            }
                        }
                    }
                }
            }
            op.check()
            main.post {
                if (active === op && !op.signal.isCanceled) {
                    listener?.onInputReady(activeEncoder, isFallback)
                    listener?.onCommandStarted(displayArgs)
                }
            }
            progress(if (duration == null) -1 else 0)
            val session = FFmpegSession.create(args.toTypedArray(), null, null, { stats ->
                val speed = stats.speed
                if (speed.isFinite() && speed > 0.0) lastSpeed = speed
                if (duration != null) {
                    progress((stats.time / duration * 100.0).coerceIn(0.0, 99.0).toInt())
                } else if (stats.time > 0.0) {
                    val elapsedMedia = VideoConversion.formatDurationMs(stats.time.toLong())
                    val detail = if (isFallback) "fallback CPU · $elapsedMedia" else elapsedMedia
                    progress(-1, detail)
                }
            })
            var sessionSucceeded = false
            try {
                op.runSession(session) { FFmpegKitConfig.ffmpegExecute(session) }
                sessionSucceeded = ReturnCode.isSuccess(session.returnCode) && !op.signal.isCanceled
            } finally {
                val finalOk = sessionSucceeded
                main.post { if (active === op) listener?.onCommandFinished(finalOk) }
            }
            requireSuccess(session, "Não foi possível converter o vídeo")
        }
        if (reusableInput != null) {
            executeWithInput(reusableInput.openPath())
        } else {
            withInput(
                op = op,
                uri = source.uri,
                onStageProgress = { pct ->
                    if (!isFallback && listener != null) {
                        main.post { if (active === op && !op.signal.isCanceled) listener.onPrepareProgress(pct) }
                    }
                }
            ) { input, _ -> executeWithInput(input) }
        }
        main.post { if (active === op && !op.signal.isCanceled) listener?.onValidatingOutput() }
        check(output.length() > 0) { "A conversão não produziu um arquivo." }
        val result = inspect(op, output.absolutePath)
        check("mp4" in result.format.split(',') && (result.durationMs ?: 0) > 0) {
            "A saída não é um vídeo MP4 válido."
        }
        return AttemptResult(outputMeta = result, lastSpeed = lastSpeed)
    }

    private fun <T> withReusableInput(
        op: Operation,
        uri: Uri,
        preferredProtocol: String,
        onStageProgress: ((Int) -> Unit)? = null,
        block: (ReusableInput) -> T
    ): T {
        op.check()
        val asset = app.contentResolver.openAssetFileDescriptor(uri, "r", op.signal)
            ?: throw IOException("Não foi possível abrir o vídeo selecionado.")
        var useDirectSaf = false
        var stageFile: File? = null
        try {
            asset.use { opened ->
                val descriptor = opened.parcelFileDescriptor
                val seekable = runCatching { Os.lseek(descriptor.fileDescriptor, 0, OsConstants.SEEK_CUR) }.isSuccess
                val length = opened.length.takeIf { it >= 0L }
                if (preferredProtocol == "saf" && seekable && opened.startOffset == 0L &&
                    (opened.declaredLength < 0 || length == descriptor.statSize)
                ) {
                    useDirectSaf = true
                } else {
                    val stage = File.createTempFile("sig-entrada-", ".tmp", app.cacheDir)
                    stageFile = stage
                    var copied = 0L
                    var lastPercent = -1
                    opened.createInputStream().use { input ->
                        stage.outputStream().use { out ->
                            val buffer = ByteArray(128 * 1024)
                            while (true) {
                                op.check()
                                if (!seekable) {
                                    val event = android.system.StructPollfd().apply {
                                        fd = descriptor.fileDescriptor
                                        events = OsConstants.POLLIN.toShort()
                                    }
                                    if (Os.poll(arrayOf(event), 200) == 0) continue
                                }
                                val n = input.read(buffer)
                                if (n < 0) break
                                out.write(buffer, 0, n)
                                copied += n.toLong()
                                if (length != null && length > 0L && onStageProgress != null) {
                                    val pct = ((copied * 100L) / length).toInt().coerceIn(0, 99)
                                    if (pct != lastPercent) {
                                        lastPercent = pct
                                        onStageProgress(pct)
                                    }
                                }
                            }
                        }
                    }
                }
            }
            op.check()
            return block(ReusableInput(app, uri, localFile = if (useDirectSaf) null else stageFile))
        } finally {
            stageFile?.delete()
        }
    }

    private fun extractKeyframes(
        uri: Uri,
        localFile: File?,
        isCancelled: () -> Boolean
    ): KeyframeScanResult {
        val extractor = MediaExtractor()
        val keyframes = mutableListOf<Long>()
        var scanned = false
        try {
            if (localFile != null) {
                extractor.setDataSource(localFile.absolutePath)
            } else {
                extractor.setDataSource(app, uri, null)
            }
            val videoTrackIndex = (0 until extractor.trackCount).firstOrNull { index ->
                extractor.getTrackFormat(index).getString(MediaFormat.KEY_MIME)?.startsWith("video/") == true
            }
            if (videoTrackIndex != null) {
                extractor.selectTrack(videoTrackIndex)
                scanned = true
                var step = 0
                while (true) {
                    if ((step++ and 0xFF) == 0 && isCancelled()) {
                        return KeyframeScanResult(emptyList(), scanned = false)
                    }
                    val sampleTime = extractor.sampleTime
                    if (extractor.sampleTrackIndex < 0) break
                    if (sampleTime >= 0L && (extractor.sampleFlags and MediaExtractor.SAMPLE_FLAG_SYNC) != 0) {
                        keyframes += sampleTime / 1000L
                    }
                    if (!extractor.advance()) break
                }
            }
        } catch (_: Throwable) {
            return KeyframeScanResult(emptyList(), scanned = false)
        } finally {
            runCatching { extractor.release() }
        }
        return KeyframeScanResult(keyframes, scanned = scanned && keyframes.isNotEmpty())
    }

    private fun detectSegmentDurationMs(file: File): Long {
        val retriever = MediaMetadataRetriever()
        return try {
            retriever.setDataSource(file.absolutePath)
            retriever.extractMetadata(MediaMetadataRetriever.METADATA_KEY_DURATION)?.toLongOrNull() ?: 0L
        } catch (_: Throwable) {
            0L
        } finally {
            runCatching { retriever.release() }
        }
    }

    /** O protocolo SAF do Kit abre o documento inteiro. Pipes e fatias usam estágio local
     * para permitir seek (inclusive o segundo passe do muxer MP4) sem ler bytes de outra fatia.
     */
    private fun <T> withInput(
        op: Operation,
        uri: Uri,
        onStageProgress: ((Int) -> Unit)? = null,
        read: (String, Long?) -> T
    ): T {
        op.check()
        val asset = app.contentResolver.openAssetFileDescriptor(uri, "r", op.signal)
            ?: throw IOException("Não foi possível abrir o vídeo selecionado.")
        asset.use {
            val descriptor = asset.parcelFileDescriptor
            val seekable = runCatching { Os.lseek(descriptor.fileDescriptor, 0, OsConstants.SEEK_CUR) }.isSuccess
            val length = asset.length.takeIf { it >= 0L }
            if (seekable && asset.startOffset == 0L && (asset.declaredLength < 0 || length == descriptor.statSize)) {
                val saf = runCatching { FFmpegKitConfig.getSafParameterForRead(app, uri) }.getOrNull()
                if (!saf.isNullOrEmpty()) return read(saf, length)
            }
            val stage = File.createTempFile("sig-entrada-", ".tmp", app.cacheDir)
            try {
                var copied = 0L
                var lastPercent = -1
                asset.createInputStream().use { input -> stage.outputStream().use { output ->
                    val buffer = ByteArray(128 * 1024)
                    while (true) {
                        op.check()
                        if (!seekable) {
                            val event = android.system.StructPollfd().apply { fd = descriptor.fileDescriptor; events = OsConstants.POLLIN.toShort() }
                            if (Os.poll(arrayOf(event), 200) == 0) continue
                        }
                        val n = input.read(buffer)
                        if (n < 0) break
                        output.write(buffer, 0, n)
                        copied += n.toLong()
                        if (length != null && length > 0L && onStageProgress != null) {
                            val pct = ((copied * 100L) / length).toInt().coerceIn(0, 99)
                            if (pct != lastPercent) {
                                lastPercent = pct
                                onStageProgress(pct)
                            }
                        }
                    }
                } }
                op.check()
                return read(stage.absolutePath, stage.length())
            } finally { stage.delete() }
        }
    }

    private fun inspect(op: Operation, path: String): VideoConversion.Meta {
        val entries = "format=format_name,duration,size,bit_rate:stream=index,codec_type,codec_name,width,height," +
            "duration,bit_rate,avg_frame_rate,r_frame_rate,sample_aspect_ratio:stream_disposition=attached_pic:" +
            "stream_tags=rotate:stream_side_data=rotation"
        val protocol = if (path.startsWith("saf:")) "saf" else "file"
        val session = MediaInformationSession.create(arrayOf("-v", "error", "-of", "json", "-show_entries", entries,
            "-protocol_whitelist", protocol, "-i", path))
        op.runSession(session) { FFmpegKitConfig.getMediaInformationExecute(session, 5000) }
        requireSuccess(session, "Não foi possível ler as informações do vídeo")
        val data = session.mediaInformation?.allProperties ?: throw IOException("O arquivo não contém informações de vídeo legíveis.")
        return VideoConversionMetadata.parse(data)
    }

    private fun capabilities(op: Operation): VideoConversion.Caps {
        val session = FFmpegSession.create(arrayOf("-hide_banner", "-encoders"))
        op.runSession(session) { FFmpegKitConfig.ffmpegExecute(session) }
        requireSuccess(session, "Não foi possível identificar os encoders instalados")
        val names = Regex("(?m)^\\s*[VA]\\S{5}\\s+(\\S+)").findAll(session.allLogsAsString).map { it.groupValues[1] }.toSet()
        fun hardwareReady(name: String, mime: String): Boolean {
            if (name !in names || FfmpegVideoEncoderRegistry.hardwareEncoderNames(mime).isEmpty()) return false
            val trial = FFmpegSession.create(arrayOf("-v", "error", "-f", "lavfi", "-i", "color=s=320x240:d=0.1",
                "-frames:v", "1", "-an", "-c:v", name, "-b:v", "500000", "-pix_fmt", "yuv420p", "-f", "null", "-"))
            op.runSession(trial) { FFmpegKitConfig.ffmpegExecute(trial) }
            return ReturnCode.isSuccess(trial.returnCode)
        }
        return VideoConversion.resolveCaps(
            availableEncoders = names,
            hardwareH264Ready = hardwareReady("h264_mediacodec", "video/avc"),
            hardwareHevcReady = hardwareReady("hevc_mediacodec", "video/hevc")
        )
    }

    private fun requireSuccess(session: Session, message: String) {
        if (ReturnCode.isSuccess(session.returnCode)) return
        val detail = session.allLogsAsString.lineSequence().filter { it.isNotBlank() }.lastOrNull()?.takeLast(200)
        throw IOException(if (detail == null) "$message." else "$message: $detail")
    }

    private fun <T> launch(done: (Result<T>) -> Unit, discard: (T) -> Unit = {}, work: (Operation) -> T) {
        check(Looper.myLooper() == Looper.getMainLooper() && !closed)
        cancel()
        val op = Operation()
        active = op
        worker.execute {
            val result = try { Result.success(work(op)) }
            catch (e: LinkageError) { Result.failure(IOException("Não foi possível carregar o FFmpeg. Verifique os componentes pelo menu FFmpeg.", e)) }
            catch (e: Exception) { Result.failure(e) }
            main.post {
                if (active !== op || op.signal.isCanceled) result.onSuccess(discard)
                if (active === op) {
                    active = null
                    done(if (op.signal.isCanceled) Result.failure(CancellationException("Operação cancelada.")) else result)
                }
            }
        }
    }

    fun cancel() {
        val op = active ?: return
        if (op.signal.isCanceled) return
        op.signal.cancel()
        // Session.cancel() ignora CREATED. Repetir até o worker retornar evita perder a corrida de partida.
        fun interrupt() {
            val running = op.sessions.toList()
            if (running.isNotEmpty() || active === op) {
                running.forEach { runCatching { it.cancel() } }
                if (active === op) main.postDelayed({ interrupt() }, 100L)
            }
        }
        interrupt()
    }

    override fun close() {
        closed = true
        cancelKeyframeScan()
        cancel()
        active = null
        worker.shutdown()
    }
}

/** Interpreta o JSON do FFprobe sem confundir a capa anexada com o fluxo principal. */
internal object VideoConversionMetadata {
    fun parse(data: JSONObject): VideoConversion.Meta {
        fun JSONArray?.objects() = (0 until (this?.length() ?: 0)).mapNotNull { this?.optJSONObject(it) }
        fun JSONObject.positive(key: String) = optString(key).toLongOrNull()?.takeIf { it > 0 }
        fun number(text: String): Double? {
            val parts = text.split('/', ':', limit = 2)
            val n = parts[0].toDoubleOrNull() ?: return null
            val d = if (parts.size == 1) 1.0 else parts[1].toDoubleOrNull() ?: return null
            return (n / d).takeIf { it.isFinite() && it > 0 }
        }
        val streams = data.optJSONArray("streams").objects()
        val video = streams.firstOrNull { it.optString("codec_type") == "video" && it.optJSONObject("disposition")?.optInt("attached_pic") != 1 }
            ?: throw IOException("O arquivo não contém uma faixa de vídeo.")
        val w = video.optInt("width"); val h = video.optInt("height")
        require(w > 0 && h > 0) { "Não foi possível determinar a resolução do vídeo." }
        val audio = streams.firstOrNull { it.optString("codec_type") == "audio" }
        val format = data.optJSONObject("format") ?: JSONObject()
        // side_data_list.rotation segue convenção anti-horária do FFmpeg; tags.rotate legado é horário (sinal oposto).
        val rotation = video.optJSONArray("side_data_list").objects().firstNotNullOfOrNull { it.optString("rotation").toDoubleOrNull() }
            ?: video.optJSONObject("tags")?.optString("rotate")?.toDoubleOrNull()?.let { -it } ?: 0.0
        require(rotation.isFinite() && kotlin.math.abs(rotation / 90 - (rotation / 90).roundToInt()) < 0.001) { "O vídeo tem uma rotação não ortogonal não suportada." }
        return VideoConversion.Meta(width = w, height = h, videoIndex = video.getInt("index"), videoCodec = video.optString("codec_name"),
            audioIndex = audio?.getInt("index"), audioCodec = audio?.optString("codec_name"),
            durationMs = (number(format.optString("duration")) ?: number(video.optString("duration")))?.times(1000)?.roundToLong(),
            sizeBytes = format.positive("size"), totalBps = format.positive("bit_rate"), videoBps = video.positive("bit_rate"), audioBps = audio?.positive("bit_rate"),
            fps = number(video.optString("avg_frame_rate")) ?: number(video.optString("r_frame_rate")),
            sar = number(video.optString("sample_aspect_ratio")) ?: 1.0, rotation = ((rotation.roundToInt() % 360) + 360) % 360,
            format = format.optString("format_name"))
    }
}
