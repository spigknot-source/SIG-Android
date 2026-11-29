package br.gov.sp.pcsp.launcher

import android.util.Log
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import java.io.File
import java.security.MessageDigest
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

/**
 * R129/T03c — célula instrumentada do **backend float no produto**.
 *
 * Roda no PJA110, no flavor `whisperlab` (`-PwhisperLab=true`), contra o pacote
 * float que a R128 deixou em `files/r128/<modelo>/pacote` e o QAIRT instalado no
 * app de laboratório. Não instala pacote, não mexe em preferência e não toca no
 * app publicado: é prova de ROTA, com recibos por JSON no logcat e em
 * `files/r129-saidas/`.
 *
 * Argumentos (`am instrument -e ...`):
 * - `r129_modelo` = `tiny` | `base` (padrão `tiny`);
 * - `r129_cache` = `1` para a célula do limite 198/199/200;
 * - `r129_passos` = passos de geração (padrão 8).
 */
@RunWith(AndroidJUnit4::class)
class WhisperNpuFloat129CelulaTest {

    private val ctx = InstrumentationRegistry.getInstrumentation().targetContext
    private val args = InstrumentationRegistry.getArguments()
    private val modelo = args.getString("r129_modelo", "tiny")
    private val modeloId: String = if (modelo.startsWith("whisper-")) modelo else "whisper-$modelo"
    private val dirPacote = File(ctx.filesDir, "r128/$modelo/pacote")
    private val sha256Pacote = mapOf(
        "tiny" to mapOf(
            "encoder.bin" to "3e64315da31a09a2c1cf8f59f95005619c43a080310a4e74e59c6dac7e09583e",
            "decoder.bin" to "81159f27aeb1c7979624032e26c9343242b88b299fb87ac3067baa9348b81d77",
            "encoder-wrapper-f16.onnx" to "499fcc9e110aca57e902728fb5e8145bf59031539772c0bec2476363401e3a9f",
            "decoder-wrapper-f16.onnx" to "7a9e9a5a23fe9fac55228ee6f3ce38cbc46ead8c697750705e6db59437a9ca6f",
        ),
        "base" to mapOf(
            "encoder.bin" to "b05f5c2f0ca8e78888e3be5781786938d75794dc9794cc34fd3c3a917509fee7",
            "decoder.bin" to "4ef94503cc4793e3178028363b40e8ea4d7285212818a142e25af411c93aa7bb",
            "encoder-wrapper-f16.onnx" to "90b7a81629a354e9708f8392a193a20d19d470dba2ebe370dfcd8c0e2960e528",
            "decoder-wrapper-f16.onnx" to "11dc611af905ff8e1f23da9005cd3a22786c0eac43e03d50ef1506264cbf2c85",
        ),
    )

    private fun sha(p: File): String {
        val d = MessageDigest.getInstance("SHA-256")
        p.inputStream().use { entrada ->
            val b = ByteArray(1 shl 20)
            while (true) {
                val n = entrada.read(b)
                if (n < 0) break
                d.update(b, 0, n)
            }
        }
        return d.digest().joinToString("") { "%02x".format(it) }
    }

    private fun registrar(nome: String, corpo: JSONObject) {
        corpo.put("schema", "sig-whisper-npu-r129/celula-float/v1")
        corpo.put("celula_versao", 3)
        corpo.put("celula", nome)
        corpo.put("modelo", modelo)
        corpo.put("aparelho", android.os.Build.MODEL)
        corpo.put(
            "soc",
            if (android.os.Build.VERSION.SDK_INT >= 31) android.os.Build.SOC_MODEL.orEmpty() else "",
        )
        corpo.put(
            "boot_id",
            runCatching { File("/proc/sys/kernel/random/boot_id").readText().trim() }.getOrDefault(""),
        )
        val texto = corpo.toString()
        Log.i("R129CELL", texto)
        val dir = File(ctx.filesDir, "r129-saidas").apply { mkdirs() }
        File(dir, "$nome.jsonl").appendText(texto + "\n")
    }

    /** Confere os quatro arquivos do pacote contra o pinado da T02 (SHA-256 completo). */
    private fun conferirPacote() {
        val esperado = sha256Pacote[modelo] ?: error("modelo sem pinos: $modelo")
        for ((nome, shaEsperado) in esperado) {
            val arquivo = File(dirPacote, nome)
            assertTrue("ausente: $nome", arquivo.isFile)
            assertEquals("sha de $nome", shaEsperado, sha(arquivo))
        }
    }

    private fun abrirBackend(pacote: PacoteFloat): WhisperOrtHtpFloatBackend {
        // Mesmo caminho do produto: ORT vem do pacote de dependências nativas e o
        // QNN do pacote QAIRT único — nada é embutido no APK.
        NativeDependencyManager.loadOrtRuntime(ctx, onLog = {}).getOrThrow()
        assertTrue("QAIRT ausente no app de laboratorio", QairtDependencyManager.isInstalled(ctx))
        QairtDependencyManager.loadQnnNatives(ctx, "htp", "73")
        return WhisperOrtHtpFloatBackend(
            pacote = pacote,
            wrapperEncoder = File(dirPacote, "encoder-wrapper-f16.onnx"),
            wrapperDecoder = File(dirPacote, "decoder-wrapper-f16.onnx"),
            dirQairt = QairtDependencyManager.packageDir(ctx),
            arco = "73",
            decodersCpu = null,
        )
    }

    private fun pcmDaJanela(): FloatArray {
        val wav = File(ctx.filesDir, args.getString("r129_wav", "a17-cwav-30016.wav"))
        assertTrue("wav ausente: ${wav.absolutePath}", wav.isFile)
        val leitura = WhisperOrtWav.ler(wav.readBytes())
        assertTrue("wav nao e PCM16 16k mono: $leitura", leitura is WhisperOrtWav.Leitura.Pcm)
        return (leitura as WhisperOrtWav.Leitura.Pcm).amostras
    }

    /**
     * R129/T03c — DESPACHO por modelo: com o pacote float do modelo no layout do
     * produto (`no_backup/whisper-npu-float/<modelo>/<versao>`), a rota do pedido
     * vira `htp`; sem pacote, `cpu`; e o abridor do despacho abre o backend float
     * e roda um passo. Nada disso usa a rota do turbo.
     */
    /**
     * Regressão do turbo: o pacote W8A16 continua verificando e a rota dele
     * continua sendo decidida pelo caminho antigo (não pelo float).
     */
    @Test
    fun turboRotaIntacta() {
        WhisperOrtHtpRota.iniciar(ctx)
        val estado = WhisperOrtNpuPacote.estado(ctx)
        val rota = WhisperOrtHtpRota.rotaDoPedido()
        val floatDoTurbo = WhisperNpuFloatPacotes.contratoFloat("whisper-large-v3-turbo")
        val recibo = JSONObject()
        recibo.put("pacote_turbo", estado.javaClass.simpleName)
        recibo.put("rota_turbo", rota)
        recibo.put("turbo_tratado_como_float", floatDoTurbo != null)
        recibo.put("outcome", if (floatDoTurbo == null) "OK" else "FALHA")
        registrar("turbo-estado", recibo)
        assertTrue("turbo nao pode entrar na familia float", floatDoTurbo == null)
    }

    /**
     * R129/T03e — portão da TELA: com o pacote do modelo presente, o menu oferece
     * NPU (`READY`) e o hardware efetivo é NPU; sem pacote, `DOWNLOAD` e CPU; a
     * rota híbrida é escolha inválida nos menores. O turbo mantém a regra da R126.
     */
    /**
     * R129/T03f — instalação REAL pela URL pública: o pacote copiado à mão sai do
     * lugar, o instalador baixa o ZIP do modelo, confere transporte, extrai em
     * staging, valida manifesto/conteúdo e promove; no fim a verificação completa
     * do diretório final tem de passar com os SHA-256 pinados.
     */
    @Test
    fun instalarPelaUrl() {
        WhisperOrtHtpRota.iniciar(ctx)
        val destino = requireNotNull(WhisperNpuFloatPacotes.dirDoModelo(ctx, modeloId)) { "modelo sem pacote float" }
        val manual = File(destino.parentFile, "1.manual")
        if (destino.exists()) {
            manual.deleteRecursively()
            assertTrue("nao consegui mover o pacote manual", destino.renameTo(manual))
        }
        WhisperNpuFloatPacotes.esquecer(modeloId)
        val ultimoProgresso = LongArray(1)
        val resultado = WhisperNpuFloatInstalador.instalar(ctx, modeloId) { p ->
            ultimoProgresso[0] = maxOf(ultimoProgresso[0], p.baixados)
        }
        val recibo = JSONObject()
        try {
            assertTrue("instalacao falhou: ${resultado.exceptionOrNull()?.message}", resultado.isSuccess)
            val estado = WhisperNpuFloatPacotes.estado(ctx, modeloId)
            assertTrue("estado final nao ficou Pronto: $estado", estado is WhisperNpuFloatPacotes.Estado.Pronto)
            assertTrue("marcador ausente", File(destino, ".installed").isFile)
            val pinos = sha256Pacote[modelo] ?: error("sem pinos")
            for ((nome, esperado) in pinos) {
                assertEquals("sha pos-instalacao de $nome", esperado, sha(File(destino, nome)))
            }
            recibo.put("arquivos", pinos.keys.toList())
            recibo.put("bytes_baixados", ultimoProgresso[0])
            recibo.put("estado", estado.javaClass.simpleName)
            recibo.put("outcome", "OK")
        } finally {
            manual.deleteRecursively()
        }
        registrar("instalar-$modelo", recibo)
    }

    /**
     * Cancelamento cooperativo: o download para no primeiro pedido de
     * cancelamento e **nada** é promovido para o diretório final.
     */
    @Test
    fun cancelarDownload() {
        val destino = requireNotNull(WhisperNpuFloatPacotes.dirDoModelo(ctx, modeloId)) { "modelo sem pacote float" }
        val manual = File(destino.parentFile, "1.manual")
        if (destino.exists()) {
            manual.deleteRecursively()
            assertTrue("nao consegui mover o pacote manual", destino.renameTo(manual))
        }
        WhisperNpuFloatPacotes.esquecer(modeloId)
        var consultas = 0
        val falha = WhisperNpuFloatInstalador.instalar(
            ctx,
            modeloId,
            cancelado = { consultas++ > 3 },
        ).exceptionOrNull()
        val recibo = JSONObject()
        try {
            assertTrue("esperava Cancelado, veio $falha", falha is WhisperNpuFloatInstalador.Cancelado)
            assertTrue("nada pode ser promovido depois do cancelamento", !destino.exists())
            recibo.put("consultas_cancelamento", consultas)
            recibo.put("destino_criado", destino.exists())
            recibo.put("outcome", "OK")
        } finally {
            destino.deleteRecursively()
            if (manual.exists()) assertTrue("nao consegui restaurar o pacote", manual.renameTo(destino))
            WhisperNpuFloatPacotes.esquecer(modeloId)
        }
        registrar("cancelar-$modelo", recibo)
    }

    @Test
    fun escolhaNaTela() {
        WhisperOrtHtpRota.iniciar(ctx)
        val pronto = WhisperNpuFloatPacotes.prontoRapido(ctx, modeloId)
        assertTrue("pacote float deveria estar presente para esta célula", pronto)
        val ready = WhisperSelectors.choiceParaModelo(modeloId, WhisperSelectors.Hardware.NPU, true, 0, floatPronto = pronto)
        val download = WhisperSelectors.choiceParaModelo(modeloId, WhisperSelectors.Hardware.NPU, true, 0, floatPronto = false)
        val hibrida = WhisperSelectors.choiceParaModelo(modeloId, WhisperSelectors.Hardware.HYBRID, true, 0, floatPronto = pronto)
        val efetivoNpu = WhisperSelectors.effectiveParaModelo(
            WhisperSelectors.Hardware.NPU, true, modeloId, 0, floatPronto = pronto,
        )
        val efetivoSemPacote = WhisperSelectors.effectiveParaModelo(
            WhisperSelectors.Hardware.NPU, true, modeloId, 0, floatPronto = false,
        )
        val turboNpuV3 = WhisperSelectors.choiceParaModelo(
            "whisper-large-v3-turbo", WhisperSelectors.Hardware.NPU, true, 3, floatPronto = false,
        )
        val turboHibridoV2 = WhisperSelectors.choiceParaModelo(
            "whisper-large-v3-turbo", WhisperSelectors.Hardware.HYBRID, true, 2, floatPronto = false,
        )
        val recibo = JSONObject()
        recibo.put("ready", ready.name)
        recibo.put("sem_pacote", download.name)
        recibo.put("hibrida", hibrida.name)
        recibo.put("efetivo_npu", efetivoNpu.name)
        recibo.put("efetivo_sem_pacote", efetivoSemPacote.name)
        recibo.put("turbo_v3_npu", turboNpuV3.name)
        recibo.put("turbo_v2_hibrido", turboHibridoV2.name)
        recibo.put(
            "outcome",
            if (ready == WhisperSelectors.Choice.READY &&
                download == WhisperSelectors.Choice.DOWNLOAD &&
                hibrida == WhisperSelectors.Choice.ROTA_INVALIDA &&
                efetivoNpu == WhisperSelectors.Hardware.NPU &&
                efetivoSemPacote == WhisperSelectors.Hardware.CPU &&
                turboNpuV3 == WhisperSelectors.Choice.READY &&
                turboHibridoV2 == WhisperSelectors.Choice.READY
            ) "OK" else "FALHA",
        )
        registrar("escolha-$modelo", recibo)
    }

    @Test
    fun despachoPorModelo() {
        WhisperOrtHtpRota.iniciar(ctx)
        val estado = WhisperNpuFloatPacotes.estado(ctx, modeloId)
        assertTrue("pacote float nao ficou pronto: $estado", estado is WhisperNpuFloatPacotes.Estado.Pronto)
        val rotaNpu = WhisperOrtRoute.rotaParaModelo(modeloId, WhisperSelectors.Hardware.NPU)
        val rotaCpu = WhisperOrtRoute.rotaParaModelo(modeloId, WhisperSelectors.Hardware.CPU)
        val rotaHibrida = WhisperOrtRoute.rotaParaModelo(modeloId, WhisperSelectors.Hardware.HYBRID)
        val backend = WhisperOrtHtpRota.abrirFloat(modeloId, 4)
        val recibo = JSONObject()
        try {
            val frontend = WhisperOrtFrontend(WhisperOrtMelFilters.slaney80)
            val mel = frontend.logMel(pcmDaJanela())
            val hidden = backend.encode(mel)
            val logits = backend.start(hidden, intArrayOf(50258, 50267, 50359, 50363))
            val passo = backend.step(0)
            recibo.put("rota_npu", rotaNpu)
            recibo.put("rota_cpu", rotaCpu)
            recibo.put("rota_hibrida", rotaHibrida)
            recibo.put("backend_rota", backend.rota)
            recibo.put("mel_detectado", backend.melBinsDetectados)
            recibo.put("logits_start", logits.size)
            recibo.put("logits_passo", passo.size)
            recibo.put("outcome", if (rotaNpu == "htp" && rotaCpu == "cpu" && rotaHibrida == "cpu") "OK" else "FALHA")
        } finally {
            runCatching { backend.close() }
        }
        registrar("despacho-$modelo", recibo)
        assertEquals("htp", rotaNpu)
        assertEquals("cpu", rotaCpu)
        assertEquals("cpu", rotaHibrida)
    }

    @Test
    fun celulaFloatNaNpu() {
        conferirPacote()
        val pacote = PacoteFloat.ler(File(dirPacote, "manifest.json").readText())
        assertEquals("mel do pacote", 80, pacote.melBins)
        val frontend = WhisperOrtFrontend(WhisperOrtMelFilters.slaney80)
        assertEquals("frontend 80 bins", 80, frontend.nMels)
        val mel = frontend.logMel(pcmDaJanela())
        val backend = abrirBackend(pacote)
        val recibo = JSONObject()
        try {
            val t0 = System.nanoTime()
            val hidden = backend.encode(mel)
            recibo.put("hidden_bytes", hidden.size)
            recibo.put("rota", backend.rota)
            recibo.put("mel_detectado", backend.melBinsDetectados)
            recibo.put("cruzar_no_encoder", pacote.cruzadasNoEncoder)
            recibo.put("cruzadas", pacote.cruzadas.size)
            recibo.put("caches_self", pacote.cachesSelf.size)
            // Prompt fixo do pt-BR da R128 (SOT, pt, transcribe, notimestamps).
            val prompt = intArrayOf(50258, 50267, 50359, 50363)
            var logits = backend.start(hidden, prompt)
            var argmax = 0
            for (i in logits.indices) if (logits[i] > logits[argmax]) argmax = i
            recibo.put("primeiro_argmax", argmax)
            recibo.put("logits", logits.size)
            val tokens = StringBuilder()
            val passos = args.getString("r129_passos", "8").toInt()
            var token = argmax
            for (i in 0 until passos) {
                tokens.append(if (i == 0) "$token" else ",$token")
                logits = backend.step(token)
                token = 0
                for (j in logits.indices) if (logits[j] > logits[token]) token = j
            }
            recibo.put("tokens", tokens.toString())
            recibo.put("ns_total", System.nanoTime() - t0)
            recibo.put("metricas", backend.metricas())
            recibo.put("cpu_decoders_carregados", backend.cpuDecodersCarregados())
            recibo.put("voltas_cpu", backend.voltasCpu)
            recibo.put("outcome", "OK")
        } finally {
            runCatching { backend.close() }
        }
        registrar("float-$modelo", recibo)
    }

    /**
     * Limite do cache sem rota `NPU→CPU`: 0..198 rodam; a posição 199 falha com
     * motivo estável (`cache:limite:199`), e nada troca de rota em silêncio.
     */
    @Test
    fun limiteDoCacheSemRotaCpu() {
        if (args.getString("r129_cache", "0") != "1") return
        conferirPacote()
        val pacote = PacoteFloat.ler(File(dirPacote, "manifest.json").readText())
        val frontend = WhisperOrtFrontend(WhisperOrtMelFilters.slaney80)
        val mel = frontend.logMel(pcmDaJanela())
        val backend = abrirBackend(pacote)
        val recibo = JSONObject()
        // O backend conta a posição a partir do começo da janela (prompt incluso).
        val promptLen = 4
        var ultimaOkBackend = -1
        var falha: String? = null
        try {
            val hidden = backend.encode(mel)
            backend.start(hidden, intArrayOf(50258, 50267, 50359, 50363))
            var passo = 0
            while (passo < 205) {
                try {
                    backend.step(50257)
                    ultimaOkBackend = promptLen + passo
                    passo++
                } catch (falhaHtp: Throwable) {
                    falha = "${falhaHtp.javaClass.simpleName}: ${falhaHtp.message}"
                    break
                }
            }
            // 200 = fora do cache: janela NOVA, cache não reusado. Reabre depois do
            // limite com o backend AINDA aberto (antes do finally).
            val reabertura = JSONObject()
            runCatching {
                val hidden2 = backend.encode(mel)
                val l1 = backend.start(hidden2, intArrayOf(50258, 50267, 50359, 50363))
                val l2 = backend.step(50257)
                reabertura.put("logits_start", l1.size)
                reabertura.put("logits_passo", l2.size)
                reabertura.put("ok", l1.size == 51865 && l2.size == 51865)
            }.onFailure { reabertura.put("erro", "${it.javaClass.simpleName}: ${it.message}") }
            recibo.put("reabertura_200", reabertura)
        } finally {
            runCatching { backend.close() }
        }
        val reabertura = recibo.optJSONObject("reabertura_200") ?: JSONObject()
        recibo.put("ultima_posicao_ok", ultimaOkBackend)
        recibo.put("falha", falha ?: "")
        recibo.put("posicao_da_falha", ultimaOkBackend + 1)
        recibo.put("voltas_cpu", backend.voltasCpu)
        recibo.put(
            "outcome",
            if (falha != null && ultimaOkBackend == 198 && falha!!.contains("cache:limite:199") &&
                reabertura.optBoolean("ok", false)
            ) "OK" else "FALHA",
        )
        registrar("cache-$modelo", recibo)
    }
}
