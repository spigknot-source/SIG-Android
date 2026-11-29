package br.gov.sp.pcsp.launcher

/**
 * Resumo legível ao fim de uma transcrição (adendo R10 §5).
 *
 * Regras que este arquivo garante (e que a UI apenas exibe):
 *  - **Modelo**: o efetivamente usado no job, congelado no encerramento.
 *  - **Hardware**: rótulo da execução efetiva informado pelo motor.
 *  - **Quantidade**: fontes concluídas (um streaming = uma fonte), não janelas,
 *    segmentos ou tokens. Em lote, separa concluídos de total.
 *  - **Duração**: áudio efetivamente processado, somado sem overlaps/padding.
 *  - **Tempo**: relógio monotônico, marcos de processamento; `null` quando a rota
 *    não permite medir com fidelidade (vira "indisponível", nunca número inventado).
 *  - **Eficiência**: duração / tempo, até três casas, sem NaN/Infinity/divisão por
 *    zero; derivada, nunca acumulada de tarefas sobrepostas.
 *  - **Status**: Concluído, Parcial, Cancelado ou Erro — sempre com os dados
 *    realmente disponíveis.
 */
data class WhisperResumo(
    val modelo: String?,
    val hardware: String,
    val concluidos: Int,
    val total: Int,
    val duracaoAudioMs: Long?,
    val tempoProcessamentoMs: Long?,
    val status: WhisperResumoStatus,
    val streaming: Boolean = false,
) {

    /** Eficiência declarada, ou `null` quando falta dado confiável. */
    val eficiencia: Double?
        get() {
            val dur = duracaoAudioMs ?: return null
            val tempo = tempoProcessamentoMs ?: return null
            if (tempo <= 0L || dur <= 0L) return null
            return dur.toDouble() / tempo.toDouble()
        }

    /** Linhas exatamente na ordem do exemplo da ordem, com indisponíveis explícitos. */
    fun linhas(): List<String> {
        val qtd = if (total > concluidos) "$concluidos de $total" else concluidos.toString()
        val qtdComStreaming = if (streaming) "$qtd (Streaming)" else qtd
        return listOf(
            "Modelo: ${modelo?.takeIf { it.isNotBlank() } ?: INDISPONIVEL}",
            "Hardware: ${hardware.takeIf { it.isNotBlank() } ?: INDISPONIVEL}",
            "Áudios transcritos: $qtdComStreaming",
            "Total de áudio transcrito: ${formatarDuracao(duracaoAudioMs)}",
            "Tempo de processamento: ${formatarTempo(tempoProcessamentoMs)}",
            "Eficiência: ${formatarEficiencia(eficiencia)}",
            "Status: ${status.rotulo}",
        )
    }

    fun texto(): String = linhas().joinToString("\n")

    companion object {
        const val INDISPONIVEL = "indisponível"

        /**
         * Hardware a partir da identidade **tipada** da rota (`WhisperBackend`:
         * CPU, GPU+Vulkan, GPU+OpenCL). Rótulo desconhecido ou genérico NÃO é
         * ecoado nem promovido: vira `indisponível` (nunca "npu" por eco, nunca
         * "gpu" genérico virando Vulkan).
         */
        fun hardwareDe(motor: String?): String {
            val bruto = motor?.trim().orEmpty()
            if (bruto.isEmpty()) return INDISPONIVEL
            // O1-R1 B4-fix (multirrota): "CPU+NPU (HTP FP16)" normaliza parte
            // a parte; qualquer parte irreconhecível contamina o todo.
            // Exceção: os rótulos WCPP usam "+" como SEPARADOR interno
            // ("GPU+Vulkan", "GPU+OpenCL") e têm regra própria abaixo.
            val mLower = bruto.lowercase()
            // R16/§5 — híbrido do laboratório ("GPU (QNN enc) + CPU (dec)"):
            // identidade por estágio, preservada integral (com espaços).
            if (mLower.startsWith("gpu (qnn")) return bruto
            if ("+" in bruto && mLower != "gpu+vulkan" && mLower != "gpu+opencl") {
                val partes = bruto.split("+").map { hardwareDe(it) }
                return if (partes.all { it != INDISPONIVEL }) partes.joinToString("+") else INDISPONIVEL
            }
            // Complemento de pedido ("EFETIVO (pedido X)"): o efetivo manda.
            val semPedido = bruto.replace(Regex("\\s*\\(pedido .+\\)\\s*$", RegexOption.IGNORE_CASE), "").trim()
            if (semPedido.length != bruto.length) return hardwareDe(semPedido.ifEmpty { null })
            val m = bruto.lowercase()
            return when {
                m == "cpu" -> "CPU"
                // R14/§1.1 — o recibo ORT guarda o hardware EFETIVO do job, que pode
                // trazer detalhe ("CPU (6 threads)"). Preserva o sufixo em vez de
                // jogar tudo para "indisponível".
                m.startsWith("cpu ") -> "CPU" + bruto.substring(3)
                m == "gpu+vulkan" || m == "vulkan" || m == "gpu (vulkan)" -> "GPU (Vulkan)"
                m == "gpu+opencl" || m == "opencl" || m == "gpu (opencl)" -> "GPU (OpenCL)"
                // R16/§5 — híbrido do laboratório: encoder QNN GPU + decoder CPU.
                // Preserva o rótulo completo (identidade por estágio, não é "GPU" puro).
                m.startsWith("gpu (qnn") -> bruto
                // O1-R1 B4 (DEF-ORT-006) — rótulos ORT EFETIVOS do recibo.
                // Pedido ("Onnx RT / ... (pedido)") nunca casa aqui: continua
                // indisponível quando não há efetivo. "npu" sozinho continua
                // indisponível (WCPP nunca produz; ORT efetivo vem qualificado).
                m == "npu→cpu" || m == "npu->cpu" || m == "htp-cpu" || m == "htp_cpu" || m == "npu-cpu" -> "NPU→CPU"
                m == "npu fp16" || m == "npu (htp fp16)" || m == "htp fp16" || m == "htp" -> "NPU (HTP FP16)"
                m == "npu w8a16" || m == "npu (htp w8a16)" || m == "htp w8a16" -> "NPU (HTP W8A16)"
                else -> INDISPONIVEL
            }
        }

        /**
         * O1-R1 B4 — rótulo EFETIVO a partir da rota (`htp`/`cpu`/`htp-cpu`)
         * com o modelo para desambiguar FP16/W8A16, como `rotuloHardware`.
         */
        fun rotuloEfetivo(rota: String?, modelo: String?): String {
            val r = rota?.trim().orEmpty().lowercase()
            if (r.isEmpty()) return INDISPONIVEL
            // Rótulo de exibição já pronto (recibo de arquivo): normaliza.
            if (r.contains(" ") || r.contains("→") || r.contains("(")) return hardwareDe(rota)
            if (r == "cpu") return "CPU"
            if (r == "htp-cpu" || r == "htp_cpu" || r == "npu-cpu") return "NPU→CPU"
            if (r == "htp" || r == "npu") {
                val tipo = runCatching { WhisperNpuModelos.contratoDe(modelo)?.tipo }.getOrNull()
                return if (tipo == WhisperNpuModelos.TipoPacote.W8A16) "NPU (HTP W8A16)"
                else "NPU (HTP FP16)"
            }
            return hardwareDe(rota)
        }

        /**
         * O1-R3/B3.2 — composição do hardware EFETIVO do job atual.
         * - `rotas` vazias = sem recibo: `indisponível` (genuíno).
         * - Ordem pela ROTA DOMINANTE: a rota com mais trechos primeiro (empate
         *   mantém a ordem de primeira aparição), cada rota com a contagem de
         *   trechos que ela atendeu — ex.: `NPU (HTP FP16) · 32 trechos + CPU ·
         *   1 trecho`. O fallback continua visível; nada é escondido.
         * - `pedido` (ex. `NPU`) vai como complemento (`... (pedido X)`), nunca
         *   no lugar do efetivo.
         */
        fun comporHardware(
            rotas: Collection<String>,
            modelo: String?,
            pedido: String?,
        ): String {
            val rotulos = rotas.map { rotuloEfetivo(it, modelo) }
                .filter { it != INDISPONIVEL }
            if (rotulos.isEmpty()) return INDISPONIVEL
            // Contagem por rota, preservando a primeira aparição para o empate.
            val contagem = LinkedHashMap<String, Int>()
            for (r in rotulos) contagem[r] = (contagem[r] ?: 0) + 1
            // `sortedWith` é ESTÁVEL: empate conserva a ordem de aparição.
            val efetivo = contagem.entries
                .sortedWith(compareByDescending { it.value })
                .joinToString(" + ") { (rotulo, n) ->
                    "$rotulo · $n ${if (n == 1) "trecho" else "trechos"}"
                }
            val ped = pedido?.trim().orEmpty()
            if (ped.isEmpty() || ped.equals(efetivo, ignoreCase = true)) return efetivo
            return "$efetivo (pedido $ped)"
        }

        /** Sufixo de contagem do rótulo composto (`· 2 trechos`). */
        private val TRECHOS = Regex("·\\s*(\\d+)\\s+trechos?$")

        /**
         * O1-R4/B2 — hardware do CARTÃO a partir do efetivo já composto.
         *
         * `comporHardware` devolve um rótulo de exibição (com a contagem de
         * trechos por rota). Re-normalizar esse texto com [hardwareDe] devolvia
         * `indisponível` e apagava a contagem — o cartão do ao vivo ORT
         * (`DEF-ORT-009`) mostrava `Hardware: indisponível` mesmo com o recibo
         * cheio. Aqui o efetivo composto é a fonte: `null` cai no rótulo bruto
         * (comportamento anterior dos caminhos sem composição).
         *
         * O composto é validado parte a parte (rótulo por [hardwareDe], contagem
         * positiva): texto fora do contrato vira `indisponível`, nunca eco.
         */
        fun hardwareDoCartao(efetivo: String?, rotuloBruto: String?): String {
            val composto = efetivo?.trim().orEmpty()
            if (composto.isEmpty()) return hardwareDe(rotuloBruto)
            val partes = composto.split(Regex("\\s\\+\\s")).map { it.trim() }.filter { it.isNotEmpty() }
            if (partes.isEmpty()) return INDISPONIVEL
            val normalizadas = ArrayList<String>(partes.size)
            for (parte in partes) {
                val trechos = TRECHOS.find(parte)
                val rotulo = if (trechos != null) parte.substring(0, trechos.range.first).trim() else parte
                val n = trechos?.groupValues?.getOrNull(1)?.toIntOrNull()
                val normalizado = hardwareDe(rotulo)
                if (normalizado == INDISPONIVEL) return INDISPONIVEL
                if (n == null) {
                    normalizadas.add(normalizado)
                } else {
                    if (n <= 0) return INDISPONIVEL
                    normalizadas.add("$normalizado · $n ${if (n == 1) "trecho" else "trechos"}")
                }
            }
            return normalizadas.joinToString(" + ")
        }

        /** mm:ss para durações de áudio; acima de 1 h vira h:mm:ss. */
        fun formatarDuracao(ms: Long?): String {
            if (ms == null || ms < 0) return INDISPONIVEL
            val totalS = ms / 1000.0
            // o exemplo da ordem mostra 60 s (não 1:00): segundos até 60 s inclusive
            if (totalS <= 60.0) return formatarSegundos(totalS)
            val s = (ms + 500) / 1000
            val h = s / 3600
            val m = (s % 3600) / 60
            val seg = s % 60
            return if (h > 0) "%d:%02d:%02d".format(h, m, seg)
            else "%d:%02d".format(m, seg)
        }

        /** Tempo de processamento com uma casa até 10 s, senão segundos inteiros. */
        fun formatarTempo(ms: Long?): String {
            if (ms == null || ms < 0) return INDISPONIVEL
            val s = ms / 1000.0
            return if (s < 10.0) "%.1f s".format(java.util.Locale.US, s).replace('.', ',')
            else "${Math.round(s)} s"
        }

        private fun formatarSegundos(s: Double): String {
            val txt = if (s < 10.0) "%.1f".format(java.util.Locale.US, s).replace('.', ',')
            else "${Math.round(s)}"
            return "$txt s"
        }

        /**
         * Até três casas, separador decimal vírgula, sem NaN/Infinity.
         * Ex.: 60/20 = "3,000"; 40/30 = "1,333".
         */
        fun formatarEficiencia(v: Double?): String {
            if (v == null || v.isNaN() || v.isInfinite() || v <= 0.0) return INDISPONIVEL
            val texto = String.format(java.util.Locale.US, "%.3f", v).replace('.', ',')
            return "${texto}x"
        }
    }
}

enum class WhisperResumoStatus(val rotulo: String) {
    CONCLUIDO("Concluído"),
    PARCIAL("Parcial"),
    CANCELADO("Cancelado"),
    ERRO("Erro"),
}
