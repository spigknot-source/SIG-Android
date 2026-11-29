package br.gov.sp.pcsp.launcher

/**
 * R130/T02 — PROMOÇÃO atômica do pacote NPU por modelo, como regra pura.
 *
 * A promoção da R129 tinha três defeitos verificados na revisão:
 *
 * 1. apagava o diretório **anterior** quando o `rename` dele para o backup
 *    falhava (vencer a falha destruindo o que já funcionava);
 * 2. copiava o staging **direto sobre o destino ativo** quando o `rename` do
 *    staging falhava (destino meio antigo, meio novo, sem verificação);
 * 3. descartava o backup antes de provar o estado final, sem rollback.
 *
 * A regra agora é explícita e testável sem disco:
 *
 * - o anterior só sai do lugar por `rename` para um backup de nome único; se o
 *   `rename` falhar, a promoção **recusa** e o anterior continua intacto;
 * - o staging só vira destino por `rename` no mesmo volume; **nunca** há cópia
 *   para o destino ativo;
 * - a verificação final roda no destino já promovido; se ela recusar, o novo é
 *   removido, o backup volta por `rename` e o rollback é verificado;
 * - o backup só é apagado **depois** de a verificação final aprovar.
 *
 * Espaço em disco entra na mesma conta: download + extração + backup do anterior
 * + margem. Sem espaço, recusa **antes** de baixar.
 */
object WhisperNpuPromocao {

    /** Margem de folga para metadados do ZIP, staging e escrita do marcador. */
    const val MARGEM_BYTES = 96L * 1024 * 1024

    /**
     * Operações de disco que a promoção precisa — injetáveis para o teste provar
     * cada falha sem tocar em arquivos reais.
     */
    interface Disco {
        fun ehDiretorio(caminho: String): Boolean
        fun existe(caminho: String): Boolean
        fun renomear(de: String, para: String): Boolean
        fun apagar(caminho: String): Boolean

        /** `null` quando o conteúdo do diretório confere; senão o motivo estável. */
        fun verificar(caminho: String): String?
    }

    /** Desfecho da promoção. Nenhum valor implica sucesso por omissão. */
    enum class Desfecho {
        /** Novo pacote ativo e verificado. */
        ATIVADO,

        /** Falhou depois de ativar e o anterior voltou (verificado). */
        REVERTIDO,

        /** Falhou e o rollback também não pôde ser provado — exige intervenção. */
        REVERTIDO_FALHOU,

        /** Recusou ANTES de mexer no destino: o anterior está intacto. */
        RECUSADO,

        /**
         * R132/T02 — o token de cancelamento foi consultado no PONTO ÚNICO
         * (imediatamente antes do primeiro rename) e recusou: nada foi movido,
         * o destino anterior continua onde estava e a preferência NPU não pode
         * ser gravada. Diferente de [RECUSADO] porque a causa é a vontade do
         * usuário, não uma falha de disco.
         */
        CANCELADO,
    }

    data class Resultado(
        val desfecho: Desfecho,
        val detalhe: String,
        /**
         * R133/T02 (B6) — caminho do backup do pacote anterior quando ele ainda
         * existe no disco, `null` quando não havia anterior.
         *
         * O backup **não** é mais apagado dentro de [promover]: a promoção
         * termina antes da verificação final do INSTALADOR, e apagar o único
         * pacote íntegro antes desse julgamento é o que impedia recuperar um
         * `REVERTIDO_FALHOU`. Quem apaga é [descartarBackup], chamado pelo
         * instalador somente depois de a verificação final responder `Pronto`.
         */
        val backupPreservado: String? = null,
    ) {
        val ativado: Boolean get() = desfecho == Desfecho.ATIVADO
    }

    /**
     * Promove [staging] para [destino], guardando o anterior em [backup].
     *
     * [backup] precisa ser um nome NOVO (o chamador usa o carimbo de nano-tempo);
     * se já existir, a promoção recusa em vez de apagar conteúdo alheio.
     *
     * R132/T02 — [cancelado] é consultado **uma única vez**, como primeira coisa
     * depois de saber que existe staging: é o PONTO ÚNICO de cancelamento/commit.
     * Antes desse ponto cancelar mantém o destino anterior e não grava
     * preferência; depois dele a instalação é irreversível pelo usuário e a tela
     * não pode prometer cancelamento retroativo.
     *
     * R132/T02 — em [desfazer] o anterior NUNCA é apagado para "abrir espaço" ao
     * rollback: se ele não puder voltar para o destino, o desfecho é
     * [Desfecho.REVERTIDO_FALHOU] e o backup continua recuperável no disco.
     */
    fun promover(
        staging: String,
        destino: String,
        backup: String,
        disco: Disco,
        cancelado: () -> Boolean = { false },
    ): Resultado {
        if (!disco.ehDiretorio(staging)) {
            return Resultado(Desfecho.RECUSADO, "staging ausente: $staging")
        }
        // PONTO ÚNICO de cancelamento/commit: nenhum rename de destino acontece
        // antes desta linha, e depois dela não há volta.
        if (cancelado()) {
            return Resultado(Desfecho.CANCELADO, "cancelado antes do ponto de commit; destino intacto")
        }
        val tinhaAnterior = disco.ehDiretorio(destino)
        if (tinhaAnterior) {
            if (disco.existe(backup)) {
                return Resultado(Desfecho.RECUSADO, "backup ocupado: $backup")
            }
            if (!disco.renomear(destino, backup)) {
                // NUNCA apagar o anterior para "vencer" a falha de rename.
                return Resultado(Desfecho.RECUSADO, "rename do anterior falhou; anterior intacto")
            }
        }
        if (!disco.renomear(staging, destino)) {
            if (!tinhaAnterior) {
                return Resultado(Desfecho.RECUSADO, "rename do staging falhou; destino ausente")
            }
            return desfazer(backup, destino, disco, "rename do staging falhou")
        }
        val recusa = disco.verificar(destino)
        if (recusa != null) {
            val removido = disco.apagar(destino)
            if (!tinhaAnterior) {
                return Resultado(
                    Desfecho.RECUSADO,
                    "verificacao final recusou: $recusa (novo removido=$removido)",
                )
            }
            return desfazer(backup, destino, disco, "verificacao final recusou: $recusa")
        }
        // R133/T02 (B6) — ATIVADO **sem** apagar o backup. A verificação final é
        // do instalador, DEPOIS desta função: se ela recusar, o backup é o único
        // caminho de volta. O descarte acontece em [descartarBackup].
        return Resultado(
            Desfecho.ATIVADO,
            if (tinhaAnterior) "promovido e verificado; backup preservado ate a verificacao final" else "promovido e verificado",
            backupPreservado = if (tinhaAnterior && disco.ehDiretorio(backup)) backup else null,
        )
    }

    /**
     * R133/T02 (B6) — descarta o backup **depois** da verificação final `Pronto`.
     *
     * Devolve `true` quando não sobrou backup (nada a apagar ou apagado). Falha
     * ao apagar não desfaz o pacote ativo: fica como backup órfão identificado.
     */
    fun descartarBackup(backup: String?, disco: Disco): Boolean {
        if (backup.isNullOrBlank()) return true
        if (!disco.existe(backup)) return true
        return disco.apagar(backup)
    }

    /**
     * Devolve o backup ao destino e PROVA o retorno; nunca o declara sem verificar.
     *
     * R132/T02 — o `apagar(destino)` fica como na R131 de propósito: a revisão
     * levantou a hipótese de que ele pudesse destruir o único pacote íntegro, mas
     * o único valor que ele apaga é o NOVO (o anterior já está no backup) e, se a
     * remoção falhar, o desfecho já é [Desfecho.REVERTIDO_FALHOU] com o backup
     * preservado. Endurecer esse ponto mudaria o detalhe de um desfecho que a
     * R131 já prova como recuperável, sem fechar nenhuma lacuna deste aceite.
     */
    private fun desfazer(backup: String, destino: String, disco: Disco, causa: String): Resultado {
        // O novo já pode ocupar o destino; ele é descartável (o staging é a fonte).
        disco.apagar(destino)
        if (!disco.renomear(backup, destino)) {
            return Resultado(
                Desfecho.REVERTIDO_FALHOU,
                "$causa; rollback nao conseguiu voltar o anterior (recuperavel em $backup)",
            )
        }
        val recusa = disco.verificar(destino)
        return if (recusa == null) {
            Resultado(Desfecho.REVERTIDO, "$causa; anterior restaurado e verificado")
        } else {
            Resultado(Desfecho.REVERTIDO_FALHOU, "$causa; anterior restaurado mas NAO verificado: $recusa")
        }
    }

    /** Espaço necessário: ZIP + extração + backup do pacote atual + margem. */
    fun espacoNecessario(
        zipBytes: Long,
        bytesDescompactados: Long,
        bytesPacoteAnterior: Long,
        margem: Long = MARGEM_BYTES,
    ): Long = zipBytes + bytesDescompactados + bytesPacoteAnterior + margem

    /** `true` quando há espaço para a instalação inteira. */
    fun espacoSuficiente(livre: Long, necessario: Long): Boolean = livre >= necessario

    /** Motivo estável da recusa por espaço (vai para log e para a tela). */
    fun motivoEspaco(livre: Long, necessario: Long): String =
        "espaco_insuficiente:livre=$livre:necessario=$necessario"
}
