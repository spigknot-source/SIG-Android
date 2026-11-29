# Granite E7 R62 — preparar diagnóstico de cópia e CTC no H1

**26/11/2026 · F10 · tentativa `E7-R62-20261126` · só PC, zero ADB.**
Ordem: [PROMPT-GRANITE-E7-R62-20261126](../prompts/PROMPT-GRANITE-E7-R62-20261126.md) ·
[parecer R61](../pareceres/PARECER-E7-R61-20261126.md).
Raiz nova `D:/Projetos/granite-lab/build/E7-R62-resultados-20261126/`, a partir do snapshot E6-R23.
Preservados H1 estrito, BASIC/6T, pesos, buckets, 8 s/2 s, `PRESERVE` e fallback recusado.
Sem alteração de CTC, JNI/NEON, zero-copy, SIG, F01, CPU-2F, EXTENDED/ALL/8T, W8A8, NPU/HTP do editor, Vulkan, E8/E9 ou Whisper. Não instalado nem executado no aparelho.

## 0. Tabela de decisão

| Pergunta da rodada | Resposta | Base |
|---|---|---|
| Encadeamento real | **provado no código** — Activity→E6R1Bench→`transcribeFile`→`transcribeFeatures`→colapsos | [encadeamento](../evidencias/E7-R62/E7-R62-ENCADEAMENTO.md) |
| Modo `timing` | **opt-in, 9 fronteiras disjuntas** por chunk, sem export/hash | [plano timing](../evidencias/E7-R62/E7-R62-TIMING-PLAN.json) |
| Modo `capture` | **opt-in, só chunk 3** do WAV `2da798ea…9abc`, 2 `.f32` LE em blocos | [plano capture](../evidencias/E7-R62/E7-R62-CAPTURE-PLAN.json) |
| Prova host | **8/8 PASS** com relógio/operações injetados + `GraniteNarCtc` Kotlin original | [prova host](../evidencias/E7-R62/E7-R62-PROVA-HOST.md) |
| Contrato de coleta | **concreto** — 7 encoder forwards/job, `VmHWM≤3.145.728 KiB`, sem progressão auto | [contrato](../evidencias/E7-R62/E7-R62-CONTRATO-COLETA.json) |
| APK selado | **compilado** `cd93e74a…` 11.482.561 B, delta opt-in provado, sem campo | [selo](../evidencias/E7-R62/E7-R62-APK.md) |
| Classificação | **`pronta_para_revisao`** — sonda pronta, campo só sob ordem posterior | §1–§2 |

## 1. O que foi feito (sem somar etapas)

1. **Fronteiras separadas no H1 real.** `GraniteE7R62Diag.SessaoTiming` mede com relógio monotônico injetável os 9 pontos na ordem do caminho: `get_bpe`, `get_multilayer`, `copia_multilayer`, `collapse_spans`, `fecha_encoder`, `get_logits_finais`, `collapse_final`, `fecha_editor`, `decode`. O getter `FLOAT` do AAR pinado retorna cópia de heap; seu tempo não é custo do argmax. Metadados (`isDirect/position/limit/capacity/order/dtype`) do próprio buffer, serializados fora dos intervalos, sem segundo buffer. Sem plano, zero `e7r62_*` — H1 idêntico. Tempos `stage_ms` existentes não são parcelas somáveis.
2. **Capture distinto.** Só chunk 3 do WAV de desenvolvimento `E7-R40-recorte-40s-L125-offset33s.wav` (SHA `2da798ea…9abc`): BPE válida `100×100352` (40.140.800 B) e fatia textual `45×100352` (18.063.360 B), Float32 LE, blocos 64 KiB, leitura absoluta sem alterar `position/limit`, antes do `close()` normal, teto `linhas×vocab×4`, 2 arquivos, espaço livre 256 MB, recusa de destino residual, temporário até validar byte count + SHA. Registra origem/chunk/formas/dtype/vocab/offset original e local zero; guarda IDs dos dois CTCs (encoder 22 `d42c615f…`, final 18 `a4da2eb1…`) e spans como referência. Sem inventar S145 ou dump anterior. Tempos de capture não alimentam o diagnóstico.
3. **Prova host no código efetivo.** Bateria JVM `GraniteE7R62DiagTest` 8/8: fronteiras disjuntas, timing sem export, capture só no selado, recusa de plano inválido antes de rodar, erro sem recibo `ok`, conteúdo/offset/limites com buffers sintéticos e `GraniteNarCtc` Kotlin original como oráculo (não só o porte Python), `VmHWM` e forwards no contrato. **Compilado ≠ testado com dublês ≠ medido no Android. Nenhum ganho ou RSS Android novo nesta rodada.**
4. **Selo.** `assembleDebug` BUILD SUCCESSFUL; APK `cd93e74a…`, 11.482.561 B, `br.gov.sp.pcsp.granitelab.e2r17`, `12/e6r23`, `arm64-v8a`. Dex contém `e7r62_timing/capture` sob guarda + `collapseLogitsWithSpans` inalterado. Fontes e logs arquivados na raiz R62.

## 2. Custódia e limites

- Só PC: zero launches, zero `verify`, zero forwards Android; nenhum APK instalado; Lab de referência e SIG intocados; H1 BASIC/6T preservado; sem matriz R43/R44, sem ALL/8T, sem NPU/HTP/Vulkan/E8/E9, sem CPU-2F, sem F01, sem adoção.
- Limites: snapshot E6-R23 SHA `1f8d98d3…`; recibo R43 SHA `3e622913…` (7 chunks, `encoder_forwards_started=7`, `VmHWM=3.517.556 KiB` acima do teto — não serve como coleta nova); host JVM + JUnit (fora do laço); fixtures sintéticas de contrato; sem objeto ARM64 novo além do APK; sem dado novo de aparelho.
- Preservados: R43, R44, R60, R61 e cadeia anterior. Esta rodada acrescenta `relatorios/E7-R62-RELATORIO.md` + `evidencias/E7-R62/` (4 MD + 3 JSON + testes + JUnit + selo + JSON do relatório + validação + manifesto).
- Campo só em ordem posterior com autorização explícita do APK exato e janela exclusiva, AC, térmica, trava e restauração do controle comprovada por hash. O diagnóstico serve para decidir se vale atacar getter ou colapso; não libera JNI/NEON nem adoção.

## 3. Evidências

[Encadeamento](../evidencias/E7-R62/E7-R62-ENCADEAMENTO.md) ·
[Plano timing](../evidencias/E7-R62/E7-R62-TIMING-PLAN.json) ·
[Plano capture](../evidencias/E7-R62/E7-R62-CAPTURE-PLAN.json) ·
[Contrato](../evidencias/E7-R62/E7-R62-CONTRATO-COLETA.json) ·
[Prova host](../evidencias/E7-R62/E7-R62-PROVA-HOST.md) ·
[Testes](../evidencias/E7-R62/E7-R62-host-testes.txt) ·
[JUnit](../evidencias/E7-R62/E7-R62-host-junit.xml) ·
[Selo APK](../evidencias/E7-R62/E7-R62-APK.md) ·
[JSON relatório](../evidencias/E7-R62/E7-R62-report.json) ·
[Validação](../evidencias/E7-R62/E7-R62-report-validation.txt) ·
[Manifesto](../evidencias/E7-R62/E7-R62-SHA256.txt)

## 4. Próximo passo

Devolvido para parecer como **`pronta_para_revisao`**. Campo (timing + capture chunk 3) só com ordem própria, APK `cd93e74a…` exato, janela exclusiva e contrato acima; sem automatizar progressão após recibo ausente/recusado. Se o caminho real não fechar no campo, declarar bloqueado sem pedir janela.
