package br.gov.sp.pcsp.launcher

/**
 * R130/T02 — IDENTIDADE da NPU, separada da identidade do pacote ORT.
 *
 * O produto sempre soube qual pacote **ORT** fornecia tokenizer/vocab/config e os
 * arquivos da CPU (`WhisperOrtModelPackage.Identity` + `versionKey`). Faltava a
 * identidade do **artefato NPU** que a sessão realmente abriu: modelo, SoC,
 * versão e SHA-256 do pacote verificado. Sem ela, três defeitos da R129:
 *
 * 1. a chave de sessão trocava de dono sem trocar de artefato (dois contextos
 *    NPU diferentes na mesma sessão em cache);
 * 2. a memória de falhas contava por versão "solta" e desligava o HTP do
 *    processo inteiro — uma falha de pacote do `tiny` tirava o `turbo` do ar;
 * 3. o rótulo do job dizia `HTP W8A16` mesmo quando o que rodou foi FP16.
 *
 * A chave é estável, curta o suficiente para log e completa no que importa
 * (modelo, SoC, versão e os 12 primeiros dígitos do SHA do ZIP).
 */
data class IdentidadeNpu(
    val modelo: String,
    val soc: String,
    val versao: String,
    val zipSha256: String,
) {
    /** Chave estável para sessão, memória de falhas e recibo. */
    val chave: String
        get() = "$modelo|$soc|v$versao|${zipSha256.lowercase().take(12)}"

    /** `true` quando a identidade tem tudo o que a sessão precisa. */
    val completa: Boolean
        get() = modelo.isNotBlank() && soc.isNotBlank() && versao.isNotBlank() &&
            zipSha256.length >= 12

    override fun toString(): String = chave

    companion object {
        /**
         * Monta a identidade a partir do contrato e do estado verificado.
         *
         * Devolve `null` quando falta qualquer componente — identidade parcial
         * **não** vira chave de sessão: sem saber qual artefato é, a rota é CPU.
         */
        fun de(
            modeloId: String?,
            versaoVerificada: String?,
            zipSha256: String?,
            socModelo: String?,
        ): IdentidadeNpu? {
            val contrato = WhisperNpuModelos.contratoDe(modeloId) ?: return null
            val identidade = IdentidadeNpu(
                modelo = contrato.id,
                soc = WhisperOrtHtpAdmissao.normalizarSoc(socModelo),
                versao = versaoVerificada.orEmpty().ifBlank { contrato.versao },
                zipSha256 = zipSha256.orEmpty().lowercase(),
            )
            return identidade.takeIf { it.completa }
        }
    }
}
