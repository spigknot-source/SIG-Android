package br.gov.sp.pcsp.launcher

/**
 * R01/Frente B — conversor puro de segmentos ORT para o commit ao vivo.
 *
 * O [WhisperOrtTranscriber] devolve o tempo ABSOLUTO de cada segmento dentro
 * do PCM do chunk (`WhisperOrtSegments.Segment.startSeconds/endSeconds`,
 * origem no início do chunk). O [LiveTextCommitter] espera esses mesmos
 * tempos como milissegundos relativos ao chunk ([LiveSegmentTime.t0Ms/t1Ms]).
 * Este objeto faz só essa tradução + sanitização, sem Android, sem I/O:
 * - descarta texto em branco e intervalos inválidos (`t1 <= t0`, negativos);
 * - garante ordenação monotônica (`t0` e `t1` não voltam no tempo);
 * - prende ao tamanho do chunk ([chunkMs]) com a mesma folga do committer.
 *
 * Lista vazia = sem evidência temporal: o committer cai no caminho estimado
 * (`KIND_EST`), exatamente como antes da R01. Nunca lança: entrada sem
 * segmentos válidos devolve lista vazia.
 */
object WhisperOrtLiveSegments {

    /** Folga do committer ([LiveTextCommitter.TIME_SLACK_MS] privado): 100 ms. */
    const val SLACK_MS = 100L

    /**
     * Converte os segmentos de [transcript] em [LiveSegmentTime].
     *
     * @param chunkMs duração do chunk em ms para prender os tempos; <= 0 desliga a trava.
     */
    fun paraLiveSegmentTime(
        transcript: WhisperOrtTranscript,
        chunkMs: Long = -1L,
    ): List<LiveSegmentTime> {
        val bruto = ArrayList<LiveSegmentTime>(8)
        for (janela in transcript.windows) {
            val segs = janela.retrieval?.segments ?: continue
            for (s in segs) {
                val texto = s.text.trim()
                if (texto.isEmpty()) continue
                val t0 = (s.startSeconds * 1000.0).toLong()
                val t1 = (s.endSeconds * 1000.0).toLong()
                if (t0 < 0L || t1 <= t0) continue
                bruto.add(LiveSegmentTime(texto, t0, t1))
            }
        }
        if (bruto.isEmpty()) return emptyList()
        bruto.sortWith(compareBy({ it.t0Ms }, { it.t1Ms }))
        val limite = if (chunkMs > 0L) chunkMs + SLACK_MS else Long.MAX_VALUE
        val saida = ArrayList<LiveSegmentTime>(bruto.size)
        var ultimoT0 = -1L
        var ultimoT1 = -1L
        for (s in bruto) {
            if (s.t0Ms < ultimoT0 || s.t1Ms < ultimoT1) continue
            if (s.t1Ms > limite) continue
            val t0 = s.t0Ms.coerceAtLeast(0L)
            val t1 = s.t1Ms.coerceAtLeast(t0 + 1L)
            if (t1 <= t0) continue
            saida.add(LiveSegmentTime(s.text, t0, t1))
            ultimoT0 = t0
            ultimoT1 = t1
        }
        return saida
    }

    /**
     * R01/Frente C — condição de cancelamento do worker ORT.
     *
     * Parada normal (`liveStopDoUsuario && !liveStopFoiCancelamento`) DRENA o
     * chunk em voo e a cauda; cancelamento explícito ou troca de sessão
     * aborta imediatamente. Sem dono (`!liveMicActive && !liveStopDoUsuario`,
     * ex. destroy sem stop) também aborta.
     */
    fun deveCancelarChunkOrt(
        liveMicActive: Boolean,
        liveStopDoUsuario: Boolean,
        liveStopFoiCancelamento: Boolean,
        sessaoAtual: Boolean,
    ): Boolean {
        if (liveStopFoiCancelamento) return true
        if (!sessaoAtual) return true
        if (!liveMicActive && !liveStopDoUsuario) return true
        return false
    }
}
