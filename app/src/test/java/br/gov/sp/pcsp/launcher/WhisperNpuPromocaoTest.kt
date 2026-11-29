package br.gov.sp.pcsp.launcher

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * R130/T02 — promoção atômica e reserva de espaço, em JVM.
 *
 * Cada teste é um ramo que a revisão da R129 apontou como não coberto: rename do
 * anterior que falha (o anterior NÃO pode ser apagado), rename do staging que
 * falha (rollback verificado), verificação final que recusa (rollback com o
 * anterior restaurado) e backup já ocupado (não apagar conteúdo alheio).
 */
class WhisperNpuPromocaoTest {

    /** Disco simulado: os caminhos são nomes; o conteúdo é o "tipo" do diretório. */
    private class DiscoFake : WhisperNpuPromocao.Disco {
        /** caminho -> conteúdo (null = diretório existe e é válido) */
        val conteudo = LinkedHashMap<String, String?>()
        val falhaRename = HashSet<String>()
        val falhaApagar = HashSet<String>()
        val renomeados = ArrayList<Pair<String, String>>()
        var recusarVerificacao: String? = null
        val caminhosVerificados = ArrayList<String>()

        override fun ehDiretorio(caminho: String): Boolean = caminho in conteudo
        override fun existe(caminho: String): Boolean = caminho in conteudo

        override fun renomear(de: String, para: String): Boolean {
            if (de in falhaRename) return false
            val valor = conteudo.remove(de) ?: return false
            conteudo[para] = valor
            renomeados.add(de to para)
            return true
        }

        override fun apagar(caminho: String): Boolean {
            if (caminho in falhaApagar) return false
            return conteudo.remove(caminho) != null
        }

        override fun verificar(caminho: String): String? {
            caminhosVerificados.add(caminho)
            if (!(caminho in conteudo)) return "ausente:$caminho"
            // A recusa vale para o conteúdo NOVO; o anterior restaurado passa —
            // é assim que o rollback é provado em vez de "declarado".
            if (caminho == destino && conteudo[caminho] == "novo") recusarVerificacao?.let { return it }
            return null
        }

        var destino = ""
    }

    private fun cenario(comAnterior: Boolean): DiscoFake {
        val disco = DiscoFake()
        disco.conteudo["/staging"] = "novo"
        if (comAnterior) disco.conteudo["/destino"] = "anterior"
        disco.destino = "/destino"
        return disco
    }

    @Test
    fun `promove com anterior e descarta o backup so depois de verificar`() {
        val disco = cenario(comAnterior = true)
        val resultado = WhisperNpuPromocao.promover("/staging", "/destino", "/backup", disco)

        assertEquals(WhisperNpuPromocao.Desfecho.ATIVADO, resultado.desfecho)
        assertEquals("novo", disco.conteudo["/destino"])
        // R133/T02 (B6) - a promocao NAO apaga mais o backup: a verificacao final e do
        // instalador, e apagar antes dela destruia o unico caminho de volta.
        assertEquals("o backup continua no disco", "anterior", disco.conteudo["/backup"])
        assertEquals("/backup", resultado.backupPreservado)
        assertTrue(WhisperNpuPromocao.descartarBackup(resultado.backupPreservado, disco))
        assertEquals("o backup sai depois da aprovacao final", null, disco.conteudo["/backup"])
    }

    @Test
    fun `rename do anterior que falha RECUSA e nao apaga o anterior`() {
        val disco = cenario(comAnterior = true)
        disco.falhaRename.add("/destino")

        val resultado = WhisperNpuPromocao.promover("/staging", "/destino", "/backup", disco)

        assertEquals(WhisperNpuPromocao.Desfecho.RECUSADO, resultado.desfecho)
        assertEquals("anterior intacto", "anterior", disco.conteudo["/destino"])
        assertEquals("staging preservado", "novo", disco.conteudo["/staging"])
        assertTrue(resultado.detalhe.contains("anterior intacto"))
    }

    @Test
    fun `rename do staging que falha restaura o anterior e verifica`() {
        val disco = cenario(comAnterior = true)
        disco.falhaRename.add("/staging")

        val resultado = WhisperNpuPromocao.promover("/staging", "/destino", "/backup", disco)

        assertEquals(WhisperNpuPromocao.Desfecho.REVERTIDO, resultado.desfecho)
        assertEquals("anterior de volta", "anterior", disco.conteudo["/destino"])
        assertTrue("rollback verificado", disco.caminhosVerificados.contains("/destino"))
    }

    @Test
    fun `rename do staging que falha sem anterior RECUSA com destino ausente`() {
        val disco = cenario(comAnterior = false)
        disco.falhaRename.add("/staging")

        val resultado = WhisperNpuPromocao.promover("/staging", "/destino", "/backup", disco)

        assertEquals(WhisperNpuPromocao.Desfecho.RECUSADO, resultado.desfecho)
        assertFalse(disco.conteudo.containsKey("/destino"))
    }

    @Test
    fun `verificacao final que recusa restaura o anterior e o verifica`() {
        val disco = cenario(comAnterior = true)
        disco.recusarVerificacao = "sha:decoder.bin"

        val resultado = WhisperNpuPromocao.promover("/staging", "/destino", "/backup", disco)

        assertEquals(WhisperNpuPromocao.Desfecho.REVERTIDO, resultado.desfecho)
        assertEquals("anterior de volta", "anterior", disco.conteudo["/destino"])
        assertEquals("backup consumido pelo rollback", null, disco.conteudo["/backup"])
        assertTrue(resultado.detalhe.contains("sha:decoder.bin"))
    }

    @Test
    fun `verificacao final que recusa sem anterior devolve RECUSADO e nada fica ativo`() {
        val disco = cenario(comAnterior = false)
        disco.recusarVerificacao = "tamanho:encoder.bin"

        val resultado = WhisperNpuPromocao.promover("/staging", "/destino", "/backup", disco)

        assertEquals(WhisperNpuPromocao.Desfecho.RECUSADO, resultado.desfecho)
        assertFalse(disco.conteudo.containsKey("/destino"))
    }

    @Test
    fun `backup ocupado recusa em vez de apagar conteudo alheio`() {
        val disco = cenario(comAnterior = true)
        disco.conteudo["/backup"] = "resto-de-outra-promocao"

        val resultado = WhisperNpuPromocao.promover("/staging", "/destino", "/backup", disco)

        assertEquals(WhisperNpuPromocao.Desfecho.RECUSADO, resultado.desfecho)
        assertEquals("anterior intacto", "anterior", disco.conteudo["/destino"])
        assertEquals("backup alheio preservado", "resto-de-outra-promocao", disco.conteudo["/backup"])
    }

    /**
     * R131/T02.2 — FOCAL do bloqueio da R130: verificação final recusa, a
     * remoção do novo falha E a restauração do anterior falha. O desfecho não
     * pode ser "ativado" nem "revertido", e o backup tem de continuar sendo o
     * ÚNICO pacote íntegro — é dele que o operador recupera.
     */
    @Test
    fun `rollback malsucedido deixa o backup como unico pacote integro`() {
        val disco = cenario(comAnterior = true)
        disco.recusarVerificacao = "sha:decoder.bin"
        disco.falhaRename.add("/backup")

        val resultado = WhisperNpuPromocao.promover("/staging", "/destino", "/backup", disco)

        assertEquals(WhisperNpuPromocao.Desfecho.REVERTIDO_FALHOU, resultado.desfecho)
        assertEquals("o anterior continua no backup", "anterior", disco.conteudo["/backup"])
        assertFalse("o novo NAO pode ficar ativo", disco.conteudo["/destino"] == "novo")
        assertTrue("detalhe precisa dizer que o rollback nao voltou", resultado.detalhe.contains("rollback"))
    }

    /**
     * R131/T02.2 — o novo preso no destino (remoção recusada) também não pode
     * virar rollback "declarado": sem conseguir tirar o novo e sem conseguir
     * voltar o anterior, o desfecho é REVERTIDO_FALHOU e o backup fica.
     */
    @Test
    fun `rollback com o novo preso nao promete anterior restaurado`() {
        val disco = cenario(comAnterior = true)
        disco.recusarVerificacao = "derivados i16 ausentes"
        disco.falhaApagar.add("/destino")
        disco.falhaRename.add("/backup")

        val resultado = WhisperNpuPromocao.promover("/staging", "/destino", "/backup", disco)

        assertEquals(WhisperNpuPromocao.Desfecho.REVERTIDO_FALHOU, resultado.desfecho)
        assertEquals("backup preservado", "anterior", disco.conteudo["/backup"])
        assertTrue(resultado.detalhe.contains("rollback"))
    }

    @Test
    fun `cancelamento antes de promover nao muda o backup nem o anterior`() {
        // A promoção nunca é chamada com cancelamento: o instalador decide antes.
        // Aqui fica provado que o caminho de recusa não consome o backup.
        val disco = cenario(comAnterior = true)
        disco.falhaRename.add("/staging")

        val resultado = WhisperNpuPromocao.promover("/staging", "/destino", "/backup", disco)

        assertEquals(WhisperNpuPromocao.Desfecho.REVERTIDO, resultado.desfecho)
        assertEquals("nenhum backup sobrou", null, disco.conteudo["/backup"])
        assertEquals("anterior restaurado", "anterior", disco.conteudo["/destino"])
    }

    @Test
    fun `staging ausente recusa sem tocar no destino`() {
        val disco = cenario(comAnterior = true)
        disco.conteudo.remove("/staging")

        val resultado = WhisperNpuPromocao.promover("/staging", "/destino", "/backup", disco)

        assertEquals(WhisperNpuPromocao.Desfecho.RECUSADO, resultado.desfecho)
        assertEquals("anterior", disco.conteudo["/destino"])
    }

    @Test
    fun `espaco necessario soma zip conteudo anterior e margem`() {
        val necessario = WhisperNpuPromocao.espacoNecessario(
            zipBytes = 100,
            bytesDescompactados = 250,
            bytesPacoteAnterior = 40,
            margem = 10,
        )
        assertEquals(400L, necessario)
        assertTrue(WhisperNpuPromocao.espacoSuficiente(400, necessario))
        assertTrue(WhisperNpuPromocao.espacoSuficiente(500, necessario))
        assertFalse(WhisperNpuPromocao.espacoSuficiente(399, necessario))
        assertTrue(WhisperNpuPromocao.motivoEspaco(399, necessario).startsWith("espaco_insuficiente:"))
    }

    @Test
    fun `margem padrao cobre metadados do zip`() {
        val semMargem = WhisperNpuPromocao.espacoNecessario(1, 1, 1, margem = 0)
        assertEquals(3L, semMargem)
        val padrao = WhisperNpuPromocao.espacoNecessario(1, 1, 1)
        assertEquals(3L + WhisperNpuPromocao.MARGEM_BYTES, padrao)
    }
}
