package br.gov.sp.pcsp.launcher

/*
 * R129/T03c — BACKEND float (tiny/base) da rota NPU do PRODUTO.
 *
 * Porte do laboratorio da R128 (`WhisperNpuR128Backend`), onde a rota foi
 * qualificada no PJA110: encoder EPContext entrega as K/V cruzadas direto ao
 * decoder (sem projetor), cache self 200/199 e realimentacao direta.
 *
 * Diferencas para o laboratorio, todas de PRODUTO:
 *  - as sessoes EPContext abrem por `WhisperOrtHtpSessoesOrt.abrir` (mesmas
 *    opcoes do turbo, um unico lugar);
 *  - o fallback para os decoders CPU e OPCIONAL e, nos menores, e `null`: a
 *    ordem da R129 nao oferece `NPU->CPU` para eles, entao o guarda de fim de
 *    cache FALHA com motivo em vez de trocar de rota em silencio;
 *  - `melBinsDetectados` vem do manifesto (80 no tiny/base), nao de constante.
 */
import ai.onnxruntime.OnnxJavaType
import ai.onnxruntime.OnnxTensor
import ai.onnxruntime.OrtEnvironment
import ai.onnxruntime.OrtLoggingLevel
import ai.onnxruntime.OrtSession
import ai.onnxruntime.TensorInfo
import java.io.File
import java.nio.ByteBuffer
import java.nio.ByteOrder

/**
 * R128/T03.1 — backend HTP do laço de geração para o pacote **float** em que o
 * encoder já entrega as K/V cruzadas.
 *
 * Por que um backend novo, e não um parâmetro no da R127: no pacote v1 o
 * [backend quantizado da R127] roda um grafo "projetor" entre encoder e decoder e
 * traduz **códigos** entre encodings diferentes (o `tiny`/`base` têm escala
 * própria na saída do cache e nas cruzadas). No pacote oficial FP16 não há
 * projetor nem encoding: são oito saídas de encoder (K/V `cross` por camada,
 * fp16 little-endian) que o decoder consome *como estão*. Reaproveitar o laço
 * quantizado exigiria `escala`/`offset` inventados e um projetor de mentira.
 *
 * O que foi preservado de propósito, para a célula ser derivada da R127 com o
 * mínimo de mudança: a superfície pública (`rota`, `melBinsDetectados`, `encode`,
 * `start`, `step`, `close`), os contadores (`voltasCpu`, `passosHtp`, …), os
 * diagnostics (`contadores()`, `metricas()`, `ultimasCruzadas`,
 * `feedsPrimeiroPasso`…) e a configuração de sessão do HTP.
 *
 * Três nomes da R127 deixam de ter sentido em float e ficam devolvendo vazio,
 * documentados no membro: `projetorEntrada` e `codigosDaJanela()` (não existe
 * projetor nem "hidden quantizado" único) e `projecoes` (contador do projetor).
 * `ultimasCruzadas` **passa a ser** as saídas do encoder — que são exatamente as
 * K/V cruzadas entregues ao decoder, o `enc_out_*` da fase de identidade.
 *
 * **Zero voltas para a CPU por desenho.** O único caminho de volta é o guarda de
 * fim de cache (`posicao >= cache_self_passado`), herdado da R127: quando ele
 * dispara, o passo conta em `voltasCpu` e a janela inteira é refeita no decoder
 * ORT CPU do mesmo modelo — nunca uma conversão silenciosa no meio da geração.
 */
class WhisperOrtHtpFloatBackend(
    private val pacote: PacoteFloat,
    private val wrapperEncoder: File,
    private val wrapperDecoder: File,
    private val dirQairt: File,
    private val arco: String,
    private val decodersCpu: (() -> WhisperOrtBackend)? = null,
    /** Projetor opcional: o pacote float não tem, então o normal é `null`. */
    private val wrapperProjetor: File? = null,
    /** T02: guarda feeds e saídas do PRIMEIRO passo do decoder (bytes exatos). */
    private val capturarPrimeiroPasso: Boolean = false,
) : WhisperOrtBackend {

    init {
        require(pacote.cruzadasNoEncoder) {
            "backend float exige cruzadas_no_encoder no manifesto: sem projetor, " +
                "as K/V cruzadas têm de sair do encoder"
        }
        require(wrapperProjetor == null) {
            "pacote float não tem projetor: passe wrapperProjetor nulo"
        }
    }

    private class Entrada(
        val nome: String,
        val buffer: ByteBuffer,
        val forma: LongArray,
        val tipo: OnnxJavaType,
        val bytesPorElemento: Int,
    ) {
        val elementos: Int get() = forma.fold(1L) { a, d -> a * d }.toInt()
        val capacidade: Int get() = elementos * bytesPorElemento
    }

    /** Instantâneo dos contadores acumulados do processo (o harness diferencia). */
    data class Contadores(
        val janelas: Int,
        val projecoes: Int,
        val tokensPrompt: Int,
        val passosHtp: Int,
        val voltasCpu: Int,
        val passosCpu: Int,
        val encodes: Int,
        val nsEncoder: Long,
        val nsProjetor: Long,
        val nsCruzadas: Long,
        val nsPromptRun: Long,
        val nsPassosRun: Long,
        val nsRealimentacao: Long,
        val nsLogits: Long,
    )

    private val env: OrtEnvironment = OrtEnvironment.getEnvironment(
        OrtLoggingLevel.ORT_LOGGING_LEVEL_WARNING, "R128-FLOAT",
    )

    private val sessaoEncoderLazy = lazy { abrir(wrapperEncoder) }
    private val sessaoDecoderLazy = lazy { abrir(wrapperDecoder).also { prepararDecoder(it) } }
    private val sessaoEncoder: OrtSession by sessaoEncoderLazy
    private val sessaoDecoder: OrtSession by sessaoDecoderLazy

    private val decodersCpuLazy: Lazy<WhisperOrtBackend>? = decodersCpu?.let { lazy(it) }

    private val entradas = LinkedHashMap<String, Entrada>()
    private val tensoresFixos = LinkedHashMap<String, OnnxTensor>()
    private val tensoresCaches = LinkedHashMap<String, OnnxTensor>()
    private val tensoresZero = LinkedHashMap<String, OnnxTensor>()
    private var tensoresPingB: LinkedHashMap<String, OnnxTensor>? = null
    private var buffersPingB: LinkedHashMap<String, ByteBuffer>? = null
    private var usarPingB = false
    /** `true` quando todos os caches self podem ser realimentados com os bytes crus. */
    private var valFeedbackCru = false

    private var cachesSelf: List<Pair<String, String>> = emptyList()
    /** `true` quando a saída do cache tem o MESMO dtype da entrada (fp16: sempre). */
    private val cacheIgual = LinkedHashMap<String, Boolean>()
    private var nomeEntradaEncoder: String? = null
    private var bufferEntradaEncoder: ByteBuffer? = null

    /** Saídas do encoder da última janela: (nome do tensor, bytes fp16), na ordem do manifesto. */
    private var cruzadasEncode: LinkedHashMap<String, ByteArray> = LinkedHashMap()
    private var fonteDosCodigos: String = "nenhuma"
    /** Log-mel da janela corrente: só o guarda de fim de cache precisa dele. */
    private var melJanela: FloatArray? = null
    private var promptJanela: IntArray? = null
    private val tokensGerados = ArrayList<Int>(256)
    private var posicao = 0
    private var modoCpu = false
    private var resultadoAnterior: OrtSession.Result? = null
    private var ultimosLogits: ByteArray? = null

    /**
     * Bytes que foram ao projetor na última janela. Em float **não existe
     * projetor**: o membro é preservado para a célula da R127 continuar
     * compilando e devolve `null`.
     */
    var projetorEntrada: ByteArray? = null
        private set

    /** K/V cruzadas da última janela, com os bytes que o decoder recebeu (= saída do encoder). */
    var ultimasCruzadas: Map<String, ByteArray> = emptyMap()
        private set

    /** T02 — feeds e saídas do primeiro passo do decoder (uma janela por processo). */
    var feedsPrimeiroPasso: Map<String, ByteArray> = emptyMap()
        private set
    var saidasPrimeiroPasso: Map<String, ByteArray> = emptyMap()
        private set

    /** "direto" | "ping-pong" | "copia". */
    var modoFeedback: String = "direto"
        private set
    var erroFeedback: String? = null
        private set

    override val rota: String get() = WhisperOrtHtpAdmissao.ROTA_HTP

    override val melBinsDetectados: Int get() = pacote.melBins

    // ---- contagens ----
    var janelas: Int = 0
        private set

    /**
     * Contador do projetor na R127. Em float não há projetor: fica em 0 e o
     * `ns_projetor` do recibo é sempre 0. A cópia das cruzadas para o decoder é
     * medida em `nsCruzadas`.
     */
    var projecoes: Int = 0
        private set
    var tokensPrompt: Int = 0
        private set
    var passosHtp: Int = 0
        private set
    var voltasCpu: Int = 0
        private set
    var passosCpu: Int = 0
        private set
    var encodes: Int = 0
        private set
    var nsEncoder: Long = 0L
        private set
    var nsProjetor: Long = 0L
        private set
    var nsCruzadas: Long = 0L
        private set
    var nsPromptRun: Long = 0L
        private set
    var nsPassosRun: Long = 0L
    var nsRealimentacao: Long = 0L
        private set
    var nsLogits: Long = 0L
        private set

    /** Pares de cache reescritos entre passo N e N+1 (em fp16: só a cópia, sem requantizar). */
    var cachesRequantizados: Long = 0L
        private set

    /** K/V cruzadas reescritas do encoder para a entrada do decoder (em fp16: cópia direta). */
    var cruzadasRequantizadas: Long = 0L
        private set

    fun contadores(): Contadores = Contadores(
        janelas, projecoes, tokensPrompt, passosHtp, voltasCpu, passosCpu,
        encodes, nsEncoder, nsProjetor, nsCruzadas, nsPromptRun, nsPassosRun,
        nsRealimentacao, nsLogits,
    )

    fun cpuDecodersCarregados(): Boolean = decodersCpuLazy?.isInitialized() == true

    /**
     * "Códigos" da janela na R127 (a saída do encoder quantizada). Em float o
     * encoder devolve oito tensores K/V e não existe um buffer único: `null`.
     * Use [ultimasCruzadas] para os bytes das saídas do encoder.
     */
    fun codigosDaJanela(): ByteArray? = null

    /**
     * Origem dos bytes entregues ao decoder: sempre `"encoder"` em float — não há
     * requantização entre a saída do encoder e a entrada do decoder.
     */
    fun fonteDosCodigosDaJanela(): String = fonteDosCodigos

    /** Saída fp16 de logits do último passo (prova bit a bit). */
    fun ultimosLogitsBytes(): ByteArray? = ultimosLogits

    /** Bytes das saídas do encoder da última janela, na ordem do manifesto. */
    fun saidasDoEncoder(): Map<String, ByteArray> = cruzadasEncode

    override fun encode(logMel: FloatArray): FloatArray {
        val inicio = System.nanoTime()
        val sessao = sessaoEncoder
        val entrada = pacote.encoder.entradas[0]
        require(logMel.size == entrada.elementos.toInt()) {
            "encoder espera ${entrada.elementos} valores de mel, vieram ${logMel.size}"
        }
        val nome = nomeEntradaEncoder ?: run {
            val primeiro = sessao.inputNames.firstOrNull() ?: error("encoder sem entrada")
            nomeEntradaEncoder = primeiro
            primeiro
        }
        val bytes = WhisperNpuFloatQuant.codificar(logMel, entrada.dtype)
        val buffer = bufferEntradaEncoder ?: ByteBuffer
            .allocateDirect(bytes.size).order(ByteOrder.LITTLE_ENDIAN)
            .also { bufferEntradaEncoder = it }
        require(buffer.capacity() == bytes.size) {
            "encoder espera ${buffer.capacity()} B, codificação produziu ${bytes.size} B"
        }
        buffer.clear()
        buffer.put(bytes)
        buffer.rewind()
        val tipo = tipoDoTensor(entrada, tipoOnnx(sessao, nome))
        val forma = formaDoTensor(sessao, nome)
        val tensor = criarTensor(Entrada(nome, buffer, forma, tipo, bytesPor(tipo)))
        val saidas = LinkedHashMap<String, ByteArray>(pacote.encoder.saidas.size)
        tensor.use { t ->
            sessao.run(mapOf(nome to t)).use { resultado ->
                for (saida in pacote.encoder.saidas) {
                    val valor = resultado.get(saida.nome).orElseThrow {
                        IllegalStateException("encoder sem a saída '${saida.nome}'")
                    } as OnnxTensor
                    val capturado = bytesDe(valor)
                    val esperado = saida.elementos.toInt() *
                        WhisperNpuFloatQuant.bytesPorElemento(saida.dtype)
                    require(capturado.size == esperado) {
                        "${saida.nome}: encoder devolveu ${capturado.size} B, " +
                            "o manifesto diz $esperado B"
                    }
                    saidas[saida.nome] = capturado
                }
            }
        }
        cruzadasEncode = saidas
        fonteDosCodigos = "encoder"
        melJanela = logMel.copyOf()
        nsEncoder += System.nanoTime() - inicio
        encodes++
        // Em float o encoder NÃO devolve um hidden: devolve as K/V cruzadas, que já
        // ficaram guardadas acima. O gerador só repassa este array para `start`.
        return FloatArray(0)
    }

    private fun abrir(wrapper: File): OrtSession =
        WhisperOrtHtpSessoesOrt.abrir(env, wrapper, dirQairt, arco)

    private fun tipoOnnx(sessao: OrtSession, nome: String): OnnxJavaType {
        val info = sessao.inputInfo[nome]?.info as? TensorInfo
            ?: error("sem TensorInfo para $nome")
        return when (info.onnxType) {
            TensorInfo.OnnxTensorType.ONNX_TENSOR_ELEMENT_DATA_TYPE_FLOAT16 -> OnnxJavaType.FLOAT16
            TensorInfo.OnnxTensorType.ONNX_TENSOR_ELEMENT_DATA_TYPE_FLOAT -> OnnxJavaType.FLOAT
            TensorInfo.OnnxTensorType.ONNX_TENSOR_ELEMENT_DATA_TYPE_INT32 -> OnnxJavaType.INT32
            else -> error("wrapper declara ${info.onnxType} para $nome")
        }
    }

    private fun bytesPor(tipo: OnnxJavaType): Int = when (tipo) {
        OnnxJavaType.FLOAT16 -> 2
        OnnxJavaType.FLOAT, OnnxJavaType.INT32 -> 4
        else -> error("tipo de wrapper não suportado: $tipo")
    }

    private fun formaDoTensor(sessao: OrtSession, nome: String): LongArray {
        val info = sessao.inputInfo[nome]?.info as? TensorInfo
            ?: error("sem TensorInfo de $nome")
        return info.shape
    }

    /**
     * O wrapper manda no tipo e o manifesto no dtype. Em float o casamento é 1:1
     * (diferente da R127, onde `UINT16` virava `INT16` no wrapper): tamanho igual
     * com tipo diferente é erro.
     */
    private fun tipoDoTensor(manifesto: NpuTensor, tipoWrapper: OnnxJavaType): OnnxJavaType {
        val esperado = when (manifesto.dtype) {
            WhisperNpuFloatQuant.F16 -> OnnxJavaType.FLOAT16
            WhisperNpuFloatQuant.F32 -> OnnxJavaType.FLOAT
            WhisperNpuFloatQuant.I32 -> OnnxJavaType.INT32
            else -> error("dtype sem tipo de wrapper: ${manifesto.dtype}")
        }
        require(esperado == tipoWrapper) {
            "${manifesto.nome}: manifesto ${manifesto.dtype} exige wrapper $esperado, " +
                "o wrapper declara $tipoWrapper"
        }
        return tipoWrapper
    }

    private fun alocar(nome: String, manifesto: NpuTensor, tipo: OnnxJavaType, forma: LongArray): Entrada {
        val elementos = forma.fold(1L) { a, d -> a * d }.toInt()
        val bytesPor = bytesPor(tipo)
        val expect = manifesto.elementos.toInt() *
            WhisperNpuFloatQuant.bytesPorElemento(manifesto.dtype)
        require(expect == elementos * bytesPor) {
            "$nome: manifesto $expect B != wrapper ${elementos * bytesPor} B"
        }
        val buffer = ByteBuffer.allocateDirect(elementos * bytesPor).order(ByteOrder.LITTLE_ENDIAN)
        return Entrada(nome, buffer, forma, tipo, bytesPor)
    }

    /**
     * Tensor ORT sobre o buffer direto (zero-cópia).
     *
     * O buffer é little-endian e o ORT lê os bytes CRUS do endereço: a ordem do
     * buffer tipado não entra na conta. A vista é criada sem `order(ByteOrder)`
     * de propósito — `ShortBuffer.order(ByteOrder)`/`FloatBuffer.order(ByteOrder)`
     * não existem no `android.jar` do projeto (só o `order()` de leitura), e é a
     * mesma forma que a R127 usa para os caches de 16 bits.
     */
    private fun criarTensor(e: Entrada): OnnxTensor = when (e.tipo) {
        OnnxJavaType.FLOAT16 -> OnnxTensor.createTensor(
            env,
            e.buffer.duplicate().asShortBuffer(),
            e.forma,
            OnnxJavaType.FLOAT16,
        )
        OnnxJavaType.FLOAT -> OnnxTensor.createTensor(
            env,
            e.buffer.duplicate().asFloatBuffer(),
            e.forma,
        )
        OnnxJavaType.INT32 -> OnnxTensor.createTensor(
            env,
            e.buffer.duplicate().asIntBuffer(),
            e.forma,
        )
        else -> error("tipo não suportado em ${e.nome}: ${e.tipo}")
    }

    private fun prepararDecoder(sessao: OrtSession) {
        entradas.clear()
        for (nome in sessao.inputNames) {
            val manifesto = pacote.decoder.entrada(nome)
                ?: error("decoder declara $nome, que o manifesto não conhece")
            val tipo = tipoDoTensor(manifesto, tipoOnnx(sessao, nome))
            val forma = formaDoTensor(sessao, nome)
            entradas[nome] = alocar(nome, manifesto, tipo, forma)
        }
        cachesSelf = sessao.outputInfo.keys
            .filter {
                (it.startsWith("k_cache_self_") || it.startsWith("v_cache_self_")) &&
                    it.endsWith("_out")
            }
            .map { it to it.removeSuffix("_out") + "_in" }
            .filter { it.second in entradas }
        require(cachesSelf.size == pacote.cachesSelf.size) {
            "caches self no grafo ${cachesSelf.size} != manifesto ${pacote.cachesSelf.size}"
        }
        cacheIgual.clear()
        for ((saidaT, entradaT) in cachesSelf) {
            val a = pacote.decoder.saida(saidaT) ?: error("manifesto sem $saidaT")
            val b = pacote.decoder.entrada(entradaT) ?: error("manifesto sem $entradaT")
            cacheIgual[entradaT] = mesmoTensor(a, b)
        }
        // Em float os pares têm o mesmo dtype e a mesma forma: a realimentação
        // crua é o caminho normal (como no `small` da R127), e o modo "copia" só
        // existe como plano B quando a sessão recusa a realimentação direta.
        valFeedbackCru = cacheIgual.values.all { it }
        require("logits" in sessao.outputInfo) { "decoder sem saída logits" }

        // As cruzadas têm de existir como entrada do decoder (o manifesto já
        // garantiu o par com o encoder); aqui só se confere o buffer alocado.
        for ((_, entradaDecoder) in pacote.cruzadas) {
            require(entradaDecoder.nome in entradas) {
                "decoder sem buffer para ${entradaDecoder.nome}"
            }
        }

        val mascara = entradas[pacote.entradaMascara.nome]
            ?: error("decoder sem buffer de máscara")
        require(mascara.elementos == pacote.cachePosicoes) {
            "máscara com ${mascara.elementos} != cache_posicoes ${pacote.cachePosicoes}"
        }

        tensoresFixos.clear()
        for (e in entradas.values) {
            if (cachesSelf.any { it.second == e.nome }) continue
            tensoresFixos[e.nome] = criarTensor(e)
        }
        tensoresCaches.clear()
        for ((_, entrada) in cachesSelf) {
            tensoresCaches[entrada] = criarTensor(entradas.getValue(entrada))
        }
        tensoresZero.clear()
        for ((_, entrada) in cachesSelf) {
            val e = entradas.getValue(entrada)
            val buf = ByteBuffer.allocateDirect(e.capacidade).order(ByteOrder.LITTLE_ENDIAN)
            val zero = Entrada(e.nome, buf, e.forma, e.tipo, e.bytesPorElemento)
            tensoresZero[entrada] = criarTensor(zero)
        }
        check(pacote.decoder.saida("logits") != null) { "manifesto sem logits" }
    }

    private fun zerarCachesDeEntrada() {
        for ((_, nomeEntrada) in cachesSelf) {
            val buf = entradas.getValue(nomeEntrada).buffer
            buf.clear()
            while (buf.hasRemaining()) buf.put(0)
            buf.rewind()
        }
    }

    /**
     * Máscara causal da janela: começa TODA mascarada e cada passo libera a
     * posição corrente a partir da direita (`cachePosicoes - 1 - posicao`), a
     * mesma convenção da R127. Em fp16 o valor mascarado é −infinito — o
     * `finfo.min` do HF é a alternativa se o grafo recusar infinito.
     */
    private fun inicializarMascara(mascara: Entrada) {
        val dtype = pacote.entradaMascara.dtype
        val buf = mascara.buffer
        for (i in 0 until mascara.elementos) {
            WhisperNpuFloatQuant.escrever(buf, i, WhisperNpuFloatQuant.MASCARADO, dtype)
        }
        buf.rewind()
    }

    private fun marcarPosicao(posicao: Int) {
        val mascara = entradas.getValue(pacote.entradaMascara.nome)
        val indice = pacote.cachePosicoes - 1 - posicao
        WhisperNpuFloatQuant.escrever(
            mascara.buffer, indice, 0f, pacote.entradaMascara.dtype,
        )
    }

    /** Abre uma janela: K/V cruzadas do encoder, caches self e máscara. */
    private fun prepararJanela() {
        sessaoDecoder
        resultadoAnterior?.let { runCatching { it.close() } }
        resultadoAnterior = null
        usarPingB = false
        modoFeedback = if (valFeedbackCru) "direto" else "copia"
        if (capturarPrimeiroPasso) {
            feedsPrimeiroPasso = emptyMap()
            saidasPrimeiroPasso = emptyMap()
        }

        val t1 = System.nanoTime()
        val recebidas = LinkedHashMap<String, ByteArray>(pacote.cruzadas.size)
        for ((saida, entrada) in pacote.cruzadas) {
            val bytes = cruzadasEncode[saida.nome]
                ?: error("encode não produziu a saída ${saida.nome}")
            val destino = entradas[entrada.nome] ?: error("decoder não tem a entrada ${entrada.nome}")
            require(bytes.size == destino.capacidade) {
                "${entrada.nome}: encoder ${bytes.size} B != entrada ${destino.capacidade} B"
            }
            destino.buffer.clear()
            destino.buffer.put(bytes)
            destino.buffer.rewind()
            recebidas[saida.nome] = bytes
        }
        cruzadasRequantizadas += recebidas.size
        ultimasCruzadas = recebidas
        projetorEntrada = null
        zerarCachesDeEntrada()
        inicializarMascara(entradas.getValue(pacote.entradaMascara.nome))
        nsCruzadas += System.nanoTime() - t1
        posicao = 0
    }

    private fun prepararIds(token: Int) {
        val ids = entradas.getValue("input_ids").buffer
        ids.putInt(0, token)
        val pos = entradas.getValue("position_ids").buffer
        pos.putInt(0, posicao)
        marcarPosicao(posicao)
    }

    private fun mesmoTensor(a: NpuTensor, b: NpuTensor): Boolean =
        a.dtype == b.dtype && a.forma.contentEquals(b.forma)

    private fun bytesDe(tensor: OnnxTensor): ByteArray {
        val bb = tensor.byteBuffer.duplicate()
        bb.rewind()
        return ByteArray(bb.remaining()).also { bb.get(it) }
    }

    private fun bytesDosTensores(feeds: Map<String, OnnxTensor>): Map<String, ByteArray> {
        val out = LinkedHashMap<String, ByteArray>(feeds.size)
        for ((nome, tensor) in feeds) out[nome] = bytesDe(tensor)
        return out
    }

    private fun bytesDoResultado(resultado: OrtSession.Result): Map<String, ByteArray> {
        val out = LinkedHashMap<String, ByteArray>()
        for (entrada in resultado) out[entrada.key] = bytesDe(entrada.value as OnnxTensor)
        return out
    }

    private fun lerLogits(resultado: OrtSession.Result): FloatArray {
        val t1 = System.nanoTime()
        val tensor = resultado.get("logits").orElseThrow {
            IllegalStateException("decoder sem saída logits no resultado")
        } as OnnxTensor
        val bytes = bytesDe(tensor)
        ultimosLogits = bytes
        val saida = WhisperNpuFloatQuant.decodificar(bytes, pacote.saidaLogits.dtype)
        nsLogits += System.nanoTime() - t1
        return saida
    }

    private fun tensorDaSaida(resultado: OrtSession.Result, nome: String): OnnxTensor =
        resultado.get(nome).orElseThrow {
            IllegalStateException("passo anterior sem a saída $nome")
        } as OnnxTensor

    private fun montarEntradas(): Pair<Map<String, OnnxTensor>, OrtSession.Result?> {
        val anterior = resultadoAnterior
        val feeds = HashMap<String, OnnxTensor>(tensoresFixos.size + cachesSelf.size)
        feeds.putAll(tensoresFixos)
        if (modoFeedback == "direto" && valFeedbackCru) {
            if (anterior == null) {
                feeds.putAll(tensoresZero)
            } else {
                for ((saida, entrada) in cachesSelf) feeds[entrada] = tensorDaSaida(anterior, saida)
            }
            return feeds to anterior
        }
        if (anterior != null) {
            for ((saida, entrada) in cachesSelf) {
                val bytes = bytesDe(tensorDaSaida(anterior, saida))
                val destino = entradas.getValue(entrada).buffer
                require(bytes.size == destino.capacity()) {
                    "$entrada: saída do passo anterior ${bytes.size} B != entrada ${destino.capacity()} B"
                }
                destino.clear()
                destino.put(bytes)
                destino.rewind()
                cachesRequantizados++
            }
        }
        val (tensoresB, buffersB) = conjuntosPing()
        if (usarPingB) {
            for ((_, entrada) in cachesSelf) {
                val origem = entradas.getValue(entrada).buffer
                origem.rewind()
                val destino = buffersB.getValue(entrada)
                destino.clear()
                destino.put(origem.duplicate())
                destino.rewind()
            }
            feeds.putAll(tensoresB)
        } else {
            feeds.putAll(tensoresCaches)
        }
        usarPingB = !usarPingB
        return feeds to anterior
    }

    private fun conjuntosPing(): Pair<LinkedHashMap<String, OnnxTensor>, LinkedHashMap<String, ByteBuffer>> {
        tensoresPingB?.let { return it to requireNotNull(buffersPingB) }
        val tensores = LinkedHashMap<String, OnnxTensor>()
        val buffers = LinkedHashMap<String, ByteBuffer>()
        for ((_, entrada) in cachesSelf) {
            val e = entradas.getValue(entrada)
            val buf = ByteBuffer.allocateDirect(e.capacidade).order(ByteOrder.LITTLE_ENDIAN)
            buffers[entrada] = buf
            tensores[entrada] = criarTensor(Entrada(e.nome, buf, e.forma, e.tipo, e.bytesPorElemento))
        }
        tensoresPingB = tensores
        buffersPingB = buffers
        return tensores to buffers
    }

    private fun rodarPasso(token: Int, prompt: Boolean): FloatArray {
        prepararIds(token)
        val tRealim = System.nanoTime()
        var (feeds, origem) = montarEntradas()
        nsRealimentacao += System.nanoTime() - tRealim

        val tRun = System.nanoTime()
        val capturando = capturarPrimeiroPasso && prompt && posicao == 0
        val resultado = try {
            if (capturando) feedsPrimeiroPasso = bytesDosTensores(feeds)
            sessaoDecoder.run(feeds)
        } catch (falha: Throwable) {
            if (modoFeedback != "direto") throw falha
            if (erroFeedback == null) erroFeedback = "${falha.javaClass.simpleName}: ${falha.message}"
            modoFeedback = "ping-pong"
            resultadoAnterior = origem
            if (origem == null) zerarCachesDeEntrada()
            val par = montarEntradas()
            feeds = par.first
            origem = par.second
            if (capturando) feedsPrimeiroPasso = bytesDosTensores(feeds)
            sessaoDecoder.run(feeds)
        }
        if (capturando) saidasPrimeiroPasso = bytesDoResultado(resultado)
        val runNs = System.nanoTime() - tRun
        if (prompt) {
            tokensPrompt++
            nsPromptRun += runNs
        } else {
            passosHtp++
            nsPassosRun += runNs
        }
        resultadoAnterior = resultado
        origem?.let { runCatching { it.close() } }
        posicao++
        return lerLogits(resultado)
    }

    /**
     * Volta para a CPU: refaz a janela inteira no decoder ORT do produto, do
     * encoder para cá. Só acontece no guarda de fim de cache — o aceite exige 0.
     */
    private fun voltarParaCpu(token: Int): FloatArray {
        val cpuLazy = decodersCpuLazy ?: throw WhisperOrtCapacidadeExcedida(
            "limite:$posicao: cache self do ${pacote.modelo} tem " +
                "${pacote.cacheSelfPassado} posicoes e o modelo nao oferece NPU->CPU " +
                "(o pedido e refeito na CPU pelo produtor, com recibo proprio)",
        )
        modoCpu = true
        voltasCpu++
        if (erroFeedback == null) {
            erroFeedback = "posicao $posicao >= cache_self_passado ${pacote.cacheSelfPassado}: " +
                "volta para a CPU"
        }
        val mel = requireNotNull(melJanela) { "janela sem log-mel para a volta à CPU" }
        val prompt = requireNotNull(promptJanela) { "janela sem prompt para a volta à CPU" }
        val cpu = cpuLazy.value
        // O decoder CPU do produto precisa do hidden do encoder CPU: as K/V
        // cruzadas de fp16 não servem para ele.
        val hiddenCpu = cpu.encode(mel)
        cpu.start(hiddenCpu, prompt)
        for (anterior in tokensGerados) cpu.step(anterior)
        tokensGerados.add(token)
        passosCpu++
        return cpu.step(token)
    }

    override fun start(hidden: FloatArray, prompt: IntArray): FloatArray {
        janelas++
        promptJanela = prompt.copyOf()
        tokensGerados.clear()
        modoCpu = false
        // `hidden` é ignorado de propósito: no pacote float as K/V cruzadas foram
        // produzidas por `encode` e são instaladas aqui.
        prepararJanela()
        var logits = FloatArray(0)
        for (token in prompt) logits = rodarPasso(token, prompt = true)
        return logits
    }

    override fun step(token: Int): FloatArray {
        if (modoCpu) {
            tokensGerados.add(token)
            passosCpu++
            return decodersCpuLazy!!.value.step(token)
        }
        if (posicao >= pacote.cacheSelfPassado) return voltarParaCpu(token)
        tokensGerados.add(token)
        return rodarPasso(token, prompt = false)
    }

    fun metricas(): String = buildString {
        append("janelas=$janelas projecoes=$projecoes tokensPrompt=$tokensPrompt ")
        append("passosHtp=$passosHtp voltasCpu=$voltasCpu passosCpu=$passosCpu ")
        append("modoFeedback=$modoFeedback cru=$valFeedbackCru fonte=$fonteDosCodigos ")
        append("cruzadas=${ultimasCruzadas.size} copiasCruzadas=$cruzadasRequantizadas ")
        append("copiasCache=$cachesRequantizados semProjetor=true ")
        append("nsEncoder=$nsEncoder nsCruzadas=$nsCruzadas ")
        append("nsPromptRun=$nsPromptRun nsPassosRun=$nsPassosRun ")
        append("nsRealimentacao=$nsRealimentacao nsLogits=$nsLogits")
    }

    override fun close() {
        runCatching { resultadoAnterior?.close() }
        resultadoAnterior = null
        if (sessaoDecoderLazy.isInitialized()) runCatching { sessaoDecoder.close() }
        if (sessaoEncoderLazy.isInitialized()) runCatching { sessaoEncoder.close() }
        runCatching { tensoresFixos.values.forEach { it.close() } }
        runCatching { tensoresCaches.values.forEach { it.close() } }
        runCatching { tensoresZero.values.forEach { it.close() } }
        runCatching { tensoresPingB?.values?.forEach { it.close() } }
        decodersCpuLazy?.let { l -> if (l.isInitialized()) runCatching { l.value.close() } }
    }
}