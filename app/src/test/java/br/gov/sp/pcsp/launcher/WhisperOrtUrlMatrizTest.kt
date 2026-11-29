package br.gov.sp.pcsp.launcher

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * R131/T02.1 — MATRIZ de origens do download ORT, em JVM.
 *
 * Motivo do teste: o preparo pareado da R130 montou `activeSmall` e deixou o
 * resolvedor de URL no default, que aponta para o **turbo**. O guard de tamanho
 * recusou o corpo do turbo, então o erro apareceu como falha de download e não
 * como "origem ≠ modelo". A vacina é estrutural
 * ([WhisperOrtModelDownload.baixarDoModelo] deriva origem e entradas de uma
 * única string) e este teste é a rede que impede o retorno do padrão antigo.
 *
 * Cobre os quatro modelos e o caso negativo `small` × origem turbo nos DOIS
 * sentidos, além de um descritor com o mesmo nome e bytes diferentes.
 */
class WhisperOrtUrlMatrizTest {

    private val modelos = listOf(
        WhisperOrtModelCatalog.MODEL,
        WhisperOrtModelCatalog.MODEL_SMALL,
        WhisperOrtModelCatalog.MODEL_TINY,
        WhisperOrtModelCatalog.MODEL_BASE,
    )

    @Test
    fun `url de cada modelo usa a origem e a revisao do proprio modelo`() {
        for (modelo in modelos) {
            val base = WhisperOrtModelDownload.basePara(modelo)
            val conjunto = WhisperOrtModelCatalog.conjuntoPara(modelo)
            assertTrue("conjunto vazio para $modelo", conjunto.isNotEmpty())
            for (entrada in conjunto) {
                val url = WhisperOrtModelDownload.urlDe(modelo, entrada.name)
                assertTrue("$modelo/${entrada.name} fora da origem: $url", url.startsWith(base))
                val caminho = if (entrada.name.endsWith(".onnx")) "onnx/${entrada.name}" else entrada.name
                assertEquals("$modelo/${entrada.name}: caminho remoto", "$base/$caminho", url)
            }
        }
    }

    @Test
    fun `origem do small nao e a do turbo e vice-versa`() {
        val small = WhisperOrtModelDownload.basePara(WhisperOrtModelCatalog.MODEL_SMALL)
        val turbo = WhisperOrtModelDownload.basePara(WhisperOrtModelCatalog.MODEL)
        assertTrue("small precisa citar a revisao do small", small.contains(WhisperOrtModelCatalog.REVISION_SMALL))
        assertTrue("turbo precisa citar a revisao do turbo", turbo.contains(WhisperOrtModelCatalog.REVISION))
        assertTrue("origens nao podem coincidir", small != turbo)
        // O defeito da R130 em uma linha: a URL default do downloader é a do
        // turbo, e é ela que a célula do small usava sem pedir o modelo.
        val nomeDoSmall = WhisperOrtModelCatalog.activeSmall.first().name
        assertTrue(
            "a URL legada aponta para o turbo (por desenho)",
            WhisperOrtModelDownload.urlDe(nomeDoSmall).startsWith(turbo),
        )
        assertTrue(
            "a URL do small NAO pode apontar para o turbo",
            !WhisperOrtModelDownload.urlDe(WhisperOrtModelCatalog.MODEL_SMALL, nomeDoSmall).startsWith(turbo),
        )
    }

    @Test
    fun `descritor coerente com o modelo e aceito nos quatro modelos`() {
        for (modelo in modelos) {
            assertNull(
                "conjunto do próprio $modelo recusado",
                WhisperOrtModelDownload.incoerencia(modelo, WhisperOrtModelCatalog.conjuntoPara(modelo)),
            )
        }
    }

    @Test
    fun `small com origem do turbo e recusado`() {
        val recusa = WhisperOrtModelDownload.incoerencia(
            WhisperOrtModelCatalog.MODEL,
            WhisperOrtModelCatalog.activeSmall,
        )
        assertNotNull("o caso negativo da R130 tem de ser recusado", recusa)
        assertTrue("motivo precisa nomear o modelo", recusa!!.contains(WhisperOrtModelCatalog.MODEL))
        // Os quatro modelos usam os MESMOS cinco nomes de arquivo: quem os separa
        // é o tamanho. Se o discriminante fosse o nome, `small` e `turbo` seriam
        // indistinguíveis e o guard de tamanho do download seria a única defesa
        // (foi o que aconteceu na R130).
        assertTrue("motivo precisa apontar o descritor divergente", recusa.contains("descritor nao e o de"))
        assertTrue("motivo precisa citar a divergencia de bytes", recusa.contains("bytes"))
        assertTrue(recusa.contains("encoder_model_int8.onnx"))
    }

    @Test
    fun `os quatro modelos compartilham os nomes e so tamanho e SHA os separam`() {
        // Prova explícita de por que a checagem por nome não bastaria.
        val turbos = WhisperOrtModelCatalog.active.map { it.name }.toSet()
        val smalls = WhisperOrtModelCatalog.activeSmall.map { it.name }.toSet()
        assertEquals("nomes do turbo e do small", turbos, smalls)
        val bytesTurbo = WhisperOrtModelCatalog.active.first { it.name == "encoder_model_int8.onnx" }
        val bytesSmall = WhisperOrtModelCatalog.activeSmall.first { it.name == "encoder_model_int8.onnx" }
        assertEquals("bytes do encoder do small", 92_326_127L, bytesSmall.sizeBytes)
        assertEquals("bytes do encoder do turbo", 644_822_094L, bytesTurbo.sizeBytes)
        assertTrue("SHA do encoder tem de diferir", bytesTurbo.sha256 != bytesSmall.sha256)
    }

    @Test
    fun `turbo com o conjunto do small e recusado no sentido inverso`() {
        val recusa = WhisperOrtModelDownload.incoerencia(
            WhisperOrtModelCatalog.MODEL_SMALL,
            WhisperOrtModelCatalog.active,
        )
        assertNotNull(recusa)
        assertTrue(recusa!!.contains(WhisperOrtModelCatalog.MODEL_SMALL))
    }

    @Test
    fun `tiny e base nao se misturam`() {
        assertNotNull(
            "tiny com o conjunto do base",
            WhisperOrtModelDownload.incoerencia(
                WhisperOrtModelCatalog.MODEL_TINY,
                WhisperOrtModelCatalog.activeBase,
            ),
        )
        assertNotNull(
            "base com o conjunto do tiny",
            WhisperOrtModelDownload.incoerencia(
                WhisperOrtModelCatalog.MODEL_BASE,
                WhisperOrtModelCatalog.activeTiny,
            ),
        )
    }

    @Test
    fun `mesmo nome com bytes diferentes e recusado`() {
        // Os cinco nomes do turbo são os mesmos do small, exceto os tamanhos.
        val forjado = WhisperOrtModelCatalog.active.map { entrada ->
            if (entrada.name == "encoder_model_int8.onnx") {
                entrada.copy(sizeBytes = WhisperOrtModelCatalog.activeSmall.first().sizeBytes)
            } else {
                entrada
            }
        }
        val recusa = WhisperOrtModelDownload.incoerencia(WhisperOrtModelCatalog.MODEL, forjado)
        assertNotNull("descritor com nome certo e tamanho de outro export tem de ser recusado", recusa)
        assertTrue(recusa!!.contains("descritor nao e o de"))
    }

    @Test
    fun `baixarDoModelo recusa modelo desconhecido sem tocar em rede`() {
        val staging = kotlin.io.path.createTempDirectory("r131-url-matriz").toFile()
        try {
            val resultado = WhisperOrtModelDownload.baixarDoModelo(
                "whisper-inexistente", staging,
                isCancelada = { false },
                onProgresso = { },
                abrirConexao = { throw AssertionError("não podia abrir conexão para modelo inválido") },
            )
            val falhou = resultado as? WhisperOrtModelDownload.Resultado.Falhou
            assertNotNull("modelo desconhecido tem de falhar tipado", falhou)
            assertTrue(falhou!!.motivo.contains("whisper-inexistente"))
        } finally {
            staging.deleteRecursively()
        }
    }

    @Test
    fun `baixarDoModelo usa a origem do modelo que recebeu`() {
        val staging = kotlin.io.path.createTempDirectory("r131-url-origem").toFile()
        val urls = ArrayList<String>()
        try {
            // Servidor controlado: registra a URL e recusa, sem baixar bytes.
            val resultado = WhisperOrtModelDownload.baixarDoModelo(
                WhisperOrtModelCatalog.MODEL_SMALL, staging,
                isCancelada = { false },
                onProgresso = { },
                abrirConexao = { url ->
                    urls.add(url)
                    throw java.io.IOException("servidor de prova")
                },
            )
            assertTrue(resultado is WhisperOrtModelDownload.Resultado.Falhou)
            assertTrue("nenhuma URL registrada", urls.isNotEmpty())
            val esperado = WhisperOrtModelDownload.basePara(WhisperOrtModelCatalog.MODEL_SMALL)
            assertTrue(
                "a primeira URL pedida precisa ser do small: ${urls.first()}",
                urls.first().startsWith(esperado),
            )
        } finally {
            staging.deleteRecursively()
        }
    }
}
