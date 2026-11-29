package br.gov.sp.pcsp.launcher

/*
 * R129/T03c — manifesto do pacote NPU **float** (tiny/base) no PRODUTO.
 *
 * Porte do laboratorio da R128 (`WhisperNpuR128Pacote`), com as classes
 * renomeadas para o padrao do produto. A validacao de POLITICA continua em
 * `WhisperNpuModelos.lerManifesto`; este arquivo entrega os DESCRITORES de
 * tensor (nome, forma, dtype) que o backend precisa para montar os tensores.
 */
import org.json.JSONObject


/**
 * Descritor de tensor do manifesto do pacote (nome, dtype QNN, forma e
 * quantizacao quando houver).
 */
data class NpuTensor(
    val nome: String,
    val dtype: String,
    val forma: LongArray,
    val escala: Double?,
    val offset: Int?,
) {
    /** Bytes por elemento do dtype QNN declarado no manifesto. */
    val bytesPorElemento: Int
        get() = when (dtype) {
            "QNN_DATATYPE_UFIXED_POINT_8", "QNN_DATATYPE_SFIXED_POINT_8",
            "QNN_DATATYPE_UINT_8", "QNN_DATATYPE_INT_8",
            -> 1
            "QNN_DATATYPE_UFIXED_POINT_16", "QNN_DATATYPE_SFIXED_POINT_16",
            "QNN_DATATYPE_UINT_16", "QNN_DATATYPE_INT_16",
            -> 2
            "QNN_DATATYPE_INT_32", "QNN_DATATYPE_UINT_32",
            -> 4
            else -> error("dtype sem tamanho conhecido: $dtype ($nome)")
        }

    val elementos: Long get() = forma.fold(1L) { a, d -> a * d }

    val quantizado: Boolean get() = escala != null && offset != null

    override fun equals(other: Any?): Boolean = other is NpuTensor && nome == other.nome &&
        dtype == other.dtype && forma.contentEquals(other.forma) && escala == other.escala &&
        offset == other.offset

    override fun hashCode(): Int = nome.hashCode() * 31 + dtype.hashCode()
}

/** Grafo do manifesto (encoder, projetor, decoder). */
data class NpuGrafo(
    val nome: String,
    /** `encoder` | `projetor` | `decoder`. */
    val papel: String,
    val otimizacao: Int,
    val vtcmMb: Int,
    val entradas: List<NpuTensor>,
    val saidas: List<NpuTensor>,
) {
    fun entrada(nome: String): NpuTensor? = entradas.firstOrNull { it.nome == nome }
    fun saida(nome: String): NpuTensor? = saidas.firstOrNull { it.nome == nome }
}

/** Arquivo do pacote, por papel, com bytes e SHA-256 publicados. */
data class NpuArquivo(
    val nome: String,
    val papel: String,
    val bytes: Long,
    val sha256: String,
)

/**
 * R128/T03.1 — leitor do manifesto do pacote NPU **float**
 * (`sig-whisper-npu-pacote/v2`).
 *
 * Por que um leitor novo em vez de estender o da R127: o manifesto v1 descreve
 * tensores quantizados (escala/offset obrigatórios) e um grafo "projetor" entre o
 * encoder e o decoder. O pacote oficial FP16 não tem nem uma coisa nem outra — as
 * K/V cruzadas saem do encoder e entram direto no decoder, sem encoding. Misturar
 * as duas variantes num leitor só faria cada `require` ter de saber de qual delas
 * está falando; aqui a regra é explícita e cada recusa tem mensagem própria. O
 * `PacoteR127` continua existindo e intocado.
 *
 * As data classes [NpuTensor], [NpuGrafo] e [NpuArquivo] são as da R127 de
 * propósito: o formato do JSON é o mesmo e duplicar as classes convidaria as
 * cópias a divergirem. **Cuidado:** [NpuTensor.bytesPorElemento] não conhece os
 * dtypes float; neste pacote o tamanho sai de
 * [WhisperNpuFloatQuant.bytesPorElemento].
 */
class PacoteFloat(
    val modelo: String,
    val melBins: Int,
    val cachePosicoes: Int,
    val cacheSelfPassado: Int,
    val camadasEnc: Int,
    val camadasDec: Int,
    val projecoesCruzadas: Int,
    val dModel: Int,
    val heads: Int,
    val headDim: Int,
    val vocab: Int,
    /** `true` quando o encoder já entrega as K/V cruzadas (não existe projetor). */
    val cruzadasNoEncoder: Boolean,
    val grafos: List<NpuGrafo>,
    val arquivos: List<NpuArquivo>,
) {
    val encoder: NpuGrafo get() = grafo("encoder")
    val decoder: NpuGrafo get() = grafo("decoder")

    /** Grafo "projetor"; `null` quando as cruzadas vêm do encoder. */
    val projetor: NpuGrafo? get() = grafos.firstOrNull { it.papel == "projetor" }

    fun grafo(papel: String): NpuGrafo =
        grafos.firstOrNull { it.papel == papel }
            ?: error("manifesto sem o grafo '$papel'")

    /** Arquivo do papel pedido, pelo nome que o próprio manifesto declara. */
    fun arquivoDe(papel: String): NpuArquivo =
        arquivos.firstOrNull { it.papel == papel && !it.nome.contains("-wrapper") }
            ?: error("manifesto sem arquivo do papel '$papel'")

    val entradaMascara: NpuTensor get() = decoder.entrada("attention_mask")
        ?: error("decoder sem attention_mask")

    val saidaLogits: NpuTensor get() = decoder.saida("logits")
        ?: error("decoder sem saída logits")

    /** (saída `_out`, entrada `_in`) do cache self, na ordem do manifesto. */
    val cachesSelf: List<Pair<NpuTensor, NpuTensor>>
        get() = decoder.saidas
            .filter {
                (it.nome.startsWith("k_cache_self_") || it.nome.startsWith("v_cache_self_")) &&
                    it.nome.endsWith("_out")
            }
            .mapNotNull { saida ->
                decoder.entrada(saida.nome.removeSuffix("_out") + "_in")?.let { saida to it }
            }

    /**
     * (saída do **encoder**, entrada do decoder) de cada K/V cruzada, na ordem das
     * entradas do decoder. É este par que substitui o projetor da R127.
     */
    val cruzadas: List<Pair<NpuTensor, NpuTensor>>
        get() = decoder.entradas
            .filter { it.nome.startsWith("k_cache_cross_") || it.nome.startsWith("v_cache_cross_") }
            .mapNotNull { entrada -> encoder.saida(entrada.nome)?.let { it to entrada } }

    val resumo: String
        get() = "modelo=$modelo tipo=float mel=$melBins camadasEnc=$camadasEnc " +
            "camadasDec=$camadasDec dModel=$dModel heads=$heads headDim=$headDim vocab=$vocab " +
            "cache=$cachePosicoes/$cacheSelfPassado cruzadasNoEncoder=$cruzadasNoEncoder " +
            "grafos=${grafos.map { it.papel }} cruzadas=${cruzadas.size} " +
            "cachesSelf=${cachesSelf.size} " +
            "mask=${entradaMascara.dtype} logits=${saidaLogits.dtype}"

    companion object {
        const val SCHEMA = "sig-whisper-npu-pacote/v2"

        /** Janela de áudio do produto: 30 s a 16 kHz viram 3000 quadros de mel. */
        const val POSICOES_AUDIO = 3000

        /**
         * Lê e valida. Lança [IllegalArgumentException] com o motivo exato quando o
         * pacote não serve para o laço — sem "consertar" o manifesto.
         */
        fun ler(json: String): PacoteFloat {
            val raiz = JSONObject(json)
            val schema = raiz.optString("schema")
            require(schema == SCHEMA) { "schema inesperado: '$schema'" }
            val tipo = raiz.optString("tipo_pacote")
            require(tipo == "float") { "tipo_pacote não é float: '$tipo'" }
            val melBins = raiz.getInt("mel_bins")
            val cachePosicoes = raiz.getInt("cache_posicoes")
            val cachePassado = raiz.getInt("cache_self_passado")
            val camadas = raiz.getJSONObject("camadas")
            val dModel = raiz.getInt("d_model")
            val heads = raiz.getInt("heads")
            val headDim = if (raiz.has("head_dim")) raiz.getInt("head_dim") else dModel / heads
            val vocab = raiz.getInt("vocab")
            val grafos = raiz.getJSONArray("grafos").let { arr ->
                (0 until arr.length()).map { i ->
                    val g = arr.getJSONObject(i)
                    NpuGrafo(
                        nome = g.getString("nome"),
                        papel = g.getString("papel"),
                        otimizacao = g.optInt("o", -1),
                        vtcmMb = g.optInt("vtcm_mb", -1),
                        entradas = tensores(g.optJSONArray("entradas")),
                        saidas = tensores(g.optJSONArray("saidas")),
                    )
                }
            }
            val arquivos = raiz.getJSONArray("arquivos").let { arr ->
                (0 until arr.length()).map { i ->
                    val a = arr.getJSONObject(i)
                    NpuArquivo(
                        nome = a.getString("nome"),
                        papel = a.getString("papel"),
                        bytes = a.getLong("bytes"),
                        sha256 = a.getString("sha256"),
                    )
                }
            }
            val pacote = PacoteFloat(
                modelo = raiz.optString("modelo"),
                melBins = melBins,
                cachePosicoes = cachePosicoes,
                cacheSelfPassado = cachePassado,
                camadasEnc = camadas.optInt("encoder", -1),
                camadasDec = camadas.getInt("decoder"),
                projecoesCruzadas = camadas.getInt("projecoes_cruzadas"),
                dModel = dModel,
                heads = heads,
                headDim = headDim,
                vocab = vocab,
                cruzadasNoEncoder = raiz.optBoolean("cruzadas_no_encoder", false),
                grafos = grafos,
                arquivos = arquivos,
            )
            pacote.validar()
            return pacote
        }

        private fun tensores(arr: org.json.JSONArray?): List<NpuTensor> {
            if (arr == null) return emptyList()
            return (0 until arr.length()).map { i ->
                val t = arr.getJSONObject(i)
                val forma = t.optJSONArray("forma")?.let { f ->
                    LongArray(f.length()) { k -> f.getLong(k) }
                }
                requireNotNull(forma) { "tensor '${t.optString("nome")}' sem forma" }
                NpuTensor(
                    nome = t.getString("nome"),
                    dtype = t.getString("dtype"),
                    forma = forma,
                    escala = if (t.isNull("escala")) null else t.getDouble("escala"),
                    offset = if (t.isNull("offset")) null else t.getInt("offset"),
                )
            }
        }
    }

    /** Coerências internas — cada `require` é uma linha que já falhou em rodada real. */
    fun validar() {
        require(modelo.startsWith("whisper-")) { "modelo inesperado: '$modelo'" }
        require(melBins in 8..256) { "mel_bins implausível: $melBins" }
        require(vocab in 100..1_000_000) { "vocab implausível: $vocab" }
        require(camadasEnc in 1..64) { "camadas encoder implausíveis: $camadasEnc" }
        require(camadasDec in 1..64) { "camadas decoder implausíveis: $camadasDec" }
        require(heads > 0) { "heads implausível: $heads" }
        require(headDim > 0) { "head_dim implausível: $headDim" }
        require(projecoesCruzadas == 2 * camadasDec) {
            "projeções cruzadas ($projecoesCruzadas) != 2×camadas ($camadasDec)"
        }
        require(cachePosicoes >= cacheSelfPassado + 1) {
            "cache $cachePosicoes sem folga sobre $cacheSelfPassado"
        }
        val papeis = grafos.map { it.papel }
        require("encoder" in papeis) { "manifesto sem o grafo 'encoder'" }
        require("decoder" in papeis) { "manifesto sem o grafo 'decoder'" }

        // Todo tensor: dtype float16/float32/int32 e — pacote float — sem encoding.
        for (grafo in grafos) {
            for (t in grafo.entradas + grafo.saidas) {
                require(t.dtype in WhisperNpuFloatQuant.DTYPES) {
                    "tensor '${t.nome}' com dtype não suportado: ${t.dtype}"
                }
                require(t.escala == null && t.offset == null) {
                    "tensor '${t.nome}' (${t.dtype}) com escala/offset: " +
                        "pacote float não carrega encoding"
                }
            }
        }

        val entradasDec = decoder.entradas.map { it.nome }.toSet()
        require("input_ids" in entradasDec) { "decoder sem input_ids" }
        require("position_ids" in entradasDec) { "decoder sem position_ids" }
        require(decoder.entrada("input_ids")!!.dtype == WhisperNpuFloatQuant.I32) {
            "input_ids com dtype ${decoder.entrada("input_ids")!!.dtype} != QNN_DATATYPE_INT_32"
        }
        require(decoder.entrada("position_ids")!!.dtype == WhisperNpuFloatQuant.I32) {
            "position_ids com dtype ${decoder.entrada("position_ids")!!.dtype} != QNN_DATATYPE_INT_32"
        }

        require(WhisperNpuFloatQuant.float(entradaMascara.dtype)) {
            "máscara com dtype não float: ${entradaMascara.dtype}"
        }
        val casa = entradaMascara.forma.last()
        require(casa == cachePosicoes.toLong()) {
            "máscara de $casa != cache_posicoes $cachePosicoes"
        }

        require(WhisperNpuFloatQuant.float(saidaLogits.dtype)) {
            "logits com dtype não float: ${saidaLogits.dtype}"
        }
        require(saidaLogits.elementos == vocab.toLong()) {
            "logits com ${saidaLogits.forma.toList()} != vocab $vocab"
        }

        val self = cachesSelf
        require(self.size == 2 * camadasDec) {
            "caches self ${self.size} != 2×camadas ($camadasDec)"
        }
        require(self.all { (saida, entrada) -> saida.forma.contentEquals(entrada.forma) }) {
            "cache self com forma de saída/entrada divergente"
        }
        require(self.all { (_, entrada) -> entrada.forma.contains(cacheSelfPassado.toLong()) }) {
            "cache self sem a dimensão $cacheSelfPassado"
        }
        require(self.all { (saida, entrada) -> saida.dtype == entrada.dtype }) {
            "cache self com dtype de saída/entrada divergente"
        }

        if (cruzadasNoEncoder) {
            require(grafos.size == 2) {
                "cruzadas no encoder exige 2 grafos; vieram ${grafos.size}"
            }
            require(grafos.map { it.papel }.toSet() == setOf("encoder", "decoder")) {
                "papéis dos grafos ${grafos.map { it.papel }} != [encoder, decoder]"
            }
            val declaradas = decoder.entradas.filter {
                it.nome.startsWith("k_cache_cross_") || it.nome.startsWith("v_cache_cross_")
            }
            for (entrada in declaradas) {
                val saida = requireNotNull(encoder.saida(entrada.nome)) {
                    "encoder sem a saída '${entrada.nome}': sem projetor, a cruzada " +
                        "tem de sair do encoder"
                }
                require(saida.forma.contentEquals(entrada.forma)) {
                    "cruzada '${entrada.nome}': encoder ${saida.forma.toList()} != " +
                        "decoder ${entrada.forma.toList()}"
                }
                require(saida.dtype == entrada.dtype) {
                    "cruzada '${entrada.nome}': encoder ${saida.dtype} != decoder ${entrada.dtype}"
                }
            }
            require(cruzadas.size == projecoesCruzadas) {
                "cruzadas encoder↔decoder: ${cruzadas.size} != $projecoesCruzadas"
            }
        } else {
            // Variante com projetor: o leitor a aceita para não fechar a porta do
            // pacote v2, mas o backend float exige `cruzadas_no_encoder`.
            val projetor = requireNotNull(projetor) {
                "pacote sem cruzadas_no_encoder exige o grafo 'projetor'"
            }
            require(projetor.saidas.size == projecoesCruzadas) {
                "saídas do projetor ${projetor.saidas.size} != $projecoesCruzadas"
            }
        }

        require(encoder.entradas.size == 1) { "encoder com ${encoder.entradas.size} entradas" }
        val features = requireNotNull(encoder.entrada("input_features")) {
            "encoder sem a entrada input_features"
        }
        require(WhisperNpuFloatQuant.float(features.dtype)) {
            "input_features com dtype não float: ${features.dtype}"
        }
        require(features.elementos == melBins.toLong() * POSICOES_AUDIO) {
            "input_features com ${features.elementos} != mel=$melBins × $POSICOES_AUDIO"
        }
        require(arquivoDe("encoder").bytes > 1024) { "arquivo do encoder vazio no manifesto" }
        require(arquivoDe("decoder").bytes > 1024) { "arquivo do decoder vazio no manifesto" }
    }
}