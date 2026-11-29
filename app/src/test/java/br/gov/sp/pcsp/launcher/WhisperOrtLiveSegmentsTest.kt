package br.gov.sp.pcsp.launcher

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * R01/Frente B — conversor ORT→live ([WhisperOrtLiveSegments]).
 *
 * Cobre a tradução de `WhisperOrtTranscript` (segmentos com
 * `startSeconds`/`endSeconds` absolutos no chunk) para `LiveSegmentTime`
 * (ms relativos), incluindo sanitização: branco/inválido/fora de ordem/
 * além do limite+folga são descartados, sem lançar.
 */
class WhisperOrtLiveSegmentsTest {

    private fun janela(vararg segs: WhisperOrtSegments.Segment): WhisperOrtWindowResult {
        val retrieval = WhisperOrtSegments.Retrieval(
            segments = segs.toList(),
            pendingText = "",
            seekSeconds = 0.0,
            singleTimestampEnding = false,
            closedBoundaries = segs.size,
        )
        return WhisperOrtWindowResult(
            window = WhisperOrtWindow(offsetSamples = 0, usableSamples = 16000, paddedSamples = 480000),
            generation = WhisperOrtGeneration(
                text = segs.joinToString(" ") { it.text },
                tokens = emptyList(),
                stopReason = WhisperOrtStopReason.EOS,
                steps = 0,
                firstTokenMillis = 0,
                totalMillis = 0,
            ),
            retrieval = retrieval,
        )
    }

    private fun transcript(vararg janelas: WhisperOrtWindowResult) = WhisperOrtTranscript(
        text = "x",
        windows = janelas.toList(),
        outcome = WhisperOrtOutcome.SUCCESS,
        stop = WhisperOrtStopReason.EOS,
        totalMillis = 0,
    )

    @Test fun converteSegundosParaMsRelativos() {
        val t = transcript(
            janela(
                WhisperOrtSegments.Segment(0.0, 1.5, "ola"),
                WhisperOrtSegments.Segment(1.5, 3.0, "mundo"),
            )
        )
        val segs = WhisperOrtLiveSegments.paraLiveSegmentTime(t, chunkMs = 5000L)
        assertEquals(2, segs.size)
        assertEquals(LiveSegmentTime("ola", 0L, 1500L), segs[0])
        assertEquals(LiveSegmentTime("mundo", 1500L, 3000L), segs[1])
    }

    @Test fun descartaBrancoEInvalido() {
        val t = transcript(
            janela(
                WhisperOrtSegments.Segment(0.0, 1.0, "  "),
                WhisperOrtSegments.Segment(2.0, 1.0, "volta"),
                WhisperOrtSegments.Segment(-1.0, 0.5, "neg"),
                WhisperOrtSegments.Segment(1.0, 2.0, "ok"),
            )
        )
        val segs = WhisperOrtLiveSegments.paraLiveSegmentTime(t, chunkMs = 5000L)
        assertEquals(1, segs.size)
        assertEquals("ok", segs[0].text)
    }

    @Test fun descartaForaDeOrdemEAcimaDoLimite() {
        val t = transcript(
            janela(
                WhisperOrtSegments.Segment(0.0, 1.0, "a"),
                WhisperOrtSegments.Segment(3.0, 4.0, "b"),
                WhisperOrtSegments.Segment(2.0, 2.5, "fora-de-ordem"),
            )
        )
        // chunk de 2 s + folga 100 ms: "b" (3-4 s) está além do limite.
        val segs = WhisperOrtLiveSegments.paraLiveSegmentTime(t, chunkMs = 2000L)
        assertEquals(1, segs.size)
        assertEquals("a", segs[0].text)
    }

    @Test fun semRetrievalViraListaVazia() {
        val w = WhisperOrtWindowResult(
            window = WhisperOrtWindow(0, 16000, 480000),
            generation = WhisperOrtGeneration("", emptyList(), WhisperOrtStopReason.EOS, 0, 0, 0),
            retrieval = null,
        )
        val t = transcript(w)
        assertTrue(WhisperOrtLiveSegments.paraLiveSegmentTime(t).isEmpty())
    }
}
