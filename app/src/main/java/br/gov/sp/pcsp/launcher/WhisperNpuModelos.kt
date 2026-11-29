package br.gov.sp.pcsp.launcher

import org.json.JSONObject

/**
 * R129/T03 — contrato unificado de admissão da NPU do Whisper por **modelo**.
 *
 * Até a R128 a rota NPU do produto era do turbo e só dele: `WhisperSelectors.choice`
 * recusava qualquer modelo que não fosse `whisper-large-v3-turbo`
 * (`UNSUPPORTED_MODEL`), `WhisperOrtNpuPacote` descrevia **um** pacote (W8A16 v2/v3)
 * e `WhisperOrtHtpRota` abria a sessão com o contrato de 128 mel do turbo. Os três
 * menores qualificados no laboratório (R127/R128) não tinham por onde entrar.
 *
 * Este arquivo é o seam PURO que passa a decidir a combinação
 * **modelo efetivo × SoC × pacote verificado × rota**, sem Android e sem I/O:
 *
 * - [Contrato] descreve, por modelo, o que o pacote tem de provar: mel, tipo
 *   (FP16 x W8A16), contrato de cache, rotas oferecidas, família/versão do pacote
 *   e os arquivos por **papel + extensão** (nunca pela ordem da lista);
 * - [admitir] devolve a rota e o motivo tipado, distinguindo pacote ausente,
 *   download pendente, pacote inválido, rota não oferecida e erro de execução;
 * - [lerManifesto] valida o manifesto do pacote sem depender da ordem, recusando
 *   duplicata, ausência, troca de modelo/SoC e hash divergente;
 * - [posicaoCache] fixa a semântica 198/199/200 do cache de 200 posições;
 * - [chaveSessao]/[chavePacote] dão a chave de sessão e de pacote por modelo,
 *   versão/hash e rota.
 *
 * **Rotas por modelo (decisão de produto da R129):** no SM8550 os três menores
 * oferecem **CPU ou NPU**; `NPU→CPU` é rota do turbo (encoder na HTP, decoders na
 * CPU) e **não** é simulada nos menores — pedir `NPU→CPU` para eles é escolha
 * inválida, não um fallback silencioso. Nos demais SoCs a rota é CPU.
 *
 * **Nada aqui baixa, instala ou abre sessão.** Quem faz isso é o chamador Android;
 * este objeto só decide e valida, para o teste JVM provar cada ramo.
 */
object WhisperNpuModelos {

    /** Rota de execução. Os ids são os mesmos já usados em log e cache. */
    enum class Rota(val id: String) {
        CPU("cpu"),
        NPU("htp"),
        NPU_CPU("htp-cpu"),
    }

    /** Tipo do pacote: o FP16 **não** é W8A16 e nunca é chamado assim. */
    enum class TipoPacote(val rotulo: String) {
        FLOAT_FP16("FP16"),
        W8A16("W8A16"),
    }

    /** Contrato de cache do decoder, por família de pacote. */
    enum class Cache(val rotulo: String) {
        /** Float: 200 posições, 199 de cache self (R128). */
        FLOAT_200_199("200/199 float"),

        /** W8A16: 200 posições com cache `UFIXED_POINT_8` (R127). */
        W8A16_UFIXED_POINT_8("200/199 UFIXED_POINT_8"),
    }

    /** Arquivo esperado do pacote, por papel e extensão. */
    data class Arquivo(val papel: String, val extensao: String, val nome: String)

    /**
     * Contrato de um modelo. [arquivos] descreve a versão corrente; [arquivosAnteriores]
     * existe só no turbo, cujo v2 (encoder + wrapper) continua aceito até o v3 verificar.
     */
    data class Contrato(
        val id: String,
        val melBins: Int,
        val tipo: TipoPacote,
        val cache: Cache,
        val rotas: Set<Rota>,
        val familia: String,
        /** Radical do nome do ZIP (`sig-whisper-<nomeBase>-sm8550-v<versao>.zip`). */
        val nomeBase: String,
        val versao: String,
        val zipBytes: Long,
        val zipSha256: String,
        val arquivos: List<Arquivo>,
        val arquivosAnteriores: List<Arquivo> = emptyList(),
        val versaoAnterior: String? = null,
        val cruzadasNoEncoder: Boolean,
    ) {
        val versaoInt: Int get() = versao.toIntOrNull() ?: 0

        /** Arquivos exigidos para a versão do manifesto lido. */
        fun arquivosDe(versaoLida: String): List<Arquivo> =
            if (versaoAnterior != null && versaoLida == versaoAnterior) arquivosAnteriores else arquivos

        fun arquivo(papel: String, extensao: String): Arquivo? =
            arquivos.firstOrNull { it.papel == papel && it.extensao == extensao }
    }

    private fun par(papel: String, extensao: String, nome: String) = Arquivo(papel, extensao, nome)

    /** `whisper-tiny` — FP16, 80 mel, K/V cruzadas saem do encoder (R128). */
    val TINY = Contrato(
        id = "whisper-tiny",
        melBins = 80,
        tipo = TipoPacote.FLOAT_FP16,
        cache = Cache.FLOAT_200_199,
        rotas = setOf(Rota.CPU, Rota.NPU),
        familia = "npu-float-tiny",
        nomeBase = "float-tiny",
        versao = "1",
        zipBytes = 117_299_468L,
        zipSha256 = "ee97e57fc69fe5847ba343afaa31649d545dda8b45525914c521f50f68701f46",
        arquivos = listOf(
            par("encoder", "bin", "encoder.bin"),
            par("decoder", "bin", "decoder.bin"),
            par("encoder", "onnx", "encoder-wrapper-f16.onnx"),
            par("decoder", "onnx", "decoder-wrapper-f16.onnx"),
        ),
        cruzadasNoEncoder = true,
    )

    /** `whisper-base` — FP16, 80 mel, K/V cruzadas saem do encoder (R128). */
    val BASE = Contrato(
        id = "whisper-base",
        melBins = 80,
        tipo = TipoPacote.FLOAT_FP16,
        cache = Cache.FLOAT_200_199,
        rotas = setOf(Rota.CPU, Rota.NPU),
        familia = "npu-float-base",
        nomeBase = "float-base",
        versao = "1",
        zipBytes = 201_610_565L,
        zipSha256 = "878f75b9f3591385ab674f0ca984f991981fe1f720ec589b4ec6cb09d182c852",
        arquivos = listOf(
            par("encoder", "bin", "encoder.bin"),
            par("decoder", "bin", "decoder.bin"),
            par("encoder", "onnx", "encoder-wrapper-f16.onnx"),
            par("decoder", "onnx", "decoder-wrapper-f16.onnx"),
        ),
        cruzadasNoEncoder = true,
    )

    /** `whisper-small` — W8A16, 80 mel, projetor de K/V cruzadas (R127). */
    val SMALL = Contrato(
        id = "whisper-small",
        melBins = 80,
        tipo = TipoPacote.W8A16,
        cache = Cache.W8A16_UFIXED_POINT_8,
        rotas = setOf(Rota.CPU, Rota.NPU),
        familia = "npu-w8a16-small",
        nomeBase = "w8a16-small",
        versao = "1",
        zipBytes = 339_506_600L,
        zipSha256 = "2be4b143eccfd63cf21b119e843d113c26b0d64a06bf925234fa8eb9fceb4845",
        arquivos = listOf(
            par("encoder", "bin", "sig_whisper_small_enc_w8a16.bin"),
            par("encoder", "onnx", "sig_whisper_small_enc_w8a16-wrapper.onnx"),
            par("projetor", "bin", "sig_whisper_small_cross_kv_projector.bin"),
            par("projetor", "onnx", "sig_whisper_small_cross_kv_projector-wrapper.onnx"),
            par("decoder", "bin", "sig_whisper_small_dec_w8a16.bin"),
            par("decoder", "onnx", "sig_whisper_small_dec_w8a16-wrapper.onnx"),
        ),
        cruzadasNoEncoder = false,
    )

    /**
     * `whisper-large-v3-turbo` — W8A16, 128 mel, v3 ponta a ponta e v2 híbrido.
     * Os valores são os já pinados em [WhisperOrtNpuPacote]; o teste garante que
     * as duas fontes não divergem.
     */
    val TURBO = Contrato(
        id = "whisper-large-v3-turbo",
        melBins = 128,
        tipo = TipoPacote.W8A16,
        cache = Cache.W8A16_UFIXED_POINT_8,
        rotas = setOf(Rota.CPU, Rota.NPU, Rota.NPU_CPU),
        familia = "npu-w8a16",
        nomeBase = "w8a16",
        versao = "3",
        zipBytes = 987_240_133L,
        zipSha256 = "9a1b9e9712cce61c82b37160bd9690e567cd83d7d6162224317c835448b75a16",
        arquivos = listOf(
            par("encoder", "bin", "sig_whisper_enc_w8a16.bin"),
            par("encoder", "onnx", "sig_whisper_enc_w8a16_i16io.onnx"),
            par("projetor", "bin", "sig_r112_cross_kv_projector.bin"),
            par("projetor", "onnx", "sig_r112_cross_kv_projector.onnx"),
            par("decoder", "bin", "decoder_o3.bin"),
            par("decoder", "onnx", "sig_whisper_dec_w8a16.onnx"),
        ),
        arquivosAnteriores = listOf(
            par("encoder", "bin", "sig_whisper_enc_w8a16.bin"),
            par("encoder", "onnx", "sig_whisper_enc_w8a16_i16io.onnx"),
        ),
        versaoAnterior = "2",
        cruzadasNoEncoder = false,
    )

    /** Todos os contratos, na ordem do menu. */
    val TODOS: List<Contrato> = listOf(TINY, BASE, SMALL, TURBO)

    /**
     * Modelos com **despacho executável** nesta build.
     *
     * R129 — `tiny` e `base` entraram com o backend float
     * (`WhisperOrtHtpFloatBackend`) e o `turbo` já era. **R130** — o `small`
     * entra com o backend próprio de três grafos (`WhisperOrtHtpSmallBackend`:
     * encoder → projetor → decoder, 80 mel, cache `UFIXED_POINT_8`), nunca pelo
     * backend de 128 mel do turbo nem pelo float. A admissão continua exigindo o
     * pacote DELE verificado — sem pacote, a rota é CPU.
     */
    val EXECUTAVEIS: Set<String> = setOf(TINY.id, BASE.id, SMALL.id, TURBO.id)

    fun contratoDe(modeloId: String?): Contrato? = TODOS.firstOrNull { it.id == modeloId }

    /** `true` quando o modelo tem rota NPU qualificada nesta versão do produto. */
    fun temNpu(modeloId: String?): Boolean = contratoDe(modeloId)?.rotas?.any { it != Rota.CPU } == true

    /** Rotas oferecidas ao modelo no SoC informado (fora do SM8550: só CPU). */
    fun rotasDoModelo(modeloId: String?, socModelo: String?): Set<Rota> {
        val contrato = contratoDe(modeloId) ?: return setOf(Rota.CPU)
        val soc = WhisperOrtHtpAdmissao.socDe(socModelo)
        if (soc == null || !soc.habilitado) return setOf(Rota.CPU)
        return contrato.rotas
    }

    /** Estado do pacote do modelo, como o chamador Android o observa. */
    data class EstadoPacote(
        val presente: Boolean,
        val verificado: Boolean,
        val versao: String? = null,
        /** Motivo estável da recusa do pacote (ex.: `sha:encoder.bin`), quando houver. */
        val motivo: String? = null,
    ) {
        companion object {
            val AUSENTE = EstadoPacote(presente = false, verificado = false)
        }
    }

    /** Motivo tipado da decisão — vai para log/resumo, nunca como texto de usuário. */
    enum class Motivo {
        ADMITIDO,
        CPU_POR_ESCOLHA,
        FABRICANTE_DIFERENTE,
        SOC_DESCONHECIDO,
        SOC_DESLIGADO,
        MODELO_SEM_NPU,
        ROTA_NAO_OFERECIDA,

        /**
         * O modelo tem pacote e política, mas o **backend de execução** dele não
         * existe nesta build (os menores, até o despacho float entrar).
         */
        ROTA_NAO_LIGADA,
        QAIRT_AUSENTE,
        PACOTE_AUSENTE,
        PACOTE_DOWNLOAD_PENDENTE,
        PACOTE_NAO_VERIFICADO,
        PACOTE_INVALIDO,
        FALHAS_CONSECUTIVAS,
        ERRO_EXECUCAO,

        /**
         * R130/T02 — o cache self encheu (posição 199) e o modelo não oferece
         * `NPU→CPU`. Não é falha de rota: o pedido é refeito na CPU e o recibo
         * diz que o texto veio de um replay.
         */
        LIMITE_CACHE,

        /** R130/T02 — escolha de rota incompatível com o modelo (não é fallback). */
        ROTA_INCOMPATIVEL,

        /** R130/T02 — o pedido foi cancelado; não é erro nem falha de pacote. */
        CANCELADO,

        /** R130/T02 — falha de RUNTIME compartilhada (QAIRT/ORT/bibliotecas). */
        RUNTIME_COMPARTILHADO,
    }

    data class Admissao(val rota: Rota, val motivo: Motivo, val detalhe: String) {
        val usarNpu: Boolean get() = rota != Rota.CPU
    }

    /**
     * Decide a rota do pedido para [modeloId]. A ordem dos testes é a ordem do
     * diagnóstico: o primeiro impedimento é o motivo reportado.
     *
     * [hardwarePedido] é a escolha do usuário (ou o padrão da tela). Pedir
     * `NPU→CPU` para um modelo que não oferece a rota devolve
     * [Motivo.ROTA_NAO_OFERECIDA] — o chamador tem de pedir escolha válida, nunca
     * regravar a preferência sozinho.
     */
    fun admitir(
        modeloId: String?,
        socModelo: String?,
        fabricante: String?,
        qairtPresente: Boolean,
        estado: EstadoPacote,
        hardwarePedido: Rota,
        memoriaFalhas: WhisperOrtHtpAdmissao.MemoriaFalhas = WhisperOrtHtpAdmissao.MemoriaFalhas(),
        erroDeExecucao: String? = null,
        executaveis: Set<String> = EXECUTAVEIS,
    ): Admissao {
        val contrato = contratoDe(modeloId)
            ?: return Admissao(Rota.CPU, Motivo.MODELO_SEM_NPU, "modelo=${modeloId.orEmpty()}")
        val detalheSoc = "modelo=${contrato.id} soc=${WhisperOrtHtpAdmissao.normalizarSoc(socModelo).ifEmpty { "?" }}"
        if (hardwarePedido == Rota.CPU) return Admissao(Rota.CPU, Motivo.CPU_POR_ESCOLHA, detalheSoc)
        if (hardwarePedido !in contrato.rotas) {
            return Admissao(Rota.CPU, Motivo.ROTA_NAO_OFERECIDA, "$detalheSoc rota=${hardwarePedido.id}")
        }
        if (!WhisperOrtHtpAdmissao.fabricanteAdmitido(fabricante)) {
            return Admissao(Rota.CPU, Motivo.FABRICANTE_DIFERENTE, detalheSoc)
        }
        val soc = WhisperOrtHtpAdmissao.socDe(socModelo)
            ?: return Admissao(Rota.CPU, Motivo.SOC_DESCONHECIDO, detalheSoc)
        if (!soc.habilitado) return Admissao(Rota.CPU, Motivo.SOC_DESLIGADO, detalheSoc)
        if (erroDeExecucao != null) {
            return Admissao(Rota.CPU, Motivo.ERRO_EXECUCAO, "$detalheSoc erro=$erroDeExecucao")
        }
        if (WhisperOrtHtpAdmissao.bloqueadoPorFalhas(memoriaFalhas, contrato.versao)) {
            return Admissao(
                Rota.CPU, Motivo.FALHAS_CONSECUTIVAS,
                "$detalheSoc falhas=${memoriaFalhas.falhas} versao=${memoriaFalhas.versao}",
            )
        }
        if (contrato.id !in executaveis) {
            return Admissao(Rota.CPU, Motivo.ROTA_NAO_LIGADA, "$detalheSoc backend=ausente")
        }
        if (!qairtPresente) return Admissao(Rota.CPU, Motivo.QAIRT_AUSENTE, detalheSoc)
        if (!estado.presente) return Admissao(Rota.CPU, Motivo.PACOTE_AUSENTE, detalheSoc)
        if (!estado.verificado) {
            val motivo = if (estado.motivo.isNullOrBlank()) Motivo.PACOTE_NAO_VERIFICADO else Motivo.PACOTE_INVALIDO
            return Admissao(Rota.CPU, motivo, "$detalheSoc motivo=${estado.motivo.orEmpty()}")
        }
        val versao = estado.versao
        if (versao != null && versao != contrato.versao && versao != contrato.versaoAnterior) {
            return Admissao(Rota.CPU, Motivo.PACOTE_INVALIDO, "$detalheSoc versao=$versao")
        }
        // v2 do turbo só serve a rota híbrida; v3 serve as duas.
        if (contrato.id == TURBO.id && versao == contrato.versaoAnterior && hardwarePedido == Rota.NPU) {
            return Admissao(Rota.NPU_CPU, Motivo.ADMITIDO, "$detalheSoc versao=$versao rota=htp-cpu")
        }
        return Admissao(hardwarePedido, Motivo.ADMITIDO, "$detalheSoc versao=${versao ?: contrato.versao}")
    }

    /**
     * Escolha salva ainda válida para o modelo? `false` quando o usuário escolheu
     * `NPU→CPU` e o modelo efetivo não oferece a rota: a tela pede escolha válida
     * e **não** regrava a preferência sem consentimento.
     */
    fun escolhaValida(modeloId: String?, hardware: Rota): Boolean {
        val contrato = contratoDe(modeloId) ?: return hardware == Rota.CPU
        return hardware in contrato.rotas
    }

    // ---------------------------------------------------------------- manifesto

    /** Item do manifesto do pacote. */
    data class ItemManifesto(val nome: String, val papel: String, val bytes: Long, val sha256: String) {
        val extensao: String get() = nome.substringAfterLast('.', "").lowercase()
    }

    /** Manifesto validado do pacote de um modelo. */
    data class Manifesto(
        val modelo: String,
        val versao: String,
        val melBins: Int,
        val cachePosicoes: Int,
        val cacheSelfPassado: Int,
        val itens: List<ItemManifesto>,
    ) {
        /** Item do papel e extensão pedidos — nunca "o primeiro do papel". */
        fun item(papel: String, extensao: String): ItemManifesto? =
            itens.firstOrNull { it.papel == papel && it.extensao == extensao.lowercase() }

        fun bytesDescompactados(): Long = itens.sumOf { it.bytes }
    }

    /** Recusa do manifesto com motivo estável (vai para log e para a CPU). */
    class RecusaManifesto(val motivo: String) : IllegalArgumentException(motivo)

    private const val SCHEMA_V1 = "sig-whisper-npu-pacote/v1"
    private const val SCHEMA_V2 = "sig-whisper-npu-pacote/v2"

    /**
     * Lê e valida o manifesto do pacote contra o [contrato] do modelo.
     *
     * Regras (todas recusam, nenhuma "conserta"):
     * - schema conhecido e coerente com o tipo do contrato (v2 = float, v1 = W8A16);
     * - `modelo` igual ao do contrato — pacote trocado entre modelos é recusa;
     * - `mel_bins` igual ao do contrato (80 nos menores, 128 no turbo);
     * - cache 200/199, como o contrato da rota;
     * - **um** arquivo por (papel, extensão) exigido: duplicata, ausência e papel
     *   desconhecido recusam; a ordem da lista não importa;
     * - bytes > 0 e SHA-256 de 64 dígitos hexadecimais.
     */
    fun lerManifesto(texto: String, contrato: Contrato): Manifesto {
        val raiz = runCatching { JSONObject(texto) }.getOrElse { throw RecusaManifesto("json_invalido") }
        val schema = raiz.optString("schema")
        if (schema != SCHEMA_V1 && schema != SCHEMA_V2) throw RecusaManifesto("schema:$schema")
        val tipoFloat = schema == SCHEMA_V2
        if (tipoFloat != (contrato.tipo == TipoPacote.FLOAT_FP16)) {
            throw RecusaManifesto("tipo_pacote:$schema")
        }
        val modelo = raiz.optString("modelo")
        if (modelo != contrato.id) throw RecusaManifesto("modelo_trocado:$modelo")
        val mel = raiz.optInt("mel_bins", -1)
        if (mel != contrato.melBins) throw RecusaManifesto("mel_bins:$mel")
        val posicoes = raiz.optInt("cache_posicoes", -1)
        val passado = raiz.optInt("cache_self_passado", -1)
        if (posicoes != POSICOES_CACHE || passado != POSICOES_PASSADO) {
            throw RecusaManifesto("cache:$posicoes/$passado")
        }
        val versao = raiz.optString("versao").ifBlank { contrato.versao }
        val exigidos = contrato.arquivosDe(versao)
        val lista = raiz.optJSONArray("arquivos") ?: throw RecusaManifesto("sem_arquivos")
        val itens = ArrayList<ItemManifesto>(lista.length())
        for (i in 0 until lista.length()) {
            val o = lista.optJSONObject(i) ?: throw RecusaManifesto("arquivo_$i")
            val nome = o.optString("nome")
            val papel = o.optString("papel")
            val bytes = o.optLong("bytes", -1L)
            val sha = o.optString("sha256")
            if (nome.isBlank() || papel.isBlank()) throw RecusaManifesto("arquivo_$i")
            if (bytes <= 0L) throw RecusaManifesto("bytes:$nome")
            if (sha.length != 64 || sha.any { it !in "0123456789abcdefABCDEF" }) {
                throw RecusaManifesto("sha:$nome")
            }
            itens.add(ItemManifesto(nome, papel, bytes, sha.lowercase()))
        }
        val porChave = itens.groupBy { it.papel to it.extensao }
        for ((chave, grupo) in porChave) {
            if (grupo.size > 1) throw RecusaManifesto("duplicado:${chave.first}/${chave.second}")
        }
        for (esperado in exigidos) {
            val achado = porChave[esperado.papel to esperado.extensao]
                ?: throw RecusaManifesto("ausente:${esperado.papel}/${esperado.extensao}")
            if (achado.size != 1) throw RecusaManifesto("duplicado:${esperado.papel}/${esperado.extensao}")
        }
        val permitidas = exigidos.map { it.papel to it.extensao }.toSet()
        for (item in itens) {
            if ((item.papel to item.extensao) !in permitidas) {
                throw RecusaManifesto("papel_desconhecido:${item.papel}/${item.extensao}")
            }
        }
        return Manifesto(modelo, versao, mel, posicoes, passado, itens)
    }

    /**
     * Confere o conteúdo extraído contra o manifesto, sem tocar em disco: recebe
     * tamanhos e hashes já medidos. Devolve `null` quando está tudo certo ou o
     * motivo estável da recusa (mesmo formato de [WhisperOrtNpuPacote.conferirArquivos]).
     */
    fun conferirConteudo(
        manifesto: Manifesto,
        tamanhos: Map<String, Long>,
        hashes: Map<String, String>,
    ): String? {
        for (item in manifesto.itens) {
            val tamanho = tamanhos[item.nome] ?: return "ausente:${item.nome}"
            if (tamanho != item.bytes) return "tamanho:${item.nome}:$tamanho!=${item.bytes}"
        }
        for (item in manifesto.itens) {
            val hash = hashes[item.nome] ?: return "ausente:${item.nome}"
            if (!hash.equals(item.sha256, ignoreCase = true)) return "sha:${item.nome}"
        }
        return null
    }

    // -------------------------------------------------------------------- cache

    /** Posições do cache de self-attention do decoder (R127/R128). */
    const val POSICOES_CACHE = 200

    /** Posições de passado do cache self (o manifesto publica `cache_self_passado`). */
    const val POSICOES_PASSADO = 199

    /** Última posição cujo passo ainda cabe no cache de 199 posições de passado. */
    const val ULTIMA_POSICAO_VALIDA = POSICOES_PASSADO - 1

    /** Semântica da posição no cache — a mesma para as duas famílias de pacote. */
    enum class Posicao {
        /** 0..198: o passo cabe no cache e pode rodar na HTP. */
        VALIDA,

        /** 199: limite — o guarda refaz a janela no decoder da CPU, com aviso. */
        LIMITE,

        /** 200 em diante: fora do cache; a janela é nova e o cache não é reusado. */
        FORA_DO_CACHE,
    }

    fun posicaoCache(posicao: Int): Posicao = when {
        posicao < 0 -> Posicao.FORA_DO_CACHE
        posicao <= ULTIMA_POSICAO_VALIDA -> Posicao.VALIDA
        posicao == ULTIMA_POSICAO_VALIDA + 1 -> Posicao.LIMITE
        else -> Posicao.FORA_DO_CACHE
    }

    // ------------------------------------------------------------- chaves/plano

    /** Chave do pacote: modelo + versão. */
    fun chavePacote(modeloId: String, versao: String): String = "$modeloId|v$versao"

    /** Raiz pública dos objetos (mesma do pacote QAIRT e dos W8A16 publicados). */
    const val BASE_R2 = "https://pub-6476622beda24c82875cb84f11f660ea.r2.dev/"

    /**
     * Chave do objeto do ZIP do modelo, no padrão já publicado:
     * `packages/<familia>/sm8550/<versao>/sig-whisper-<nomeBase>-sm8550-v<versao>.zip`.
     */
    fun chaveDoPacote(contrato: Contrato, versao: String = contrato.versao): String =
        "packages/${contrato.familia}/sm8550/$versao/sig-whisper-${contrato.nomeBase}-sm8550-v$versao.zip"

    /** URL pública do ZIP do modelo. */
    fun urlDoPacote(contrato: Contrato, versao: String = contrato.versao): String =
        BASE_R2 + chaveDoPacote(contrato, versao)

    /**
     * Chave da sessão: modelo + versão + hash do ZIP + rota. Trocar qualquer um
     * dos quatro abre sessão nova — nunca reaproveita a sessão de outro modelo.
     */
    fun chaveSessao(modeloId: String, versao: String, zipSha256: String, rota: Rota): String =
        "$modeloId|v$versao|${zipSha256.take(12)}|${rota.id}"

    /** Item do plano de download. */
    data class ItemDownload(val nome: String, val bytes: Long, val url: String = "")

    /** Plano de download do modelo, com bytes reais do ZIP. */
    data class Plano(val itens: List<ItemDownload>) {
        val totalBytes: Long get() = itens.sumOf { it.bytes }

        /** Total em MB decimais (1 MB = 1.000.000 bytes), com vírgula decimal. */
        val totalMbDecimal: String get() = mbDecimal(totalBytes)
    }

    /** Formata bytes em MB decimais com uma casa e vírgula (pt-BR). */
    fun mbDecimal(bytes: Long): String {
        val decimos = (bytes * 10 + 500_000) / 1_000_000
        return "${decimos / 10},${decimos % 10} MB"
    }

    /**
     * Plano de download do modelo. O QAIRT só entra quando ainda não está
     * instalado; o pacote do modelo nunca repete as bibliotecas do runtime.
     */
    fun planoDeDownload(
        modeloId: String?,
        qairtInstalado: Boolean,
        bytesQairt: Long,
        nomeZipQairt: String = "sig-qairt-arm64-v8a-v1.zip",
    ): Plano {
        val contrato = contratoDe(modeloId) ?: return Plano(emptyList())
        val itens = ArrayList<ItemDownload>(2)
        itens.add(
            ItemDownload(
                "sig-whisper-${contrato.nomeBase}-sm8550-v${contrato.versao}.zip",
                contrato.zipBytes,
                urlDoPacote(contrato),
            ),
        )
        if (!qairtInstalado) itens.add(ItemDownload(nomeZipQairt, bytesQairt))
        return Plano(itens)
    }
}
