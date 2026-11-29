package br.gov.sp.pcsp.launcher

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import java.io.File

/**
 * R131/T01.2 — PRÉ-VALIDAÇÃO dos quatro conjuntos ORT pelo instalador REAL.
 *
 * A ordem pede que o conjunto inteiro (bytes + SHA-256 do catálogo) seja
 * pré-validado **pelo instalador real**, e não por um script que reimplementa o
 * mesmo cálculo. Este teste chama `WhisperOrtPackageInstaller.install`, que é a
 * porta de produção: mede tamanho, SHA-256 integral, fingerprint, monta
 * `versions/<chave>` imutável, grava o marcador e publica `active`.
 *
 * Fontes (cache da rodada, nenhum download aqui):
 * - `tiny`, `base`, `small`: `D:/tmp/r127/ort/<modelo>`
 * - `turbo`: `D:/tmp/r131/ort-turbo` (encoder e metadados baixados na R131 a
 *   partir da revisão `360ebcde…`; decoders vindos do cache int8 da R26)
 *
 * O `install` **move** o staging, então cada conjunto é copiado para um staging
 * próprio antes: o cache da rodada fica intacto para as células seguintes.
 *
 * Sem o cache no host, o caso do modelo é *skipped* (registrado como tal, nunca
 * contado como aprovado).
 */
class WhisperNpuR131PrevalidacaoTest {

    private data class Fonte(val modelo: String, val dir: File, val bytes: Long)

    private val fontes = listOf(
        Fonte(WhisperOrtModelCatalog.MODEL_TINY, File("D:/tmp/r127/ort/tiny"), 70_846_880L),
        Fonte(WhisperOrtModelCatalog.MODEL_BASE, File("D:/tmp/r127/ort/base"), 127_627_027L),
        Fonte(WhisperOrtModelCatalog.MODEL_SMALL, File("D:/tmp/r127/ort/small"), 391_008_658L),
        Fonte(WhisperOrtModelCatalog.MODEL, File("D:/tmp/r131/ort-turbo"), 1_512_087_985L),
    )

    @Test
    fun `os quatro conjuntos ORT instalam pelo instalador real`() {
        // Opt-in pela presença do cache: em host sem a rodada, nada a provar.
        assumeTrue(
            "cache ORT da rodada ausente",
            fontes.any { it.dir.isDirectory },
        )

        val raiz = File("D:/tmp/r131/proof/prevalidacao")
        raiz.mkdirs()

        for (fonte in fontes) {
            assumeTrue("cache de ${fonte.modelo} ausente em ${fonte.dir.path}", fonte.dir.isDirectory)

            val catalogo = WhisperOrtModelCatalog.conjuntoPara(fonte.modelo)
            assertEquals("descritor de ${fonte.modelo} com tamanho inesperado", 5, catalogo.size)
            assertEquals(
                "soma do catálogo de ${fonte.modelo}",
                fonte.bytes,
                catalogo.sumOf { it.sizeBytes },
            )

            // Staging próprio: o install MOVE o diretório.
            val staging = File(raiz, "staging-${fonte.modelo}")
            staging.deleteRecursively()
            staging.mkdirs()
            for (entrada in catalogo) {
                val origem = File(fonte.dir, entrada.name)
                assumeTrue("${fonte.modelo}/${entrada.name} ausente no cache", origem.isFile)
                origem.copyTo(File(staging, entrada.name), overwrite = true)
            }

            val root = File(raiz, "root-${fonte.modelo}")
            root.deleteRecursively()
            root.mkdirs()

            val resultado = WhisperOrtPackageInstaller.install(
                staging, root, WhisperOrtModelCatalog.identity(fonte.modelo), catalogo,
            )
            val validado = (resultado as? WhisperOrtPackageInstaller.Outcome.Ready)?.validated
            assertNotNull("${fonte.modelo}: instalador recusou — $resultado", validado)
            assertEquals("${fonte.modelo}: modelo do pacote", fonte.modelo, validado!!.identity.model)
            assertEquals("${fonte.modelo}: arquivos validados", 5, validado.files.size)
            assertEquals(
                "${fonte.modelo}: bytes validados",
                fonte.bytes,
                validado.files.sumOf { it.sizeBytes },
            )
            assertTrue("${fonte.modelo}: chave vazia", validado.versionKey.isNotBlank())
            assertTrue(
                "${fonte.modelo}: active nao publicado",
                File(root, WhisperOrtPackageInstaller.ACTIVE).isFile,
            )

            // Reabrir prova que a versão publicada é estável.
            val reaberto = WhisperOrtPackageInstaller.open(
                root, WhisperOrtModelCatalog.identity(fonte.modelo), catalogo,
            )
            val revalidado = (reaberto as? WhisperOrtPackageInstaller.Outcome.Ready)?.validated
            assertNotNull("${fonte.modelo}: reabertura recusou — $reaberto", revalidado)
            assertEquals(
                "${fonte.modelo}: chave mudou na reabertura",
                validado.versionKey,
                revalidado!!.versionKey,
            )

            // O cache de origem continua intacto (as células seguintes dependem
            // dele e a ordem proíbe consumir o cache como fonte de estado).
            assertTrue(
                "${fonte.modelo}: cache de origem foi consumido",
                File(fonte.dir, catalogo.first().name).isFile,
            )
            staging.deleteRecursively()
        }
    }
}
