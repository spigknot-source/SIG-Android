package br.gov.sp.pcsp.launcher

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * O1-R5 — RED/GREEN de `DEF-WCPP-016`: o terminal depois de reparo falho não
 * pode inserir texto no prefixo `COMMITTED`.
 *
 * Causa provada na captura do aparelho (O1-R5 L1, `small` CPU, `Whisper.cpp`,
 * mesma fala da K5): a janela 2 retém `ao Pau` DUAS vezes e a janela 3 retém
 * `em` DUAS vezes — os MESMOS objetos-palavra em duas regiões (`holdRegion`
 * da classificação + `holdRegion` do prefixo). No `finalize()`, o primeiro
 * dreno move as palavras para o FIM (correto) e o segundo encontra as mesmas
 * palavras já `COMMITTED` (`pending` vazio → retorno 0) mas ainda marca a
 * região como `REJECTED_COMMITTED`, deixando o texto TAMBÉM no meio da
 * `timeline`: o prefixo `[0, committed_end)` muda (posição 67, ` ao Pau`).
 *
 * Este teste usa a sequência EXATA de janelas da sessão do aparelho (textos,
 * `unique`, contexto e segmentos), sem áudio real. O PCM é sintético com o
 * tamanho exato da janela (só o tamanho importa para o anexo da região).
 *
 * Contrato GREEN (O1-R3 §5.6 intacto):
 * - nada some (vale o R8B-5): o pendente vai para o FIM, nunca descartado;
 * - nada entra no meio do confirmado (vale o `DEF-WCPP-011`);
 * - o texto pendente de região que não pode ir para o lugar fecha TIPADO
 *   (`REPAIR_COMMITTED_PROTECTED`), sem duplicar ocorrência.
 */
class LiveTextCommitterO1R5Test {

    private fun pcm(samples: Long): ByteArray {
        val out = ByteArray((samples * 2).toInt())
        for (i in 0 until samples.toInt()) {
            val v = ((i * 37) % 3001) - 1500
            out[i * 2] = (v and 0xFF).toByte()
            out[i * 2 + 1] = ((v shr 8) and 0xFF).toByte()
        }
        return out
    }

    private fun seg(texto: String, t0: Long, t1: Long) = LiveSegmentTime(texto, t0, t1)

    /**
     * As 4 janelas da L1 (`small` CPU, F-PAR-A em laço): mesmos textos,
     * intervalos, contexto e segmentos da sessão do aparelho.
     */
    private fun janelasK5(c: LiveTextCommitter) {
        c.onWindow(
            0, "protocolo bravo 3 em Andaluc", 0L, 32000L, 0, null,
            listOf(seg("protocolo bravo 3 em Andaluc", 0L, 2000L)),
            7L, pcm(32000L),
        )
        c.onWindow(
            1, "protocolo bravo 3 em andamento.  Vistoria concluída no Galpau Norte",
            32000L, 107520L, 32000, null,
            listOf(
                seg("protocolo bravo 3 em andamento.", 0L, 3920L),
                seg("Vistoria concluída no Galpau Norte", 3920L, 6480L),
            ),
            7L, pcm(107520L),
        )
        c.onWindow(
            2, "ao Pau Norte.  Nenhuma irregularidade encontrada pelos fiscais protocolo bravo trisem andamento.",
            119680L, 231040L, 32000, null,
            listOf(
                seg("ao Pau Norte.", 0L, 2280L),
                seg("Nenhuma irregularidade encontrada pelos fiscais protocolo bravo trisem andamento.", 2280L, 8760L),
            ),
            7L, pcm(143360L),
        )
        c.onWindow(
            3, "em andamento.  Vistoria concluída no Galpau Norte",
            244480L, 297600L, 32000, null,
            listOf(
                seg("em andamento.", 0L, 2240L),
                seg("Vistoria concluída no Galpau Norte", 2240L, 4800L),
            ),
            7L, pcm(85120L),
        )
    }

    @Test
    fun `o1r5 reparo recusado e finalize nao reinsere no prefixo committed`() {
        val c = LiveTextCommitter()
        janelasK5(c)
        assertTrue(
            "cenário precisa de regiões retidas (era ${c.pendingRepairCount()})",
            c.pendingRepairCount() >= 2,
        )
        // Reparos como no aparelho: pedidos, recusados atrás do confirmado
        // (nada adotado), regiões seguem retidas até o terminal.
        var pedidos = 0
        while (true) {
            val req = c.takeRepairRequest() ?: break
            pedidos++
            val adotado = c.completeRepair(req.regionId, "lixo do reparo", null)
            assertFalse(
                "reparo atrás do confirmado tem de ser recusado (região ${req.regionId})",
                adotado,
            )
        }
        assertTrue("cenário precisa de reparos pedidos (era $pedidos)", pedidos > 0)

        val committedAntes = c.displayParts().committed
        assertTrue("cenário precisa de prefixo confirmado ('$committedAntes')", committedAntes.isNotBlank())
        c.finalize()
        val depois = c.displayParts()
        assertTrue(
            "o terminal não pode reescrever o prefixo COMMITTED: " +
                "antes='$committedAntes' depois='${depois.committed}'",
            depois.committed.startsWith(committedAntes),
        )
        // R8B-5: nada some — o pendente ("Pau" só existe nas regiões retidas)
        // continua no texto, fora do meio do confirmado.
        assertTrue(
            "texto retido não pode sumir no terminal: '${c.displayText()}'",
            c.displayText().contains("Pau"),
        )
        assertEquals(
            "região atrás do confirmado fecha TIPADA sem reescrever",
            0, c.regionOutcome().promotedUnconfirmed,
        )
    }

    @Test
    fun `o1r5 mesma palavra retida uma vez por objeto`() {
        // A mesma ocorrência não pode virar duas regiões: a segunda retenção
        // dos mesmos objetos-palavra é no-op (uma dona por palavra).
        val c = LiveTextCommitter()
        janelasK5(c)
        val antes = c.heldWordCount()
        c.finalize()
        // Cada palavra retida aparece UMA vez no texto final (sem duplicata
        // no meio + no fim): "Pau" ocorre uma única vez.
        val ocorrencias = c.displayText().split("Pau").size - 1
        assertEquals(
            "palavra retida duplicada no texto final ('${c.displayText()}', retidas=$antes)",
            1, ocorrencias,
        )
    }
}
