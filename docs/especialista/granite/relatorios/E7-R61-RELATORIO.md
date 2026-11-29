# Granite E7 R61 — separar o custo do CTC e testar um candidato no PC

**26/11/2026 · F10 · tentativa `E7-R61-20261126` · só PC, zero ADB.**
Ordem: [PROMPT-GRANITE-E7-R61-20261126.md](../prompts/PROMPT-GRANITE-E7-R61-20261126.md) ·
[parecer R60](../pareceres/PARECER-E7-R60-20261126.md) ·
[etapa 3 do plano E7](../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L33-L35).
Raiz nova `D:/Projetos/granite-lab/build/E7-R61-resultados-20261126/`.
Preservados E6-R23 e H1 BASIC/6T; rota padrão e SIG intocados. Sem campo, sem
APK, sem F01, sem CPU-2F, EXTENDED/ALL/8T, W8A8, NPU/HTP, Vulkan, E8/E9, Whisper.

## 0. Tabela de decisão

| Pergunta da rodada | Resposta | Base |
|---|---|---|
| Fronteiras dos relógios CTC | **mapeadas** — 1.683 ms são etapas, não argmax; decomposição pura desconhecida | [relógios](../evidencias/E7-R61/E7-R61-RELOGIOS-CTC.md) |
| Dumps de logits congelados | **nenhum íntegro** — só hashes/IDs; fixtures sintéticas de contrato | [inventário](../evidencias/E7-R61/E7-R61-DUMPS-INVENTARIO.md) |
| Consumidor da primeira ablação | **`collapseLogitsWithSpans` do encoder** (69% do CTC, tensor contíguo, IDs+spans) | [prova focal](../evidencias/E7-R61/E7-R61-PROVA-FOCAL.md) |
| Equivalência em fixtures sintéticas | **33/33 PASS** (empates, blanks, offsets, limites, NaN/Inf, OOB) | [testes](../evidencias/E7-R61/E7-R61-testes-equivalencia.txt) |
| Medição no PC | **só host** — acesso/cópia/colapso separados, sem estimar Android | [bench](../evidencias/E7-R61/E7-R61-host-bench.json) |
| Objeto AArch64 | **nenhum** — sem toolchain no host; compilado≠executado | [prova focal §5](../evidencias/E7-R61/E7-R61-PROVA-FOCAL.md) |
| Classificação | **`bloqueado`** — sem equivalência executada, sem buffer seguro, sem custo isolado | §1–§2 |

## 1. Por que bloqueado (condição de parada)

1. **Os 1.683 ms não são custo do argmax.** `ctc_encoder 1161 ms + ctc_final
   522 ms` (warm p1-b1) são paredes `elapsedRealtime()` entre `markStage`s que
   incluem `close()` do `Result`, capturas (`ctc_encoder/ctc_spans/ctc_ids`),
   `emitir` de spans e hashes (`instrumentoNs` incluído na parede, não subtraído).
   `copia_multilayer` (124 ms) está fora, mas mostra que a etapa carrega cópia;
   `decode` (14 ms) carrega decode+hashes. Não somar etapas aninhadas nem tratar
   a soma como argmax — sem cronômetros dedicados ao redor só do `collapse`,
   o custo puro no Android é **desconhecido** (fronteiras em
   `E7-R61-RELOGIOS-CTC.md`).
2. **Sem dump, sem replay.** Nenhum `encoder_bpe_logits` ou `logits` textual foi
   capturado na campanha (flags `debugHashTensors=false/captureEditorDir=null`;
   zero `bpe_hash/editor-chunk/logits-text` no log R43; varredura de `.f32/.npy`
   sem achado CTC). Hash de logits ou lista de IDs não é dump. Nada foi
   regenerado como real: bench e bateria usam fixtures sintéticas seed 20261126
   com forma/vocab reais, rotuladas contrato.
3. **Sem caminho seguro de buffer.** O snapshot lê direto do `FloatBuffer` do ORT
   antes de `close()`, com offset lógico no editor (`frameOffset=textStart`) e
   guarda `(offset+frames)*vocab<=limit` em `Long` — mas `isDirect/capacity/order`
   e vida útil no pinado 1.29.0 ARM64 não estão observados (host de contrato é
   1.25.1 x86). O protótipo C isolado documenta direta vs cópia e overflow em
   `size_t/uint64`, porém sem compilar (sem `clang/gcc/zig/cl` no host) e sem
   executar — JNI como zero-copy não está provado.
4. **Host não decide Android.** Bench numpy `host-x86_64` (encoder 65,2 M:
   acesso 66,15 ms, redução+colapso 28,75 ms; texto 30,2 M: 13,15 ms; cópia 10 M:
   11,83 ms) separa fases nos mesmos buffers, mas não estima ganho no aparelho
   nem converte a hipótese de `<50 ms` em resultado.

## 2. Custódia e limites

- Só PC: zero launches, zero `verify`, zero forwards; nenhum APK instalado; Lab de
  referência e SIG intocados; E6-R23 e H1 BASIC/6T preservados.
- Não repetida matriz R43/R44; sem ALL/8T; sem NPU/HTP/Vulkan/E8/E9; sem CPU-2F;
  sem F01; sem adoção.
- Limites: snapshot E6-R23 SHA `1f8d98d3…`; recibo R43 SHA `3e622913…`; host
  x86_64 + numpy + ORT-python 1.25.1 (referência, fora do laço); fixtures
  sintéticas (contrato, não paridade); sem objeto ARM64; 1 aparelho/1 boot da R43
  continua valendo para o traço; números do host valem só para wiring/contrato.
- Preservados: R43, R44, R60 e cadeia anterior. Esta rodada acrescenta
  `relatorios/E7-R61-RELATORIO.md` + `evidencias/E7-R61/` (3 MD + 4 scripts + bench
  JSON + testes + JSON do relatório + validação + manifesto).

## 3. Evidências

[Relógios](../evidencias/E7-R61/E7-R61-RELOGIOS-CTC.md) ·
[Dumps](../evidencias/E7-R61/E7-R61-DUMPS-INVENTARIO.md) ·
[Prova focal](../evidencias/E7-R61/E7-R61-PROVA-FOCAL.md) ·
[Bench JSON](../evidencias/E7-R61/E7-R61-host-bench.json) ·
[Testes](../evidencias/E7-R61/E7-R61-testes-equivalencia.txt) ·
[Oráculo](../evidencias/E7-R61/E7-R61-ctc-oracle.py) ·
[Bateria](../evidencias/E7-R61/E7-R61-test-ctc-equivalence.py) ·
[C isolado](../evidencias/E7-R61/E7-R61-ctc-argmax-neon.c) ·
[Bench script](../evidencias/E7-R61/E7-R61-bench-ctc-host.py) ·
[JSON relatório](../evidencias/E7-R61/E7-R61-report.json) ·
[Validação](../evidencias/E7-R61/E7-R61-report-validation.txt) ·
[Manifesto](../evidencias/E7-R61/E7-R61-SHA256.txt)

## 4. Próximo passo

Devolvido para parecer como **`bloqueado`**. Reabrir só com ordem própria e
janela que, sem mudar a rota H1: (i) instrumente `t_collapse` puro nos dois CTCs
por chunk (excluindo `close()`/capturas/hashes) e publique `isDirect/capacity/order`
+ ponto de `close()`; (ii) capture um dump congelado por escopo com SHA/forma/
offset/IDs de referência; (iii) só então avalie um único JNI/NEON contra o buffer
direto, com paridade nas 33 bordas + dumps e delta de etapa + guarda de RSS.
**Compilado ≠ testado com dublês ≠ medido no Android — aqui, só contrato no PC,
sem Android.**
