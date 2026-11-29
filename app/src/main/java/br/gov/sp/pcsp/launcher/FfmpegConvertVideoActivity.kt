package br.gov.sp.pcsp.launcher

import android.app.DownloadManager
import android.content.ActivityNotFoundException
import android.content.Intent
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.net.Uri
import android.os.Bundle
import android.os.SystemClock
import android.text.InputType
import android.text.SpannableString
import android.text.format.DateUtils
import android.text.style.ForegroundColorSpan
import android.transition.TransitionManager
import android.view.Gravity
import android.view.View
import android.widget.CheckBox
import android.widget.EditText
import android.widget.ImageButton
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AlertDialog
import androidx.appcompat.app.AppCompatActivity
import androidx.core.widget.doAfterTextChanged
import androidx.documentfile.provider.DocumentFile
import java.io.File
import java.io.FileOutputStream
import java.util.Locale
import java.util.concurrent.CancellationException
import kotlin.math.abs
import kotlin.math.roundToLong
import br.gov.sp.pcsp.launcher.VideoConversion as Rules

/** Tela de conversão de vídeo no padrão visual e operacional do menu FFmpeg. */
class FfmpegConvertVideoActivity : AppCompatActivity() {
    private val engine by lazy { VideoConversionEngine(this) }

    private lateinit var convertScroll: ScrollView
    private lateinit var convertBody: LinearLayout
    private lateinit var buttonSelectVideo: ImageButton
    private lateinit var arrowInputOutput: View
    private lateinit var buttonSelectOutputFolder: ImageButton
    private lateinit var emptyHint: TextView
    private lateinit var convertControls: LinearLayout
    private lateinit var selectedFile: TextView
    private lateinit var selectedMeta: TextView
    private lateinit var buttonOriginalDetails: TextView
    private lateinit var originalDetails: TextView
    private val presetButtons = linkedMapOf<Rules.Preset, TextView>()
    private lateinit var presetCustom: View
    private lateinit var presetCustomLabel: TextView
    private lateinit var buttonResolution: TextView
    private lateinit var buttonFps: TextView
    private lateinit var buttonAdvancedToggle: TextView
    private lateinit var advancedSection: LinearLayout
    private lateinit var buttonBitrate: TextView
    private lateinit var buttonCodec: TextView
    private lateinit var buttonAudio: TextView
    private lateinit var buttonSpeed: TextView
    private lateinit var estimateText: TextView
    private lateinit var parallelKeyframes: CheckBox
    private lateinit var parallelSegmentsContainer: View
    private lateinit var inputParallelSegments: EditText
    private lateinit var buttonConvert: ImageButton
    private lateinit var progress: ProgressBar
    private lateinit var outputFileName: TextView
    private lateinit var outputActions: View
    private lateinit var buttonSaveToFolder: ImageButton
    private lateinit var buttonOutputFolder: ImageButton
    private lateinit var buttonOutputShare: ImageButton
    private lateinit var outputStats: TextView
    private lateinit var status: TextView

    private var source: VideoConversionEngine.Source? = null
    private var config: Rules.Config? = null
    private var preset: Rules.Preset? = Rules.Preset.CURRENT
    private var output: File? = null
    private var preSelectedOutputDirUri: Uri? = null
    private var finalOutputDirUri: Uri? = null
    private var lastOutputUri: Uri? = null
    private var lastOutputName = ""
    private var activeTracker: FfmpegTaskTracker? = null
    private var cachedKeyframes: VideoConversionEngine.KeyframeScanResult? = null
    private var keyframeScanGeneration = 0

    private var probing = false
    private var converting = false
    private var saving = false
    private val busy: Boolean get() = probing || converting || saving

    private val pickVideo = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            runCatching { contentResolver.takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION) }
            loadVideo(uri)
        }
    }

    private val pickPreOutputFolder = registerForActivityResult(ActivityResultContracts.OpenDocumentTree()) { uri ->
        if (uri != null) {
            runCatching {
                contentResolver.takePersistableUriPermission(
                    uri,
                    Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_WRITE_URI_PERMISSION
                )
            }
            preSelectedOutputDirUri = uri
            val doc = DocumentFile.fromTreeUri(this, uri)
            Toast.makeText(this, "Pasta de saída: ${doc?.name ?: "Selecionada"}", Toast.LENGTH_SHORT).show()
            updatePreOutputFolderIcon()
            refreshCommandPreview()
        }
    }

    private val pickSaveFolder = registerForActivityResult(ActivityResultContracts.OpenDocumentTree()) { uri ->
        if (uri != null) {
            runCatching {
                contentResolver.takePersistableUriPermission(
                    uri,
                    Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_WRITE_URI_PERMISSION
                )
            }
            saveOutputToTreeUri(uri)
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        keepContentInsideSystemBars()
        setContentView(R.layout.activity_ffmpeg_convert_video)

        convertScroll = findViewById(R.id.convert_scroll)
        convertBody = findViewById(R.id.convert_body)
        buttonSelectVideo = findViewById(R.id.button_select_video)
        arrowInputOutput = findViewById(R.id.arrow_input_output)
        buttonSelectOutputFolder = findViewById(R.id.button_select_output_folder)
        emptyHint = findViewById(R.id.empty_hint)
        convertControls = findViewById(R.id.convert_controls)
        selectedFile = findViewById(R.id.selected_file)
        selectedMeta = findViewById(R.id.selected_meta)
        buttonOriginalDetails = findViewById(R.id.button_original_details)
        originalDetails = findViewById(R.id.original_details)
        presetButtons[Rules.Preset.CURRENT] = findViewById(R.id.preset_current)
        presetButtons[Rules.Preset.SHARE] = findViewById(R.id.preset_share)
        presetButtons[Rules.Preset.BALANCED] = findViewById(R.id.preset_balanced)
        presetButtons[Rules.Preset.MAXIMUM] = findViewById(R.id.preset_maximum)
        presetCustom = findViewById(R.id.preset_custom)
        presetCustomLabel = findViewById(R.id.preset_custom_label)
        buttonResolution = findViewById(R.id.button_resolution)
        buttonFps = findViewById(R.id.button_fps)
        buttonAdvancedToggle = findViewById(R.id.button_advanced_toggle)
        advancedSection = findViewById(R.id.advanced_section)
        buttonBitrate = findViewById(R.id.button_bitrate)
        buttonCodec = findViewById(R.id.button_codec)
        buttonAudio = findViewById(R.id.button_audio)
        buttonSpeed = findViewById(R.id.button_speed)
        estimateText = findViewById(R.id.estimate_text)
        parallelKeyframes = findViewById(R.id.check_parallel_keyframes)
        parallelSegmentsContainer = findViewById(R.id.parallel_segments_container)
        inputParallelSegments = findViewById(R.id.input_parallel_segments)
        buttonConvert = findViewById(R.id.button_convert)
        progress = findViewById(R.id.progress)
        outputFileName = findViewById(R.id.output_file_name)
        outputActions = findViewById(R.id.output_actions)
        buttonSaveToFolder = findViewById(R.id.button_save_to_folder)
        buttonOutputFolder = findViewById(R.id.button_output_folder)
        buttonOutputShare = findViewById(R.id.button_output_share)
        outputStats = findViewById(R.id.output_stats)
        status = findViewById(R.id.status)
        status.accessibilityLiveRegion = View.ACCESSIBILITY_LIVE_REGION_POLITE

        val exit = installCancelAndExitGuard(isTaskRunning = { busy && !saving }, cancelTask = { cancelConversion() })
        findViewById<ImageButton>(R.id.btnBack).setOnClickListener { exit() }
        buttonSelectVideo.setOnClickListener { selectInput() }
        buttonSelectOutputFolder.setOnClickListener { if (!busy) pickPreOutputFolder.launch(null) }
        buttonOriginalDetails.setOnClickListener { toggleSection(originalDetails, buttonOriginalDetails, "Detalhes do original") }
        presetButtons.forEach { (target, view) -> view.setOnClickListener { applyPreset(target) } }
        presetCustom.setOnClickListener { showCustomDialog() }

        buttonResolution.setOnClickListener {
            withSelection { s, c ->
                val opts = Rules.resolutions(s.meta)
                choose("Resolução", opts.map(::resName)) {
                    custom(c.copy(shortEdge = opts[it].shortEdge, customWidth = null, customHeight = null))
                }
            }
        }
        buttonFps.setOnClickListener {
            withSelection { s, c ->
                val opts = Rules.frameRates(s.meta)
                choose("Taxa de quadros", opts.map { fpsName(s.meta, it) }) { custom(c.copy(fps = opts[it])) }
            }
        }
        buttonAdvancedToggle.setOnClickListener { toggleSection(advancedSection, buttonAdvancedToggle, "Configurações avançadas") }
        buttonBitrate.setOnClickListener {
            withSelection { s, c ->
                val opts = Rules.bitrates(s.meta, c)
                val labels = opts.mapIndexed { i, b ->
                    if (b == null) autoRateOptionLabel(s.meta, c)
                    else rate(b) + when (i) {
                        1 -> " — mais detalhes"
                        2 -> " — equilibrado"
                        3 -> " — arquivo menor"
                        4 -> " — compressão elevada"
                        else -> ""
                    }
                } + "Digitar valor em kbps…"
                choose("Bitrate de vídeo", labels) { i ->
                    if (i < opts.size) custom(c.copy(videoBps = opts[i])) else customRate(s.meta, c)
                }
            }
        }
        buttonCodec.setOnClickListener {
            withSelection { s, c ->
                val opts = Rules.codecs(s.meta, s.caps)
                choose("Codec de vídeo", opts.map(::codecName)) { i ->
                    val next = opts[i]
                    custom(
                        if (s.caps.encoder(next) == null) {
                            c.copy(
                                codec = next,
                                shortEdge = null,
                                customWidth = null,
                                customHeight = null,
                                fps = null,
                                videoBps = null,
                                customValues = false,
                                autoProfile = Rules.AutoProfile.ORIGINAL
                            )
                        } else {
                            c.copy(codec = next)
                        }
                    )
                }
            }
        }
        buttonAudio.setOnClickListener {
            withSelection { s, c ->
                val opts = Rules.audioOptions(s.meta, s.caps)
                choose("Áudio da cópia", opts.map(::audioName)) { custom(c.copy(audio = opts[it])) }
            }
        }
        buttonSpeed.setOnClickListener {
            withSelection { _, c ->
                val opts = Rules.Speed.values()
                choose("Velocidade", opts.map(::speedName)) { custom(c.copy(speed = opts[it])) }
            }
        }
        findViewById<TextView>(R.id.help_parallel_keyframes).setOnClickListener {
            showHelp(
                "Modo experimental: o app corta o vídeo nos keyframes em trechos equilibrados, " +
                    "converte os trechos em paralelo e junta tudo no MP4 final (mantendo o áudio contínuo, " +
                    "sem estalos nas emendas). Pode acelerar vídeos grandes em alguns aparelhos, mas também " +
                    "pode não ajudar quando o encoder já estiver no limite. Se falhar, o app repete automaticamente no modo sequencial."
            )
        }
        findViewById<TextView>(R.id.help_parallel_segments).setOnClickListener {
            showParallelSegmentsHelp()
        }
        parallelKeyframes.setOnCheckedChangeListener { _, _ ->
            updateParallelControlsState()
            refreshCommandPreview()
        }
        inputParallelSegments.doAfterTextChanged { refreshCommandPreview() }
        buttonConvert.setOnClickListener {
            if (converting || probing) cancelConversion() else convert()
        }
        outputFileName.setOnClickListener { openOutputFile() }
        buttonSaveToFolder.setOnClickListener {
            if (saving || converting || probing) return@setOnClickListener
            val preUri = preSelectedOutputDirUri
            if (preUri != null) saveOutputToTreeUri(preUri) else pickSaveFolder.launch(null)
        }
        buttonOutputFolder.setOnClickListener { openOutputFolder() }
        buttonOutputShare.setOnClickListener { shareOutputFile() }

        render()
        refreshCommandPreview()
        handleIncomingShareIntent(intent)
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        handleIncomingShareIntent(intent, replaceIfBusy = true)
    }

    /** Converter aceita somente video, e apenas um por compartilhamento. */
    private fun handleIncomingShareIntent(intent: Intent?, replaceIfBusy: Boolean = false) {
        if (!SharedMediaIntents.isShareAction(intent)) return
        val media = runCatching { SharedMediaIntents.mediaFrom(this, intent) }.getOrElse {
            activeTracker = null
            setPlainStatus(failureMessage(it), isError = true)
            return
        }
        val video = media.firstOrNull { it.isVideo }
        if (video == null) {
            Toast.makeText(this, "A ferramenta Converter aceita apenas vídeo.", Toast.LENGTH_LONG).show()
            activeTracker = null
            setPlainStatus("Compartilhe um vídeo para converter.")
            return
        }
        if (saving) {
            Toast.makeText(this, "Aguarde concluir o salvamento da cópia antes de carregar outro vídeo.", Toast.LENGTH_LONG).show()
            return
        }
        ensureNativeDependencies { loadVideo(video.uri, replaceIfBusy = replaceIfBusy) }
    }

    private fun selectInput() {
        if (busy) return
        ensureNativeDependencies { pickVideo.launch(arrayOf("video/*")) }
    }

    private fun loadVideo(uri: Uri, replaceIfBusy: Boolean = false) {
        if (saving || (busy && !replaceIfBusy)) return
        keyframeScanGeneration++
        cachedKeyframes = null
        engine.cancelKeyframeScan()
        clearOutputResult()
        activeTracker = null
        converting = false
        probing = true
        setPlainStatus("Lendo informações do vídeo…")
        render()
        engine.probe(uri) { result ->
            probing = false
            result.onSuccess { input ->
                val initial = runCatching { Rules.preset(input.meta, input.caps, Rules.Preset.CURRENT) }
                initial.onSuccess {
                    clearOutputResult()
                    source = input
                    config = it
                    preset = Rules.Preset.CURRENT
                    originalDetails.visibility = View.GONE
                    buttonOriginalDetails.text = "Detalhes do original ▾"
                    setPlainStatus("")
                    startPreviewKeyframeScan(uri, input.meta)
                }.onFailure {
                    setPlainStatus("Não há uma configuração compatível: ${it.message.orEmpty()}", isError = true)
                }
            }.onFailure {
                setPlainStatus(failureMessage(it), isError = it !is CancellationException)
            }
            render()
            refreshCommandPreview()
        }
    }

    private fun startPreviewKeyframeScan(uri: Uri, meta: Rules.Meta) {
        if ((meta.durationMs ?: 0L) < Rules.MIN_PARALLEL_DURATION_MS) return
        val generation = ++keyframeScanGeneration
        engine.scanKeyframes(uri) { scanResult ->
            if (generation == keyframeScanGeneration && source?.uri == uri && !converting && !isDestroyed) {
                cachedKeyframes = scanResult
                refreshCommandPreview()
            }
        }
    }

    private fun ensureNativeDependencies(onReady: () -> Unit) {
        if (NativeDependencyManager.isInstalled(this)) {
            onReady()
            return
        }
        val plan = NativeDependencyManager.downloadPlan()
        DownloadPlanDialog.confirmar(
            this,
            plan,
            prefacio = "A conversão precisa dos componentes de vídeo do SIG. O download é feito uma única vez."
        ) {
            val dialog = DownloadPlanDialog.progresso(this, plan, titulo = "Preparando conversor", cancelavel = false)
            Thread {
                val result = NativeDependencyManager.install(applicationContext) { p ->
                    runOnUiThread {
                        if (!isFinishing && !isDestroyed) dialog.atualizarPacote(p.downloaded, p.total, p.stage, p.baixando)
                    }
                }
                runOnUiThread {
                    if (!isFinishing && !isDestroyed) {
                        result.fold({
                            dialog.concluirContinuando(plan.totalBytes)
                            onReady()
                        }, {
                            dialog.fechar()
                            activeTracker = null
                            setPlainStatus(failureMessage(it), isError = true)
                        })
                    }
                }
            }.start()
        }
    }

    private fun applyPreset(target: Rules.Preset) {
        val s = source ?: return
        if (busy) return
        config = Rules.preset(s.meta, s.caps, target)
        preset = target
        changed()
    }

    private fun showCustomDialog() = withSelection { s, c ->
        if (s.caps.encoder(c.codec) == null) {
            Toast.makeText(this, "Recodificação indisponível para o codec selecionado.", Toast.LENGTH_SHORT).show()
            return@withSelection
        }
        val m = s.meta
        val original = Rules.resolutions(m).first { it.shortEdge == null }
        val selected = Rules.targetResolution(m, c)

        val container = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(12), dp(20), dp(4))
        }

        fun labelView(text: String, topMarginDp: Int = 10) = TextView(this).apply {
            this.text = text
            textSize = 12f
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            ).apply { topMargin = dp(topMarginDp) }
        }

        container.addView(TextView(this).apply {
            text = "Informe os valores desejados. Deixe em branco para manter o original ou automático."
            textSize = 12f
        })

        container.addView(labelView("Resolução (largura × altura em px)", topMarginDp = 12))
        val widthInput = EditText(this).apply {
            inputType = InputType.TYPE_CLASS_NUMBER
            hint = original.width.toString()
            setText(
                when {
                    c.customWidth != null -> c.customWidth.toString()
                    c.shortEdge != null -> selected.width.toString()
                    else -> ""
                }
            )
            layoutParams = LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f)
        }
        val timesLabel = TextView(this).apply {
            text = "×"
            gravity = Gravity.CENTER
            setPadding(dp(8), 0, dp(8), 0)
            textSize = 16f
        }
        val heightInput = EditText(this).apply {
            inputType = InputType.TYPE_CLASS_NUMBER
            hint = original.height.toString()
            setText(
                when {
                    c.customHeight != null -> c.customHeight.toString()
                    c.shortEdge != null -> selected.height.toString()
                    else -> ""
                }
            )
            layoutParams = LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f)
        }
        val resRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            addView(widthInput)
            addView(timesLabel)
            addView(heightInput)
        }
        container.addView(resRow)

        container.addView(labelView("FPS (quadros por segundo)"))
        val fpsInput = EditText(this).apply {
            inputType = InputType.TYPE_CLASS_NUMBER
            hint = m.fps?.let { "Atual (${fmt(it)})" } ?: "Atual"
            setText(c.fps?.toString().orEmpty())
        }
        container.addView(fpsInput)

        container.addView(labelView("Bitrate de vídeo (kbps)"))
        val currentRateKbps = Rules.effectiveVideoBps(m, c)?.let { (it / 1000L).coerceAtLeast(1L) }
        val bitrateInput = EditText(this).apply {
            inputType = InputType.TYPE_CLASS_NUMBER
            hint = if (currentRateKbps != null) "Automático (~$currentRateKbps)" else "Automático"
            setText(c.videoBps?.let { (it / 1000L).coerceAtLeast(1L).toString() }.orEmpty())
        }
        container.addView(bitrateInput)

        val dlg = AlertDialog.Builder(this)
            .setTitle("Configuração personalizada")
            .setView(container)
            .setNegativeButton("Cancelar", null)
            .setPositiveButton("Aplicar", null)
            .create()

        dlg.setOnShowListener {
            dlg.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                widthInput.error = null
                heightInput.error = null
                fpsInput.error = null
                bitrateInput.error = null

                val parsed = Rules.parseCustomInputs(
                    widthText = widthInput.text.toString(),
                    heightText = heightInput.text.toString(),
                    fpsText = fpsInput.text.toString(),
                    bitrateKbpsText = bitrateInput.text.toString()
                )
                if (!parsed.isValid) {
                    parsed.widthError?.let { widthInput.error = it }
                    parsed.heightError?.let { heightInput.error = it }
                    parsed.fpsError?.let { fpsInput.error = it }
                    parsed.bitrateError?.let { bitrateInput.error = it }
                    when {
                        parsed.widthError != null -> widthInput.requestFocus()
                        parsed.heightError != null -> heightInput.requestFocus()
                        parsed.fpsError != null -> fpsInput.requestFocus()
                        parsed.bitrateError != null -> bitrateInput.requestFocus()
                    }
                    return@setOnClickListener
                }

                val sameAsOriginalSize = parsed.customWidth == original.width && parsed.customHeight == original.height
                val next = c.copy(
                    shortEdge = null,
                    customWidth = if (sameAsOriginalSize) null else parsed.customWidth,
                    customHeight = if (sameAsOriginalSize) null else parsed.customHeight,
                    fps = parsed.fps,
                    videoBps = parsed.videoBps,
                    customValues = true
                )
                custom(next)
                dlg.dismiss()
            }
        }
        dlg.show()
    }

    private fun render() {
        val s = source
        val c = config
        val hasSource = s != null && c != null

        emptyHint.visibility = if (hasSource) View.GONE else View.VISIBLE
        convertControls.visibility = if (hasSource) View.VISIBLE else View.GONE
        arrowInputOutput.visibility = if (hasSource) View.VISIBLE else View.GONE
        buttonSelectOutputFolder.visibility = if (hasSource) View.VISIBLE else View.GONE
        updatePreOutputFolderIcon()

        buttonSelectVideo.isEnabled = !busy
        buttonSelectVideo.alpha = if (busy) 0.45f else 1f
        buttonSelectOutputFolder.isEnabled = !busy
        buttonSelectOutputFolder.alpha = if (busy) 0.45f else 1f
        progress.visibility = if (busy) View.VISIBLE else View.GONE

        updateConvertButtonState(hasSource)

        if (!hasSource) return
        val m = s!!.meta
        val cfg = c!!
        val resolutions = Rules.resolutions(m)
        val original = resolutions.first { it.shortEdge == null }
        val selected = Rules.targetResolution(m, cfg)

        selectedFile.text = s.name
        selectedMeta.text = "${bytes(m.sizeBytes)}  ·  ${original.width} × ${original.height}  ·  ${m.durationMs?.let { DateUtils.formatElapsedTime(it / 1000) } ?: "duração desconhecida"}"
        val dar = m.width.toDouble() * m.sar / m.height
        val aspect = if (m.rotation % 180 != 0) 1 / dar else dar
        originalDetails.text = "Formato: ${Rules.formatContainerName(m.format, s.name)}\n" +
            "Proporção exibida: ${fmt(aspect)}:1\n" +
            "Vídeo: ${m.videoCodec} · ${fpsName(m, null)} · ${rate(Rules.referenceBps(m))}\n" +
            "Áudio: ${if (m.audioIndex == null) "sem áudio" else "${m.audioCodec ?: "desconhecido"} · ${rate(m.audioBps)}"}"

        val enc = s.caps.encoder(cfg.codec)
        presetButtons.forEach { (key, view) ->
            val active = preset == key
            view.isEnabled = !busy
            view.isClickable = !busy
            view.isFocusable = !busy
            if (active) {
                view.background = selectedPresetBackground()
            } else {
                view.setBackgroundResource(R.drawable.ffmpeg_outline_button_bg)
            }
            view.setTextColor(if (active) Color.WHITE else Color.parseColor("#CCFFFFFF"))
            view.setTypeface(null, if (active) Typeface.BOLD else Typeface.NORMAL)
            view.alpha = if (busy) 0.45f else 1f
        }
        val customActive = preset == null
        val customEnabled = !busy && enc != null
        presetCustom.isEnabled = customEnabled
        presetCustom.isClickable = customEnabled
        presetCustom.isFocusable = customEnabled
        if (customActive) {
            presetCustom.background = selectedPresetBackground()
        } else {
            presetCustom.setBackgroundResource(R.drawable.ffmpeg_outline_button_bg)
        }
        presetCustomLabel.setTextColor(if (customActive) Color.WHITE else Color.parseColor("#CCFFFFFF"))
        presetCustomLabel.setTypeface(null, if (customActive) Typeface.BOLD else Typeface.NORMAL)
        presetCustom.alpha = if (customEnabled) 1f else 0.45f

        val copy = Rules.copiesVideo(m, cfg)
        val est = Rules.estimate(m, cfg, s.caps)

        val resLabel = if (cfg.customWidth != null && cfg.customHeight != null) {
            "${selected.width} × ${selected.height} (Custom)"
        } else {
            resName(selected)
        }
        val fpsLabel = fpsName(m, cfg.fps)
        val bitrateLabel = bitrateSummary(m, cfg, copy, est.videoBps)
        val codecLabel = codecName(cfg.codec)
        val audioLabel = audioName(cfg.audio)
        val speedLabel = speedName(cfg.speed)

        buttonResolution.text = resLabel
        buttonResolution.contentDescription = "Resolução: $resLabel"
        buttonFps.text = fpsLabel
        buttonFps.contentDescription = "Quadros: $fpsLabel"
        buttonBitrate.text = bitrateLabel
        buttonBitrate.contentDescription = "Bitrate de vídeo: $bitrateLabel"
        buttonCodec.text = codecLabel
        buttonCodec.contentDescription = "Codec: $codecLabel"
        buttonAudio.text = audioLabel
        buttonAudio.contentDescription = "Áudio: $audioLabel"
        buttonSpeed.text = speedLabel
        buttonSpeed.contentDescription = "Velocidade: $speedLabel"

        setSelectorEnabled(buttonResolution, !busy && enc != null)
        setSelectorEnabled(buttonFps, !busy && enc != null)
        setSelectorEnabled(buttonBitrate, !busy && enc != null)
        setSelectorEnabled(buttonCodec, !busy)
        setSelectorEnabled(buttonAudio, !busy)
        setSelectorEnabled(buttonSpeed, !busy && !copy && enc in listOf("libx264", "libx265"))

        val savings = est.savedBytes
        val pct = est.savedPercent
        estimateText.text = buildString {
            append("Original: ${bytes(m.sizeBytes)}\nCópia estimada: ${bytes(est.bytes)}")
            if (savings != null && pct != null) {
                append("\n${if (savings < 0) "Pode aumentar" else "Economia estimada"}: ${bytes(abs(savings))} (${fmt(abs(pct))}%)")
            }
            val rateKind = when {
                cfg.videoBps != null -> "manual"
                copy -> "original"
                else -> "automático"
            }
            append("\nBitrate de vídeo estimado: ${rate(est.videoBps)} ($rateKind)")
            append(
                when {
                    copy -> "\nVídeo copiado sem recodificar."
                    enc?.endsWith("_mediacodec") == true && s.caps.fallbackEncoder(cfg.codec) != null ->
                        "\nVídeo recodificado por hardware (MediaCodec), com fallback automático para CPU. O tamanho final pode variar."
                    enc?.endsWith("_mediacodec") == true ->
                        "\nVídeo recodificado por hardware (MediaCodec). O tamanho final pode variar."
                    else -> "\nVídeo recodificado por CPU (${enc ?: "software"}). O tamanho final pode variar."
                }
            )
            if (m.audioIndex != null && cfg.audio == Rules.Audio.NONE) {
                append("\nAtenção: esta cópia não terá áudio.")
            }
        }
        updateParallelControlsState(m, s.caps, cfg)
    }

    private fun currentParallelConfig(): Rules.ParallelConfig {
        val requested = if (::inputParallelSegments.isInitialized) {
            inputParallelSegments.text?.toString()?.trim()?.toIntOrNull()?.takeIf { it > 0 }
        } else {
            null
        }
        val enabled = ::parallelKeyframes.isInitialized && parallelKeyframes.isChecked
        return Rules.ParallelConfig(enabled = enabled, requestedSegments = requested)
    }

    private fun updateParallelControlsState(
        meta: Rules.Meta? = source?.meta,
        caps: Rules.Caps? = source?.caps,
        cfg: Rules.Config? = config
    ) {
        if (!::parallelKeyframes.isInitialized) return
        val eligible = meta != null && caps != null && cfg != null && Rules.isParallelEligible(meta, caps, cfg)
        parallelKeyframes.isEnabled = !busy && eligible
        parallelKeyframes.alpha = if (!busy && eligible) 1f else 0.42f
        val showSegments = eligible && parallelKeyframes.isChecked
        parallelSegmentsContainer.visibility = if (showSegments) View.VISIBLE else View.GONE
        inputParallelSegments.isEnabled = !busy && showSegments
        inputParallelSegments.alpha = if (!busy && showSegments) 1f else 0.42f
    }

    private fun showHelp(message: String) {
        AlertDialog.Builder(this)
            .setMessage(message)
            .setPositiveButton("OK", null)
            .show()
    }

    private fun showParallelSegmentsHelp() {
        val baseMessage = "Define quantos trechos serão criados e quantos o app tentará processar ao mesmo tempo. Valores altos podem consumir muita memória, aquecer o aparelho, atingir o limite do encoder ou travar a tarefa. Use apenas para testes."
        val s = source
        val c = config
        val activeEncoder = if (s != null && c != null && !Rules.copiesVideo(s.meta, c)) s.caps.encoder(c.codec) else null
        val advertisedLimit = if (activeEncoder?.endsWith("_mediacodec") == true && c != null) {
            FfmpegVideoEncoderRegistry.advertisedMaxInstances(FfmpegVideoEncoder(activeEncoder, c.codec.stream))
        } else {
            null
        }
        val safeLimit = advertisedLimit?.minus(1)?.coerceAtLeast(1)
        if (!parallelKeyframes.isChecked || safeLimit == null) {
            showHelp(baseMessage)
            return
        }
        val warning = "\n\nO limite de seu dispositivo parece ser $safeLimit processos simultâneos."
        val message = SpannableString(baseMessage + warning).apply {
            setSpan(
                ForegroundColorSpan(Color.rgb(255, 90, 90)),
                baseMessage.length,
                length,
                SpannableString.SPAN_EXCLUSIVE_EXCLUSIVE
            )
        }
        AlertDialog.Builder(this)
            .setMessage(message)
            .setPositiveButton("OK", null)
            .show()
    }

    private fun updateConvertButtonState(hasSource: Boolean) {
        if (converting) {
            buttonConvert.setImageResource(R.drawable.ic_ffmpeg_cancel_red)
            buttonConvert.setBackgroundResource(R.drawable.ffmpeg_outline_red_button_bg)
            buttonConvert.contentDescription = "Cancelar"
            buttonConvert.isEnabled = true
            buttonConvert.isClickable = true
            buttonConvert.isFocusable = true
            buttonConvert.alpha = 1f
        } else {
            val enabled = hasSource && !saving && !probing
            buttonConvert.setImageResource(R.drawable.ic_ffmpeg_convert_video)
            buttonConvert.setBackgroundResource(R.drawable.ffmpeg_outline_green_button_bg)
            buttonConvert.contentDescription = "Converter vídeo"
            buttonConvert.isEnabled = enabled
            buttonConvert.isClickable = enabled
            buttonConvert.isFocusable = enabled
            buttonConvert.alpha = if (enabled) 1f else 0.45f
        }
    }

    private fun updatePreOutputFolderIcon() {
        buttonSelectOutputFolder.setBackgroundResource(
            if (preSelectedOutputDirUri != null) R.drawable.ffmpeg_outline_green_button_bg
            else R.drawable.ffmpeg_outline_button_bg
        )
    }

    private fun refreshCommandPreview() {
        if (converting || probing || !::status.isInitialized) return
        val s = source
        val c = config
        if (s == null || c == null) {
            FfmpegCommandPresenter.placeholder(status, "Selecione um vídeo para visualizar o comando FFmpeg.")
            return
        }
        val previewInput = s.name.ifBlank { "input.mp4" }
        val previewOutput = buildOutputName(s.name)
        val availableProcessors = Runtime.getRuntime().availableProcessors().coerceAtLeast(1)
        val parallelCfg = currentParallelConfig()
        if (Rules.canUseParallel(s.meta, s.caps, c, parallelCfg, availableProcessors)) {
            val durationMs = s.meta.durationMs!!
            val targetCount = Rules.resolveTargetSegments(parallelCfg, availableProcessors)
            val keyframes = cachedKeyframes
            val splitPoints = Rules.selectKeyframeSplitPoints(keyframes?.keyframesMs.orEmpty(), durationMs, targetCount)
            val hasNoInternalKeyframes = keyframes?.scanned == true && splitPoints.isEmpty()
            if (!hasNoInternalKeyframes) {
                val previewCommands = runCatching {
                    val segmentCount = if (splitPoints.isNotEmpty()) splitPoints.size + 1 else targetCount
                    val encoder = requireNotNull(s.caps.encoder(c.codec))
                    val workerCount = minOf(targetCount, segmentCount).coerceAtLeast(1)
                    val workerThreads = Rules.parallelWorkerThreads(encoder, availableProcessors, workerCount)
                    val splitArgs = Rules.parallelSplitArguments(
                        meta = s.meta,
                        input = previewInput,
                        outputPattern = "output_%05d.mkv",
                        splitPointsSec = splitPoints,
                        targetSegments = targetCount,
                        protocolWhitelist = s.inputProtocol
                    )
                    val segmentArgs = Rules.parallelSegmentArguments(
                        meta = s.meta,
                        caps = s.caps,
                        config = c,
                        input = "input.mkv",
                        output = "output.mp4",
                        workerThreads = workerThreads
                    )
                    val includeAudio = c.audio != Rules.Audio.NONE
                    val concatArgs = Rules.parallelConcatArguments(
                        meta = s.meta,
                        caps = s.caps,
                        config = c,
                        concatListPath = "input.txt",
                        audioSourceInput = if (includeAudio) previewInput else null,
                        output = previewOutput,
                        audioProtocolWhitelist = if (includeAudio) s.inputProtocol else null
                    )
                    listOf(
                        FfmpegCommandPresenter.PreviewCommand(splitArgs),
                        FfmpegCommandPresenter.PreviewCommand(segmentArgs, segmentCount),
                        FfmpegCommandPresenter.PreviewCommand(concatArgs)
                    )
                }.getOrNull()
                if (previewCommands != null) {
                    FfmpegCommandPresenter.preview(status, previewCommands)
                    return
                }
            }
        }
        val args = runCatching {
            Rules.executionArguments(s.meta, s.caps, c, previewInput, previewOutput, s.inputProtocol)
        }.getOrNull()
        if (args != null) {
            FfmpegCommandPresenter.preview(status, args)
        } else {
            FfmpegCommandPresenter.placeholder(status, "Não foi possível planejar o comando FFmpeg para esta configuração.")
        }
    }

    private fun convert() = withSelection { s, c ->
        if (busy) return@withSelection
        // Invalida qualquer varredura de prévia em voo para não sobrescrever o log real da execução.
        keyframeScanGeneration++
        engine.cancelKeyframeScan()
        clearOutputResult()
        converting = true
        render()

        val availableProcessors = Runtime.getRuntime().availableProcessors().coerceAtLeast(1)
        val parallelCfg = currentParallelConfig()
        val isCopy = Rules.copiesVideo(s.meta, c)
        val useParallel = Rules.canUseParallel(s.meta, s.caps, c, parallelCfg, availableProcessors)
        val primaryEncoder = if (isCopy) "copy" else s.caps.encoder(c.codec)
        val convertLabel = if (isCopy) "Copiando vídeo sem recodificar" else "Convertendo vídeo"

        val tracker = if (useParallel) {
            FfmpegTaskTracker(status, listOf("Preparando vídeo"))
        } else {
            FfmpegTaskTracker(status, listOf("Preparando vídeo", convertLabel, "Validando arquivo MP4"))
        }
        var splitTaskIndex = -1
        var segmentTaskOffset = -1
        var joinTaskIndex = -1
        var convertTaskIndex = if (useParallel) -1 else 1
        var validateTaskIndex = if (useParallel) -1 else 2
        if (!useParallel) { tracker.setTaskEncoder(1, primaryEncoder) }
        tracker.startTask(0)
        activeTracker = tracker

        val listener = object : VideoConversionEngine.ConversionListener {
            override fun onPrepareProgress(percent: Int) {
                tracker.setTaskProgress(0, percent)
            }

            override fun onSplitStarted(displayArguments: List<String>) {
                tracker.completeTask(0)
                splitTaskIndex = tracker.taskCount()
                tracker.appendTasks(listOf("Dividindo vídeo em trechos"))
                tracker.startTask(splitTaskIndex)
                FfmpegCommandPresenter.show(status, displayArguments)
            }

            override fun onSplitProgress(percent: Int) {
                if (splitTaskIndex >= 0) tracker.setTaskProgress(splitTaskIndex, percent)
            }

            override fun onSplitFinished(segmentCount: Int, targetSegments: Int, workerCount: Int, encoderName: String?) {
                if (splitTaskIndex >= 0) tracker.completeTask(splitTaskIndex)
                if (segmentCount < targetSegments) {
                    tracker.setLiveStatus("Paralelo ajustado: $segmentCount trecho(s) utilizável(is).")
                }
                segmentTaskOffset = tracker.taskCount()
                tracker.appendTasks((1..segmentCount).map { "Convertendo trecho $it" }, encoderName)
                joinTaskIndex = tracker.taskCount()
                tracker.appendTasks(listOf("Juntando vídeo final"))
            }

            override fun onParallelEncodeStarted(displayArguments: List<String>, repetitions: Int) {
                FfmpegCommandPresenter.show(status, displayArguments, repetitions)
            }

            override fun onSegmentStarted(segmentIndex: Int) {
                if (segmentTaskOffset >= 0) tracker.setTaskProgress(segmentTaskOffset + segmentIndex, 0)
            }

            override fun onSegmentProgress(segmentIndex: Int, percent: Int, speedDetail: String, combinedSpeed: Double) {
                if (segmentTaskOffset >= 0) {
                    tracker.setTaskProgress(segmentTaskOffset + segmentIndex, percent, speedDetail)
                }
                if (combinedSpeed > 0.0) {
                    tracker.setLiveStatus("Velocidade real estimada: ${String.format(Locale.US, "%.1fx", combinedSpeed)}")
                }
            }

            override fun onSegmentCompleted(segmentIndex: Int) {
                if (segmentTaskOffset >= 0) tracker.completeTask(segmentTaskOffset + segmentIndex)
            }

            override fun onParallelEncodeFinished(succeeded: Boolean) {
                tracker.clearLiveStatus()
                FfmpegCommandPresenter.completeLastShown(status, succeeded)
            }

            override fun onJoinStarted(displayArguments: List<String>) {
                if (joinTaskIndex >= 0) tracker.startTask(joinTaskIndex)
                FfmpegCommandPresenter.show(status, displayArguments)
            }

            override fun onJoinProgress(percent: Int) {
                if (joinTaskIndex >= 0) tracker.setTaskProgress(joinTaskIndex, percent)
            }

            override fun onFallbackToSequential(encoderName: String?, reason: String?) {
                tracker.clearLiveStatus()
                tracker.completeTask(0)
                val label = if (reason?.contains("keyframes internos", ignoreCase = true) == true) {
                    "Convertendo vídeo (sem keyframes internos)"
                } else {
                    "Fallback sequencial"
                }
                convertTaskIndex = tracker.taskCount()
                tracker.appendTasks(listOf(label), encoderName)
                tracker.startTask(convertTaskIndex)
            }

            override fun onInputReady(encoderName: String?, fallbackToCpu: Boolean) {
                if (!fallbackToCpu) {
                    if (!useParallel) tracker.completeTask(0)
                    if (convertTaskIndex >= 0) {
                        tracker.setTaskEncoder(convertTaskIndex, encoderName)
                        tracker.startTask(convertTaskIndex)
                    }
                } else if (convertTaskIndex >= 0) {
                    tracker.setTaskEncoder(convertTaskIndex, encoderName)
                    tracker.setTaskProgress(convertTaskIndex, 0, "fallback CPU")
                }
            }

            override fun onCommandStarted(displayArguments: List<String>) {
                FfmpegCommandPresenter.show(status, displayArguments)
            }

            override fun onEncodeProgress(percent: Int, detail: String) {
                if (convertTaskIndex >= 0) tracker.setTaskProgress(convertTaskIndex, percent, detail)
            }

            override fun onCommandFinished(succeeded: Boolean) {
                FfmpegCommandPresenter.completeLastShown(status, succeeded)
            }

            override fun onValidatingOutput() {
                if (convertTaskIndex >= 0) {
                    tracker.completeTask(convertTaskIndex)
                } else if (joinTaskIndex >= 0) {
                    tracker.completeTask(joinTaskIndex)
                }
                if (validateTaskIndex < 0) {
                    validateTaskIndex = tracker.taskCount()
                    tracker.appendTasks(listOf("Validando arquivo MP4"))
                }
                tracker.startTask(validateTaskIndex)
            }
        }

        engine.convert(
            source = s,
            config = c,
            listener = listener,
            parallel = parallelCfg,
            precomputedKeyframes = cachedKeyframes
        ) { result ->
            converting = false
            result.onSuccess { outcome ->
                discardTempOutput()
                output = outcome.file
                lastOutputUri = null
                finalOutputDirUri = null
                lastOutputName = buildOutputName(s.name)

                val statsText = Rules.formatStatistics(
                    elapsedMs = outcome.elapsedMs,
                    mediaDurationMs = outcome.outputMeta?.durationMs ?: s.meta.durationMs,
                    originalSizeBytes = s.meta.sizeBytes,
                    outputSizeBytes = outcome.file.length(),
                    ffmpegSpeed = outcome.ffmpegSpeed,
                    encoderUsed = outcome.encoderUsed,
                    usedCpuFallback = outcome.usedCpuFallback,
                    parallelSegments = outcome.parallelSegments,
                    parallelWorkers = outcome.parallelWorkers,
                    usedSequentialFallback = outcome.usedSequentialFallback
                )
                tracker.clearLiveStatus()
                if (validateTaskIndex >= 0) tracker.completeTask(validateTaskIndex)
                tracker.success(statsText)

                outputFileName.text = lastOutputName
                outputFileName.visibility = View.VISIBLE
                outputActions.visibility = View.VISIBLE
                buttonSaveToFolder.visibility = View.VISIBLE
                buttonSaveToFolder.isEnabled = true
                buttonSaveToFolder.alpha = 1f
                buttonOutputFolder.visibility = View.GONE
                buttonOutputShare.visibility = View.GONE

                outputStats.text = "Estatísticas:\n$statsText"
                outputStats.setTextColor(Color.parseColor("#FF2ECC71"))
                outputStats.visibility = View.VISIBLE

                convertScroll.post { convertScroll.smoothScrollTo(0, outputActions.bottom) }
            }.onFailure { err ->
                tracker.clearLiveStatus()
                tracker.fail(failureMessage(err))
            }
            render()
        }
    }

    private fun cancelConversion() {
        activeTracker?.setLiveStatus("Cancelando...")
        engine.cancel()
    }

    private fun saveOutputToTreeUri(treeUri: Uri) {
        val file = output ?: return
        if (busy) return
        val destDir = DocumentFile.fromTreeUri(this, treeUri)
        if (destDir == null || !destDir.isDirectory) {
            showSaveMessage("Erro: pasta de destino inválida.", isError = true)
            return
        }
        val desiredName = lastOutputName.ifBlank { buildOutputName(source?.name ?: "video") }
        saving = true
        buttonSaveToFolder.isEnabled = false
        buttonSaveToFolder.alpha = 0.45f
        showSaveMessage("Salvando \"$desiredName\"... 0%")
        render()

        Thread {
            val result = runCatching {
                val targetName = FfmpegMediaPolicies.uniqueOutputName(desiredName) { destDir.findFile(it) != null }
                val doc = requireNotNull(destDir.createFile("video/mp4", targetName)) { "Não foi possível criar a cópia." }
                try {
                    val expected = file.length().coerceAtLeast(1L)
                    var copied = 0L
                    var lastUiUpdate = 0L
                    val buffer = ByteArray(1024 * 1024)
                    val outStream = requireNotNull(contentResolver.openOutputStream(doc.uri, "w")) {
                        "Não foi possível abrir o arquivo de destino."
                    }
                    outStream.use { out ->
                        file.inputStream().use { src ->
                            while (true) {
                                val read = src.read(buffer)
                                if (read < 0) break
                                out.write(buffer, 0, read)
                                copied += read.toLong()
                                val now = SystemClock.elapsedRealtime()
                                if (now - lastUiUpdate >= 400L || copied == expected) {
                                    lastUiUpdate = now
                                    val pct = ((copied * 100L) / expected).coerceIn(0L, 100L)
                                    runOnUiThread {
                                        if (!isDestroyed && !isFinishing) {
                                            showSaveMessage("Salvando \"$targetName\"... $pct% (${bytes(copied)} / ${bytes(expected)})")
                                        }
                                    }
                                }
                            }
                        }
                        out.flush()
                        if (out is FileOutputStream) {
                            runCatching { out.fd.sync() }
                        }
                    }
                    check(copied == file.length()) { "Gravação incompleta." }
                    doc to (doc.name ?: targetName)
                } catch (e: Exception) {
                    runCatching { doc.delete() }
                    throw e
                }
            }
            runOnUiThread {
                saving = false
                buttonSaveToFolder.isEnabled = true
                buttonSaveToFolder.alpha = 1f
                if (isDestroyed || isFinishing) {
                    file.delete()
                    return@runOnUiThread
                }
                result.fold({
                    val (doc, savedName) = it
                    finalOutputDirUri = treeUri
                    lastOutputUri = doc.uri
                    lastOutputName = savedName
                    outputFileName.text = savedName
                    outputFileName.visibility = View.VISIBLE
                    buttonSaveToFolder.visibility = View.GONE
                    buttonOutputFolder.visibility = View.VISIBLE
                    buttonOutputShare.visibility = View.VISIBLE
                    file.delete()
                    output = null
                    val folderName = destDir.name ?: "selecionada"
                    showSaveMessage("Arquivo salvo na pasta \"$folderName\"")
                    convertScroll.post { convertScroll.smoothScrollTo(0, outputFileName.bottom) }
                }, {
                    showSaveMessage(
                        "Não foi possível salvar: ${it.localizedMessage ?: "erro inesperado"}. Você pode tentar outra pasta.",
                        isError = true
                    )
                })
                render()
            }
        }.start()
    }

    private fun showSaveMessage(message: String, isError: Boolean = false) {
        val tracker = activeTracker
        if (tracker != null && !isError) {
            tracker.setLiveStatus(message)
        } else if (tracker != null) {
            tracker.setLiveStatus("Erro: $message")
        } else {
            setPlainStatus(message, isError)
        }
    }

    private fun openOutputFile() {
        val uri = lastOutputUri ?: return
        val intent = Intent(Intent.ACTION_VIEW).apply {
            setDataAndType(uri, "video/mp4")
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        try {
            startActivity(intent)
        } catch (_: ActivityNotFoundException) {
            Toast.makeText(this, "Não encontrei app para abrir o vídeo.", Toast.LENGTH_SHORT).show()
        }
    }

    private fun openOutputFolder() {
        val uri = finalOutputDirUri ?: return
        val intent = Intent(Intent.ACTION_VIEW).apply {
            setDataAndType(uri, "vnd.android.document/directory")
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        try {
            startActivity(intent)
        } catch (_: Exception) {
            try {
                startActivity(Intent(DownloadManager.ACTION_VIEW_DOWNLOADS))
            } catch (_: Exception) {
                Toast.makeText(this, "Não consegui abrir a pasta.", Toast.LENGTH_SHORT).show()
            }
        }
    }

    private fun shareOutputFile() {
        val uri = lastOutputUri ?: return
        val intent = Intent(Intent.ACTION_SEND).apply {
            type = "video/mp4"
            putExtra(Intent.EXTRA_STREAM, uri)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        try {
            startActivity(Intent.createChooser(intent, "Compartilhar vídeo"))
        } catch (_: Exception) {
            Toast.makeText(this, "Não consegui compartilhar o arquivo.", Toast.LENGTH_SHORT).show()
        }
    }

    private fun customRate(m: Rules.Meta, c: Rules.Config) {
        val input = EditText(this).apply {
            inputType = InputType.TYPE_CLASS_NUMBER
            hint = "Ex.: 1500"
        }
        val max = Rules.referenceBps(m)
        val dlg = AlertDialog.Builder(this)
            .setTitle("Bitrate em kbps")
            .setMessage(max?.let { "Máximo do original: ${it / 1000} kbps" })
            .setView(input)
            .setNegativeButton("Voltar", null)
            .setPositiveButton("Aplicar", null)
            .create()
        dlg.setOnShowListener {
            dlg.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                val k = input.text.toString().toLongOrNull()
                if (k == null || k !in 1..((max ?: Int.MAX_VALUE.toLong()) / 1000)) {
                    input.error = "Informe um valor dentro do limite."
                } else {
                    custom(c.copy(videoBps = k * 1000))
                    dlg.dismiss()
                }
            }
        }
        dlg.show()
    }

    private fun failureMessage(t: Throwable): String = when (t) {
        is CancellationException -> "Operação cancelada."
        is SecurityException -> "Sem permissão para ler o vídeo selecionado."
        else -> "Não foi possível concluir: ${t.localizedMessage ?: "verifique o arquivo e o espaço livre"}"
    }

    private fun setPlainStatus(message: String, isError: Boolean = false) {
        status.gravity = Gravity.CENTER
        status.setTextColor(Color.parseColor(if (isError) "#FFFF4A4A" else "#DDFFFFFF"))
        status.text = message
    }

    private fun changed() {
        clearOutputResult()
        activeTracker = null
        setPlainStatus("")
        render()
        refreshCommandPreview()
    }

    private fun custom(c: Rules.Config) {
        config = c
        preset = null
        changed()
    }

    private fun discardTempOutput() {
        output?.delete()
        output = null
    }

    private fun clearOutputResult() {
        discardTempOutput()
        lastOutputUri = null
        finalOutputDirUri = null
        lastOutputName = ""
        if (::outputFileName.isInitialized) {
            outputFileName.text = ""
            outputFileName.visibility = View.GONE
            outputActions.visibility = View.GONE
            outputStats.text = ""
            outputStats.visibility = View.GONE
        }
    }

    override fun onDestroy() {
        engine.close()
        if (!saving) discardTempOutput()
        super.onDestroy()
    }

    private inline fun withSelection(block: (VideoConversionEngine.Source, Rules.Config) -> Unit) {
        if (busy) return
        val s = source ?: return
        val c = config ?: return
        block(s, c)
    }

    private fun choose(title: String, options: List<String>, selected: (Int) -> Unit) {
        AlertDialog.Builder(this)
            .setTitle(title)
            .setItems(options.toTypedArray()) { _, i -> selected(i) }
            .setNegativeButton("Voltar", null)
            .show()
    }

    private fun toggleSection(section: View, toggleView: TextView, title: String) {
        TransitionManager.beginDelayedTransition(convertBody)
        val open = section.visibility != View.VISIBLE
        section.visibility = if (open) View.VISIBLE else View.GONE
        toggleView.text = "$title ${if (open) "▴" else "▾"}"
    }

    private fun setSelectorEnabled(view: TextView, enabled: Boolean) {
        view.isEnabled = enabled
        view.isClickable = enabled
        view.isFocusable = enabled
        view.alpha = if (enabled) 1f else 0.45f
    }

    private fun selectedPresetBackground() = GradientDrawable().apply {
        shape = GradientDrawable.RECTANGLE
        cornerRadius = dp(5).toFloat()
        setColor(Color.parseColor("#335EDAF2"))
        setStroke(dp(2), Color.parseColor("#FF5EDAF2"))
    }

    private fun dp(value: Int) = (value * resources.displayMetrics.density).roundToLong().toInt()

    private fun buildOutputName(sourceName: String): String {
        val base = sourceName.substringBeforeLast('.', sourceName)
            .ifBlank { "video" }
            .take(90)
            .replace(Regex("""[\\/:*?"<>|]"""), "_")
        return "${base}_convertido.mp4"
    }

    private fun autoRateOptionLabel(m: Rules.Meta, c: Rules.Config): String {
        val auto = if (Rules.copiesVideo(m, c.copy(videoBps = null))) Rules.referenceBps(m)
        else Rules.autoVideoBps(m, c.copy(videoBps = null))
        return if (auto != null) "Automático (~${rate(auto)})" else "Automático"
    }

    private fun bitrateSummary(m: Rules.Meta, c: Rules.Config, copy: Boolean, effective: Long?): String = when {
        c.videoBps != null -> "${rate(c.videoBps)} (Manual)"
        copy -> if (effective != null) "Automático (original · ~${rate(effective)})" else "Automático"
        effective != null -> "Automático (~${rate(effective)})"
        else -> "Automático"
    }

    private fun fmt(d: Double) = Rules.formatDecimal(d)
    private fun bytes(n: Long?) = Rules.formatBytes(n)
    private fun rate(b: Long?) = b?.let { if (it >= 1_000_000) "${fmt(it / 1e6)} Mbps" else "${fmt(it / 1000.0)} kbps" } ?: "bitrate indisponível"
    private fun fpsName(m: Rules.Meta, f: Int?) = f?.let { "$it FPS" } ?: "${m.fps?.let { "${fmt(it)} FPS" } ?: "Cadência original"} (Atual)"
    private fun resName(r: Rules.Resolution) = "${r.width} × ${r.height}${if (r.shortEdge == null) " (Atual)" else ""}"
    private fun codecName(c: Rules.Codec) = if (c == Rules.Codec.H264) "H.264 — maior compatibilidade" else "H.265 (HEVC) — maior compressão"
    private fun speedName(s: Rules.Speed) = when (s) { Rules.Speed.FAST -> "Rápida"; Rules.Speed.BALANCED -> "Equilibrada"; Rules.Speed.SLOW -> "Lenta" }
    private fun audioName(a: Rules.Audio) = when (a) {
        Rules.Audio.COPY -> "Original, sem recodificar"
        Rules.Audio.NONE -> "Sem áudio"
        Rules.Audio.AAC96 -> "AAC · 96 kbps"
        Rules.Audio.AAC128 -> "AAC · 128 kbps"
        Rules.Audio.AAC192 -> "AAC · 192 kbps"
    }
}
