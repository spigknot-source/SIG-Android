# Granite E7 R44 — CPU-2F pronto para piloto; cabeça fora da prioridade

**25/11/2026 · F10 · tentativa `E7-R44-20261125` · status: concluída para revisão (host primeiro, sem aparelho).** Ordem revisada após parecer independente; substitui a versão anterior. **Somente PC, zero ADB**: nenhuma leitura ou sonda no aparelho, nenhum rebuild, nenhum APK tocado, nenhuma evidência anterior alterada. Raiz isolada `D:/Projetos/granite-lab/build/E7-R44-resultados-20261125/`. Não repetidos B1, F01, WAVs no aparelho; sem HTP do editor, ORT-CPU com otimização nova, A8, JNI/NEON, alteração do projetor, Vulkan, W4/W2, E8/E9. [Plano E7](<../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md>) · [Ordem R44](<../prompts/PROMPT-GRANITE-E7-R44-20261125.md>) · [Parecer R43](<../pareceres/PARECER-E7-R43-20261125.md>) · [Relatório R43](<E7-R43-RELATORIO.md>)

## 0. Abertura — CPU-2F pronto para piloto / CABEÇA bloqueada

| Pergunta | Resposta |
|---|---|
| **CPU-2F está pronto para piloto?** | **Sim, pronto para piloto (host).** Protótipo de orquestração em duas fases, isolado do Lab, com tetos declarados (8 trechos / 8 MiB / 2 MiB por entrada) e contabilidade explícita; **31/31 testes host passam**, incluindo recorte 6×T400+1×T200 em 1 lote, 2 WAVs = 2 aberturas de editor, flush multi-lote, edges, zero sobreposição ida+volta, cancelamento/falhas com limpeza idempotente e replay S89 com hashes reais até a fronteira pré-`llm.run`. |
| **O que a paridade realmente cobre?** | Integridade das **entradas** até a fronteira pré-`llm.run` (S89: embeds/pos/CTC SHAs reais conferem) + ciclo de vida da orquestração (ordem, sessões, purges, limites) com backend falso. **Não** cobre paridade do modelo (logits/IDs/texto do ORT), ganho de tempo ou memória do Android — o backend falso não executa o modelo. |
| **Próximo dado ARM64 necessário?** | Perfil diagnóstico do editor **original** no OnePlus (S89 + forma maior íntegra, até 1 sessão por forma, sem concorrência), separando `MatMulNBits` corpo × `lm_head` e demais ops, tempos de `open`/`run` diretos. Sem ele, nenhuma decisão de ORT-CPU, A8 ou HTP-SEG. |
| **O que saiu da prioridade?** | **CABEÇA** (cópia experimental não executada): cabeça W8 = 9,85% do `run` no host (<12%, critério de corte), e o histórico F06 mostra a cabeça limitada por tráfego de pesos (Slice FP32 não acelerou). Piloto parado sem impedir o CPU-2F. B1 segue encerrada (R43). |

**Decisão:** recomendar o piloto A×CPU-2F **somente** com ordem própria, janela do Gustavo e aprovação separada — **nada nesta rodada autoriza aparelho ou APK experimental.**

## 1. Controle congelado e orçamento

Controle futuro: **H1 com política A da R43** — HTP estrito T200/T400, projetor CPU, editor W8 `int8b-blk128` / BASIC / 6T, janelas 8 s/2 s, `PRESERVE`, sem alterar precisão, vocabulário ou seleção de bucket. O plano CPU-2F muda **a ordem e a vida útil das sessões**, não os cálculos. O baseline já medido não substitui um futuro braço A pareado.

Decomposição recalculada nos recibos R43 p1/p2 ([detalhe](<../evidencias/E7-R43/logs/r43-p1-a/e6r1-bench-receipts.jsonl>) em [`E7-R44-DECOMPOSICAO-R43.md`](<../evidencias/E7-R44/E7-R44-DECOMPOSICAO-R43.md>)):

- Ciclo (`job_total_ms`): p1 82.251,5→63.415,9 (**−22,90%**), p2 80.767,4→62.962,3 (**−22,05%**).
- A/p1-warm: etapa editor **26.548 ms**, aberturas 5.605+5.877=**11.482 ms**, saldo **15.066 ms** (não é `llm.run` puro — inclui tensores, closes, CTC, instrumento), fora da etapa 14.867,2 ms.
- B1/p1-warm: etapa **14.650 ms**, aberturas **0**, saldo 14.650 ms; fora da etapa **15.549,5 ms** (caminho medido: encoder_tensor 5.758 + encoder_run 4.003 + projector 3.499 + CTC 1.683 + resto) — **não** teto físico nem previsão do CPU-2F.
- Como medir o `run` direto: `llm_run_begin/end` por trecho ao redor de `llm.run`, `open_ms` separado; `overhead = etapa − opens − run`. Sem dupla contagem; sem tratar etapa como cronômetro de `run`.
- Memória: picos B1 **3.435,1/3.422,1 MiB** (teto 3.072; excesso 363,1/350,1), primeiro pico no `fim_abrir_encoder` t200/t400 com editor residente. `Pss_Anon` é do processo (não prova buffer específico); KiB÷1.024=MiB.

## 2. CPU-2F: protótipo pronto (host, backend falso)

Rastreio por trecho até imediatamente antes de `llm.run` (l.2823 do snapshot E6-R23): frontend → encoder_tensor → `enc.run` → copia_multilayer → ctc_encoder → projector → montagem de embeddings (interleave+`buildSlots`, S=validAudio+slots) → captura exata pré-`llm.run` → `llm.run(inputs_embeds, position_ids)` → ctc_final → decode. O ponto de seam fica entre a montagem (l.2715) e o `llm.run` (l.2823); a extração segura exigiria refactor no Lab de referência (vedado), então o protótipo espelha o contrato em cópia isolada, com o controle original como padrão.

Desenho: fase 1 (sem editor) prepara trechos em ordem, fecha encoder/projetor vencidos nas trocas com os purges do controle (`PURGE_ALL`/`PURGE_CLOSE_EDITOR`), barreira (fecha ambos, purge, só então abre o editor); fase 2 (sem encoder/projetor) consome o lote em ordem, 1 abertura por lote, fecha antes do próximo lote/WAV. Transporta só dados próprios (cópias de embeddings/pos + metadados/CTC); nunca `OrtSession.Result`, tensores nativos ou logits entre trechos. Preserva slots/posição, ordem, fronteiras, CTC/IDs, texto, atenção bidirecional intra-trecho e `PRESERVE`.

Tetos: 8 trechos / 8 MiB retidos / 2 MiB por entrada. Recorte (7 trechos, 6.725.632 B de embeddings) cabe em **1 lote** (6.739.368 B retidos, pico ≈7,93 MB). Provas: 31/31 host (detalhes e delimitação em [`E7-R44-CPU2F-CONTRATO-TESTES.md`](<../evidencias/E7-R44/E7-R44-CPU2F-CONTRATO-TESTES.md>)). Falso backend prova ciclo de vida, **não** modelo/ganho/memória Android. Primeiro parcial muda de momento (fase 1 prepara tudo antes de editar) — trade-off registrado, não aceito por padrão.

## 3. W8, cabeça e perfil ARM64

Inventário integral em [`E7-R44-INVENTARIO-W8.md`](<../evidencias/E7-R44/E7-R44-INVENTARIO-W8.md>). Resumo: ONNX `6bbefb7b…9ec60` (2.221.414 B) + data `9e7102e3…09ce2` (1.657.409.536 B); 281 `MatMulNBits` (280 corpo + 1 `lm_head`), todos `bits=8/block=128`, **`accuracy_level` ausente**; cauda norma→`lm_head`→`/8.0`→`Cast`→logits Float32; AAR `onnxruntime-android-qnn:1.29.0` (proveniência, sem RE; sem claim de kernel); entradas S89/S75/**S130** (S125/S145 sem captura — não inventadas; `ptbr-conf_1618`/`ptbr-test_1986` disponíveis, F01 intacto).

Host S89 (BASIC, 6T): abertura 9.932,9 ms; runs 4.805,8/4.837,6/5.001,1 ms; perfilado 5.006,0 ms; CTC host 2,27 ms. `lm_head` = 493,1 ms/run = **10,77% dos MatMulNBits, 9,85% do run** → abaixo do corte de 12%: **CABEÇA parada** (sem cópia experimental, sem tocar precisão/vocabulário). Especificação do perfil ARM64 e desenho condicional do piloto A×CPU-2F (2 pares espelhados, `runs=2`, critério ≥4,5 s no 2º WAV + `VmHWM≤2.867 MiB`, teto duro 3.072) em [`E7-R44-PERFIL-ARM64-PILOTO.md`](<../evidencias/E7-R44/E7-R44-PERFIL-ARM64-PILOTO.md>) — **especificação, não despacho**.

## 4. Vacina R43 e decisão

Todo campo futuro exige ordem própria, janela do Gustavo e aprovação separada para APK experimental. Vacina: **validar e consumir o mesmo plano** (hash, ordem, nonce, orçamento, replays) em vez de regenerar células; **reserva persistente antes do lançamento**, sem retries implícitos; monitorar AC, foco, térmica e memória; após **cada** bloco verificar o `VmHWM` efetivo e **bloquear o seguinte** se faltar prova ou passar de 3 GiB (ou limite mais estrito do ensaio); leitura ao vivo é complementar. Comportamento de limpeza/parada já provado no PC (testes 7–9 do CPU-2F).

**Nada autoriza uso do aparelho ou de APK experimental.** Resultados Android nesta rodada: **não executado** (nunca zero como métrica).

## 5. Custódia

- Preservados: R39–R43, F01, fila de escuta, modelos, APK, Lab de referência e todas as evidências anteriores intactos; raiz nova `E7-R44-resultados-20261125`.
- Entregue em `evidencias/E7-R44/`: decomposição R43, inventário/runtime e hashes, contrato/testes CPU-2F e saídas (`cpu2f.py`, `test-cpu2f.py`, `test-cpu2f-saida.txt`), perfis/paridade, desenho de perfil ARM64 e do piloto, JSON schema v3 validado com `FormatChecker` e manifesto com o JSON na primeira linha de hashes, cobrindo este Markdown. Pesos grandes por caminho/tamanho/SHA.
- Limitações: host x86≠ARM64; backend falso não prova modelo/ganho/memória; `llm.run` puro sem instrumento dedicado; 1 forma no perfil host (S89); S145/S125 sem captura.

## 6. Evidências

[Decomposição R43](<../evidencias/E7-R44/E7-R44-DECOMPOSICAO-R43.md>) · [Inventário W8](<../evidencias/E7-R44/E7-R44-INVENTARIO-W8.md>) · [Contrato/testes CPU-2F](<../evidencias/E7-R44/E7-R44-CPU2F-CONTRATO-TESTES.md>) · [Perfil ARM64 + piloto](<../evidencias/E7-R44/E7-R44-PERFIL-ARM64-PILOTO.md>) · [Relatório JSON](<../evidencias/E7-R44/E7-R44-report.json>) · [Validação schema v3](<../evidencias/E7-R44/E7-R44-report-validation.txt>) · [Manifesto](<../evidencias/E7-R44/E7-R44-SHA256.txt>)

Devolvido para parecer.
