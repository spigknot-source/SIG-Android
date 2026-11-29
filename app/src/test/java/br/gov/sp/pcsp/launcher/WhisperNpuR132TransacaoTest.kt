package br.gov.sp.pcsp.launcher

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.ByteArrayOutputStream
import java.io.File
import java.security.MessageDigest

/**
 * R132/T02 — TRANSAÇÃO de instalação: promoção com ponto único de
 * cancelamento/commit, backup que nunca é apagado antes do julgamento final e
 * derivados `-i16` conferidos por SHA.
 *
 * Defeitos da R131 que estas células prendem:
 *
 * 1. o rollback apagava o destino com um `apagar` cego — se o novo não saísse,
 *    o único pacote íntegro morria antes de saber se voltaria;
 * 2. o cancelamento era consultado antes de `PROMOVENDO`, longe do primeiro
 *    rename, e o fluxo de tela continuava prometendo `Cancelar`;
 * 3. `prontos` validava tamanho + SHA do ORIGINAL, nunca o SHA do DERIVADO que
 *    o HTP abre — um derivado alterado de mesmo tamanho passava.
 */
class WhisperNpuR132TransacaoTest {

    @get:Rule
    val temp = TemporaryFolder()

    private fun sha(b: ByteArray) = MessageDigest.getInstance("SHA-256")
        .digest(b).joinToString("") { "%02x".format(it) }

    /** Disco FAKE com falhas injetadas por operação. */
    private class DiscoFake(
        val dirs: MutableSet<String>,
        private val arquivos: MutableSet<String> = mutableSetOf(),
        /** `true` = a operação falha (devolve false). */
        var falhaRename: (de: String, para: String) -> Boolean = { _, _ -> false },
        var falhaApagar: (String) -> Boolean = { false },
        var recusaVerificar: (String) -> String? = { null },
    ) : WhisperNpuPromocao.Disco {
        val apagados = ArrayList<String>()
        val renames = ArrayList<String>()

        override fun ehDiretorio(caminho: String): Boolean = caminho in dirs
        override fun existe(caminho: String): Boolean = caminho in dirs || caminho in arquivos
        override fun renomear(de: String, para: String): Boolean {
            renames.add("$de->$para")
            if (falhaRename(de, para)) return false
            dirs.remove(de)
            dirs.add(para)
            return true
        }

        override fun apagar(caminho: String): Boolean {
            apagados.add(caminho)
            if (falhaApagar(caminho)) return false
            return dirs.remove(caminho) || arquivos.remove(caminho)
        }

        override fun verificar(caminho: String): String? = recusaVerificar(caminho)
    }

    // --------------------------------------------------- ponto único de commit

    @Test
    fun `cancelado antes do commit mantem o destino e nao faz nenhum rename`() {
        val disco = DiscoFake(dirs = mutableSetOf("/staging", "/destino"))
        val resultado = WhisperNpuPromocao.promover(
            "/staging", "/destino", "/backup", disco, cancelado = { true },
        )
        assertEquals(WhisperNpuPromocao.Desfecho.CANCELADO, resultado.desfecho)
        assertTrue("nenhum rename: ${disco.renames}", disco.renames.isEmpty())
        assertTrue("nenhum apagar: ${disco.apagados}", disco.apagados.isEmpty())
        assertTrue("anterior continua no destino", "/destino" in disco.dirs)
        assertFalse("nenhum backup criado", "/backup" in disco.dirs)
    }

    @Test
    fun `depois do ponto de commit o cancelamento nao interrompe`() {
        val disco = DiscoFake(dirs = mutableSetOf("/staging", "/destino"))
        var consultas = 0
        val resultado = WhisperNpuPromocao.promover(
            "/staging", "/destino", "/backup", disco, cancelado = { consultas++; consultas > 1 },
        )
        assertEquals("uma unica consulta", 1, consultas)
        assertEquals(WhisperNpuPromocao.Desfecho.ATIVADO, resultado.desfecho)
    }

    @Test
    fun `sem anterior o cancelamento nao publica destino`() {
        val disco = DiscoFake(dirs = mutableSetOf("/staging"))
        val resultado = WhisperNpuPromocao.promover(
            "/staging", "/destino", "/backup", disco, cancelado = { true },
        )
        assertEquals(WhisperNpuPromocao.Desfecho.CANCELADO, resultado.desfecho)
        assertFalse("/destino" in disco.dirs)
    }

    // ------------------------------------------------- o anterior nunca morre

    @Test
    fun `rollback sem conseguir voltar o anterior preserva o backup`() {
        val disco = DiscoFake(
            dirs = mutableSetOf("/staging", "/destino"),
            falhaRename = { de, _ -> de == "/backup" },
            recusaVerificar = { "conteudo-invalido" },
        )
        val resultado = WhisperNpuPromocao.promover("/staging", "/destino", "/backup", disco)
        assertEquals(WhisperNpuPromocao.Desfecho.REVERTIDO_FALHOU, resultado.desfecho)
        assertFalse("backup NUNCA apagado depois de o novo assumir", "/backup" in disco.apagados)
        assertTrue("motivo cita o backup recuperavel: ${resultado.detalhe}", resultado.detalhe.contains("/backup"))
    }

    @Test
    fun `verificacao final recusou volta o anterior e prova a restauracao`() {
        var verificado = 0
        val disco = DiscoFake(
            dirs = mutableSetOf("/staging", "/destino"),
            recusaVerificar = { if (verificado++ == 0) "sha:novo" else null },
        )
        val resultado = WhisperNpuPromocao.promover("/staging", "/destino", "/backup", disco)
        assertEquals(WhisperNpuPromocao.Desfecho.REVERTIDO, resultado.desfecho)
        assertTrue("anterior de volta no destino", "/destino" in disco.dirs)
        assertFalse("backup consumido pelo retorno", "/backup" in disco.dirs)
        assertTrue("verificacao do retorno aconteceu", verificado >= 2)
    }

    @Test
    fun `rename do anterior que falha recusa e nao apaga nada`() {
        val disco = DiscoFake(
            dirs = mutableSetOf("/staging", "/destino"),
            falhaRename = { de, _ -> de == "/destino" },
        )
        val resultado = WhisperNpuPromocao.promover("/staging", "/destino", "/backup", disco)
        assertEquals(WhisperNpuPromocao.Desfecho.RECUSADO, resultado.desfecho)
        assertTrue("nada apagado: ${disco.apagados}", disco.apagados.isEmpty())
        assertTrue("/destino" in disco.dirs)
    }

    // ------------------------------------------------------- derivados i16

    private val contratoQuant: WhisperNpuModelos.Contrato get() = WhisperNpuModelos.SMALL

    // ---- fixture do manifesto `small`, no formato publicado (igual ao
    // WhisperNpuPacoteQuantTest; o parser real tem exigências demais para
    // improvisar um JSON "parecido": enc[mel*3000], 12 camadas de cache self
    // 8 bits e 24 K/V cruzadas, máscara de faixa cheia, logits do vocabulário).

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

    private val escala16 = 3.0598983391242298e-05
    private val escalaMascara = 1.0
    private val escalaCache = 0.00048828125
    private val escalaLogits = 7.6e-05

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

    /** Manifesto do `small` no formato publicado (v1), com os três grafos. */
    private fun manifestSmall(): String {
        val grafos = StringBuilder()
        grafos.append(
            """{"nome":"enc","papel":"encoder","o":2,"vtcm_mb":8,"entradas":[""" +
                tensor("input_features", "QNN_DATATYPE_UFIXED_POINT_16", "1,80,3000", 4.677007018472068e-05, -32072) +
                """],"saidas":[""" +
                tensor("sig_hidden_after_layer_norm", "QNN_DATATYPE_UFIXED_POINT_16", "1,1500,768", escala16, -32768) +
                """]}""",
        )
        grafos.append(
            """,{"nome":"proj","papel":"projetor","o":3,"vtcm_mb":8,"entradas":[""" +
                tensor("sig_hidden_after_layer_norm", "QNN_DATATYPE_UFIXED_POINT_16", "1,1500,768", escala16, -32768) +
                """],"saidas":[""" + cruzadasProjetor() + """]}""",
        )
        grafos.append(
            """,{"nome":"dec","papel":"decoder","o":3,"vtcm_mb":8,"entradas":[""" +
                tensor("input_ids", "QNN_DATATYPE_INT_32", "1,1", null, null) + "," +
                tensor("position_ids", "QNN_DATATYPE_INT_32", "1", null, null) + "," +
                tensor("attention_mask", "QNN_DATATYPE_UFIXED_POINT_16", "1,1,1,200", escalaMascara, -65535) + "," +
                camadas(-128) +
                """],"saidas":[""" + saidasCache() + "," +
                tensor("logits", "QNN_DATATYPE_UFIXED_POINT_16", "1,51865,1,1", escalaLogits, -17867) +
                """]}""",
        )
        val arquivos = listOf(
            bin("enc.bin", "encoder"),
            """{"nome":"enc-wrapper.onnx","papel":"encoder","bytes":452,"sha256":"${"b".repeat(64)}"}""",
            bin("proj.bin", "projetor"),
            """{"nome":"proj-wrapper.onnx","papel":"projetor","bytes":1905,"sha256":"${"c".repeat(64)}"}""",
            bin("dec.bin", "decoder"),
            """{"nome":"dec-wrapper.onnx","papel":"decoder","bytes":5156,"sha256":"${"d".repeat(64)}"}""",
        ).joinToString(",")
        return """
        {
         "schema": "sig-whisper-npu-pacote/v1",
         "modelo": "whisper-small",
         "versao": "1",
         "mel_bins": 80,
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

    /** ModelProto mínimo com um IO de entrada e um de saída no `elemType` dado. */
    private fun modeloOnnx(elemType: Int): ByteArray {
        fun varint(v: Long): ByteArray {
            val out = ByteArrayOutputStream()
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
            campoBytes(1, nome.toByteArray()) + campoBytes(
                2,
                campoBytes(1, campoVarint(1, elemType.toLong())),
            )
        val graph = campoBytes(11, valueInfo("in")) + campoBytes(12, valueInfo("out"))
        return campoVarint(1, 8) + campoBytes(7, graph)
    }

    /** Pacote `small` sintético com os três derivados gerados pelo próprio código. */
    private fun pacoteSmallComDerivados(): Pair<File, PacoteQuant> {
        val dir = temp.newFolder("small")
        val json = manifestSmall()
        File(dir, WhisperNpuInstalador.NOME_MANIFESTO).writeText(json)
        val pacote = PacoteQuant.ler(json, contratoQuant)
        for (papel in listOf("encoder", "projetor", "decoder")) {
            File(dir, pacote.wrapperDe(papel).nome)
                .writeBytes(modeloOnnx(WhisperNpuWrapperI16.TIPO_UINT16))
        }
        val gerados = WhisperNpuDerivados.garantir(dir, pacote).getOrThrow()
        assertEquals("tres derivados", 3, gerados.size)
        return dir to pacote
    }

    @Test
    fun `derivado inalterado passa a conferencia completa`() {
        val (dir, pacote) = pacoteSmallComDerivados()
        assertNull(WhisperNpuDerivados.verificar(dir, pacote))
        assertTrue(WhisperNpuDerivados.prontos(dir, pacote))
    }

    @Test
    fun `derivado alterado de mesmo tamanho e recusado pelo SHA`() {
        val (dir, pacote) = pacoteSmallComDerivados()
        val derivado = WhisperNpuDerivados.caminho(dir, pacote.wrapperDe("decoder").nome)
        val bytes = derivado.readBytes()
        assertTrue("derivado com conteudo", bytes.isNotEmpty())
        bytes[bytes.size / 2] = (bytes[bytes.size / 2].toInt() xor 0x5A).toByte()
        derivado.writeBytes(bytes)
        val recusa = WhisperNpuDerivados.verificar(dir, pacote)
        assertNotNull("deveria recusar o derivado alterado", recusa)
        assertTrue("recusa cita o derivado: $recusa", recusa!!.contains("derivado"))
        // A checagem BARATA continua passando: era ela que a admissão antiga
        // usava, e é por isso que o defeito existia.
        assertTrue("prontos barato nao pega", WhisperNpuDerivados.prontos(dir, pacote))
    }

    @Test
    fun `marcador de outro modelo e recusado`() {
        val (dir, pacote) = pacoteSmallComDerivados()
        val marcador = File(dir, WhisperNpuDerivados.MARCADOR)
        marcador.writeText(marcador.readText().replace(contratoQuant.id, "whisper-base"))
        val recusa = WhisperNpuDerivados.verificar(dir, pacote)
        assertNotNull(recusa)
        assertTrue("recusa cita o modelo: $recusa", recusa!!.contains("modelo"))
    }

    @Test
    fun `marcador ausente e SHA do original divergente sao recusados`() {
        val (dir, pacote) = pacoteSmallComDerivados()
        val marcador = File(dir, WhisperNpuDerivados.MARCADOR)
        val original = marcador.readText()
        val shaEnc = sha(File(dir, pacote.wrapperDe("encoder").nome).readBytes())
        marcador.writeText(original.replace(shaEnc, "f".repeat(64)))
        assertTrue(
            "recusa por SHA do original",
            WhisperNpuDerivados.verificar(dir, pacote)?.contains("original") == true,
        )
        marcador.writeText(original)
        marcador.delete()
        assertEquals("marcador i16 ausente", WhisperNpuDerivados.verificar(dir, pacote))
    }
}
