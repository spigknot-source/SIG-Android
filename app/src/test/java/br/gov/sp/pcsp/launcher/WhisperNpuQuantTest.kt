package br.gov.sp.pcsp.launcher

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.abs

/**
 * R130/T03 — (des)quantização pelos encodings do manifesto, em JVM.
 *
 * A regra que a R127 pagou para aprender: `UFIXED_POINT_8` é **unsigned** e o
 * `small` publica offset **−128** no cache e nas K/V cruzadas. Ler como int8
 * daria só valores negativos. O teste cobre as duas faixas, os DOIS sinais do
 * offset (contrato do produto x publicado no contexto) e a máscara de 16 bits
 * com offset −65535.
 */
class WhisperNpuQuantTest {

    private val cache8 = NpuTensor(
        nome = "k_cache_self_0_out",
        dtype = "QNN_DATATYPE_UFIXED_POINT_8",
        forma = longArrayOf(12, 1, 64, 199),
        escala = 0.06397456675767899,
        offset = -128,
    )

    @Test
    fun `offset publicado -128 devolve a faixa unsigned`() {
        assertEquals(0..255, WhisperNpuQuant.faixa(cache8.dtype))
        assertTrue(WhisperNpuQuant.unsigned(cache8.dtype))

        // valor 0 -> código round(0 / escala - (-128)) = 128
        assertEquals(128, WhisperNpuQuant.codigo(0f, 0.06397456675767899, -128, cache8.dtype))
        // código 0 -> valor (0 + -128) * escala (negativo: a faixa começa abaixo de zero)
        assertEquals((-128 * 0.06397456675767899).toFloat(), WhisperNpuQuant.valor(0, 0.06397456675767899, -128))
        // código 255 é o topo da faixa
        assertEquals(255, WhisperNpuQuant.codigo(1000f, 0.06397456675767899, -128, cache8.dtype))
    }

    @Test
    fun `hesse meio passo vai e volta no u8 e no u16`() {
        val u8 = WhisperNpuQuant.quantizar(floatArrayOf(0f, 1.5f, -2.5f), 0.05, -128, "QNN_DATATYPE_UFIXED_POINT_8")
        val volta8 = WhisperNpuQuant.desquantizar(u8, 0.05, -128, "QNN_DATATYPE_UFIXED_POINT_8")
        assertEquals(3, volta8.size)
        for (i in volta8.indices) assertTrue("u8[$i]=${volta8[i]}", abs(volta8[i] - floatArrayOf(0f, 1.5f, -2.5f)[i]) <= 0.05f + 1e-6f)

        // A máscara u16 só carrega dois valores (0 = livre, -100 = vazio); é o
        // encoding real do export, com faixa cheia 0..65535.
        val u16 = WhisperNpuQuant.quantizar(
            floatArrayOf(0f, -100f), 0.0015259021893143654, -65535, "QNN_DATATYPE_UFIXED_POINT_16",
        )
        val volta16 = WhisperNpuQuant.desquantizar(u16, 0.0015259021893143654, -65535, "QNN_DATATYPE_UFIXED_POINT_16")
        assertEquals(0f, volta16[0], 1e-3f)
        assertTrue("vazio satura no piso da faixa", volta16[1] < -50f)
    }

    @Test
    fun `os dois sinais do offset descrevem a mesma conta`() {
        val escala = 3.499292361084372e-04
        // Contexto publica -31745; o produto guarda OFFSET_OCULTO = +31745 com
        // `codigo = round(x/escala) + offset`. As duas formas dão o MESMO código,
        // e `valor = (codigo + offset_publicado) * escala` volta ao mesmo float.
        val publicado = WhisperNpuQuant.codigo(3f, escala, -31745, "QNN_DATATYPE_UFIXED_POINT_16")
        val produto = (kotlin.math.round(3f / escala) + 31745).toInt()
        assertEquals(produto, publicado)
        assertEquals(3f, WhisperNpuQuant.valor(publicado, escala, -31745), 1e-3f)
        assertEquals(3f, ((produto - 31745) * escala).toFloat(), 1e-3f)
    }

    @Test
    fun `mascara de 16 bits usa offset -65535 e libera da direita`() {
        val escala = 0.0015259021893143654
        val tipo = "QNN_DATATYPE_UFIXED_POINT_16"
        val livre = WhisperNpuQuant.codigo(0f, escala, -65535, tipo)
        val vazio = WhisperNpuQuant.codigo(-100f, escala, -65535, tipo)

        assertEquals(65535, livre)
        assertEquals("vazio satura no piso", 0, vazio)
        assertTrue(livre > vazio)

        // A regra do índice da máscara alinhada à direita (R113/R127).
        val posicoes = 200
        assertEquals(199, indiceMascara(0, posicoes))
        assertEquals(0, indiceMascara(199, posicoes))
    }

    @Test
    fun `dtype sem faixa conhecida falha em vez de adivinhar`() {
        var falhou = false
        runCatching { WhisperNpuQuant.faixa("QNN_DATATYPE_FLOAT_16") }.onFailure { falhou = true }
        assertTrue(falhou)
        assertFalse(WhisperNpuQuant.inteiro("QNN_DATATYPE_UFIXED_POINT_8"))
    }

    private fun indiceMascara(posicao: Int, tamanho: Int): Int = tamanho - 1 - posicao
}
