package br.gov.sp.pcsp.launcher

import org.junit.Assert.*
import org.junit.Test

/**
 * O1-R1 B4 (DEF-ORT-006) — RED: cartão mostra o hardware EFETIVO do recibo,
 * nunca "indisponível" por rótulo ORT não reconhecido; multirrota compõe.
 */
class WhisperResumoEfetivoO1R1Test {

    @Test
    fun rotulosOrtEfetivosReconhecidos() {
        assertEquals("CPU", WhisperResumo.hardwareDe("CPU"))
        assertEquals("NPU→CPU", WhisperResumo.hardwareDe("NPU→CPU"))
        assertEquals("NPU (HTP FP16)", WhisperResumo.hardwareDe("NPU FP16"))
        assertEquals("NPU (HTP W8A16)", WhisperResumo.hardwareDe("NPU W8A16"))
        assertEquals("NPU (HTP FP16)", WhisperResumo.hardwareDe("htp"))
        assertEquals("NPU→CPU", WhisperResumo.hardwareDe("htp-cpu"))
        assertEquals("NPU (HTP W8A16)", WhisperResumo.hardwareDe("htp w8a16"))
    }

    @Test
    fun pedidoNuncaViraEfetivo() {
        // "Onnx RT / NPU (pedido)" é pedido, não efetivo: não pode virar NPU.
        val rotulo = WhisperResumo.hardwareDe("Onnx RT / NPU (pedido)")
        assertEquals(WhisperResumo.INDISPONIVEL, rotulo)
    }

    @Test
    fun composicaoMultirrotaSemEsconderFallback() {
        val composto = WhisperResumo.comporHardware(
            rotas = listOf("htp", "cpu"),
            modelo = "whisper-tiny",
            pedido = null,
        )
        assertTrue(composto.contains("CPU"))
        assertTrue(composto.contains("NPU"))
        assertFalse(composto.contains(WhisperResumo.INDISPONIVEL))
    }

    @Test
    fun ausenciaRealDeReciboContinuaIndisponivel() {
        val composto = WhisperResumo.comporHardware(
            rotas = emptyList(),
            modelo = "whisper-base",
            pedido = null,
        )
        assertEquals(WhisperResumo.INDISPONIVEL, composto)
    }

    @Test
    fun rotulosWcppInalterados() {
        assertEquals("GPU (Vulkan)", WhisperResumo.hardwareDe("GPU+Vulkan"))
        assertEquals("GPU (OpenCL)", WhisperResumo.hardwareDe("GPU+OpenCL"))
        assertEquals("CPU (6 threads)", WhisperResumo.hardwareDe("CPU (6 threads)"))
    }
}
