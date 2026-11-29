package br.gov.sp.pcsp.launcher

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.File

/**
 * R130/T03 — contrato do pacote `small` no PRODUTO (três grafos, 80 mel, cache
 * `UFIXED_POINT_8` com offset −128) e geração dos wrappers `-i16`.
 *
 * O JSON é montado no próprio teste, no formato do manifesto publicado
 * (`sig-whisper-npu-pacote/v1`), para provar as recusas sem carregar 339 MB.
 */
class WhisperNpuPacoteQuantTest {

    @get:Rule
    val temp = TemporaryFolder()

    // --------------------------------------------------------------- fixture

    private fun tensor(
        nome: String,
        dtype: String,
        forma: String,
        escala: Double?,
        offset: Int?,
    ): String = buildString {
        append("""{"nome":"$nome","dtype":"$dtype","forma":[$forma]""")
        if (escala == null) append(""","escala":null,"offset":null""") else {
            append(""","escala":$escala,"offset":$offset""")
        }
        append('}')
    }

    private val escala16 = 0.0009995163418352604
    private val offset16 = -33941
    private val escalaMascara = 0.0015259021893143654
    private val escalaCache = 0.06397456675767899
    private val escalaLogits = 0.0012925398768857121

    private fun camadas(offsetCache: Int): String = (0 until 12).joinToString(",") { i ->
        tensor("k_cache_self_${i}_in", "QNN_DATATYPE_UFIXED_POINT_8", "12,1,64,199", escalaCache, offsetCache) + "," +
            tensor("v_cache_self_${i}_in", "QNN_DATATYPE_UFIXED_POINT_8", "12,1,199,64", escalaCache, offsetCache) + "," +
            tensor("k_cache_cross_$i", "QNN_DATATYPE_UFIXED_POINT_8", "12,1,64,1500", escalaCache, offsetCache) + "," +
            tensor("v_cache_cross_$i", "QNN_DATATYPE_UFIXED_POINT_8", "12,1,1500,64", escalaCache, offsetCache)
    }

    private fun saidasCache(): String = (0 until 12).joinToString(",") { i ->
        tensor("k_cache_self_${i}_out", "QNN_DATATYPE_UFIXED_POINT_8", "12,1,64,199", escalaCache, -128) + "," +
            tensor("v_cache_self_${i}_out", "QNN_DATATYPE_UFIXED_POINT_8", "12,1,199,64", escalaCache, -128)
    }

    private fun cruzadasProjetor(offsetCache: Int = -128): String = (0 until 12).joinToString(",") { i ->
        tensor("k_cache_cross_$i", "QNN_DATATYPE_UFIXED_POINT_8", "12,1,64,1500", escalaCache, offsetCache) + "," +
            tensor("v_cache_cross_$i", "QNN_DATATYPE_UFIXED_POINT_8", "12,1,1500,64", escalaCache, offsetCache)
    }

    private fun bin(nome: String, papel: String): String =
        """{"nome":"$nome","papel":"$papel","bytes":2048,"sha256":"${"a".repeat(64)}"}"""

    private fun manifest(
        melBins: Int = 80,
        cacheOffset: Int = -128,
        mascaraOffset: Int = -65535,
        comProjetor: Boolean = true,
    ): String {
        val grafos = StringBuilder()
        grafos.append(
            """{"nome":"enc","papel":"encoder","o":2,"vtcm_mb":8,"entradas":[""" +
                tensor("input_features", "QNN_DATATYPE_UFIXED_POINT_16", "1,80,3000", 4.677007018472068e-05, -32072) +
                """],"saidas":[""" +
                tensor("sig_hidden_after_layer_norm", "QNN_DATATYPE_UFIXED_POINT_16", "1,1500,768", escala16, offset16) +
                """]}""",
        )
        if (comProjetor) {
            grafos.append(
                """,{"nome":"proj","papel":"projetor","o":3,"vtcm_mb":8,"entradas":[""" +
                    tensor("sig_hidden_after_layer_norm", "QNN_DATATYPE_UFIXED_POINT_16", "1,1500,768", escala16, offset16) +
                    """],"saidas":[""" + cruzadasProjetor(cacheOffset) + """]}""",
            )
        }
        grafos.append(
            """,{"nome":"dec","papel":"decoder","o":3,"vtcm_mb":8,"entradas":[""" +
                tensor("input_ids", "QNN_DATATYPE_INT_32", "1,1", null, null) + "," +
                tensor("position_ids", "QNN_DATATYPE_INT_32", "1", null, null) + "," +
                tensor("attention_mask", "QNN_DATATYPE_UFIXED_POINT_16", "1,1,1,200", escalaMascara, mascaraOffset) + "," +
                camadas(cacheOffset) +
                """],"saidas":[""" + saidasCache() + "," +
                tensor("logits", "QNN_DATATYPE_UFIXED_POINT_16", "1,51865,1,1", escalaLogits, -17867) +
                """]}""",
        )
        val arquivos = listOfNotNull(
            bin("enc.bin", "encoder"),
            """{"nome":"enc-wrapper.onnx","papel":"encoder","bytes":452,"sha256":"${"b".repeat(64)}"}""",
            if (comProjetor) bin("proj.bin", "projetor") else null,
            if (comProjetor) """{"nome":"proj-wrapper.onnx","papel":"projetor","bytes":1905,"sha256":"${"c".repeat(64)}"}""" else null,
            bin("dec.bin", "decoder"),
            """{"nome":"dec-wrapper.onnx","papel":"decoder","bytes":5156,"sha256":"${"d".repeat(64)}"}""",
        ).joinToString(",")
        return """
        {
         "schema": "sig-whisper-npu-pacote/v1",
         "modelo": "whisper-small",
         "versao": "1",
         "mel_bins": $melBins,
         "cache_posicoes": 200,
         "cache_self_passado": 199,
         "camadas": {"encoder": 12, "decoder": 12, "projecoes_cruzadas": 24},
         "d_model": 768,
         "heads": 12,
         "head_dim": 64,
         "vocab": 51865,
         "grafos": [$grafos],
         "arquivos": [$arquivos]
        }
        """.trimIndent()
    }

    private val contrato = WhisperNpuModelos.SMALL

    // ----------------------------------------------------------------- testes

    @Test
    fun `manifesto real do small entra com os tres grafos e sem requantizacao`() {
        val pacote = PacoteQuant.ler(manifest(), contrato)

        assertEquals("whisper-small", pacote.modelo)
        assertEquals(80, pacote.melBins)
        assertEquals(3, pacote.grafos.size)
        assertEquals(24, pacote.cruzadas.size)
        assertEquals(24, pacote.cachesSelf.size)
        assertTrue("encoder → projetor direto", pacote.encoderProjetorDireto)
        assertTrue("todos os pares de cache iguais (cache 8 bits)", pacote.cachesComRequantizacao.isEmpty())
        assertTrue("todas as cruzadas iguais", pacote.cruzadasComRequantizacao.isEmpty())
        assertEquals(-128, pacote.cachesSelf.first().second.offset)
        assertEquals(-65535, pacote.entradaMascara.offset)
    }

    @Test
    fun `cache com offset diferente de -128 e recusado com motivo`() {
        val recusa = runCatching { PacoteQuant.ler(manifest(cacheOffset = -127), contrato) }.exceptionOrNull()
        assertTrue("motivo estável", recusa is WhisperNpuModelos.RecusaManifesto)
        assertTrue(recusa!!.message!!.startsWith("cache_offset:"))
    }

    @Test
    fun `mascara sem o offset de faixa cheia e recusada`() {
        val recusa = runCatching { PacoteQuant.ler(manifest(mascaraOffset = -32768), contrato) }.exceptionOrNull()
        assertTrue(recusa is WhisperNpuModelos.RecusaManifesto)
        assertTrue(recusa!!.message!!.startsWith("mascara_offset:"))
    }

    @Test
    fun `manifesto de 128 bins nao entra no contrato do small`() {
        val recusa = runCatching { PacoteQuant.ler(manifest(melBins = 128), contrato) }.exceptionOrNull()
        assertTrue(recusa is WhisperNpuModelos.RecusaManifesto)
        assertTrue(recusa!!.message!!.startsWith("mel_bins:"))
    }

    @Test
    fun `pacote sem projetor e recusado`() {
        val recusa = runCatching { PacoteQuant.ler(manifest(comProjetor = false), contrato) }.exceptionOrNull()
        assertTrue(recusa is WhisperNpuModelos.RecusaManifesto)
        assertTrue(recusa!!.message!!.startsWith("sem_grafo:projetor"))
    }

    @Test
    fun `pacote de outro modelo e recusado`() {
        val json = manifest().replace("\"modelo\": \"whisper-small\"", "\"modelo\": \"whisper-base\"")
        val recusa = runCatching { PacoteQuant.ler(json, contrato) }.exceptionOrNull()
        assertTrue(recusa is WhisperNpuModelos.RecusaManifesto)
        assertTrue(recusa!!.message!!.startsWith("modelo_trocado:"))
    }

    // ---------------------------------------------------- derivados i16 (disco)

    @Test
    fun `derivados i16 sao gerados no pacote e conferem por marcador`() {
        val dir = temp.newFolder("small")
        val pacote = PacoteQuant.ler(manifest(), contrato)
        File(dir, "manifest.json").writeText(manifest())
        // Wrappers sintéticos: entrada e saída UINT16 (o caso do pacote publicado).
        File(dir, "enc-wrapper.onnx").writeBytes(modeloOnnx(WhisperNpuWrapperI16.TIPO_UINT16))
        File(dir, "proj-wrapper.onnx").writeBytes(modeloOnnx(WhisperNpuWrapperI16.TIPO_UINT16))
        File(dir, "dec-wrapper.onnx").writeBytes(modeloOnnx(WhisperNpuWrapperI16.TIPO_UINT16))

        // Tamanho declarado no manifesto não é conferido aqui (é a fase do
        // instalador); o derivado tem de manter o tamanho do ORIGINAL.
        val mapa = WhisperNpuDerivados.garantir(dir, pacote).getOrThrow()
        assertEquals(setOf("encoder", "projetor", "decoder"), mapa.keys)

        for ((papel, derivado) in mapa) {
            val original = File(dir, pacote.wrapperDe(papel).nome)
            assertTrue("${derivado.name} existe", derivado.isFile)
            assertEquals("mesmo tamanho do original", original.length(), derivado.length())
            assertTrue(
                WhisperNpuWrapperI16.tiposIo(derivado.readBytes())
                    .all { it.elemType == WhisperNpuWrapperI16.TIPO_INT16 },
            )
        }
        assertTrue(WhisperNpuDerivados.prontos(dir, pacote))

        // Pacote trocado (wrapper do original muda) invalida o marcador.
        File(dir, "enc-wrapper.onnx").writeBytes(modeloOnnx(WhisperNpuWrapperI16.TIPO_INT16))
        assertFalse(WhisperNpuDerivados.prontos(dir, pacote))
    }

    /** ModelProto mínimo com um IO de entrada e um de saída no `elemType` dado. */
    private fun modeloOnnx(elemType: Int): ByteArray {
        fun varint(v: Long): ByteArray {
            val out = java.io.ByteArrayOutputStream()
            var x = v
            while (true) {
                val b = (x and 0x7F).toInt()
                x = x ushr 7
                if (x == 0L) {
                    out.write(b)
                    return out.toByteArray()
                }
                out.write(b or 0x80)
            }
        }

        fun tag(f: Int, w: Int) = varint(((f shl 3) or w).toLong())

        fun campoBytes(f: Int, b: ByteArray) = tag(f, 2) + varint(b.size.toLong()) + b

        fun campoVarint(f: Int, v: Long) = tag(f, 0) + varint(v)

        fun valueInfo(nome: String): ByteArray =
            campoBytes(1, nome.toByteArray()) + campoBytes(2, campoBytes(1, campoVarint(1, elemType.toLong())))

        val graph = campoBytes(11, valueInfo("in")) + campoBytes(12, valueInfo("out"))
        return campoVarint(1, 8) + campoBytes(7, graph)
    }
}
