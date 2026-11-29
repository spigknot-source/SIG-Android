package br.gov.sp.pcsp.launcher

/*
 * R129/T03c — conversao float16/float32/int32 do pacote float, porte do
 * laboratorio da R128. Sem escalas: no pacote float nao existe quantizacao.
 */
import java.nio.ByteBuffer
import java.nio.ByteOrder

/**
 * R128/T03.1 — codificação e decodificação dos tensores **float** do pacote.
 *
 * Por que existe: o [conversor quantizado da R127] só sabe escrever códigos inteiros a
 * partir da escala/offset do manifesto. O pacote oficial da Qualcomm
 * (`whisper_tiny`/`whisper_base`, FP16, QAIRT 2.51) não tem encoding nenhum —
 * `QNN_QUANTIZATION_ENCODING_UNDEFINED`, escala/offset nulos. Ali "desquantizar"
 * é ler fp16, e "quantizar" é escrever fp16: o trabalho é de *formato de bytes*,
 * não de aritmética de escala. Este arquivo concentra essa conta (e a máscara
 * causal) para o backend ficar só com o laço.
 *
 * A conversão fp16 é feita bit a bit de propósito: `java.lang.Float.floatToFloat16`
 * não existe no `minSdk 24` do projeto e `android.util.Half` só aparece no 26.
 * Usar o atalho do JDK compilaria na JVM do teste e estouraria no aparelho —
 * exatamente o tipo de diferença que só aparece na célula, depois de gasto o
 * orçamento de build.
 */
object WhisperNpuFloatQuant {

    const val F16 = "QNN_DATATYPE_FLOAT_16"
    const val F32 = "QNN_DATATYPE_FLOAT_32"
    const val I32 = "QNN_DATATYPE_INT_32"

    /** Dtypes que o manifesto v2 pode declarar. */
    val DTYPES: Set<String> = linkedSetOf(F16, F32, I32)

    /** Valor da posição mascarada: o modelo soma a máscara antes do softmax. */
    val MASCARADO: Float = Float.NEGATIVE_INFINITY

    fun bytesPorElemento(dtype: String): Int = when (dtype) {
        F16 -> 2
        F32, I32 -> 4
        else -> error("dtype sem tamanho conhecido: $dtype")
    }

    /** `true` para os dtypes de ponto flutuante (os que não têm encoding). */
    fun float(dtype: String): Boolean = dtype == F16 || dtype == F32

    // --------------------------------------------------------------- fp16 bits

    /**
     * Float → bits de fp16 (IEEE 754 binário 16), com arredondamento ao par e
     * saturação para ±infinito. NaN continua NaN (payload quieto), para não
     * transformar um logit inválido em número enorme silencioso.
     */
    fun bitsDeFloat16(valor: Float): Short {
        val bits = java.lang.Float.floatToRawIntBits(valor)
        val sinal = (bits ushr 16) and 0x8000
        val expoente = (bits ushr 23) and 0xFF
        val mantissa = bits and 0x7F_FFFF
        if (expoente == 0xFF) {
            return (sinal or 0x7C00 or if (mantissa != 0) 0x200 else 0).toShort()
        }
        // expoente do fp16 = expoente-127+15 = expoente-112
        val e = expoente - 112
        if (e >= 0x1F) return (sinal or 0x7C00).toShort()
        if (e <= 0) {
            if (e < -10) return sinal.toShort()
            val completo = mantissa or 0x80_0000
            val deslocamento = 14 - e
            var subnormal = completo ushr deslocamento
            val resto = completo and ((1 shl deslocamento) - 1)
            val metade = 1 shl (deslocamento - 1)
            if (resto > metade || (resto == metade && (subnormal and 1) == 1)) subnormal++
            return (sinal or subnormal).toShort()
        }
        val semSinal = (e shl 10) or (mantissa ushr 13)
        val resto = mantissa and 0x1FFF
        val arredondado = semSinal +
            if (resto > 0x1000 || (resto == 0x1000 && (semSinal and 1) == 1)) 1 else 0
        return (sinal or arredondado).toShort()
    }

    /** Bits de fp16 → Float, incluindo subnormais, ±0, ±infinito e NaN. */
    fun floatDeBits16(bits: Int): Float {
        val b = bits and 0xFFFF
        val sinal = (b and 0x8000) shl 16
        val expoente = (b ushr 10) and 0x1F
        val mantissa = b and 0x3FF
        if (expoente == 0) {
            // subnormal: mantissa · 2⁻²⁴ (o zero cai no mesmo caminho com valor 0)
            val v = java.lang.Math.scalb(mantissa.toDouble(), -24).toFloat()
            return if (sinal != 0) -v else v
        }
        if (expoente == 0x1F) {
            if (mantissa != 0) return Float.NaN
            return if (sinal != 0) Float.NEGATIVE_INFINITY else Float.POSITIVE_INFINITY
        }
        val bitsF = sinal or (((expoente - 15 + 127) shl 23) or (mantissa shl 13))
        return java.lang.Float.intBitsToFloat(bitsF)
    }

    // ------------------------------------------------------------- codificação

    fun codificarFp16(valores: FloatArray): ByteArray {
        val bb = ByteBuffer.allocate(valores.size * 2).order(ByteOrder.LITTLE_ENDIAN)
        for (v in valores) bb.putShort(bitsDeFloat16(v))
        return bb.array()
    }

    fun decodificarFp16(bytes: ByteArray): FloatArray {
        require(bytes.size % 2 == 0) { "fp16 com ${bytes.size} B (ímpar)" }
        val bb = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
        val out = FloatArray(bytes.size / 2)
        for (i in out.indices) out[i] = floatDeBits16(bb.getShort().toInt())
        return out
    }

    fun codificarFp32(valores: FloatArray): ByteArray {
        val bb = ByteBuffer.allocate(valores.size * 4).order(ByteOrder.LITTLE_ENDIAN)
        for (v in valores) bb.putFloat(v)
        return bb.array()
    }

    fun decodificarFp32(bytes: ByteArray): FloatArray {
        require(bytes.size % 4 == 0) { "fp32 com ${bytes.size} B (não múltiplo de 4)" }
        val bb = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
        val out = FloatArray(bytes.size / 4)
        for (i in out.indices) out[i] = bb.getFloat()
        return out
    }

    fun codificarInt32(valores: IntArray): ByteArray {
        val bb = ByteBuffer.allocate(valores.size * 4).order(ByteOrder.LITTLE_ENDIAN)
        for (v in valores) bb.putInt(v)
        return bb.array()
    }

    fun decodificarInt32(bytes: ByteArray): IntArray {
        require(bytes.size % 4 == 0) { "int32 com ${bytes.size} B (não múltiplo de 4)" }
        val bb = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
        val out = IntArray(bytes.size / 4)
        for (i in out.indices) out[i] = bb.getInt()
        return out
    }

    /** `FloatArray` → bytes little-endian no dtype float pedido. */
    fun codificar(valores: FloatArray, dtype: String): ByteArray = when (dtype) {
        F16 -> codificarFp16(valores)
        F32 -> codificarFp32(valores)
        else -> error("codificar float para dtype $dtype")
    }

    /** Bytes little-endian → `FloatArray` no dtype float pedido. */
    fun decodificar(bytes: ByteArray, dtype: String): FloatArray = when (dtype) {
        F16 -> decodificarFp16(bytes)
        F32 -> decodificarFp32(bytes)
        else -> error("decodificar float de dtype $dtype")
    }

    /** Um valor float escrito direto no buffer little-endian do tensor. */
    fun escrever(destino: ByteBuffer, indice: Int, valor: Float, dtype: String) {
        when (dtype) {
            F16 -> destino.putShort(indice * 2, bitsDeFloat16(valor))
            F32 -> destino.putFloat(indice * 4, valor)
            else -> error("dtype não float: $dtype")
        }
    }

    // --------------------------------------------------------------- máscara

    /**
     * Máscara causal alinhada à direita, na convenção que o
     * [backend quantizado da R127] usa para o decoder (`WhisperNpuFloatContrato.indiceMascara`):
     * a posição `p` ocupa o índice `cachePosicoes - 1 - p`, tudo até ela está livre
     * (0) e o resto continua mascarado. Encher de "livre" e mascarar o futuro ao
     * contrário faz o decoder ler o token corrente como mascarado.
     */
    fun mascaraCausal(posicao: Int, cachePosicoes: Int): FloatArray {
        require(cachePosicoes > 0) { "cache_posicoes inválido: $cachePosicoes" }
        require(posicao in 0 until cachePosicoes) {
            "posição $posicao fora do cache de $cachePosicoes"
        }
        val mascara = FloatArray(cachePosicoes) { MASCARADO }
        for (i in (cachePosicoes - 1 - posicao) until cachePosicoes) mascara[i] = 0f
        return mascara
    }
}