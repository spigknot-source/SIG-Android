package br.gov.sp.pcsp.launcher

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * O1-R3 — RED/GREEN de `DEF-WCPP-011` (B2): o reparo da região retida e o
 * dreno final NUNCA reescrevem o texto já `COMMITTED`.
 *
 * Observável no aparelho (T04 47/95; T10-R2 `v-tiny-vk-c5`
 * `committed_reescritas=3`): o prefixo que o render promete como confirmado
 * (`DisplayParts.committed`, o mesmo corte do `committed_end` medido nas
 * amostras do S10) muda depois do reparo/dreno. Este teste reproduz a
 * reescrita com uma sequência de janelas SINTÉTICA, sem áudio real:
 *
 *  - janela 0 retém a hipótese (segmento começando no contexto — a mesma
 *    geometria do `LiveTextContractR9DTest`);
 *  - janela 1 anexa texto novo, que passa a ser o prefixo CONFIRMADO;
 *  - o reparo da região da janela 0 chega DEPOIS e a inserção dela na frente
 *    troca o prefixo (hoje aceito; o contrato exige rejeição/recorte).
 *
 * Contrato GREEN: reparo que alcance texto já `COMMITTED` é REJEITADO tipado;
 * a cadeia `COMMITTED` só cresce por sufixo durante o job; o dreno final não
 * altera o prefixo confirmado; edição de região ABERTA (cauda) continua
 * aplicada.
 */
class LiveTextCommitterO1R3Test {

    private fun pcm(samples: Int): ByteArray {
        val out = ByteArray(samples * 2)
        for (i in 0 until samples) {
            val v = ((i * 37) % 3001) - 1500
            out[i * 2] = (v and 0xFF).toByte()
            out[i * 2 + 1] = ((v shr 8) and 0xFF).toByte()
        }
        return out
    }

    /** Janela com segmento que TOCA o contexto: a hipótese fica RETIDA. */
    private fun janelaQueRetem(c: LiveTextCommitter, idx: Int, texto: String) {
        val us = 8_640L
        val ue = 34_560L
        val ctx = 8_640
        val winLen = (ue - us) + ctx
        c.onWindow(
            idx, texto, us, ue, ctx, null,
            listOf(LiveSegmentTime(texto, 0L, 2_160L)), 1L, pcm(winLen.toInt()),
        )
    }

    /** Janela seguinte, anexada (sem contexto): vira o prefixo CONFIRMADO. */
    private fun janelaQueAnexa(c: LiveTextCommitter, idx: Int, texto: String) {
        val us = 34_560L
        val ue = 120_000L
        c.onWindow(idx, texto, us, ue, 0, null, null, 1L, pcm((ue - us).toInt()))
    }

    /**
     * Cenário base: região retida na janela 0 + texto confirmado da janela 1.
     * Devolve o committer e o id da região retida.
     */
    private fun cenarioRegiaoAtrasDoConfirmado(): Pair<LiveTextCommitter, Long> {
        val c = LiveTextCommitter()
        janelaQueRetem(c, 0, "Confirmado agora")
        janelaQueAnexa(c, 1, "segunda parte do texto")
        assertTrue("cenário precisa ter região retida", c.pendingRepairCount() == 1)
        val req = c.takeRepairRequest()
        assertNotNull("cenário precisa da região com áudio preservado", req)
        return c to req!!.regionId
    }

    @Test
    fun `b2 reparo que alcanca o prefixo confirmado e rejeitado`() {
        val (c, regiao) = cenarioRegiaoAtrasDoConfirmado()
        val confirmadoAntes = c.displayParts().committed
        assertTrue(
            "cenário precisa de prefixo confirmado não vazio (era '$confirmadoAntes')",
            confirmadoAntes.isNotBlank(),
        )
        val aplicado = c.completeRepair(regiao, "Confirmado agora", null)
        assertFalse("reparo atrás do confirmado NÃO pode ser adotado", aplicado)
        assertEquals(
            "prefixo confirmado trocou de conteúdo",
            confirmadoAntes,
            c.displayParts().committed,
        )
        assertFalse(
            "texto do reparo não pode surgir na frente do confirmado: '${c.displayText()}'",
            c.displayText().startsWith("Confirmado"),
        )
    }

    @Test
    fun `b2 dreno final nao altera o prefixo confirmado`() {
        val (c, _) = cenarioRegiaoAtrasDoConfirmado()
        val confirmadoAntes = c.displayParts().committed
        c.finalize()
        val depois = c.displayParts().committed
        assertTrue(
            "prefixo confirmado deixou de ser prefixo (antes='$confirmadoAntes' depois='$depois')",
            depois.startsWith(confirmadoAntes),
        )
        assertFalse(
            "dreno final não pode inserir a hipótese retida na frente: '${c.displayText()}'",
            c.displayText().startsWith("Confirmado"),
        )
    }

    @Test
    fun `b2 reparo da regiao aberta continua aplicado`() {
        // Região retida é a ÚLTIMA da timeline (nenhum texto confirmado depois):
        // é a região ABERTA — o reparo continua valendo.
        val c = LiveTextCommitter()
        janelaQueRetem(c, 0, "Confirmado agora")
        val req = c.takeRepairRequest()
        assertNotNull(req)
        val confirmadoAntes = c.displayParts().committed
        val aplicado = c.completeRepair(req!!.regionId, "Confirmado agora", null)
        assertTrue("reparo da região aberta tem de ser aplicado", aplicado)
        c.finalize()
        assertTrue(
            "texto da região aberta tem de entrar no display",
            c.displayText().contains("Confirmado"),
        )
        assertEquals(
            "região aberta não tinha prefixo confirmado a proteger",
            "",
            confirmadoAntes,
        )
        assertEquals(1, c.regionOutcome().resolvedByRepair)
    }

    @Test
    fun `b2 confirmado antigo permanece intacto apos o reparo rejeitado`() {
        val (c, regiao) = cenarioRegiaoAtrasDoConfirmado()
        val confirmadoAntes = c.committedText()
        assertTrue(confirmadoAntes.isNotBlank())
        c.completeRepair(regiao, "Confirmado agora", null)
        c.finalize()
        assertEquals(
            "cadeia COMMITTED não pode perder o que já estava confirmado",
            confirmadoAntes,
            c.committedText().split(" ").take(confirmadoAntes.split(" ").size).joinToString(" "),
        )
    }
}
