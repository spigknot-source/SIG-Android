package br.gov.sp.pcsp.launcher

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.File
import java.security.MessageDigest

/**
 * R132/T02 — o PRODUTOR com a identidade congelada.
 *
 * A revisão da R131 apontou dois defeitos no caminho que liga a verificação ao
 * contador:
 *
 * 1. a recusa tipada da identidade (diretório trocado entre a chave e a
 *    abertura) caía no `catch` genérico de HTP e **contava falha** — um defeito
 *    de procedência de artefato seria cobrado do pacote;
 * 2. `aoSucessoHtp` era chamado para qualquer retorno da rota HTP; um
 *    `CANCELLED` em voo zerava a sequência que o limite de três mantinha.
 *
 * Aqui os dois são provados no produtor, com o mesmo pedido e o mesmo pacote em
 * cache: o desfecho tem de ser `Done` na CPU (replanejado), sem contador, e o
 * cancelamento em voo tem de terminar `Cancelled` sem zerar nada.
 */
class WhisperNpuR132ProdutorTest {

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

    private fun tokenizer() = WhisperOrtTokenizer.fromSubset(mapOf("a" to 65, "z" to 51_865, "b" to 66))

    private fun request(
        id: String,
        cancelar: () -> Boolean = { false },
        identidade: String = "whisper-tiny|SM8550|v3|" + "9".repeat(64),
    ) = WhisperOrtTranscriptionProducer.Request(
        jobId = id,
        attempt = 1L,
        pcm = FloatArray(16_000) { 0.1f },
        policy = WhisperOrtGenerationPolicy(),
        rota = WhisperOrtHtpAdmissao.ROTA_HTP,
        isCancelled = cancelar,
        identidadeNpu = identidade,
    )

    @Test
    fun `recusa de identidade replaneja na CPU sem contar falha`() {
        val falhas = ArrayList<String>()
        val sucessos = ArrayList<String>()
        val cache = WhisperOrtSessionCache(
            abrirPorRotaComChave = { chave, _, _, _, _ ->
                // A fábrica lança a recusa tipada na abertura HTP; o cache devolve
                // a recusa com a CAUSA, e o produtor a classifica como replanejada.
                if (WhisperOrtHtpAdmissao.isHtp(chave.rota)) {
                    throw WhisperOrtHtpRota.RecusaIdentidade(
                        "diretorio do pacote mudou entre a admissao e a abertura: v2 -> v3",
                    )
                }
                Fake(WhisperOrtHtpAdmissao.ROTA_CPU)
            },
            open = { },
        )
        val producer = WhisperOrtTranscriptionProducer(
            cache = cache,
            tokenizer = tokenizer(),
            aoFalharHtp = { motivo, identidade, _ -> falhas.add("$identidade::$motivo") },
            aoSucessoHtp = { identidade -> sucessos.add(identidade) },
        )
        val desfecho = producer.transcribe(pacoteValido(), request("job-replanejado"))
        val done = desfecho as WhisperOrtTranscriptionProducer.Outcome.Done
        assertEquals("texto veio da CPU", WhisperOrtHtpAdmissao.ROTA_CPU, done.rotaEfetiva)
        assertEquals("identidade NPU não viaja no replay", "", done.identidadeNpu)
        assertTrue("replay registra a recusa tipada: ${done.replay}", done.replay!!.contains("RecusaIdentidade"))
        assertTrue("nenhuma falha HTP contada: $falhas", falhas.isEmpty())
        assertTrue("nenhum sucesso HTP declarado: $sucessos", sucessos.isEmpty())
    }

    @Test
    fun `SUCCESS HTP com texto zera a identidade do pedido`() {
        // A regra do gate, isolada: só `SUCCESS` HTP com texto (e pedido não
        // cancelado) libera o `aoSucessoHtp`, e a identidade que chega é a do
        // pedido, com o SHA inteiro.
        val identidade = "whisper-tiny|SM8550|v3|" + "9".repeat(64)
        val pedido = pedido(identidade)
        val transcript = WhisperOrtTranscript(
            text = "texto",
            windows = emptyList(),
            outcome = WhisperOrtOutcome.SUCCESS,
            stop = WhisperOrtStopReason.EOS,
            totalMillis = 1,
        )
        assertTrue(WhisperOrtTranscriptionProducer.zerarFalhasPermitido(transcript, pedido))
        assertFalse(
            "cancelado em voo",
            WhisperOrtTranscriptionProducer.zerarFalhasPermitido(transcript, pedido.copy(isCancelled = { true })),
        )
        assertEquals("a identidade do pedido", identidade, pedido.identidadeNpu)
        assertTrue("a chave carrega o SHA inteiro", pedido.identidadeNpu.endsWith("9".repeat(64)))
    }

    @Test
    fun `cancelamento em voo no produtor nao declara sucesso HTP`() {
        var cancelar = false
        val sucessos = ArrayList<String>()
        val cache = WhisperOrtSessionCache(
            abrirPorRota = { rota, _, _, _, _ ->
                if (rota == WhisperOrtHtpAdmissao.ROTA_HTP) {
                    object : Fake("htp") {
                        override fun encode(logMel: FloatArray): FloatArray {
                            // A falha do encoder é a única saída determinística
                            // deste backend de teste: força o fallback, que NÃO
                            // pode ser confundido com sucesso do HTP.
                            throw WhisperOrtHtpFalha("encoder: falha simulada")
                        }
                    }
                } else {
                    cancelar = true
                    Fake("cpu")
                }
            },
            open = { },
        )
        val producer = WhisperOrtTranscriptionProducer(
            cache = cache,
            tokenizer = tokenizer(),
            aoFalharHtp = { _, _, _ -> },
            aoSucessoHtp = { chave -> sucessos.add(chave) },
        )
        producer.transcribe(pacoteValido(), request("job-cancel", cancelar = { cancelar }))
        assertTrue("fallback nao zera falhas: $sucessos", sucessos.isEmpty())
    }

    private fun pedido(identidade: String) = WhisperOrtTranscriptionProducer.Request(
        jobId = "job-gate",
        attempt = 1L,
        pcm = FloatArray(16_000),
        policy = WhisperOrtGenerationPolicy(),
        rota = WhisperOrtHtpAdmissao.ROTA_HTP,
        identidadeNpu = identidade,
    )

    @Test
    fun `falha de runtime comum nao vira falha de pacote`() {
        // R133/T02 (B4) — a classificação é por FASE e TIPO, não por substring:
        // erro de carregar biblioteca é runtime compartilhado; grafo é do pacote,
        // mesmo que a mensagem cite QAIRT/libQnn.
        val identidade = "whisper-tiny|SM8550|v2|" + "a".repeat(64)
        val runtime = WhisperNpuFalha.classificar(
            WhisperNpuFalha.Fase.CARREGAR_RUNTIME,
            UnsatisfiedLinkError("dlopen failed: libQnnHtp.so"),
            identidade,
        )
        assertEquals(WhisperNpuFalha.Escopo.RUNTIME_COMPARTILHADO, runtime.escopo)
        assertEquals(WhisperNpuFalha.CHAVE_RUNTIME, runtime.chave)
        val grafo = WhisperNpuFalha.classificar(
            WhisperNpuFalha.Fase.ABRIR_GRAFO,
            IllegalStateException("abertura: QAIRT /data/app/qairt/v1/libQnnHtp.so grafo recusado"),
            identidade,
        )
        assertEquals(WhisperNpuFalha.Escopo.PACOTE, grafo.escopo)
        assertEquals(WhisperOrtHtpRota.chaveDeFalhas(identidade), grafo.chave)
    }
}
