package br.gov.sp.pcsp.launcher

/**
 * R129/T03b — instalação do pacote NPU **por modelo**, em regra PURA.
 *
 * Até a R128 o download/instalação da aceleração NPU era do turbo e de mais
 * ninguém: [WhisperOrtNpuPacote] tem uma URL, um SHA e um diretório de versão.
 * Este seam resolve o que faltava para os menores sem tocar no pacote do turbo:
 *
 * - **plano por modelo** — URL, bytes e SHA-256 do ZIP saem do [Contrato]
 *   congelado na T02 (`WhisperNpuModelos.planoDeDownload`/`urlDoPacote`);
 * - **verificação de transporte** — tamanho e SHA-256 do ZIP antes de extrair;
 * - **manifesto e conteúdo** — reaproveita as regras da R129
 *   ([WhisperNpuModelos.lerManifesto]/[WhisperNpuModelos.conferirConteudo]);
 * - **destino por chave** — diretório `raiz/<modelo>/<versao>` e staging
 *   separado, para uma sessão de um modelo nunca abrir o pacote de outro.
 *
 * Continua sendo decisão do chamador Android: baixar (só por ação do usuário),
 * extrair em staging, promover por `rename` atômico e gravar o marcador. Aqui
 * não há I/O, rede nem Android.
 */
object WhisperNpuInstalador {

    /** Entrada da decisão de instalação, com o que o chamador mediu. */
    data class Entrada(
        val modeloId: String?,
        /** Bytes do ZIP baixado. */
        val zipBytes: Long,
        /** SHA-256 do ZIP baixado (hex, minúsculo ou maiúsculo). */
        val zipSha256: String,
        /** Texto do `manifest.json` extraído do ZIP. */
        val manifestoTexto: String,
        /** Tamanho de cada arquivo extraído, por nome. */
        val tamanhos: Map<String, Long>,
        /** SHA-256 de cada arquivo extraído, por nome. */
        val hashes: Map<String, String>,
        /** `true` quando o pacote já está verificado em disco para a chave. */
        val jaInstalado: Boolean = false,
    )

    /** Resultado da decisão de instalação. */
    sealed class Resultado {
        /** Pode promover `staging` para [dir]. */
        data class Pronto(val dir: String, val chave: String, val manifesto: WhisperNpuModelos.Manifesto) : Resultado()

        /** Já existe pacote verificado: não baixar de novo. */
        data class JaInstalado(val chave: String) : Resultado()

        /** ZIP com tamanho/SHA diferente do pinado — recusa antes de extrair. */
        data class TransporteDivergente(val esperadoBytes: Long, val obtidoBytes: Long, val shaConfere: Boolean) : Resultado()

        /** Manifesto recusado (modelo trocado, mel, cache, arquivo faltando/duplicado). */
        data class ManifestoInvalido(val motivo: String) : Resultado()

        /** Conteúdo extraído não confere com o manifesto (SHA, tamanho ou ausência). */
        data class ConteudoInvalido(val motivo: String) : Resultado()

        /** Modelo sem contrato de pacote nesta build. */
        data object PacoteAusente : Resultado()
    }

    /** Raiz dos pacotes: um subdiretório por modelo e versão. */
    fun dirDoPacote(raiz: String, modeloId: String, versao: String): String =
        "$raiz/$modeloId/$versao"

    /** Staging da instalação — nunca dentro do diretório final. */
    fun dirStaging(raiz: String, modeloId: String, versao: String, nano: Long): String =
        "$raiz/.staging-$modeloId-v$versao-$nano"

    /** Nome do marcador de instalação verificada (mesmo desenho do pacote do turbo). */
    const val MARCADOR = ".installed"

    /** Manifesto dentro do ZIP. */
    const val NOME_MANIFESTO = "manifest.json"

    /**
     * Verifica o transporte: tamanho e SHA-256 do ZIP contra o pinado no
     * contrato. Não abre o arquivo — o chamador mede e passa.
     */
    fun transporteConfere(contrato: WhisperNpuModelos.Contrato, bytes: Long, sha256: String): Boolean =
        bytes == contrato.zipBytes && sha256.equals(contrato.zipSha256, ignoreCase = true)

    /**
     * Decide se o pacote baixado pode ser instalado para [Entrada.modeloId].
     *
     * A ordem é a do diagnóstico: modelo → já instalado → transporte → manifesto
     * → versão → conteúdo. Nenhuma etapa "conserta" o pacote.
     */
    fun decidir(entrada: Entrada, raiz: String): Resultado {
        val contrato = WhisperNpuModelos.contratoDe(entrada.modeloId) ?: return Resultado.PacoteAusente
        val chave = WhisperNpuModelos.chavePacote(contrato.id, contrato.versao)
        if (entrada.jaInstalado) return Resultado.JaInstalado(chave)
        if (!transporteConfere(contrato, entrada.zipBytes, entrada.zipSha256)) {
            return Resultado.TransporteDivergente(
                esperadoBytes = contrato.zipBytes,
                obtidoBytes = entrada.zipBytes,
                shaConfere = entrada.zipSha256.equals(contrato.zipSha256, ignoreCase = true),
            )
        }
        val manifesto = try {
            WhisperNpuModelos.lerManifesto(entrada.manifestoTexto, contrato)
        } catch (recusa: WhisperNpuModelos.RecusaManifesto) {
            return Resultado.ManifestoInvalido(recusa.motivo)
        }
        val versao = manifesto.versao
        if (versao != contrato.versao && versao != contrato.versaoAnterior) {
            return Resultado.ManifestoInvalido("versao:$versao")
        }
        WhisperNpuModelos.conferirConteudo(manifesto, entrada.tamanhos, entrada.hashes)?.let {
            return Resultado.ConteudoInvalido(it)
        }
        return Resultado.Pronto(
            dir = dirDoPacote(raiz, contrato.id, versao),
            chave = WhisperNpuModelos.chavePacote(contrato.id, versao),
            manifesto = manifesto,
        )
    }
}
