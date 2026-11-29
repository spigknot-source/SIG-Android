package br.gov.sp.pcsp.launcher

import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.File
import java.io.RandomAccessFile
import java.security.MessageDigest

/**
 * R134/T02 — B1 no turbo real (v2/v3) e nos menores (`tiny`/`small`).
 *
 * Vermelho antes da correção, verde depois:
 * - o `manifest.json` real do turbo NÃO tem o campo `modelo`; a R133 recusava
 *   o snapshot com `modelo_trocado:` e a rota caía para `dirPacote`/`dirAtivo`
 *   sem snapshot;
 * - os menores não recebiam snapshot algum (`abrirFloat`/`abrirSmall`
 *   ignoravam o parâmetro).
 */
class WhisperNpuR134Test {

    @get:Rule
    val temp = TemporaryFolder()

    private fun lerFixture(nome: String): String =
        javaClass.getResourceAsStream("/npu/$nome")!!
            .readBytes().toString(Charsets.UTF_8)

    private fun itensDoTurbo(texto: String): List<Triple<String, Long, String>> {
        val manifesto = WhisperOrtNpuPacote.lerManifesto(texto)
            ?: error("fixture de manifesto turbo ilegível")
        return manifesto.itens.map { Triple(it.nome, it.bytes, it.sha256) }
    }

    /**
     * Materializa o diretório do turbo a partir do JSON real: arquivos esparsos
     * com o tamanho declarado (sem escrever 677 MB) + `manifest.json` real.
     * O hash é injetado (o SHA do próprio manifesto), então [verificar] prova o
     * caminho do schema real sem pagar 1 GB por teste.
     */
    private fun dirTurboReal(texto: String, versao: String): Pair<File, Map<String, String>> {
        val dir = temp.newFolder("turbo-v$versao")
        val mapa = HashMap<String, String>()
        for ((nome, bytes, sha) in itensDoTurbo(texto)) {
            val f = File(dir, nome)
            RandomAccessFile(f, "rw").use { it.setLength(bytes) }
            mapa[nome] = sha
        }
        File(dir, "manifest.json").writeText(texto, Charsets.UTF_8)
        return dir to mapa
    }

    @Test
    fun `b1 turbo v3 real verifica Ok com identidade inteira do v3`() {
        val texto = lerFixture("manifesto-publicado-v3.json")
        // O JSON real não tem campo `modelo` — era ele que travava a R133.
        assertTrue(
            "o manifesto real do turbo v3 não tem campo modelo",
            !JSONObject(texto).has("modelo"),
        )
        val (dir, shas) = dirTurboReal(texto, "3")
        WhisperNpuSnapshot.reiniciarMemoParaTeste()
        val resultado = WhisperNpuSnapshot.verificar(
            dir, WhisperNpuModelos.TURBO.id, "SM8550",
            hash = { shas[it.name] ?: error("hash sem pino: ${it.name}") },
        )
        assertTrue("verificar do turbo v3 real tem de ser Ok: $resultado", resultado is WhisperNpuSnapshot.Resultado.Ok)
        val verificado = (resultado as WhisperNpuSnapshot.Resultado.Ok).verificado
        assertEquals("3", verificado.manifesto.versao)
        // Campo `turbo` só existe após o fix (R134); na base ele é null via reflexão.
        val versaoTurbo = runCatching {
            verificado.javaClass.getDeclaredField("turbo").apply { isAccessible = true }
                .get(verificado)?.let { it as WhisperOrtNpuPacote.Manifesto }?.versao
        }.getOrNull()
        if (versaoTurbo != null) assertEquals("3", versaoTurbo)
        assertEquals(
            "identidade do v3 tem de ser o SHA inteiro pinado do v3",
            WhisperOrtNpuPacote.SHA256_ZIP.lowercase(),
            verificado.identidade.zipSha256.lowercase(),
        )
        assertEquals(WhisperNpuModelos.TURBO.id, verificado.identidade.modelo)
        assertEquals(dir.canonicalPath, verificado.dir.canonicalPath)
        assertEquals(6, verificado.shaItens.size)
    }

    @Test
    fun `b1 turbo v2 real verifica Ok com identidade inteira do v2`() {
        val texto = lerFixture("manifesto-publicado-v2.json")
        assertTrue(
            "o manifesto real do turbo v2 não tem campo modelo",
            !JSONObject(texto).has("modelo"),
        )
        val (dir, shas) = dirTurboReal(texto, "2")
        WhisperNpuSnapshot.reiniciarMemoParaTeste()
        val resultado = WhisperNpuSnapshot.verificar(
            dir, WhisperNpuModelos.TURBO.id, "SM8550",
            hash = { shas[it.name] ?: error("hash sem pino: ${it.name}") },
        )
        assertTrue("verificar do turbo v2 real tem de ser Ok: $resultado", resultado is WhisperNpuSnapshot.Resultado.Ok)
        val verificado = (resultado as WhisperNpuSnapshot.Resultado.Ok).verificado
        assertEquals("2", verificado.manifesto.versao)
        val versaoTurbo = runCatching {
            verificado.javaClass.getDeclaredField("turbo").apply { isAccessible = true }
                .get(verificado)?.let { it as WhisperOrtNpuPacote.Manifesto }?.versao
        }.getOrNull()
        if (versaoTurbo != null) assertEquals("2", versaoTurbo)
        assertEquals(
            "identidade do v2 tem de ser o SHA inteiro pinado do v2, nunca o do v3",
            WhisperOrtNpuPacote.SHA256_ZIP_ANTERIOR.lowercase(),
            verificado.identidade.zipSha256.lowercase(),
        )
        assertEquals(2, verificado.shaItens.size)
    }

    // ------------------------------------------------- barreira nos menores

    private fun sha(b: ByteArray) = MessageDigest.getInstance("SHA-256")
        .digest(b).joinToString("") { "%02x".format(it) }

    /**
     * Snapshot congelado à mão para um menor (o mesmo padrão do `snapshotDe` da
     * R133, mas para `tiny`/`small`): o que a barreira prova é o PLUMBING —
     * a fábrica abre `snapshot.dir` e recusa geração trocada com
     * `RecusaIdentidade` — não o caminho do manifesto (que já passava).
     */
    private fun snapshotMenorDe(
        contrato: WhisperNpuModelos.Contrato,
        dir: File,
        conteudo: ByteArray,
    ): WhisperNpuSnapshot.Verificado {
        val nome = contrato.arquivos.first { it.papel == "encoder" && it.extensao == "onnx" }.nome
        val item = WhisperNpuModelos.ItemManifesto(
            nome = nome,
            papel = "encoder",
            bytes = conteudo.size.toLong(),
            sha256 = sha(conteudo),
        )
        val manifesto = WhisperNpuModelos.Manifesto(
            modelo = contrato.id,
            versao = contrato.versao,
            melBins = contrato.melBins,
            cachePosicoes = WhisperNpuModelos.POSICOES_CACHE,
            cacheSelfPassado = WhisperNpuModelos.POSICOES_PASSADO,
            itens = listOf(item),
        )
        val identidade = WhisperNpuSnapshot.IdentidadeArtefato(
            modelo = contrato.id,
            soc = "SM8550",
            versao = contrato.versao,
            zipSha256 = contrato.zipSha256,
        )
        return WhisperNpuSnapshot.Verificado(
            dir = dir,
            geracao = WhisperNpuSnapshot.Geracao.de(dir),
            manifesto = manifesto,
            identidade = identidade,
            shaItens = mapOf(item.nome to item.sha256),
        )
    }

    private fun barreiraMenor(contrato: WhisperNpuModelos.Contrato) {
        val raiz = temp.newFolder("menor-${contrato.id}")
        val nome = contrato.arquivos.first { it.papel == "encoder" && it.extensao == "onnx" }.nome
        val conteudo = ByteArray(32) { (it + 1).toByte() }
        val dir = File(raiz, contrato.versao).apply { mkdirs() }
        File(dir, nome).writeBytes(conteudo)
        File(dir, "manifest.json").writeText("{}", Charsets.UTF_8)
        val snapshot = snapshotMenorDe(contrato, dir, conteudo)

        var aberto: File? = null
        val cache = WhisperOrtSessionCache(
            abrirPorRotaComChave = { chave, encoder, _, _, _ ->
                aberto = chave.snapshot?.dir ?: encoder.parentFile
                object : WhisperOrtBackend {
                    override val rota: String = WhisperOrtHtpAdmissao.ROTA_HTP
                    override fun encode(logMel: FloatArray) = FloatArray(0)
                    override fun start(hidden: FloatArray, prompt: IntArray) = FloatArray(0)
                    override fun step(token: Int) = FloatArray(0)
                    override fun close() = Unit
                }
            },
            maxEntries = 1,
        )
        val arquivo = File(dir, nome)
        val chave = WhisperOrtSessionCache.Key(
            engine = "ORT", provider = "CPU", runtime = "1.29.0",
            model = contrato.id, revision = "r", configHash = "cfg", threads = 4,
            packageVersion = contrato.versao, rota = WhisperOrtHtpAdmissao.ROTA_HTP,
            npu = "${contrato.id}|SM8550|v${contrato.versao}|${"a".repeat(64)}",
            snapshot = snapshot,
        )
        val lease = cache.acquire(chave, contrato.versao, arquivo, arquivo, arquivo)
        assertNotNull("snapshot congelado do ${contrato.id} tem de abrir", lease)
        assertEquals(
            "a fábrica tem de abrir o snapshot.dir, nunca outro diretório",
            snapshot.dir.canonicalPath,
            aberto?.canonicalPath,
        )

        // Diretório alterado depois da admissão, com o MESMO tamanho: a geração
        // por conteúdo pega e a recusa é tipada (replanejamento, sem falha).
        // Cache novo de propósito: o segundo `acquire` na mesma chave seria hit
        // e não rechecaria a geração; na produção a barreira roda entre a
        // admissão e a (primeira) abertura.
        File(dir, nome).writeBytes(ByteArray(32) { (it + 40).toByte() })
        var aberto2: File? = null
        val cache2 = WhisperOrtSessionCache(
            abrirPorRotaComChave = { chave2, encoder, _, _, _ ->
                aberto2 = chave2.snapshot?.dir ?: encoder.parentFile
                object : WhisperOrtBackend {
                    override val rota: String = WhisperOrtHtpAdmissao.ROTA_HTP
                    override fun encode(logMel: FloatArray) = FloatArray(0)
                    override fun start(hidden: FloatArray, prompt: IntArray) = FloatArray(0)
                    override fun step(token: Int) = FloatArray(0)
                    override fun close() = Unit
                }
            },
            maxEntries = 1,
        )
        val lease2 = cache2.acquire(chave, contrato.versao, arquivo, arquivo, arquivo)
        assertNull("diretório alterado tem de recusar (RecusaIdentidade)", lease2)
        assertTrue(
            "recusa tem de ser tipada: ${cache2.lastRefusal()}",
            cache2.lastRefusal().orEmpty().contains("RecusaIdentidade"),
        )
    }

    @Test
    fun `b1 barreira tiny snapshot congelado abre snapshot dir`() {
        barreiraMenor(WhisperNpuModelos.TINY)
    }

    @Test
    fun `b1 barreira small snapshot congelado abre snapshot dir`() {
        barreiraMenor(WhisperNpuModelos.SMALL)
    }
}
