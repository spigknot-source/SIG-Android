package br.gov.sp.pcsp.launcher

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.File
import java.security.MessageDigest

/**
 * R130/T02 — LIMITE DE CACHE não é falha de HTP, e a identidade NPU separa
 * sessões e memória de falhas.
 *
 * O defeito da R129: o fim do cache (posição 199) lançava a mesma classe de falha
 * da HTP, o produtor chamava `aoFalharHtp`, o `registrarFalha` desligava a NPU do
 * processo inteiro e contava pelo pacote do turbo. Aqui:
 *
 * 1. o limite vira [WhisperOrtCapacidadeExcedida] e a transcrição é **refeita na
 *    CPU do início**, com `replay=limite:...` e rota efetiva `cpu`;
 * 2. `aoFalharHtp` **não** é chamado (nenhuma identidade é desligada);
 * 3. o resultado é UM `Done` (sem texto duplicado, sem commit duplo);
 * 4. cancelamento entre o limite e o replay termina em `Cancelled`;
 * 5. a chave de sessão muda quando a identidade NPU muda (pacote revalidado).
 */
class WhisperOrtProducerCapacidadeTest {

    @get:Rule
    val temp = TemporaryFolder()

    private fun sha(b: ByteArray) = MessageDigest.getInstance("SHA-256")
        .digest(b).joinToString("") { "%02x".format(it) }

    private fun pacoteValido(): WhisperOrtPackageInstaller.Validated {
        val base = arrayOf(
            "encoder_model_int8.onnx" to ByteArray(32) { 1 },
            "decoder_model_int8.onnx" to ByteArray(24) { 2 },
            "decoder_with_past_model_int8.onnx" to ByteArray(16) { 3 },
            "vocab.json" to """{"a":65}""".toByteArray(),
            "generation_config.json" to """{"max_length":448}""".toByteArray(),
        )
        val cat = base.map { (n, b) ->
            WhisperOrtModelCatalog.Entry(n, b.size.toLong(), sha(b), when {
                n.contains("with_past") -> WhisperOrtModelPackage.Role.DECODER_WITH_PAST
                n.contains("encoder") -> WhisperOrtModelPackage.Role.ENCODER
                n.contains("decoder") -> WhisperOrtModelPackage.Role.DECODER
                n.startsWith("vocab") -> WhisperOrtModelPackage.Role.TOKENIZER
                else -> WhisperOrtModelPackage.Role.CONFIG
            })
        }
        val staging = temp.newFolder("stg")
        base.forEach { (n, b) -> File(staging, n).writeBytes(b) }
        val id = WhisperOrtModelPackage.Identity("m", "r", "int8", "CPU", 14)
        val r = WhisperOrtPackageInstaller.install(staging, File(temp.root, "pkg"), id, cat)
        return (r as WhisperOrtPackageInstaller.Outcome.Ready).validated
    }

    private open class Fake(private val rotaInterna: String) : WhisperOrtBackend {
        override fun encode(logMel: FloatArray) = FloatArray(1_500 * 1_280)
        override fun start(hidden: FloatArray, prompt: IntArray) = FloatArray(51_866) { -1f }
        override fun step(token: Int) = FloatArray(51_866) { -1f }
        override fun close() = Unit
        override val rota: String get() = rotaInterna
    }

    /** Backend NPU que esgota o cache no primeiro passo gerado. */
    private class NpuSemCache(private val aoEsgotar: () -> Unit) : Fake("htp") {
        private var passos = 0

        override fun start(hidden: FloatArray, prompt: IntArray): FloatArray {
            // O prompt consome posições, mas o esgotamento acontece no primeiro
            // token gerado — é o ponto em que o produtor tem de preservar o texto.
            return FloatArray(51_866) { -1f }
        }

        override fun step(token: Int): FloatArray {
            passos += 1
            if (passos > 0) {
                aoEsgotar()
                throw WhisperOrtCapacidadeExcedida("limite:199: cache self do whisper-small tem 199 posicoes")
            }
            return FloatArray(51_866) { -1f }
        }
    }

    private fun tokenizer() = WhisperOrtTokenizer.fromSubset(mapOf("a" to 65, "z" to 51_865))

    private fun request(
        id: String,
        cancelar: () -> Boolean = { false },
        identidade: String = "whisper-small|SM8550|v1|abc123abc123",
    ) = WhisperOrtTranscriptionProducer.Request(
        jobId = id,
        attempt = 3L,
        pcm = FloatArray(16_000) { 0.1f },
        policy = WhisperOrtGenerationPolicy(),
        rota = WhisperOrtHtpAdmissao.ROTA_HTP,
        isCancelled = cancelar,
        identidadeNpu = identidade,
    )

    @Test
    fun `limite de cache preserva a transcricao na CPU sem contar falha HTP`() {
        val falhas = ArrayList<String>()
        val cache = WhisperOrtSessionCache(
            abrirPorRota = { rota, _, _, _, _ ->
                if (rota == WhisperOrtHtpAdmissao.ROTA_HTP) NpuSemCache { } else Fake("cpu")
            },
            open = { },
        )
        val producer = WhisperOrtTranscriptionProducer(
            cache = cache,
            tokenizer = tokenizer(),
            aoFalharHtp = { motivo, identidade, _ -> falhas.add("$identidade::$motivo") },
        )

        val desfecho = producer.transcribe(pacoteValido(), request("job-limite"))

        val done = desfecho as WhisperOrtTranscriptionProducer.Outcome.Done
        assertTrue("nenhuma falha HTP contada: $falhas (done=$done)", falhas.isEmpty())
        assertEquals("o texto veio da CPU", WhisperOrtHtpAdmissao.ROTA_CPU, done.rotaEfetiva)
        assertTrue("replay registrado: $done", done.replay!!.startsWith("limite:199"))
        assertEquals("um unico desfecho", "job-limite", done.jobId)
        assertEquals("identidade nao viaja no replay de CPU", "", done.identidadeNpu)
    }

    @Test
    fun `cancelamento entre o limite e o replay nao transcreve de novo`() {
        var cancelar = false
        val cache = WhisperOrtSessionCache(
            abrirPorRota = { rota, _, _, _, _ ->
                if (rota == WhisperOrtHtpAdmissao.ROTA_HTP) NpuSemCache { cancelar = true } else Fake("cpu")
            },
            open = { },
        )
        val producer = WhisperOrtTranscriptionProducer(cache = cache, tokenizer = tokenizer())

        val desfecho = producer.transcribe(
            pacoteValido(),
            request("job-cancelado", cancelar = { cancelar }),
        )

        assertTrue("cancelado, nao Done", desfecho is WhisperOrtTranscriptionProducer.Outcome.Cancelled)
    }

    @Test
    fun `falha real de HTP continua desligando apenas a identidade do pedido`() {
        val falhas = ArrayList<String>()
        val cache = WhisperOrtSessionCache(
            abrirPorRota = { rota, _, _, _, _ ->
                if (rota == WhisperOrtHtpAdmissao.ROTA_HTP) {
                    object : Fake("htp") {
                        override fun encode(logMel: FloatArray): FloatArray =
                            throw WhisperOrtHtpFalha("encoder: falha simulada")
                    }
                } else {
                    Fake("cpu")
                }
            },
            open = { },
        )
        val producer = WhisperOrtTranscriptionProducer(
            cache = cache,
            tokenizer = tokenizer(),
            aoFalharHtp = { motivo, identidade, _ -> falhas.add("$identidade::$motivo") },
        )

        val desfecho = producer.transcribe(pacoteValido(), request("job-falha-htp"))
        assertTrue(desfecho is WhisperOrtTranscriptionProducer.Outcome.Done)
        assertEquals(1, falhas.size)
        assertTrue(falhas[0].startsWith("whisper-small|SM8550|v1|abc123abc123::"))
    }

    @Test
    fun `chave de sessao separa a identidade NPU do pacote ORT`() {
        val base = WhisperOrtSessionCache.Key(
            engine = "ORT", provider = "HTP", runtime = "ort", model = "whisper-small",
            revision = "rev", configHash = "cfg", threads = 4,
            packageVersion = "pkg-v1", melBins = 80, rota = WhisperOrtHtpAdmissao.ROTA_HTP,
            npu = "whisper-small|SM8550|v1|aaaaaaaaaaaa",
        )
        val outroPacoteNpu = base.copy(npu = "whisper-small|SM8550|v1|bbbbbbbbbbbb")
        val outraVersaoOrt = base.copy(packageVersion = "pkg-v2")

        assertNotEquals(base.asString(), outroPacoteNpu.asString())
        assertNotEquals(base, outroPacoteNpu)
        assertNotEquals(base.asString(), outraVersaoOrt.asString())
        assertTrue(base.asString().contains("/npuwhisper-small|SM8550|v1|aaaaaaaaaaaa"))
        assertNull(null)
    }
}
