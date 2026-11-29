package br.gov.sp.pcsp.launcher

import org.junit.Assert.assertEquals
import org.junit.Test

/**
 * O1-R1 B4-fix (prova de aparelho G1-r3) — composição multirrota no cartão.
 *
 * Achado no aparelho: chunks `htp` + 1 replay `cpu` (limite:199) compõem
 * "CPU+NPU (HTP FP16)", que o `hardwareDe` devolvia como `indisponível`.
 * O fallback ficava escondido — exatamente o que a B4 proíbe.
 */
class WhisperResumoComposicaoO1R1Test {

    @Test
    fun composicaoMultirrotaPreservaFallback() {
        assertEquals(
            "CPU+NPU (HTP FP16)",
            WhisperResumo.hardwareDe("CPU+NPU (HTP FP16)"),
        )
    }

    @Test
    fun composicaoViaComporeHardware() {
        // O1-R3/B3.2 — a composição passou a ordenar pela rota DOMINANTE com a
        // contagem de trechos (antes: união alfabética sem contagem). O fallback
        // continua visível: `htp` (2 trechos) domina e `cpu` (1) aparece.
        assertEquals(
            "NPU (HTP FP16) · 2 trechos + CPU · 1 trecho",
            WhisperResumo.comporHardware(listOf("htp", "cpu", "htp"), "whisper-tiny", null),
        )
    }

    @Test
    fun parteDesconhecidaContaminaoTodo() {
        assertEquals(
            WhisperResumo.INDISPONIVEL,
            WhisperResumo.hardwareDe("CPU+xyzzy"),
        )
    }

    @Test
    fun complementoDePedidoMostraEfetivo() {
        assertEquals(
            "NPU (HTP FP16)",
            WhisperResumo.hardwareDe("NPU (HTP FP16) (pedido NPU)"),
        )
    }

    @Test
    fun pedidoPuroContinuaIndisponivel() {
        assertEquals(
            WhisperResumo.INDISPONIVEL,
            WhisperResumo.hardwareDe("Onnx RT / NPU (pedido)"),
        )
    }
}
