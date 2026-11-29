package br.gov.sp.pcsp.launcher

import android.content.Context
import android.os.StatFs
import java.io.BufferedInputStream
import java.io.File
import java.io.FileInputStream
import java.io.FileOutputStream
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.locks.ReentrantLock
import java.util.zip.ZipFile
import java.util.zip.ZipInputStream

/**
 * R130/T02 — INSTALAÇÃO do pacote NPU **por modelo** (`tiny`, `base`, `small`).
 *
 * A R129 provou o percurso felizes e deixou três defeitos na promoção, além de
 * não reservar espaço nem limitar a concorrência. O fluxo agora é:
 *
 * 1. **trava por pacote** — duas instalações do mesmo modelo não correm juntas;
 * 2. **espaço reservado** — ZIP + conteúdo descompactado + margem, conferidos
 *    **antes** do download (e o conteúdo descompactado vem do diretório central
 *    do ZIP, não de um palpite);
 * 3. **download** com progresso e cancelamento cooperativo — nada baixa sem ação
 *    do usuário, e CPU explícita não chama isto;
 * 4. **transporte** — tamanho e SHA-256 do ZIP contra o contrato congelado;
 * 5. **extração em staging** com guarda de zip-slip, limite de entradas,
 *    **deduplicação de nomes** e teto de bytes;
 * 6. **manifesto e conteúdo** por papel/tamanho/SHA-256;
 * 7. **derivados `-i16`** do `small` gerados no staging (o pacote publicado
 *    declara UINT16, que o ORT Java não abre — ver [WhisperNpuDerivados]);
 * 8. **promoção atômica** ([WhisperNpuPromocao]): rename do anterior para backup,
 *    rename do staging para destino, verificação completa **com o anterior ainda
 *    presente**, rollback verificado se a verificação recusar, e só então o
 *    backup é descartado. Nunca apaga o anterior para vencer falha de rename e
 *    nunca copia para o destino ativo.
 */
object WhisperNpuFloatInstalador {

    private const val TAG = "WhisperNpuFloat"
    private const val MARCADOR = ".installed"

    /** Teto de entradas do ZIP (o pacote tem 6 + manifesto + licença). */
    const val MAX_ENTRADAS = 32

    /** Teto de bytes descompactados aceitos, além do que o manifesto declarar. */
    const val MAX_BYTES_EXTRAIDOS = 1_200_000_000L

    /** Cancelamento cooperativo do download/extração. */
    class Cancelado : IllegalStateException("download cancelado")

    /** R132/T02 — cancelamento no PONTO ÚNICO de commit: nada foi movido. */
    class CanceladoAntesDoCommit : IllegalStateException("cancelado antes do ponto de commit")

    /**
     * R133/T02 (B5/B6) — falhou depois de ativar e o rollback NÃO foi provado.
     *
     * Tipo próprio (em vez de `IllegalStateException` genérica) para a tela
     * distinguir "cancelado" de "o anterior precisa ser recuperado à mão": a
     * mensagem carrega o caminho do backup e nunca pode ser reescrita como
     * cancelamento.
     */
    class RollbackNaoProvado(mensagem: String) : IllegalStateException(mensagem)

    /** Fase observável da instalação (a tela mostra o rótulo). */
    enum class Fase { BAIXANDO, EXTRAINDO, VERIFICANDO, PROMOVENDO, PRONTO }

    /** Progresso observável. */
    data class Progresso(val baixados: Long, val total: Long, val fase: Fase)

    private val travas = ConcurrentHashMap<String, ReentrantLock>()

    private fun trava(chave: String): ReentrantLock = travas.computeIfAbsent(chave) { ReentrantLock(true) }

    /**
     * Instala o pacote do modelo. Idempotente quando já está pronto.
     *
     * @param cancelado consultado entre blocos do download, entre entradas do ZIP
     *   e antes de promover.
     */
    fun instalar(
        context: Context,
        modelo: String?,
        cancelado: () -> Boolean = { false },
        onProgresso: (Progresso) -> Unit = { },
    ): Result<Unit> {
        val contrato = WhisperNpuFloatPacotes.contratoComPacote(modelo)
            ?: return Result.failure(IllegalArgumentException("modelo sem pacote por modelo: ${modelo.orEmpty()}"))
        val chave = WhisperNpuModelos.chavePacote(contrato.id, contrato.versao)
        val trava = trava(chave)
        if (!trava.tryLock()) {
            return Result.failure(IllegalStateException("instalacao em andamento: $chave"))
        }
        return try {
            runCatching { instalarComTrava(context, contrato, cancelado, onProgresso) }
        } finally {
            trava.unlock()
        }
    }

    private fun instalarComTrava(
        context: Context,
        contrato: WhisperNpuModelos.Contrato,
        cancelado: () -> Boolean,
        onProgresso: (Progresso) -> Unit,
    ) {
        // R131/T02.2 — o atalho "já instalado" NÃO aceita só tamanho/existência.
        // A conferência completa do pacote pinado (manifesto do contrato, bytes
        // e SHA de cada item, marcador `.installed` e, no `small`, os derivados
        // `-i16`) é o que separa "arquivo do tamanho certo" de "pacote pronto".
        // Um destino residual com o mesmo tamanho e SHA errado repetia um falso
        // `Pronto`; memo de outra instalação também não vale como prova.
        //
        // R132/T02 — o atalho passou a exigir o SNAPSHOT VERIFICADO (o mesmo que
        // a rota usa): marcador `.installed`, SHA inteiro de cada item e SHA de
        // cada derivado `-i16`. Antes um diretório sem manifesto ou sem marcador,
        // ou com derivado alterado de mesmo tamanho, respondia `Pronto` aqui e o
        // HTP abria outra coisa depois.
        val raizExistente = WhisperNpuFloatPacotes.raiz(context, contrato.tipo)
        val destinoExistente = File(
            WhisperNpuInstalador.dirDoPacote(raizExistente.absolutePath, contrato.id, contrato.versao),
        )
        if (destinoExistente.isDirectory) {
            WhisperNpuFloatPacotes.esquecer(contrato.id)
            val recusa = recusaNoDestino(contrato, destinoExistente)
            if (recusa == null) {
                onProgresso(Progresso(contrato.zipBytes, contrato.zipBytes, Fase.PRONTO))
                return
            }
            // Destino residual (não vazio, mas não conferido): a promoção trata
            // como "anterior" e o backup fica preservado se o rollback falhar.
            android.util.Log.i(TAG, "destino residual do ${contrato.id}: $recusa")
        }
        val raiz = WhisperNpuFloatPacotes.raiz(context, contrato.tipo).apply { mkdirs() }
        val destino = File(WhisperNpuInstalador.dirDoPacote(raiz.absolutePath, contrato.id, contrato.versao))
        val carimbo = System.nanoTime()
        val zip = File(context.cacheDir, "npu-${contrato.nomeBase}-v${contrato.versao}.zip")
        val staging = File(WhisperNpuInstalador.dirStaging(raiz.absolutePath, contrato.id, contrato.versao, carimbo))
        val backup = File(destino.parentFile, ".anterior-${contrato.id}-v${contrato.versao}-$carimbo")
        // Só é `true` depois de promoção ATIVADA e verificação final aprovada.
        // Antes disso o backup é o único pacote íntegro possível e NÃO pode sair.
        var ativadoEVerificado = false
        try {
            reservarEspaco(raiz, contrato.zipBytes + WhisperNpuPromocao.MARGEM_BYTES, "download")
            baixar(zip, WhisperNpuModelos.urlDoPacote(contrato), contrato, cancelado, onProgresso)
            if (cancelado()) throw Cancelado()
            val obtido = sha256(zip)
            check(WhisperNpuInstalador.transporteConfere(contrato, zip.length(), obtido)) {
                "SHA-256 do ZIP nao confere (${zip.length()} B, $obtido)"
            }
            // Espaço REAL da extração: soma do diretório central do ZIP.
            val descompactado = bytesDescompactados(zip)
            reservarEspaco(raiz, descompactado + WhisperNpuPromocao.MARGEM_BYTES, "extracao")
            onProgresso(Progresso(contrato.zipBytes, contrato.zipBytes, Fase.EXTRAINDO))
            staging.mkdirs()
            extrairZip(zip, staging, descompactado, cancelado)
            onProgresso(Progresso(contrato.zipBytes, contrato.zipBytes, Fase.VERIFICANDO))
            val manifesto = verificarConteudo(staging, contrato)
            // `.installed` entra no STAGING: a promoção passa a incluir o marcador,
            // e a verificação final do destino o confere junto com o resto.
            File(staging, MARCADOR).writeText("verificado=${manifesto.versao}\n")
            val quant = (manifesto as? ManifestoVerificado.Quant)?.pacote
            if (quant != null) {
                val derivados = WhisperNpuDerivados.garantir(staging, quant).getOrThrow()
                check(WhisperNpuDerivados.prontos(staging, quant)) {
                    "derivados i16 nao conferem: ${derivados.keys}"
                }
            }
            if (cancelado()) throw Cancelado()
            onProgresso(Progresso(contrato.zipBytes, contrato.zipBytes, Fase.PROMOVENDO))
            // O `rename` do staging só pode cair num diretório que JÁ existe: no
            // aparelho a promoção recusou com "rename do staging falhou" porque
            // `<raiz>/<modelo>/` ainda não tinha sido criado (R130, 1º install do
            // small). A pasta do modelo é criada aqui e conferida antes do rename.
            val pai = destino.parentFile
            pai?.mkdirs()
            check(pai == null || pai.isDirectory) { "sem diretorio do modelo: $pai" }
            val disco = DiscoDeArquivos(contrato)
            // R132/T02 — o token de cancelamento é consultado no PONTO ÚNICO, dentro
            // da promoção, imediatamente antes do primeiro rename. Antes dele o
            // destino anterior fica onde está e nenhuma preferência NPU é gravada;
            // depois dele a instalação é irreversível pela tela.
            val promocao = WhisperNpuPromocao.promover(
                staging.absolutePath, destino.absolutePath, backup.absolutePath, disco, cancelado,
            )
            when (promocao.desfecho) {
                WhisperNpuPromocao.Desfecho.ATIVADO -> Unit
                WhisperNpuPromocao.Desfecho.CANCELADO -> throw CanceladoAntesDoCommit()
                WhisperNpuPromocao.Desfecho.RECUSADO ->
                    error("promocao recusada: ${promocao.detalhe}")
                WhisperNpuPromocao.Desfecho.REVERTIDO ->
                    error("promocao revertida: ${promocao.detalhe}")
                WhisperNpuPromocao.Desfecho.REVERTIDO_FALHOU -> throw RollbackNaoProvado(
                    "promocao falhou e o rollback NAO foi provado: ${promocao.detalhe}; " +
                        "anterior recuperavel em ${recuperavel(backup, destino)}",
                )
            }
            WhisperNpuFloatPacotes.esquecer(contrato.id)
            val final = WhisperNpuFloatPacotes.estado(context, contrato.id)
            // R133/T02 (B6) — a mensagem da recusa APONTA o backup: com o pacote
            // novo recusado, o anterior é o que o operador precisa recuperar.
            check(final is WhisperNpuFloatPacotes.Estado.Pronto) {
                "verificacao pos-promocao recusou: $final; anterior preservado em ${recuperavel(backup, destino)}"
            }
            ativadoEVerificado = true
            // R133/T02 (B6) — só AGORA o backup pode sair: a verificação final
            // respondeu `Pronto`. Antes disso ele é o único pacote íntegro.
            val backupDescartado = WhisperNpuPromocao.descartarBackup(promocao.backupPreservado, disco)
            onProgresso(Progresso(contrato.zipBytes, contrato.zipBytes, Fase.PRONTO))
            if (!backupDescartado) {
                android.util.Log.w(TAG, "backup do ${contrato.id} nao removido: ${backup.absolutePath}")
            }
            android.util.Log.i(
                TAG,
                "pacote instalado: ${contrato.id} v${manifesto.versao} tipo=${contrato.tipo.rotulo} em $destino",
            )
        } catch (falha: Throwable) {
            // R131/T02.2 — falha de rename, de verificação final ou de rollback
            // deixa o anterior no backup. Ele é preservado E identificado, em vez
            // de sumir no `finally` só porque o destino é um diretório.
            if (backup.exists()) {
                android.util.Log.e(
                    TAG,
                    "anterior do ${contrato.id} preservado em ${backup.absolutePath}: ${falha.message}",
                    falha,
                )
            }
            throw falha
        } finally {
            staging.deleteRecursively()
            zip.delete()
            // O backup só é descartado quando a promoção foi ATIVADA e a
            // verificação final aprovou — nunca por "o destino é um diretório".
            if (ativadoEVerificado && backup.exists()) backup.deleteRecursively()
        }
    }

    /**
     * Onde o pacote anterior recuperável está agora, para o operador.
     *
     * Com o rollback não provado, o backup ainda guarda o anterior íntegro; se
     * ele já não existe, o destino residual é a única coisa em disco e o recibo
     * precisa dizer isso em vez de prometer restauração.
     */
    private fun recuperavel(backup: File, destino: File): String = when {
        backup.isDirectory -> backup.absolutePath
        destino.isDirectory -> "${destino.absolutePath} (residual; sem backup)"
        else -> "(sem pacote em disco)"
    }

    /**
     * R132/T02 — recusa de admissão de um diretório que JÁ existe no destino.
     *
     * É a mesma conferência que governa a ativação: o pacote pinado do contrato
     * (manifesto, bytes e SHA inteiro de cada item), o marcador `.installed` e —
     * no `small` — o SHA de cada derivado `-i16` que o HTP vai abrir.
     *
     * Devolve `null` quando o destino é exatamente o pacote verificado; senão o
     * motivo estável (que separa "derivado alterado" de "SHA do item" para o log
     * dizer o que de fato está errado).
     */
    internal fun recusaNoDestino(contrato: WhisperNpuModelos.Contrato, destino: File): String? {
        if (!File(destino, MARCADOR).isFile) return "marcador ausente"
        // O snapshot completo confere manifesto, bytes e SHA inteiro de cada item
        // e, no `small`, o SHA de cada derivado `-i16` que o HTP vai abrir.
        return runCatching { DiscoDeArquivos(contrato).verificar(destino.absolutePath) }
            .getOrElse { falha -> falha.message ?: falha.javaClass.simpleName }
    }

    /** Manifesto aceito, com o descritor do tipo (FP16 x W8A16). */
    private sealed class ManifestoVerificado(val versao: String, val manifesto: WhisperNpuModelos.Manifesto) {
        class Fp16(versao: String, manifesto: WhisperNpuModelos.Manifesto, val pacote: PacoteFloat) :
            ManifestoVerificado(versao, manifesto)

        class Quant(versao: String, manifesto: WhisperNpuModelos.Manifesto, val pacote: PacoteQuant) :
            ManifestoVerificado(versao, manifesto)
    }

    /** Confere manifesto + bytes + SHA de cada item; devolve o descritor do tipo. */
    private fun verificarConteudo(dir: File, contrato: WhisperNpuModelos.Contrato): ManifestoVerificado {
        val texto = File(dir, WhisperNpuInstalador.NOME_MANIFESTO)
        check(texto.isFile) { "pacote sem manifest.json" }
        val manifesto = WhisperNpuModelos.lerManifesto(texto.readText(), contrato)
        val tamanhos = manifesto.itens.associate { it.nome to File(dir, it.nome).length() }
        val hashes = manifesto.itens.associate { it.nome to sha256(File(dir, it.nome)) }
        WhisperNpuModelos.conferirConteudo(manifesto, tamanhos, hashes)?.let { error("pacote invalido: $it") }
        return if (contrato.tipo == WhisperNpuModelos.TipoPacote.FLOAT_FP16) {
            ManifestoVerificado.Fp16(manifesto.versao, manifesto, PacoteFloat.ler(texto.readText()))
        } else {
            ManifestoVerificado.Quant(manifesto.versao, manifesto, PacoteQuant.ler(texto.readText(), contrato))
        }
    }

    /** Soma dos tamanhos descompactados, pelo diretório central do ZIP. */
    fun bytesDescompactados(zip: File): Long {
        var total = 0L
        ZipFile(zip).use { arquivo ->
            val entradas = arquivo.entries()
            var contador = 0
            while (entradas.hasMoreElements()) {
                val entrada = entradas.nextElement()
                contador += 1
                check(contador <= MAX_ENTRADAS) { "ZIP com entradas demais (>$MAX_ENTRADAS)" }
                if (!entrada.isDirectory) total += entrada.size.coerceAtLeast(0L)
            }
        }
        check(total <= MAX_BYTES_EXTRAIDOS) { "ZIP grande demais: $total B" }
        return total
    }

    /** Recusa com motivo estável quando o volume do pacote não tem espaço. */
    private fun reservarEspaco(raiz: File, necessario: Long, fase: String) {
        val livre = runCatching { StatFs(raiz.absolutePath).availableBytes }.getOrDefault(Long.MAX_VALUE)
        check(WhisperNpuPromocao.espacoSuficiente(livre, necessario)) {
            "espaco_insuficiente($fase):" + WhisperNpuPromocao.motivoEspaco(livre, necessario)
        }
    }

    private fun baixar(
        destino: File,
        url: String,
        contrato: WhisperNpuModelos.Contrato,
        cancelado: () -> Boolean,
        onProgresso: (Progresso) -> Unit,
    ) {
        val conexao = (URL(url).openConnection() as HttpURLConnection).apply {
            instanceFollowRedirects = true
            connectTimeout = 20_000
            readTimeout = 300_000
            setRequestProperty("User-Agent", "SIG-Android/${BuildConfig.VERSION_NAME}")
        }
        try {
            check(conexao.responseCode in 200..299) { "download retornou HTTP ${conexao.responseCode}" }
            val total = conexao.contentLengthLong.takeIf { it > 0L } ?: contrato.zipBytes
            val digest = MessageDigest.getInstance("SHA-256")
            FileOutputStream(destino).use { saida ->
                BufferedInputStream(conexao.inputStream).use { entrada ->
                    val buffer = ByteArray(256 * 1024)
                    var baixados = 0L
                    while (true) {
                        if (cancelado()) throw Cancelado()
                        val n = entrada.read(buffer)
                        if (n < 0) break
                        saida.write(buffer, 0, n)
                        digest.update(buffer, 0, n)
                        baixados += n
                        check(baixados <= contrato.zipBytes + 1024L) { "download maior que o contrato" }
                        onProgresso(Progresso(baixados, total, Fase.BAIXANDO))
                    }
                    saida.fd.sync()
                }
            }
        } finally {
            conexao.disconnect()
        }
    }

    /**
     * Extrai só arquivos (sem diretórios), recusando caminho fora do staging,
     * duplicata de nome e bytes acima do diretório central.
     */
    private fun extrairZip(
        zip: File,
        destino: File,
        bytesEsperados: Long,
        cancelado: () -> Boolean,
    ) {
        val canonico = destino.canonicalFile
        val vistos = HashSet<String>(MAX_ENTRADAS)
        var extraidos = 0L
        var total = 0L
        ZipInputStream(BufferedInputStream(FileInputStream(zip))).use { entrada ->
            while (true) {
                if (cancelado()) throw Cancelado()
                val item = entrada.nextEntry ?: break
                val nome = item.name.replace('\\', '/').substringAfterLast('/')
                check(nome.isNotBlank() && !nome.contains("..")) { "entrada ZIP invalida: ${item.name}" }
                if (item.isDirectory) continue
                check(vistos.add(nome)) { "entrada ZIP duplicada: $nome" }
                extraidos += 1
                check(extraidos <= MAX_ENTRADAS) { "entradas demais no ZIP" }
                val saida = File(destino, nome).canonicalFile
                check(saida.path.startsWith(canonico.path + File.separator)) { "entrada ZIP invalida" }
                FileOutputStream(saida).use { fluxo -> entrada.copyTo(fluxo, 256 * 1024) }
                entrada.closeEntry()
                total += saida.length()
                check(total <= bytesEsperados + 1_048_576L) {
                    "extracao maior que o diretorio central ($total > $bytesEsperados)"
                }
            }
        }
    }

    /**
     * Disco real da promoção: `verificar` é a conferência COMPLETA do diretório
     * (manifesto do contrato, bytes e SHA de cada item, marcador e — no `small` —
     * os derivados `-i16`).
     */
    private class DiscoDeArquivos(
        private val contrato: WhisperNpuModelos.Contrato,
    ) : WhisperNpuPromocao.Disco {
        override fun ehDiretorio(caminho: String): Boolean = File(caminho).isDirectory

        override fun existe(caminho: String): Boolean = File(caminho).exists()

        override fun renomear(de: String, para: String): Boolean = File(de).renameTo(File(para))

        override fun apagar(caminho: String): Boolean = File(caminho).deleteRecursively()

        override fun verificar(caminho: String): String? = runCatching {
            val dir = File(caminho)
            check(File(dir, MARCADOR).isFile) { "marcador ausente" }
            val verificado = verificarConteudo(dir, contrato)
            if (verificado is ManifestoVerificado.Quant) {
                // R132/T02 — o HTP abre o DERIVADO `-i16`, não o original: a
                // conferência completa valida o SHA de cada derivado contra o
                // marcador (antes bastava tamanho, e um derivado alterado de
                // mesmo tamanho passava).
                val declarados = verificado.manifesto.itens.associate { it.nome to it.sha256 }
                WhisperNpuDerivados.verificar(dir, verificado.pacote) { nome -> declarados[nome] }
                    ?.let { error(it) }
            }
            null
        }.getOrElse { falha -> falha.message ?: falha.javaClass.simpleName }

    }

    fun sha256(arquivo: File): String {
        val digest = MessageDigest.getInstance("SHA-256")
        arquivo.inputStream().use { entrada ->
            val buffer = ByteArray(1 shl 20)
            while (true) {
                val n = entrada.read(buffer)
                if (n < 0) break
                digest.update(buffer, 0, n)
            }
        }
        return digest.digest().joinToString("") { "%02x".format(it) }
    }
}
