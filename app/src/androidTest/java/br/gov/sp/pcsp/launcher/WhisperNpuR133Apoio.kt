package br.gov.sp.pcsp.launcher

import android.content.Context
import android.util.Log
import androidx.test.platform.app.InstrumentationRegistry
import org.json.JSONObject
import java.io.File
import java.security.MessageDigest
import java.util.concurrent.TimeUnit

/**
 * R133/T03–T04 — apoio único das células de aceite no PJA110.
 *
 * O que a ordem exige de CADA job, e que antes não existia em célula nenhuma:
 *
 * 1. **token único por tentativa** em todo marcador (o host injeta `-e token`);
 * 2. **captura do logcat DENTRO do processo**, logo após o terminal, com
 *    `logcat -d -v threadtime --pid=<myPid>` — não o `stdout` do `am instrument`;
 * 3. **log de rota por job**: `ort-rota pedida=` e `ort-rota efetiva=` recortados
 *    da janela entre os marcadores de início e fim do job, mais a linha de
 *    abertura da rota quando for HTP;
 * 4. **recibo** com token, PID, job, caminho+SHA do APK instalado e relógio do
 *    aparelho — o relógio do host o runner já grava por sessão.
 *
 * O recorte por janela é o que liga a linha de rota ao job: cada job abre e fecha
 * com marcador que carrega token e nome do job, e só as linhas entre eles contam.
 */
class CelulaR133(private val nome: String) {

    val ctx: Context = InstrumentationRegistry.getInstrumentation().targetContext

    /** Token da tentativa, injetado pelo runner com `-e token`. */
    val token: String = InstrumentationRegistry.getArguments().getString("token")
        ?: error("argumento -e token ausente para a celula $nome")

    val pid: Int = android.os.Process.myPid()

    val bootId: String = File("/proc/sys/kernel/random/boot_id")
        .takeIf { it.isFile }?.readText()?.trim().orEmpty()

    private val dir: File = File(ctx.filesDir, "r133").apply { mkdirs() }

    /** Recibo da sessão: um arquivo por célula, zerado no começo da sessão. */
    val recibo: File = File(dir, "recibo-${seguro(nome)}.jsonl").apply { writeText("") }

    /** Logcat agregado da sessão: é o arquivo que o runner puxa. */
    val logcat: File = File(dir, "logcat-${seguro(nome)}.log").apply { writeText("") }

    fun sha256(bytes: ByteArray): String = MessageDigest.getInstance("SHA-256")
        .digest(bytes).joinToString("") { "%02x".format(it) }

    fun sha256(arquivo: File): String = sha256(arquivo.readBytes())

    /** Caminho e SHA-256 do APK que ESTE processo está executando. */
    fun apkInstalado(): Pair<String, String> {
        val caminho = ctx.applicationInfo.sourceDir
        return caminho to sha256(File(caminho))
    }

    fun agoraMs(): Long = System.currentTimeMillis()

    /**
     * Roda um job: marcador de início, corpo, marcador de fim, captura do logcat
     * do próprio PID e recibo. O corpo deve conter a espera pelo terminal.
     */
    fun job(rotulo: String, corpo: () -> Unit): ResultadoJob {
        val inicio = agoraMs()
        Log.i(TAG, "R133-JOB-INICIO token=$token job=$rotulo pid=$pid")
        var erro: Throwable? = null
        try {
            corpo()
        } catch (t: Throwable) {
            erro = t
        } finally {
            Log.i(TAG, "R133-JOB-FIM token=$token job=$rotulo pid=$pid")
        }
        // A captura acontece mesmo quando o corpo falha: o log de rota é a prova
        // do desfecho, não prêmio de sucesso.
        val janela = capturar(rotulo)
        val decorrido = agoraMs() - inicio
        gravarRecibo(rotulo, janela, decorrido, erro)
        if (erro != null) throw erro
        return ResultadoJob(
            pedidas = janela.pedidas,
            efetivas = janela.efetivas,
            aberturas = janela.aberturas,
            linhasLogcat = janela.linhas,
        )
    }

    /** Recorte da janela do job (entre o INICIO e o FIM daquele token+job). */
    private fun capturar(rotulo: String): Janela {
        val destino = File(dir, "logcat-${seguro(nome)}-${seguro(rotulo)}.log")
        val texto = executarLogcat()
        destino.writeText(texto)
        logcat.appendText(texto)
        val marcadorInicio = "R133-JOB-INICIO token=$token job=$rotulo"
        val marcadorFim = "R133-JOB-FIM token=$token job=$rotulo"
        val linhas = texto.lines()
        val de = linhas.indexOfFirst { it.contains(marcadorInicio) }
        val ate = linhas.indexOfLast { it.contains(marcadorFim) }
        val recorte = when {
            de >= 0 && ate > de -> linhas.subList(de, ate + 1).joinToString("\n")
            de >= 0 -> linhas.subList(de, linhas.size).joinToString("\n")
            else -> texto
        }
        return Janela(
            recorte = recorte,
            linhas = linhas.size,
            pedidas = Regex("ort-rota pedida=([^\\s]+)").findAll(recorte)
                .map { it.groupValues[1] }.toList(),
            efetivas = Regex("ort-rota efetiva=([^\\s]+)").findAll(recorte)
                .map { it.groupValues[1] }.toList(),
            aberturas = Regex("rota=htp-[a-z0-9-]+[^\\n]*").findAll(recorte)
                .map { it.value.trim() }.toList(),
        )
    }

    /** `logcat -d -v threadtime --pid=<myPid>` — capturado de DENTRO do processo. */
    private fun executarLogcat(): String = runCatching {
        val proc = ProcessBuilder("/system/bin/logcat", "-d", "-v", "threadtime", "--pid=$pid")
            .redirectErrorStream(true)
            .start()
        proc.outputStream.close()
        val texto = proc.inputStream.bufferedReader().use { it.readText() }
        proc.waitFor(90, TimeUnit.SECONDS)
        texto
    }.getOrElse { "ERRO-LOGCAT: ${it.message}" }

    private fun gravarRecibo(rotulo: String, janela: Janela, decorrido: Long, erro: Throwable?) {
        val (caminho, sha) = runCatching { apkInstalado() }
            .getOrElse { "" to "ERRO:${it.message}" }
        val doc = JSONObject()
            .put("schema", "sig-whisper-npu-r133-recibo/v1")
            .put("rodada", "R133")
            .put("celula", nome)
            .put("job", rotulo)
            .put("token", token)
            .put("pid", pid)
            .put("boot_id", bootId)
            .put("apk_instalado", caminho)
            .put("apk_sha256", sha)
            .put("relogio_aparelho_ms", agoraMs())
            .put("decorrido_ms", decorrido)
            .put("logcat_linhas", janela.linhas)
            .put("rota_pedida", janela.pedidas.joinToString("|"))
            .put("rota_efetiva", janela.efetivas.joinToString("|"))
            .put("rota_abertura", janela.aberturas.joinToString(" | "))
            .put("erro", erro?.let { it.javaClass.simpleName + ": " + it.message } ?: JSONObject.NULL)
        recibo.appendText(doc.toString() + "\n")
    }

    /** Recibo avulso (etapas que não são job de inferência, ex.: instalação). */
    fun anotar(etapa: String, campos: Map<String, Any?> = emptyMap()) {
        val doc = JSONObject()
            .put("schema", "sig-whisper-npu-r133-recibo/v1")
            .put("rodada", "R133")
            .put("celula", nome)
            .put("job", etapa)
            .put("token", token)
            .put("pid", pid)
            .put("boot_id", bootId)
            .put("relogio_aparelho_ms", agoraMs())
        for ((k, v) in campos) doc.put(k, v ?: JSONObject.NULL)
        recibo.appendText(doc.toString() + "\n")
    }

    private data class Janela(
        val recorte: String,
        val linhas: Int,
        val pedidas: List<String>,
        val efetivas: List<String>,
        val aberturas: List<String>,
    )

    companion object {
        const val TAG = "WhisperLabR133"

        fun seguro(texto: String): String = texto.replace(Regex("[^A-Za-z0-9_.-]"), "_")
    }
}

/** Resultado de um job, para as asserções da célula. */
data class ResultadoJob(
    val pedidas: List<String>,
    val efetivas: List<String>,
    val aberturas: List<String>,
    val linhasLogcat: Int,
)
