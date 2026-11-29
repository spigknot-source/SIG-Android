# Granite E7 R58 — fronteira do relógio isolada na chamada ORT real (só PC)

**25/11/2026 · F10 · tentativa `E7-R58-20261125` · status: concluída para revisão —
só PC + build local, zero ADB.**
Ordem: [PROMPT-GRANITE-E7-R58-20261125.md](../prompts/PROMPT-GRANITE-E7-R58-20261125.md) ·
[parecer R57](../pareceres/PARECER-E7-R57-20261125.md) ·
[relatório R57](E7-R57-RELATORIO.md).
Raiz nova `D:/Projetos/granite-lab/build/E7-R58-resultados-20261125/` (isolado + logs +
`E7-R58-apk-ab.apk` + XMLs + `E7-R58-test-entradas.py`/saída). Não foi instalado nem
executado APK no aparelho; a matriz R57 não foi repetida.

## 0. Tabela de decisão

| Pergunta da rodada | Resposta | Base |
|---|---|---|
| Correção focal aplicada | **sim** — `run_ms` SÓ em torno de `OrtSession.run` | [fronteira](../evidencias/E7-R58/E7-R58-FRONTEIRA-ISOLADA.md) |
| RED→GREEN da fronteira | **provado** — RED 69 vs 17, GREEN 40/40 + 17/17 | [RED-GREEN](../evidencias/E7-R58/E7-R58-RED-GREEN.md) |
| APK novo selado | **sim** — `985fbaac…` (11280971 B), não instalado | [identidades](../evidencias/E7-R58/E7-R58-IDENTIDADES-SHAS.md) |
| Campo executado | **não** — 0 sessões, 0 forwards (zero ADB por ordem) | [diagnóstico](../evidencias/E7-R58/E7-R58-DIAGNOSTICO.md) |
| Triagem ≥8% no forward limpo | **não avaliada** | sem dado de campo |
| Promoção de variante / NPU / réplicas | **nada autorizado** | só com prova + APK aprovado + janela exclusiva |

Custos do teste focal (injetados, não medidos no aparelho): abrir 11, preparar 13,
`ort.run` 17, materializar 23, fechar resultado 29, liberar 19 (fora dos relógios);
inflação 69 = 17+23+29 quando acesso/fechamento entram na janela.

## 1. Delta R56 → R58 (só a fronteira)

Em R56 a Sonda media `sessao.executar(prep)` inteiro (`ort.run` + `floatBuffer` +
cópia + `Result.close` dentro do `run_ms`). Na R58 a interface `Sessao` separa
`runOrt` (SÓ `OrtSession.run`) / `materializar` (acesso + cópia, sem fechar) /
`fecharResultado` (fecha o `Result`); o recibo publica `open_ms`, `prep_ms`,
`run_ms`, `mater_ms` e `fechar_result_ms` separados, e **`ciclo_ms` não é publicado**
(nenhuma soma parcial como ciclo). Pinos, ordem selada
(`BASIC/S89 → EXTENDED/S89 → EXTENDED/S130 → BASIC/S130`), ORT 1.29.0, CPU/6T/arm64-v8a
e variante `int8b-blk128` intactos. `NarEngine` igual à R56 (`+abrirEditorNivelIsolado`);
`EncoderTuning` idêntico à base E6-R23 (diff vazio). Detalhe em
[diff Sonda](../evidencias/E7-R58/E7-R58-diff-GraniteE7R56-vs-E7R58-Sonda.diff),
[diff Bench](../evidencias/E7-R58/E7-R58-diff-GraniteE7R56-vs-E7R58-Bench.diff) e
[KOTLIN-DIFF](../evidencias/E7-R58/E7-R58-KOTLIN-DIFF.md).

## 2. Custódia e limitações

- Preservados: R56/R57 e cadeia anterior intactos. Esta rodada acrescenta
  `relatorios/E7-R58-RELATORIO.md` + `evidencias/E7-R58/` (7 docs, 7 fontes finais,
  5 diffs, 12 testes/logs, APK + SHA, JSON, validação, manifesto).
- Limitações: somente PC + build local, zero ADB — 0 forwards Android; testes host
  provam ordem/fronteira/contagem/parada/roteamento/pinos, não paridade de campo,
  ganho ou RSS; host x86 ≠ ARM64; dublês com ORT falso injetado, não ORT real no aparelho.
- **Nada aqui autoriza aparelho ou APK além da bancada**: o APK `985fbaac…` está
  selado e não instalado; réplicas e qualquer medição de campo exigem ordem posterior
  com prova da fronteira + aprovação explícita do APK + janela exclusiva.

## 3. Evidências

[Identidades e SHAs](../evidencias/E7-R58/E7-R58-IDENTIDADES-SHAS.md) ·
[Fronteira isolada](../evidencias/E7-R58/E7-R58-FRONTEIRA-ISOLADA.md) ·
[Contrato do recibo](../evidencias/E7-R58/E7-R58-CONTRATO-RECIBO.md) ·
[Caminho efetivo e diffs](../evidencias/E7-R58/E7-R58-KOTLIN-DIFF.md) ·
[RED-GREEN](../evidencias/E7-R58/E7-R58-RED-GREEN.md) ·
[Portão de build](../evidencias/E7-R58/E7-R58-PORTAO-BUILD.md) ·
[Diagnóstico](../evidencias/E7-R58/E7-R58-DIAGNOSTICO.md) ·
[Relatório JSON](../evidencias/E7-R58/E7-R58-report.json) ·
[Validação](../evidencias/E7-R58/E7-R58-report-validation.txt) ·
[Manifesto](../evidencias/E7-R58/E7-R58-SHA256.txt)

## 4. Próximo passo

Devolvido para parecer. **Compilado ≠ testado com dublês ≠ medido.**
Com ordem própria, janela confirmada e o APK exato `985fbaac…` aprovado: medir no
Android (mesma ordem selada, 1 run limpo por célula) e só então estimar dispersão
por forma antes de qualquer decisão de produto. Sem nova ordem, nada mais autoriza
aparelho ou APK experimental.
