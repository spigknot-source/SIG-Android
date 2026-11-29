package br.gov.sp.pcsp.launcher

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import java.io.File
import java.security.MessageDigest

/**
 * R131/T02.1 — PROVA SEPARADA de download ORT do `small` pelo resolvedor REAL.
 *
 * O cache da R127 já tinha os cinco arquivos conferidos, mas **cache não é prova
 * de download**: ele prova o que está em disco, não que a origem pinada entrega
 * aquilo nem que a ativação funciona. Esta prova faz o caminho inteiro:
 *
 * 1. `WhisperOrtModelDownload.baixarDoModelo(MODEL_SMALL, staging)` — resolvedor
 *    real, origem e revisão derivadas do próprio `small`;
 * 2. bytes e SHA-256 de cada arquivo medidos contra o catálogo pinado;
 * 3. `WhisperOrtPackageInstaller.install` — a ativação real (marcador atômico,
 *    `versions/<chave>`, `active` publicado por rename).
 *
 * É **opt-in** por arquivo-sentinela: baixar 391 MB em cada execução da suíte
 * transformaria o gate num teste de rede. A prova da rodada roda uma vez com a
 * sentinela criada e o resultado é arquivado na EV; nas execuções seguintes o
 * teste aparece como *skipped*, o que é registrado no recibo — não silenciado.
 */
class WhisperOrtDownloadSmallRealTest {

    private val sentinela = File("D:/tmp/r131/proof/download-real.flag")

    private fun sha256(arquivo: File): String {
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

    @Test
    fun `baixa o small pelo resolvedor real e ativa pelo instalador real`() {
        assumeTrue(
            "prova de rede opt-in: crie ${sentinela.path} para executar",
            sentinela.isFile,
        )

        val modelo = WhisperOrtModelCatalog.MODEL_SMALL
        val catalogo = WhisperOrtModelCatalog.conjuntoPara(modelo)
        val raizProva = File("D:/tmp/r131/proof/ort-small")
        raizProva.deleteRecursively()
        raizProva.mkdirs()
        val staging = File(raizProva, "staging")
        val root = File(raizProva, "root")
        root.mkdirs()

        val inicio = System.nanoTime()
        val resultado = WhisperOrtModelDownload.baixarDoModelo(modelo, staging)
        val segundos = (System.nanoTime() - inicio) / 1_000_000_000.0

        val pronto = resultado as? WhisperOrtModelDownload.Resultado.Pronto
        assertNotNull(
            "download do small nao chegou a Pronto: " +
                ((resultado as? WhisperOrtModelDownload.Resultado.Falhou)?.motivo ?: "-"),
            pronto,
        )

        // 2. Origem: a URL usada tem de ser a do small, com a revisão pinada.
        val base = WhisperOrtModelDownload.basePara(modelo)
        assertTrue("origem sem revisao do small: $base", base.contains(WhisperOrtModelCatalog.REVISION_SMALL))
        assertEquals(
            "a primeira URL do conjunto nao e do small",
            "$base/onnx/${catalogo.first().name}",
            WhisperOrtModelDownload.urlDe(modelo, catalogo.first().name),
        )

        // Bytes e SHA-256 de cada arquivo contra o catálogo.
        var total = 0L
        for (entrada in catalogo) {
            val arquivo = File(staging, entrada.name)
            assertTrue("ausente no staging: ${entrada.name}", arquivo.isFile)
            assertEquals("bytes de ${entrada.name}", entrada.sizeBytes, arquivo.length())
            assertEquals("SHA-256 de ${entrada.name}", entrada.sha256, sha256(arquivo))
            total += arquivo.length()
        }
        assertEquals("soma do catalogo do small", 391_008_658L, total)

        // 3. Ativação real.
        val instalado = WhisperOrtPackageInstaller.install(
            staging, root, WhisperOrtModelCatalog.identity(modelo), catalogo,
        )
        val validado = (instalado as? WhisperOrtPackageInstaller.Outcome.Ready)?.validated
        assertNotNull("instalador recusou: $instalado", validado)
        assertEquals("identidade do pacote", WhisperOrtModelCatalog.MODEL_SMALL, validado!!.identity.model)
        assertEquals("revisao", WhisperOrtModelCatalog.REVISION_SMALL, validado.identity.revision)
        assertTrue("chave de versao vazia", validado.versionKey.isNotBlank())
        assertTrue(
            "active nao publicado",
            File(root, WhisperOrtPackageInstaller.ACTIVE).isFile,
        )
        assertTrue(
            "versao imutavel ausente",
            File(File(root, WhisperOrtPackageInstaller.VERSIONS), validado.versionKey).isDirectory,
        )

        // Reabrir prova que a ativação é estável (mesma chave, sem rehash do
        // conteúdo em cada leitura).
        val reaberto = WhisperOrtPackageInstaller.open(
            root, WhisperOrtModelCatalog.identity(modelo), catalogo,
        )
        val revalidado = (reaberto as? WhisperOrtPackageInstaller.Outcome.Ready)?.validated
        assertNotNull("reabertura recusou: $reaberto", revalidado)
        assertEquals("chave mudou na reabertura", validado.versionKey, revalidado!!.versionKey)

        // Recibo da prova (bruto da EV), com números que o relatório cita.
        val recibo = File("D:/tmp/r131/proof/DOWNLOAD-SMALL-REAL.json")
        recibo.parentFile?.mkdirs()
        recibo.writeText(
            buildString {
                append("{\n")
                append("  \"modelo\": \"").append(modelo).append("\",\n")
                append("  \"revisao\": \"").append(WhisperOrtModelCatalog.REVISION_SMALL).append("\",\n")
                append("  \"origem\": \"").append(base).append("\",\n")
                append("  \"arquivos\": ").append(catalogo.size).append(",\n")
                append("  \"bytes\": ").append(total).append(",\n")
                append("  \"segundos\": ").append(String.format(java.util.Locale.ROOT, "%.1f", segundos)).append(",\n")
                append("  \"versao\": \"").append(validado.versionKey).append("\",\n")
                append("  \"active\": true,\n")
                append("  \"cache_foi_prova\": false\n")
                append("}\n")
            },
        )
        println("PROVA-DOWNLOAD-SMALL bytes=$total segundos=$segundos versao=${validado.versionKey}")
    }
}
