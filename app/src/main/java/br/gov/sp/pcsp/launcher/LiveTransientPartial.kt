package br.gov.sp.pcsp.launcher

/**
 * R02/Frente B — junção da parcial transitória intra-decode com o texto oficial.
 *
 * Regra de ouro: a parcial intra-decode NUNCA entra no [LiveTextCommitter] e
 * NUNCA reescreve texto já confirmado (`COMMITTED`). Ela é exibida como cauda
 * transitória concatenada após `committer.displayText()` e zerada
 * atomicamente assim que o `committer.onWindow()` conclui o chunk (ou o chunk
 * é cancelado/falha/termina), quando a UI republica o texto oficial.
 *
 * Este objeto é PURO (sem Android): remove eventual prefixo duplicado curto
 * da parcial em relação ao final do texto oficial (o prefixo do decode atual
 * repete a cauda do commit anterior) e concatena com um espaço. Sem
 * duplicação óbvia na fronteira e sem reescrita do confirmado.
 */
object LiveTransientPartial {

    /**
     * Texto a exibir: oficial + cauda transitória (sem duplicar a fronteira).
     * `""` quando ambos vazios (a UI mantém o último publicado).
     */
    fun merge(base: String, partial: String): String {
        val b = base.trim()
        val p = partial.trim()
        if (b.isEmpty()) return p
        if (p.isEmpty()) return b
        val stripped = stripPrefixOverlap(b, p)
        if (stripped.isEmpty()) return b
        return "$b $stripped"
    }

    /**
     * Remove da frente de [partial] o maior prefixo que já é sufixo de [base].
     *
     * Comparação por palavras (robusta a pontuação/case): até 8 palavras de
     * overlap. Se nada casa, devolve [partial] intacta.
     */
    fun stripPrefixOverlap(base: String, partial: String): String {
        val baseWords = base.trim().split(Regex("\\s+")).filter { it.isNotBlank() }
        val partWords = partial.trim().split(Regex("\\s+")).filter { it.isNotBlank() }
        if (baseWords.isEmpty() || partWords.isEmpty()) return partial.trim()
        val maxK = minOf(8, baseWords.size, partWords.size)
        var k = maxK
        while (k > 0) {
            val suffix = baseWords.takeLast(k).map { norm(it) }
            val prefix = partWords.take(k).map { norm(it) }
            if (suffix == prefix) {
                return partWords.drop(k).joinToString(" ")
            }
            k--
        }
        // Fronteira por caracteres (parcial cortada no meio da palavra):
        // prefixo curto (< 24 chars) da parcial que é sufixo literal do base.
        val b = base.trimEnd()
        val p = partial.trim()
        val maxChars = minOf(24, b.length, p.length)
        var c = maxChars
        while (c > 0) {
            if (b.endsWith(p.take(c), ignoreCase = true)) {
                return p.drop(c).trimStart()
            }
            c--
        }
        return p
    }

    private fun norm(w: String): String =
        w.lowercase().trim('.', ',', ';', ':', '!', '?', '"', '\'', '«', '»', '(', ')')
}
