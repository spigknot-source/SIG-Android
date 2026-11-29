package br.gov.sp.pcsp.launcher

/**
 * R130/T03 — quantização e desquantização pelos **encodings do manifesto**.
 *
 * Porte do laboratório da R127 (`WhisperNpuR127Quant`) para o produto. O pacote
 * `small` é W8A16: o cache self e as K/V cruzadas são `UFIXED_POINT_8` com
 * **offset publicado −128** e faixa **unsigned 0..255** — ler como int8 daria só
 * valores negativos (a R127 mediu isso). O `UFIXED_POINT_16` é 0..65535.
 *
 * Convenção do QAIRT: o offset publicado é **somado** ao código, então
 *
 *     código = round(valor / escala − offset)
 *     valor  = (código + offset) · escala
 *
 * O sinal importa. O produto guarda `OFFSET_OCULTO = +31745` para o turbo e o
 * contexto publica `−31745`; as duas formas descrevem a mesma conta. Aqui entra
 * sempre o offset **publicado no manifesto**; nenhuma constante do turbo é
 * presumida.
 */
object WhisperNpuQuant {

    /** Faixa de códigos do dtype QNN, já no vocabulário inteiro (unsigned quando for o caso). */
    fun faixa(dtype: String): IntRange = when (dtype) {
        "QNN_DATATYPE_UFIXED_POINT_8", "QNN_DATATYPE_UINT_8" -> 0..255
        "QNN_DATATYPE_SFIXED_POINT_8", "QNN_DATATYPE_INT_8" -> -128..127
        "QNN_DATATYPE_UFIXED_POINT_16", "QNN_DATATYPE_UINT_16" -> 0..65535
        "QNN_DATATYPE_SFIXED_POINT_16", "QNN_DATATYPE_INT_16" -> -32768..32767
        "QNN_DATATYPE_INT_32", "QNN_DATATYPE_UINT_32" -> Int.MIN_VALUE..Int.MAX_VALUE
        else -> error("dtype sem faixa conhecida: $dtype")
    }

    /** Bytes por elemento do dtype QNN (1, 2 ou 4). */
    fun bytesPorElemento(dtype: String): Int = when (faixa(dtype)) {
        0..255, -128..127 -> 1
        0..65535, -32768..32767 -> 2
        else -> 4
    }

    /** `true` para os dtypes inteiros (sem escala/offset no manifesto). */
    fun inteiro(dtype: String): Boolean = dtype.startsWith("QNN_DATATYPE_INT_") ||
        dtype.startsWith("QNN_DATATYPE_UINT_")

    /** `true` para os unsigned — a linha que a R127 pagou para aprender. */
    fun unsigned(dtype: String): Boolean = dtype.startsWith("QNN_DATATYPE_UFIXED_POINT_") ||
        dtype.startsWith("QNN_DATATYPE_UINT_")

    /** Um float no código do tensor, saturado na faixa do dtype. */
    fun codigo(valor: Float, escala: Double, offset: Int, dtype: String): Int {
        val bruto = valor.toDouble() / escala - offset
        val f = kotlin.math.round(bruto)
        val limite = faixa(dtype)
        return f.coerceIn(limite.first.toDouble(), limite.last.toDouble()).toInt()
    }

    /** Um código de volta ao float. */
    fun valor(codigo: Int, escala: Double, offset: Int): Float =
        ((codigo.toDouble() + offset) * escala).toFloat()

    /** `FloatArray` → bytes little-endian no dtype pedido. */
    fun quantizar(valores: FloatArray, escala: Double, offset: Int, dtype: String): ByteArray {
        val bytesPor = bytesPorElemento(dtype)
        val out = ByteArray(valores.size * bytesPor)
        for (i in valores.indices) {
            val c = codigo(valores[i], escala, offset, dtype)
            when (bytesPor) {
                1 -> out[i] = c.toByte()
                2 -> {
                    out[2 * i] = (c and 0xFF).toByte()
                    out[2 * i + 1] = ((c ushr 8) and 0xFF).toByte()
                }
                else -> {
                    out[4 * i] = (c and 0xFF).toByte()
                    out[4 * i + 1] = ((c ushr 8) and 0xFF).toByte()
                    out[4 * i + 2] = ((c ushr 16) and 0xFF).toByte()
                    out[4 * i + 3] = ((c ushr 24) and 0xFF).toByte()
                }
            }
        }
        return out
    }

    /** Código `i` de um buffer little-endian. */
    fun codigoEm(bytes: ByteArray, i: Int, dtype: String): Int = when (faixa(dtype)) {
        0..255 -> bytes[i].toInt() and 0xFF
        -128..127 -> bytes[i].toInt()
        0..65535 -> (bytes[2 * i].toInt() and 0xFF) or ((bytes[2 * i + 1].toInt() and 0xFF) shl 8)
        -32768..32767 -> {
            val v = (bytes[2 * i].toInt() and 0xFF) or ((bytes[2 * i + 1].toInt() and 0xFF) shl 8)
            v.toShort().toInt()
        }
        else -> (bytes[4 * i].toInt() and 0xFF) or
            ((bytes[4 * i + 1].toInt() and 0xFF) shl 8) or
            ((bytes[4 * i + 2].toInt() and 0xFF) shl 16) or
            ((bytes[4 * i + 3].toInt() and 0xFF) shl 24)
    }

    /** Bytes little-endian → `FloatArray` pelo encoding declarado. */
    fun desquantizar(bytes: ByteArray, escala: Double, offset: Int, dtype: String): FloatArray {
        val bytesPor = bytesPorElemento(dtype)
        val n = bytes.size / bytesPor
        val out = FloatArray(n)
        for (i in 0 until n) out[i] = valor(codigoEm(bytes, i, dtype), escala, offset)
        return out
    }

    /** Bytes do tensor já quantizado, pelo encoding dele (`erro` quando falta encoding). */
    fun quantizarSePossivel(valores: FloatArray, tensor: NpuTensor): ByteArray {
        val escala = tensor.escala ?: error("${tensor.nome} sem escala")
        val offset = tensor.offset ?: error("${tensor.nome} sem offset")
        return quantizar(valores, escala, offset, tensor.dtype)
    }

    fun desquantizar(tensor: NpuTensor, bytes: ByteArray): FloatArray {
        val escala = tensor.escala ?: error("${tensor.nome} sem escala")
        val offset = tensor.offset ?: error("${tensor.nome} sem offset")
        return desquantizar(bytes, escala, offset, tensor.dtype)
    }

    /** Mesmo dtype, mesma escala e mesmo offset — a condição da passagem direta. */
    fun mesmoEncoding(a: NpuTensor, b: NpuTensor): Boolean =
        a.dtype == b.dtype && a.escala == b.escala && a.offset == b.offset
}
