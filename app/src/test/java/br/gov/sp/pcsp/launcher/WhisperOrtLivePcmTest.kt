package br.gov.sp.pcsp.launcher

import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class WhisperOrtLivePcmTest {
    @Test fun pcm16LePreservaSinalSemArquivoWav() {
        assertArrayEquals(floatArrayOf(-1f, 0f, 32767f / 32768f),
            WhisperOrtWav.pcm16Mono(byteArrayOf(0, -128, 0, 0, -1, 127)), 0f)
    }

    @Test fun fragmentoIncompletoNaoViraSilencio() {
        assertThrows(IllegalArgumentException::class.java) { WhisperOrtWav.pcm16Mono(byteArrayOf(1)) }
    }
}
