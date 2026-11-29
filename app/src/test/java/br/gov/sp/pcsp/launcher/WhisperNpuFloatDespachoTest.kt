package br.gov.sp.pcsp.launcher

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/**
 * R129/T03c — DESPACHO por modelo, no que é puro.
 *
 * Prova duas coisas que o aparelho confirma no fim (célula `despachoPorModelo`):
 * 1. a família float é só do `tiny`/`base` — `small` e `turbo` seguem W8A16;
 * 2. o cache de sessões usa a fábrica **com a chave** quando ela existe, e a
 *    chave que chega é a do modelo/rota/mel do pedido (é isso que faz o
 *    despacho abrir o pacote do MODELO, e não o do botão).
 */
class WhisperNpuFloatDespachoTest {

    @Test
    fun `familia float e so do tiny e do base`() {
        assertEquals(
            WhisperNpuModelos.TipoPacote.FLOAT_FP16,
            WhisperNpuFloatPacotes.contratoFloat("whisper-tiny")?.tipo,
        )
        assertEquals(
            WhisperNpuModelos.TipoPacote.FLOAT_FP16,
            WhisperNpuFloatPacotes.contratoFloat("whisper-base")?.tipo,
        )
        assertNull("small e W8A16", WhisperNpuFloatPacotes.contratoFloat("whisper-small"))
        assertNull("turbo e W8A16", WhisperNpuFloatPacotes.contratoFloat("whisper-large-v3-turbo"))
        assertNull("modelo desconhecido", WhisperNpuFloatPacotes.contratoFloat("whisper-medium"))
        assertNull("nulo", WhisperNpuFloatPacotes.contratoFloat(null))
    }

    private fun chave(
        modelo: String = "whisper-tiny",
        melBins: Int = 80,
        rota: String = WhisperOrtHtpAdmissao.ROTA_HTP,
        versao: String = "v1",
    ) = WhisperOrtSessionCache.Key(
        engine = "ORT",
        provider = "HTP",
        runtime = "onnxruntime",
        model = modelo,
        revision = versao,
        configHash = "enc,dec,vocab",
        threads = 4,
        packageVersion = versao,
        melBins = melBins,
        rota = rota,
    )

    private fun arquivo(nome: String): File =
        File.createTempFile("ort-despacho-", "-$nome").apply { deleteOnExit() }

    @Test
    fun `cache entrega a chave do modelo a fabrica de despacho`() {
        val vistas = ArrayList<WhisperOrtSessionCache.Key>()
        val porRotaChamado = booleanArrayOf(false)
        val cache = WhisperOrtSessionCache(
            abrirPorRota = { _, _, _, _, _ ->
                porRotaChamado[0] = true
                WhisperOrtFakeBackend(listOf(listOf(1, WhisperOrtPrompt.END_OF_TEXT)))
            },
            abrirPorRotaComChave = { chave, _, _, _, _ ->
                vistas.add(chave)
                WhisperOrtFakeBackend(listOf(listOf(1, WhisperOrtPrompt.END_OF_TEXT)))
            },
            open = { },
        )
        val k = chave()
        cache.acquire(k, k.packageVersion, arquivo("enc"), arquivo("dec"), arquivo("past"))
        assertEquals("uma abertura", 1, vistas.size)
        assertEquals("whisper-tiny", vistas[0].model)
        assertEquals(80, vistas[0].melBins)
        assertEquals(WhisperOrtHtpAdmissao.ROTA_HTP, vistas[0].rota)
        assertTrue("a fabrica antiga nao pode ser chamada quando a com chave existe", !porRotaChamado[0])
    }

    @Test
    fun `sem a fabrica com chave o caminho anterior continua valendo`() {
        var rotaVista: String? = null
        val cache = WhisperOrtSessionCache(
            abrirPorRota = { rota, _, _, _, _ ->
                rotaVista = rota
                WhisperOrtFakeBackend(listOf(listOf(1, WhisperOrtPrompt.END_OF_TEXT)))
            },
            open = { },
        )
        val k = chave(rota = WhisperOrtHtpAdmissao.ROTA_CPU)
        cache.acquire(k, k.packageVersion, arquivo("enc"), arquivo("dec"), arquivo("past"))
        assertEquals(WhisperOrtHtpAdmissao.ROTA_CPU, rotaVista)
    }
}
