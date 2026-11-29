package br.gov.sp.pcsp.launcher

import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * R129/T03b — instalação do pacote NPU por modelo (regra pura).
 *
 * Cobre: plano/destino por chave modelo|versão, recusa de transporte divergente,
 * manifesto trocado ou fora de ordem, conteúdo corrompido, pacote já instalado
 * (não baixa de novo) e a versão anterior do turbo.
 */
class WhisperNpuInstaladorTest {

    private fun manifesto(
        modelo: String,
        schema: String = "sig-whisper-npu-pacote/v2",
        mel: Int = 80,
        arquivos: List<Triple<String, String, Long>>,
        versao: String? = null,
    ): String {
        val raiz = JSONObject()
            .put("schema", schema)
            .put("modelo", modelo)
            .put("mel_bins", mel)
            .put("cache_posicoes", 200)
            .put("cache_self_passado", 199)
            .put("tipo_pacote", if (schema.endsWith("/v2")) "float" else "w8a16")
        if (versao != null) raiz.put("versao", versao)
        val arr = JSONArray()
        for ((nome, papel, bytes) in arquivos) {
            arr.put(JSONObject().put("nome", nome).put("papel", papel).put("bytes", bytes).put("sha256", "c".repeat(64)))
        }
        return raiz.put("arquivos", arr).toString()
    }

    private fun arquivosFloat() = listOf(
        Triple("encoder.bin", "encoder", 10L),
        Triple("decoder.bin", "decoder", 20L),
        Triple("encoder-wrapper-f16.onnx", "encoder", 30L),
        Triple("decoder-wrapper-f16.onnx", "decoder", 40L),
    )

    private fun entrada(
        modelo: String? = "whisper-tiny",
        zipBytes: Long = WhisperNpuModelos.TINY.zipBytes,
        zipSha: String = WhisperNpuModelos.TINY.zipSha256,
        texto: String = manifesto("whisper-tiny", arquivos = arquivosFloat()),
        arquivos: List<Triple<String, String, Long>> = arquivosFloat(),
        hashAlterado: Map<String, String> = emptyMap(),
        jaInstalado: Boolean = false,
    ) = WhisperNpuInstalador.Entrada(
        modeloId = modelo,
        zipBytes = zipBytes,
        zipSha256 = zipSha,
        manifestoTexto = texto,
        tamanhos = arquivos.associate { it.first to it.third },
        hashes = arquivos.associate { it.first to "c".repeat(64) } + hashAlterado,
        jaInstalado = jaInstalado,
    )

    @Test
    fun `pacote integro fica pronto no diretorio do modelo e da versao`() {
        val r = WhisperNpuInstalador.decidir(entrada(), raiz = "/dados/whisper-npu")
        assertTrue(r is WhisperNpuInstalador.Resultado.Pronto)
        val pronto = r as WhisperNpuInstalador.Resultado.Pronto
        assertEquals("/dados/whisper-npu/whisper-tiny/1", pronto.dir)
        assertEquals("whisper-tiny|v1", pronto.chave)
        assertEquals(1, pronto.manifesto.versao.toInt())
    }

    @Test
    fun `destino separa modelo e versao e nunca colide`() {
        val raiz = "/r"
        val tiny1 = WhisperNpuInstalador.dirDoPacote(raiz, "whisper-tiny", "1")
        val base1 = WhisperNpuInstalador.dirDoPacote(raiz, "whisper-base", "1")
        val turbo2 = WhisperNpuInstalador.dirDoPacote(raiz, "whisper-large-v3-turbo", "2")
        val turbo3 = WhisperNpuInstalador.dirDoPacote(raiz, "whisper-large-v3-turbo", "3")
        assertEquals(4, setOf(tiny1, base1, turbo2, turbo3).size)
        assertNotEquals(WhisperNpuInstalador.dirStaging(raiz, "whisper-tiny", "1", 10L), tiny1)
        assertTrue(WhisperNpuInstalador.dirStaging(raiz, "whisper-tiny", "1", 10L).contains(".staging-"))
    }

    @Test
    fun `transporte divergente recusa antes de olhar o manifesto`() {
        val bytesErrados = WhisperNpuInstalador.decidir(entrada(zipBytes = 1L), "/r")
        assertTrue(bytesErrados is WhisperNpuInstalador.Resultado.TransporteDivergente)
        assertEquals(1L, (bytesErrados as WhisperNpuInstalador.Resultado.TransporteDivergente).obtidoBytes)

        val shaErrado = WhisperNpuInstalador.decidir(entrada(zipSha = "0".repeat(64)), "/r")
        assertTrue(shaErrado is WhisperNpuInstalador.Resultado.TransporteDivergente)
        assertEquals(false, (shaErrado as WhisperNpuInstalador.Resultado.TransporteDivergente).shaConfere)
    }

    @Test
    fun `manifesto trocado entre modelos e recusado`() {
        val r = WhisperNpuInstalador.decidir(
            entrada(texto = manifesto("whisper-base", arquivos = arquivosFloat())),
            "/r",
        )
        assertEquals("modelo_trocado:whisper-base", (r as WhisperNpuInstalador.Resultado.ManifestoInvalido).motivo)
    }

    @Test
    fun `manifesto fora de ordem e aceito e o conteudo corrompido e recusado`() {
        val invertido = arquivosFloat().reversed()
        val ok = WhisperNpuInstalador.decidir(
            entrada(texto = manifesto("whisper-tiny", arquivos = invertido), arquivos = invertido),
            "/r",
        )
        assertTrue(ok is WhisperNpuInstalador.Resultado.Pronto)

        val corrompido = WhisperNpuInstalador.decidir(entrada(hashAlterado = mapOf("decoder.bin" to "d".repeat(64))), "/r")
        assertEquals("sha:decoder.bin", (corrompido as WhisperNpuInstalador.Resultado.ConteudoInvalido).motivo)

        // Arquivo exigido pelo contrato mas ausente do manifesto: recusa no manifesto.
        val faltandoNoManifesto = arquivosFloat().filter { !it.first.contains("decoder-wrapper") }
        val semWrapper = WhisperNpuInstalador.decidir(
            entrada(texto = manifesto("whisper-tiny", arquivos = faltandoNoManifesto), arquivos = faltandoNoManifesto),
            "/r",
        )
        assertEquals("ausente:decoder/onnx", (semWrapper as WhisperNpuInstalador.Resultado.ManifestoInvalido).motivo)

        // Arquivo no manifesto mas ausente na extração: recusa no conteúdo.
        val naoExtraido = WhisperNpuInstalador.decidir(
            entrada(arquivos = arquivosFloat().filter { !it.first.contains("decoder-wrapper") }),
            "/r",
        )
        assertEquals(
            "ausente:decoder-wrapper-f16.onnx",
            (naoExtraido as WhisperNpuInstalador.Resultado.ConteudoInvalido).motivo,
        )
    }

    @Test
    fun `pacote ja instalado nao baixa de novo`() {
        val r = WhisperNpuInstalador.decidir(
            entrada(zipBytes = 1L, zipSha = "0".repeat(64), jaInstalado = true),
            "/r",
        )
        assertEquals("whisper-tiny|v1", (r as WhisperNpuInstalador.Resultado.JaInstalado).chave)
    }

    @Test
    fun `turbo v2 verificado instala no diretorio da versao 2`() {
        val arquivosV2 = listOf(
            Triple("sig_whisper_enc_w8a16.bin", "encoder", 10L),
            Triple("sig_whisper_enc_w8a16_i16io.onnx", "encoder", 11L),
        )
        val r = WhisperNpuInstalador.decidir(
            WhisperNpuInstalador.Entrada(
                modeloId = "whisper-large-v3-turbo",
                zipBytes = WhisperNpuModelos.TURBO.zipBytes,
                zipSha256 = WhisperNpuModelos.TURBO.zipSha256,
                manifestoTexto = manifesto("whisper-large-v3-turbo", schema = "sig-whisper-npu-pacote/v1", mel = 128, arquivos = arquivosV2, versao = "2"),
                tamanhos = arquivosV2.associate { it.first to it.third },
                hashes = arquivosV2.associate { it.first to "c".repeat(64) },
            ),
            "/r",
        )
        assertTrue(r is WhisperNpuInstalador.Resultado.Pronto)
        val p = r as WhisperNpuInstalador.Resultado.Pronto
        assertEquals("/r/whisper-large-v3-turbo/2", p.dir)
        assertEquals("whisper-large-v3-turbo|v2", p.chave)
    }

    @Test
    fun `modelo sem contrato devolve pacote ausente`() {
        assertEquals(
            WhisperNpuInstalador.Resultado.PacoteAusente,
            WhisperNpuInstalador.decidir(entrada(modelo = "whisper-medium"), "/r"),
        )
        assertEquals(
            WhisperNpuInstalador.Resultado.PacoteAusente,
            WhisperNpuInstalador.decidir(entrada(modelo = null), "/r"),
        )
    }

    @Test
    fun `transporteConfere exige bytes e sha do contrato`() {
        assertTrue(WhisperNpuInstalador.transporteConfere(WhisperNpuModelos.BASE, WhisperNpuModelos.BASE.zipBytes, WhisperNpuModelos.BASE.zipSha256.uppercase()))
        assertTrue(!WhisperNpuInstalador.transporteConfere(WhisperNpuModelos.BASE, WhisperNpuModelos.BASE.zipBytes - 1, WhisperNpuModelos.BASE.zipSha256))
        assertTrue(!WhisperNpuInstalador.transporteConfere(WhisperNpuModelos.BASE, WhisperNpuModelos.BASE.zipBytes, "0".repeat(64)))
    }
}
