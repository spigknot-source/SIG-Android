package br.gov.sp.pcsp.launcher

import android.util.Log
import androidx.test.platform.app.InstrumentationRegistry
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.security.MessageDigest

/**
 * R132/T01 — SONDA do próprio processo, no padrão da R126 (§86–91).
 *
 * Por que existe: a revisão da R131 registrou `logcat_por_pid_na_ev = 0`. Os oito
 * logs daquela rodada eram `stdout` de `am instrument`, sem `threadtime` por PID,
 * então nada provava **qual** processo produziu cada recibo — e um `log -t` do
 * host não serve: ele é emitido pelo processo `log` (UID 2000), não pelo app.
 *
 * O marcador tem de sair de DENTRO do processo avaliado. Esta célula:
 *
 * 1. emite `SONDA-R132 pid=<pid> token=<token>` com `android.util.Log`, no
 *    processo do laboratório;
 * 2. grava um recibo com `pid`, `token`, `boot_id` e o SHA do próprio token;
 * 3. **mantém o processo vivo** por [SEGUNDOS_VIVO] para o host conseguir o
 *    `logcat -d -v threadtime --pid <pid>` enquanto o processo ainda existe
 *    (depois da instrumentação o Android pode matá-lo).
 *
 * O host só aceita a sonda quando o PID do recibo é o PID da linha do logcat,
 * e arquiva stdout separado do logcat.
 */
class WhisperNpuR132SondaTest {

    private val ctx = InstrumentationRegistry.getInstrumentation().targetContext
    private val arg = InstrumentationRegistry.getArguments()

    @Test
    fun sondaDoProprioProcesso() {
        val token = arg.getString("token") ?: error("argumento -e token ausente")
        val pid = android.os.Process.myPid()
        val bootId = File("/proc/sys/kernel/random/boot_id").takeIf { it.isFile }
            ?.readText()?.trim().orEmpty()
        val tag = "WhisperLabSonda"
        val marcador = "SONDA-R132 pid=$pid token=$token"

        // 1) o marcador sai do processo avaliado.
        Log.i(tag, marcador)
        // 2) e também da lambda de identidade, para o host poder provar o vínculo.
        Log.i(tag, "SONDA-R132-identidade uid=${android.os.Process.myUid()} pkg=${ctx.packageName}")

        val recibo = JSONObject()
            .put("schema", "sig-whisper-npu-r132-sonda-recibo/v1")
            .put("rodada", "R132")
            .put("pid", pid)
            .put("token", token)
            .put("marcador", marcador)
            .put("boot_id", bootId)
            .put("uid", android.os.Process.myUid())
            .put("pacote", ctx.packageName)
            .put("token_sha256", MessageDigest.getInstance("SHA-256")
                .digest(token.toByteArray()).joinToString("") { "%02x".format(it) })
            .put("processo_vivo_ate_epoch_ms", System.currentTimeMillis() + SEGUNDOS_VIVO * 1000L)
        File(ctx.filesDir, "r132-sonda-$token.json").writeText(recibo.toString(2) + "\n")

        assertEquals("marcador tem de citar o PID do recibo", pid, recibo.getInt("pid"))
        assertTrue("pacote da sonda", ctx.packageName == "br.gov.sp.pcsp.whisperlab")

        // 3) segura o processo para o host ler o logcat filtrado pelo PID.
        repeat(SEGUNDOS_VIVO * 20) { Thread.sleep(50) }
        Log.i(tag, "SONDA-R132 fim pid=$pid token=$token")
    }

    private companion object {
        /** Tempo de vida extra do processo após a emissão do marcador. */
        const val SEGUNDOS_VIVO = 30
    }
}
