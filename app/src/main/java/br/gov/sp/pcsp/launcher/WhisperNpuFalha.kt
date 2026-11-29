package br.gov.sp.pcsp.launcher

/**
 * R133/T02 (B4) — classificação da falha da rota NPU por FASE e por TIPO.
 *
 * Defeito apontado pela revisão (B4): com `compartilhada = true` o
 * `registrarFalha` também incrementava `falhas:<identidade do modelo>`
 * persistido. Três processos com o QAIRT quebrado desligavam o MODELO para
 * sempre — e a classificação era textual (`motivo.contains("qairt")`), então um
 * caminho `…qairt…` na mensagem de uma falha de grafo virava falha de runtime.
 *
 * A regra agora é explícita e não olha a mensagem:
 *
 * - **carregar o runtime** (dlopen/`UnsatisfiedLinkError`/biblioteca QNN) é falha
 *   do RUNTIME COMPARTILHADO: vai para a chave própria persistida
 *   ([CHAVE_RUNTIME]) e **não** incrementa `falhas:<modelo>`;
 * - **abrir ou rodar o grafo** é falha do PACOTE do modelo, mesmo que o texto do
 *   erro cite um caminho do QAIRT: o escopo vem da FASE, não da substring;
 * - o tipo do erro entra como rótulo estável (classe do `Throwable`, nunca parte
 *   da mensagem), para o diagnóstico não depender de texto de biblioteca.
 *
 * A contagem é feita uma única vez por processo pelo chamador
 * (`WhisperOrtHtpRota.contouFalhaNesteProcesso`): fábrica e produtor não podem
 * contar a mesma falha duas vezes.
 */
object WhisperNpuFalha {

    /** Chave persistida da falha de runtime compartilhado (independente de modelo). */
    const val CHAVE_RUNTIME = "falhas:runtime"

    /** Em que ponto da operação a falha aconteceu. */
    enum class Fase {
        /** `System.loadLibrary`/dlopen do runtime (QNN/ORT) — compartilhado. */
        CARREGAR_RUNTIME,

        /** Criação da sessão e abertura do grafo do modelo. */
        ABRIR_GRAFO,

        /** Execução do grafo já aberto. */
        RODAR_GRAFO,
    }

    /** De quem é a falha. */
    enum class Escopo {
        /** Runtime compartilhado por todos os modelos do processo. */
        RUNTIME_COMPARTILHADO,

        /** Pacote/identidade de UM modelo. */
        PACOTE,
    }

    data class Classificacao(
        val escopo: Escopo,
        val fase: Fase,
        /** Chave de preferência onde a contagem deve ser gravada. */
        val chave: String,
        /** Rótulo estável para log/recibo (nunca texto de usuário). */
        val rotulo: String,
    )

    /**
     * Classifica a falha. [identidade] é a chave do modelo (vazia na carga de
     * runtime, que não pertence a modelo nenhum).
     */
    fun classificar(fase: Fase, erro: Throwable?, identidade: String = ""): Classificacao {
        val tipo = tipoDe(erro)
        return when (fase) {
            Fase.CARREGAR_RUNTIME -> Classificacao(
                escopo = Escopo.RUNTIME_COMPARTILHADO,
                fase = fase,
                chave = CHAVE_RUNTIME,
                rotulo = "runtime:$tipo",
            )
            Fase.ABRIR_GRAFO, Fase.RODAR_GRAFO -> Classificacao(
                escopo = Escopo.PACOTE,
                fase = fase,
                chave = WhisperOrtHtpRota.chaveDeFalhas(identidade),
                rotulo = "pacote:${fase.name.lowercase()}:$tipo",
            )
        }
    }

    /**
     * Rótulo do TIPO do erro — só a classe (e a classe da causa), sem mensagem.
     *
     * `UnsatisfiedLinkError` e `NoClassDefFoundError` carregam o nome da lib na
     * mensagem, mas o tipo já basta; usar o texto reintroduziria a classificação
     * por substring que este objeto existe para eliminar.
     */
    fun tipoDe(erro: Throwable?): String {
        if (erro == null) return "sem_erro"
        val causa = erro.cause
        return if (causa != null && causa !== erro) {
            "${erro.javaClass.simpleName}/${causa.javaClass.simpleName}"
        } else {
            erro.javaClass.simpleName
        }
    }

    /** `true` quando a falha é do runtime compartilhado (não desliga modelo). */
    fun ehRuntimeCompartilhado(fase: Fase): Boolean = fase == Fase.CARREGAR_RUNTIME

    /**
     * `true` quando a falha desta fase pode desligar o PACOTE (contador por
     * identidade). Falha de grafo continua sendo do pacote mesmo com caminho do
     * QAIRT na mensagem.
     */
    fun desligaPacote(fase: Fase): Boolean = fase == Fase.ABRIR_GRAFO || fase == Fase.RODAR_GRAFO
}
