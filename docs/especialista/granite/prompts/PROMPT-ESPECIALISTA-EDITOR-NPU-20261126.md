# PROMPT PARA ESPECIALISTA INDEPENDENTE — Diagnóstico e novas vias de aceleração do “editor” Granite 4.1 NAR (Android / ONNX Runtime CPU **e NPU**)

> **Para o especialista:** neste projeto “editor” **não** é um editor de código-fonte tipo Monaco/VS Code nem um componente de UI web. É o **estágio LLM de um pipeline speech-to-text NAR (Non-Autoregressive)** no app Android **Granite Lab** (`br.gov.sp.pcsp.granitelab.e2r17`). Você foi chamado como especialista em otimização de desempenho de editores e aplicações exatamente porque o problema real é de **pipeline, inferência CPU e NPU, cópias de buffers, sessões, EPContext QNN/HTP, memória de pico e ordenação de etapas** — os mesmos fundamentos de editores pesados e apps web complexos. **É para explorar NPU também**: QNN HTP/GPU para editor, encoder e projetor, com método rigoroso, sem repetir falhas já documentadas. Analise o código real, os recibos e os perfis. Não reconstrua a investigação do zero: parta do ponto documentado abaixo e proponha vias novas, verificáveis, CPU e NPU. Não promova variante por teste host, micrografo ou string de binário. Campo só com ordem própria + aprovação explícita do APK exato + janela exclusiva. Nenhuma autorização de campo, build, ADB, E8/E9 ou reabertura está dada por este prompt.

---

## 1. Contextualização técnica — o que é o “editor” e onde dói

### 1.1. Arquitetura e componentes

Pipeline por trecho (`transcribeChunk` em `GraniteNarEngine.kt`), geometria fixa **H1 política A da R43** (referência atual, sem homologação):

```
WAV 16 kHz mono → frontend → garantirBucket/encoderPara/projectorPara
→ encoder_tensor → enc.run → copia_multilayer → ctc_encoder
→ projector proj.run → montagem de embeddings → llm.run (“editor”)
→ ctc_final → decode
```

* **Frontend:** WAV 16 kHz mono; STFT NFFT 512, hop 160, 80 mels, stack 2, dim 160; `frames=floor(samples/(2*160))`, rejeita `frames>2000`. `INPUT_DIM=160`. Entrada do encoder `float32 [1,bucket,160]` com zero-padding.
* **Encoder:** wrappers `wrapper-t200c.onnx` / `wrapper-t400.onnx`. Na referência H1: **HTP estrito T200/T400** (`session.disable_cpu_ep_fallback=1`, `ep.context_enable=0`, `libQnnHtp.so`, `htp_performance_mode=burst`). Saídas: `encoder_bpe_logits` + `multilayer_features`. Infra QNN utilizável em debug, mas a rota normal NAR na UI força CPU (`GraniteActivity.kt:985`, `:1024`).
* **CTC do encoder:** `GraniteNarCtc.collapseLogitsWithSpans(bpe, validBpe, 100352)`, `BLANK=100257`, argmax `>` estrito (primeiro vencedor em empate), spans semiabertos. Lê direto do `FloatBuffer` do ORT antes de `encOut.close()`.
* **Projetor:** `granite-4.1-nar-projector-t0200-fp16.onnx` SHA `ae7c553d4fc76d0efc8f4db723834a477a9dce05699157bdaa7908cf477d7c` / `t0400` SHA `14b6f3d5c43bba57f8e725954ef7d06deadcc462e24ee55587b3552d66558`. Entrada efetiva `multilayer_features FLOAT [1,bucket,4096]` via `OnnxTensor.createTensor(env, FloatBuffer.wrap(multilayerArr),…)`, onde `multilayerArr` é cópia `FloatArray(multilayer.remaining())` obtida antes de `encOut.close()`. Núcleo por chunk: T400 `400×4096×4=6.553.600 B`; T200 `200×4096×4=3.276.800 B`. Sessão **CPU, `config={}`, `strict=true`, `intra_op=null` (omitido = default ORT)**, `cpu_arena_requested=false` (isso **não** significa arena desativada). Saída observada `projector_out FLOAT [1,81,2048]` (T400) / `[1,42,2048]` (T200). Só `valid_audio=realFrames/5` vetores são consumidos, divididos por `EMBEDDING_MULTIPLIER=12.0f`.
* **Editor (o alvo CPU + candidato NPU):** `granite-4.1-nar-llm-int8b-blk128.onnx` **2.221.414 B** SHA `6bbefb7bf8c7b1ee018f4f1bde69c0c86efd4b61bb1b729a25e5ae567ed9ec60` + `.data` **1.657.409.536 B** SHA `9e7102e306fc91026ffd180c13e2a0bc027cfec1870a6cfb00c0dc1427090ce2`. **281 nós `MatMulNBits`, domínio `com.microsoft`, `bits=8`, `block_size=128`, sem `accuracy_level`, sem `zero_points`**. Packing observado: `B UINT8 [N,K/128,128]` + `scales FP16 [N,K/128]`; `A` e saída **FP16 na interface**. Ex.: `q_proj [2048,16,128]`, `down_proj [2048,32,128]`. Não há quantizador explícito de ativação no ONNX. `HIDDEN=2048`, `VOCAB_SIZE=100352`. Entradas do app: `inputs_embeds [1,S,2048] FLOAT` + `position_ids [1,S] INT64`, sem `attention_mask` externo. Saída `logits FLOAT [1,S,100352]`. Colapso só da região textual a partir de `validAudio` (`frameOffset=textStart`). Sem geração token-a-token, sem prefill/decode causal, sem KV-cache. Bidirecional.
* **CTC final + decode:** `collapseLogits(logits, textFrames, 100352, frameOffset=textStart)` + `decodeByteLevel` BPE byte-level → bytes → UTF-8 trim + hashes `sha256IntLe` / `sha256Text` (em `instrumentoNs`, incluído na parede da etapa, não subtraído).
* **Buckets/janelas:** buckets 200,400,800,1200,1600,2000; menor instalado que comporta; só t200/t400 passam na política histórica. Janelas **8 s / 2 s overlap**, buckets T200/T400, `JoinPolicy.PRESERVE`, `bucket_swap_close_both_first=true`. Recorte de referência 40 s → 7 trechos (6×T400 + 1×T200 final). Recorte R40 SHA `2da798ea97963cbea8b8734a244bb2bbf0a8300eb3c78cc0ecd3498a669abc`.

### 1.2. Tecnologias, versões e identidades pinadas (não trocar sem prova)

* Aparelho único de campo: **OnePlus 15 CPH2747 `100.108.27.64:5555`**, `arm64-v8a` (único `ndk.abiFilters`), SoC SM8850. Whisper `PJA110 100.114.88.45:5555` **nunca** tocado.
* Runtime pinado: **ORT Android 1.29.0**, AAR `onnxruntime-android-qnn-1.29.0.aar` **9.419.194 B** SHA `cc4cfd72a47703aee65d8e6ce7448fa7488e3fff6556f9d6d354ec1687347cfd`; `lib/arm64-v8a/libonnxruntime.so` **23.990.744 B** SHA `f1caf5448b86fb5ab6584f26c219786dc3c807d20b2bc02667782c2dd3c7a32c`; `libonnxruntime4j_jni.so` **111.504 B** SHA `2483a05b68484eb6f68cca5e4ff505184d0fbcc576ef592bcf072bc0c6e`. Host de contrato era **ORT 1.25.1 x86_64** — **não** é controle do pinado (aceita `accuracy_level=9`, o pinado limita a 0–4 por strings). QAIRT/QNN v1 pin `df879cd7…`, 5 libs pinadas (nenhuma sessão QNN aberta na R60).
* **Infra NPU existente (para explorar, não presumir):** enum `CPU`, `GPU_QNN`, `NPU_QNN_HTP` em `GraniteEngine.kt:364`; chamada GPU usa `libQnnGpu.so`, HTP usa `libQnnHtp.so`; `GraniteNarEpContext.kt:46`, engine `:1237`, `:1372` (só encoder acelerado usa contexto; projector/editor permanecem OFF); `GraniteNarSessionProbe.kt:49,:70,:103`; `GraniteNarPerfis.kt:38,:64`; `installedLibraryFiles` em `QairtDependencyManager.kt:143` lista presença, não carregamento efetivo. Não há seleção Granite OpenCL direta ou Vulkan direta nessa rota.
* APK controle **e6r23/12** SHA `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4` **11.195.563 B**. APKs de bancada selados e **não** instalados salvo ordem com janela: R56 `7b02c404599658f7954c02b888163d3f37e577772c4b208e4e2e5f4aebd277c0` 11.261.883 B; R58 `985fbaac7bed46726fc13d5f2aa0f2458541f79343bcf3c3abc437ebf07948ad` 11.280.971 B; R62 `cd93e74a…` 11.482.561 B; R63 `C58283A25E6904538D005BA441906B98F92F80A7536BD124E3744833359AB2E3` 11.235.723 B.
* Motor snapshot E6-R23: `GraniteNarEngine.kt` 152.999 B SHA `1f8d98d3…`; tuning `GraniteEncoderTuning.kt` SHA `33cc31c9…` (intocado; H1 `BASIC/6T` via `perfilEditor(nivel=null,…)`).
* Sondas congeladas S89/S130 (nunca S145): S89 `pt_br_1552` S=89=56+33 bucket 400 embeds 729.088 B `b3ce59aa21f942522cb1156afa7a1731b09985b949922864b6f3bbf17818d8b7` pos 712 B `aa9383bfd974894c9cfce4ba74281b0b9d93a080d3acb9ca818ef9be6dfe6d29`; S130 `fr_fr_1553` S=130=69+61 bucket 400 embeds 1.064.960 B `0b32957134f37020e1470a3838268ec17f817026b186e529a7e01932bb5c26ef` pos 1.040 B `d27961ba6788f7e9bb6d50cc564038abcbe904e5a77deb6cc22c9461c6e01cb3`. Script de 18 checks GREEN contra arquivos físicos.

### 1.3. Problema, sintomas e reprodução

* **Meta v4 (não relaxada):** 40 s em ≤10 s (melhor rota, sessão quente); só CPU em ≤20 s; toque→primeiro texto frio ≤15 s (áudio ≤8 s); pico RSS/`VmHWM` ≤3 GiB (**3.145.728 KiB**); triagem operacional 2.867 MiB / 2.935.808 KiB (folga ~205 MiB); não-inferioridade F01 vs rota CPU (202 pares congelados, bootstrap pareado 10.000 seed `20261107`, IC95 ≤+0,5 pp WER/CER).
* **Sintoma:** mesmo com residência total do editor (R43 B1), o recorte de 40 s leva **~30 s quente** (B1 30.199 ms p1 / 29.909 ms p2), longe dos 10 s. Sem residência, ~41–42 s. O estágio `editor` é o maior sozinho (14.650 ms de 30.199 ms quente B1, 48,5%; A 64%), mas **não** basta: fora da etapa há 15.549 ms (`encoder_tensor` 5.758 ms dos quais 4.518 ms são duas aberturas de encoder, `encoder_run` 4.003 ms, `projector` 3.499 ms, CTC 1.683 ms = 1.161 encoder + 522 final, `copia_multilayer` 124 ms, `decode` 14 ms + frontend/montagem). São **paredes `elapsedRealtime()` entre `markStage`s**, com `close()` de `Result`, capturas, `emitir` de spans e hashes dentro — **não** são relógios exclusivos de `llm.run` nem piso físico. Não somar aberturas à etapa nem somar etapas aninhadas.
* **Memória:** teto julgado por pico `VmHWM` de execução completa. B1 estoura: **3.435,1 / 3.422,1 MiB** (3,35/3,34 GiB). Salto +979 MiB num único ponto: abertura do encoder t200 com editor residente. Histórico R43 B1 `VmHWM 3.517.556 KiB / VmPeak 14.431.648 KiB` no `fim_abrir_encoder t200` após 6×T400.
* **Reprodução exigida (quando houver ordem com janela, o que este prompt não autoriza):** CPH2747 exclusivo, AC, trava cooperativa `D:/Projetos/granite-lab/build/.travas-e7/aparelho-100_108_27_64_5555.lock`, Lab em foco, bateria ≤36 °C antes de cada célula, Δ estrito <2 °C intra-par, `VmHWM` válido ≤ teto, backup + `sha256sum` de `base.apk` antes/depois, controle reinstalado ao fim. Sem isso, a medição é inválida.

---

## 2. Histórico completo — o que foi tentado, o que aconteceu

> Caminhos em `docs/especialista/granite/`. `prompts/` e `relatorios/` são planos por rodada; `pareceres/` registra a decisão do especialista; `evidencias/<RODADA>/` traz JSON schema v3 + `FormatChecker` e manifesto SHA-256; brutos grandes ficam em `D:/Projetos/granite-lab/build/<RODADA>-resultados-*/` referenciados por SHA.

### 2.1. Antes do Plano E7 (não omitir — bloqueiam repetição ingênua)

* **F00–F16, E2, F01/F02/F06:** base NAR, runtime e pilotos. E2 R14: execução isolada rápida de segmento HTP mas **3,93 GiB em JIT e 3,88 GiB na reabertura** naquele arranjo — veda JIT no aparelho. E2 R20: troca de vencedor em S75 com F4 — veta aceitar numerics sem prova. F01: **202 pares congelados** como referência de qualidade; **134 prioritários são subconjunto dos 202** (`prioridade_uniao_134`), não 134+202. F06 R23: cabeça FP16 **270,9 ms / 2.586 ms ≈10,5%** em S89 naquele ambiente — primeiro sinal de que cabeça não é gargalo.
* **E7 R15–R37 (infra):** trilha encerrada pelo `PARECER-E7-CONTINUIDADE-20261124.md`. Sem ganho de produto.
* **E7 R39–R41:** gate CPU F2×H1 e pendências semânticas preservados; triagem 2.867 MiB definida. Comparar variante com H1 não fecha esses itens.
* **Vedados antes do E7 e não reabertos sem decisão específica:** W4/W2, Vulkan/MNN, JIT HTP no aparelho, prefixos HTP 4/8 blocos, flag de arena CPU como nova variável, KV-cache causal, mudanças de chunks/`PRESERVE`, residência B1 nas trocas, 2 encoders residentes, troca de geometria por conveniência, `.ort` pré-otimizado sem prova de prepacking/fusão, compartilhamento de pesos/arquivo mapeado sem suporte pinado, fechar encoder para viabilizar projetor HTP no mesmo pacote.

### 2.2. R42–R45 — ataque ao editor (transição para o E7)

* Problema: editor domina o tempo por trecho mas o `llm.run` puro não estava isolado.
* Hipótese: trocar só o nível de otimização ORT-CPU e depois threads isolaria ganho no corpo.
* Resultado: preparou o Plano E7; nenhum ganho promovido.

### 2.3. R43 — residência B1 (única medida de ciclo de produto; reprovada por memória)

* Documentos: `relatorios/E7-R43-RELATORIO.md`, `pareceres/PARECER-E7-R43-20261125.md`, `evidencias/E7-R43/E7-R43-TEMPOS.csv`, `E7-R43-PARIDADE.csv`, `E7-R43-LEDGER.json`, logs `r43-p1-b1/e6r1-bench-log.txt`, `e6r1-bench-receipts.jsonl`.
* Desenho: 6 lançamentos, 12/12 WAVs, 0 falhos, ordens espelhadas p1 A→B0→B1 / p2 B1→B0→A, 1 célula `runs=2` por lançamento. Braços: A referência (`PURGE_ALL` + fecha editor na descida), B0 sem sonda/purge T200 (chave omitida, fecha editor), B1 residente (chave omitida, `PURGE_KEEP_EDITOR`, `editor_resident=true`).
* Esperado: ≥20% no 2º WAV com pico ≤3 GiB.
* Obtido: **mediana B1×A +27,74% no 2º WAV** (p1 +27,08% 41.415→30.199 ms; p2 +28,39% 41.769→29.909 ms); ciclo +23,49%/+22,34% sem penalidade; B1−B0 ≈ B1−A, B0−A −1,77%/−0,33% (sonda/purge T200 não custa tempo). **Memória reprova:** B1 3.435,1/3.422,1 MiB > teto; A 2.492,6/2.453,7 MiB passa; B0 3.046,6/2.820,7 MiB passa com 25 MiB de folga no p1. Paridade exata 12 WAVs (texto `e268a466…`, CTC `2f835924…`, geometria `2219bbb8…`, 7 trechos, 640.000 amostras, 538 caracteres).
* Decisão: **encerrar residência**, devolver perfil do corpo como próximo alvo. B0 não prova economia de purge; purge T200 é benéfico para memória (−554 MiB p1).

### 2.4. R44–R47 — CPU-2F (arquivada sem execução Android)

* Ideia: por lote do mesmo WAV, preparar features/encoder/slotting/projetor/entradas compactas **sem editor vivo**; fechar encoder/projetor, purge, abrir **uma** sessão W8; consumir em ordem; liberar antes do próximo lote. Buffer de embeddings do recorte 6.725.632 B (~6,41 MiB). Critério: ≥4,5 s no 2º WAV na mediana dos pares + `VmHWM` ≤2.867 MiB.
* Implementação R47 recusou no caminho real antes de adquirir/preparar: fonte devolve `H1Cru`, orquestrador só aceita `Entrada`/`Map` → `IllegalArgumentException` (`E7-R47-GraniteNarEngine.kt#L2244-L2265` vs `E7-R47-GraniteCpu2fOrchestrator.kt#L239-L257`). Sem `onChunkJob` (primeiro texto), sem `chunk_end`/`ctc_ids`, progresso misturado, runner fora do plano. Anexo = relatório; 33/33 hashes e schema OK, mas validador comparava SHA da descrição, não dos arquivos.
* Decisão `PARECER-E7-R47-20261125.md`: **arquivar CPU-2F nesta campanha**, não instalar APK R47, não abrir corretiva. Sem medida Android de ganho/RSS/paridade. Não atribuir a B0 o benefício da purga nem a CPU-2F o ganho de B1.

### 2.5. R48–R51 — perfil ARM64 do W8 original (base factual da campanha, inclusive para NPU)

* R48–R50 só preparo/bancada, zero campo. R51: campo com duas autorizações (APK `484c3874…` 11.231.287 B + janela), PID 20770, 2/2 `ok`, sem warmup/retries/encoder/projetor. Preflight 63%, 32,7–33,5 °C, `MemAvailable` 4,5–4,9 GiB, fora do AC com janela confirmada.
* Documentos: `relatorios/E7-R51-RELATORIO.md`, `evidencias/E7-R51/E7-R51-EXECUCAO.md`, `E7-R51-ATRIBUICAO.md`, `E7-R51-PERFIS.json` + brutos `56ab3797…` 5.809.052 B / `40f73e38…` 5.826.654 B em `D:/Projetos/granite-lab/build/E7-R51-resultados-20261125/device/`.
* Medido (diagnóstico com profiling, **não** latência de produto): S89 `open` 2.956 / `run` perfilado 1.256 / `mat` 214 / `ctc` 134 ms, 16 IDs, `VmHWM` 2.041.264 KiB; S130 `open` 5.099 / `run` 2.073 / `mat` 506 / `ctc` 114 ms, 30 IDs, `VmHWM` 2.145.248 KiB. 5.152 eventos `Node`, todos `CPUExecutionProvider`, zero overlap, parents excluídos, reproduzidos independentemente.
* Atribuição: corpo `MatMulNBits` **71,21% / 69,38%**; `lm_head` **9,32% / 8,86% (<12% → baixa prioridade)**; atenção 8,64%/10,99%; normas 2,65%/2,29%; RoPE ~0,02%; casts ~0,86%; outros ~6%; não atribuído 1,29%/1,11%. **Sem dado de kernel i8mm/KleidiAI/sdot/SME** (só nome `MatMul_Q8`, opaco). NPU/HTP-SEG não volta sem ganho líquido pós-abertura/ponte/sufixo.
* R52: custódia do controle (backup + `sha256sum` de `base.apk` arquivado). Restauração antes provada só por logcat sem saída do hash — fechada na R52.

### 2.6. R53–R59 — ORT-CPU EXTENDED (única triagem com réplicas; encerrada sem ganho reproduzível)

* R53–R56: bancada 4 células seladas `BASIC/S89→EXTENDED/S89→EXTENDED/S130→BASIC/S130`, um processo, um `sessao.run` limpo por célula, sem warmup/retry/profiling, reserva `batch_id`/nonce/SHA antes de abrir, fonte pré-célula (AC, ≤36 °C, Δ<2 °C), `VmHWM` estrito `^VmHWM:\s+(\d+)\s+kB$` teto 3.145.728 KiB, paridade por digest BASIC×EXTENDED, `close` em `finally`. Motor `GraniteNarEngine.kt` 155.347 B `6c477563…` (igual R53/R55; `+abrirEditorNivelIsolado`), tuning intocado `33cc31c9…`. Sonda R56 761 linhas 35.187 B `59b36388…`, bench 449 linhas 18.822 B `d1b28e32…`, 30+10 testes GREEN, entradas 18/18.
* **R57 (relógio composto — excluir da triagem):** APK R56 11.261.883 B, PID 4343. S89 BASIC 1.676 vs EXTENDED 1.520 ms (−9,31%); S130 2.341/2.341 (0). Abertura EXT +119 ms S89; subtotal `open+prep+run` −37 ms S89 / −7 ms S130 (não é ciclo). Erro encontrado na R57: `executar()` incluía `ort.run` + `floatBuffer` + cópia + `Result.close()` dentro do `run_ms`; dublê debitava tudo em `liberar`, sem recuperação por subtração.
* **R58 (correção host, sem campo):** separa `runOrt` (só `OrtSession.run`) / `materializar` (acesso+cópia, sem fechar) / `fecharResultado`. Custos injetados abrir 11 / preparar 13 / `runOrt` 17 / materializar 23 / fechar 29 / liberar 19. Inflação 69=17+23+29 quando acesso/fechamento entram na janela. Focal 40/40 + bench 17/17. Full core 312 executados, 1 `FileNotFoundException` no bridge conhecido (fixture `../../host` ausente). APK novo 11.280.971 B `985fbaac…`.
* **R59 (3 blocos isolados, ordem fixa):** APK R58 + janela, 3 PIDs 21236/25577/28204, 12/12 `ok`, AC, 20,7–21,8 °C Δ≤0,1, pico isolado 2.207.440 KiB (< teto, não é pico de pipeline). Deltas `100×(BASIC−EXTENDED)/BASIC` sobre `run_ms` isolado: S89 B1 +18,27% (1.177→962) / B2 −1,16% (1.035→1.047) / B3 +1,01% (986→976), **mediana +1,01%**; S130 +0,91%/−0,19%/+6,37%, **mediana +0,91%**. Só S89/B1 passa ≥8% (BASIC 1.177 vs 1.035/986 = dispersão, causa não atribuída); B2 negativo nas duas formas. Paridade de logits nos 2 replays, não corpus; ciclo não medido.
* Decisão R59/R66: **encerrar EXTENDED**, sem repetir matriz fixa, sem ALL/8T, sem extrapolar para WAV. BASIC/6T permanece controle.

### 2.7. R60 — W8A8 (bloqueado por falta de prova; relevante para NPU)

* Documentos: `relatorios/E7-R60-RELATORIO.md`, `evidencias/E7-R60/E7-R60-CONTRATO-MATMULNBITS.md`, `E7-R60-HOST-CONTRATO.md`, `E7-R60-TESTEMUNHO-ARM64.md`, `E7-R60-IDENTIDADES-SHAS.md`.
* Efetivo **W8A16, não W8A8**: 281 `MatMulNBits` sem `accuracy_level`, `B UINT8 [N,K/128,128]` + `scales FP16`, `A` FP16 (cadeia `Cast_1 to=FP16` + perfis R51). W8A8 exigiria quantizar `A` (nós inexistentes) + kernel compatível — nenhum observado. `.so` 1.29.0 tem `MatMulNBits×76`/`KleidiAI×21`/`neon×18`/`sme×16`/`i8mm×2` mas `sdot×0`/`MatMul_Q8×0`; contexto KleidiAI é Q4 com `zero_points`; `kai_*` visíveis são `qai4/qai8dxp+f32`, `neon_dotprod`, `sme_mopa/sme2` — **nada liga W8/blk128+A-INT8 a via rápida**. Faixa 0–4 provada por strings; default sem atributo sem valor provado.
* Host 4/4 divergência default×acc4 além de 1e-3/1e-3 (`max_abs` 0,01181–0,01807, `rel_fro` 0,00514–0,00661; fixture seed 20261126, FP16, M=1/4, ORT 1.25.1 x86). Wiring passa; equivalência falha. Host aceita `acc=9`, logo não replica a validação do pinado. Sem observabilidade de despacho (`CPUExecutionProvider` opaco). Gate prospectivo ≥20% no forward vs melhor CPU só no forward completo — micrografo/host não avaliam.
* Decisão: arquivar `accuracy_level=4` no pinado; sem APK de campo.

### 2.8. R61–R64 — CTC/JNI-NEON e sonda H1/CTC (arquivada por memória, sem campo)

* R61: 1.683 ms são paredes (`ctc_encoder` 1.161 + `ctc_final` 522, com `close()`/capturas/hashes/instrumento dentro); `copia_multilayer` 124 ms fora mas carrega cópia. `getFloatBuffer()` do AAR pinado **retorna cópia heap** (`javap -c -p`: `FloatBuffer.allocate(capacity)` + `put` + `rewind`, AAR `cc4cfd72…`). C isolado não compilou (sem `clang/gcc/zig/cl`), redução NEON só esqueleto sob `#ifdef __aarch64__`, `ctc_check` não chamado, guarda protege `frames×vocab` não `(offset+frames)×vocab`. 33 casos sintéticos PASS no porte Python, não no Kotlin/C. Sem dump íntegro (só hashes/IDs; `.f32` existentes são F06 MLP/attn/rope, `.npy` F02). Bench NumPy host (encoder 65,2 M: acesso 66,15 ms, redução+colapso 28,75 ms; texto 30,2 M: 13,15 ms) não estima OnePlus. Classificação `bloqueado`.
* R62: peças aceitas no host (8/8 JVM com oráculo Kotlin), mas **APK bloqueado para campo**: planos descritivos não consumidos pelo leitor (`GraniteE6R1Bench` itera `tasks` legado), `capture` sozinho não exporta o par (fatia textual em `r62Sessao!=null` dependente de `timing`), selo apontava árvore com delta CPU-2F, pico histórico > teto. APK `cd93e74a…` 11.482.561 B não instalar.
* R63: despacho ligado no PC (leitor R63 chega ao motor; `timing` 9 fronteiras disjuntas + `capture` 2 dumps com timing desligado; WAV curto 3 s 96.044 B `7245f3cb…` → 1 trecho bucket 200 `validBpe=38` `validAudio=30`; RED→GREEN 8/8 no seam real). **Campo bloqueado:** `rotaObs` já nasce `H1`, parser `VmHWM` apaga não-dígito (`-1`→`1`) e deixa zero passar, deduplica fases antes de validar; JSON com `status=bloqueada_para_campo` **fora do enum v3** apesar de `0 erros` declarado. Memória: BPE T200 `50×100352` 20.070.400 B + cópia do getter; editor todas as S linhas ×2; sem teto em arenas/pesos/abertura. APK `C58283A2…` 11.235.723 B não instalar. Orçamento: histórico 3.517.556 KiB > teto; 1 trecho não garante pico baixo; portão pós-job não previne primeiro pico.
* R64: auditoria de memória fecha como **`bloqueada_em_recurso`**, sem novo build. Pico 3.517.556 KiB no `fim_abrir_encoder t200` (último de 7 trechos, residente, após 6×T400, PID 27837) **+371.828 KiB sobre o teto**; não isola primeiro T200 fresco; planilha corrige tensor/cópia sem limitar sessões/arenas; PSS/`VmPeak` não substituem `VmHWM`. Schema v3 real passa; o mesmo doc com `bloqueada_para_campo` é rejeitado pelo enum. Sonda arquivada sem build/campo/janela.
* Portões R62/R63 permanecem abertos por desenho (não corrigidos sem premissa de memória).

### 2.9. R65–R66 — projetor e fechamento (sem ensaio, sem promoção)

* R65: parede quente **3.499 ms = 6×T400 (3.250 ms) + 1×T200 (249 ms)**, soma de 7 paredes de etapa (preparação + forward + fechamento de entrada + obtenção de `audio_embeds` + captura; abertura fora; hash condicional off com `debugHashTensors=false`). Entrada `[1,bucket,4096]` (encoder `[1,bucket,160]` — corrigir `[1,bucket,80]` do inventário). Zerar o projetor deixa ~26,7 s no quente B1, longe de ≤10 s; fração de `intra_op` seria <1 s mesmo com −20% otimista. Sem dump reutilizável (`capture` nunca executou em campo), sem isolamento de variável, sem margem com coexistência. **Sem nova bancada.**
* R66: matriz por hipótese com fontes primárias + condição de reabertura; correção aditiva B1 vs CPU-2F; quadro para Gustavo (referência sem homologação, metas v4 + teto mantidos, 134⊂202, pendências preservadas); validação v3 real 7/7. **Campanha encerrada, sem E8/E9 nem nova execução.**

---

## 3. Análise crítica do Plano E7 (`planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md`)

* **Por que foi elaborado:** a revisão independente mostrou que reaberturas explicavam o grosso do ganho R43 (A 26.548 ms na etapa editor, 5.605+5.877 ms de aberturas; saldo 15.066 ms, não 14.966 ms; B1 14.650 ms são etapa, não `run` exclusivo) e que o editor sozinho não fecha os 10 s (B1 30.199−14.650=15.549 ms fora). Era preciso medir `run` direto, perfilar antes de extrapolar e parar de somar aberturas à etapa.
* **Hipóteses:** CPU-2F = H1 do parecer externo (ganhar reabertura sem coexistência); ORT-CPU = H2a (só nível de otimização, depois threads); A8-CPU = H2b (ativação INT8); HTP-SEG = H3 (um segmento AOT); CABEÇA = H4 (só se <12% do `run` e redução ≥30% no forward completo).
* **O que funcionou integralmente:** perfil ARM64 R51 (corpo dominante, cabeça <12%); isolamento do relógio R58 (`runOrt`/`materializar`/`fecharResultado`); paridade por digest BASIC×EXTENDED em 2 replays; custódia (backup + `sha256sum`, reserva persistente, mesma ordem/hash/nonce/orçamento).
* **O que funcionou parcialmente:** R43 mediu ciclo e paridade mas reprovou memória; R59 mediu `run` isolado com dispersão mas sem ciclo nem ordem balanceada; R63 ligou o despacho no host mas manteve falsos verdes.
* **O que não funcionou:** CPU-2F (recusa determinística); EXTENDED (medianas ~1% sem ≥8% reproduzível); W8A8 (sem caminho verificável); CTC/JNI (sem custo puro, sem dump, sem buffer seguro, sem objeto ARM64); projetor (sem premissa); HTP-SEG (não executado, vedado).
* **Problemas novos:** relógio composto R57; `VmHWM` cumulativo por PID confundido com pico por braço; `getFloatBuffer()` como cópia heap; schema v3 com status fora do enum; `rotaObs`/`VmHWM`/deduplicação como falsos verdes.
* **Reversões:** residência B1 encerrada por memória; CPU-2F arquivada; EXTENDED encerrado; `accuracy_level=4` arquivada; sonda H1/CTC arquivada; projetor sem bancada.
* **O que permanece no código atual:** nada promovido. Referência é H1 política A / BASIC/6T E6-R23. APKs R56/R58/R62/R63 selados, não instalados (salvo R57/R59 sob janela, com controle devolvido `f4bc3435…`).
* **Não alcançado:** ≤10 s / ≤20 s; pico ≤3 GiB com qualquer aceleração; ≥8% reproduzível no `run`; ≥20% W8A8; <50 ms CTC; ciclo completo de candidata; paridade de corpus (202 pares).
* **Pouco explorado (com gate explícito, inclusive NPU):** um segmento HTP-SEG AOT com orçamento que remova parcela dominante do corpo; `intra_op` só no projetor com paridade e margem; afinidade/`.ort` como ablações separadas; NPU para CTC/projetor/editor com EPContext gerado no host, placement estrito e controle todo-CPU — todos exigem prova de compatibilidade, margem de primeiro T200 fresco e ordem/APK/janela próprios, sem empilhar opções. **Este prompt autoriza o especialista a explorar NPU justamente aqui, sem repetir JIT, 4/8 blocos ou fallback silencioso.**

Documentos para acesso direto (todos em `docs/especialista/granite/`): `planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md`; `prompts/PROMPT-GRANITE-E7-R43-20261125.md` … `PROMPT-GRANITE-E7-R66-20261126.md`; `relatorios/E7-R43-RELATORIO.md`, `E7-R51-RELATORIO.md`, `E7-R57-RELATORIO.md`, `E7-R58-RELATORIO.md`, `E7-R59-RELATORIO.md`, `E7-R60-RELATORIO.md`, `E7-R61-RELATORIO.md`, `E7-R62-RELATORIO.md`, `E7-R63-RELATORIO.md`, `E7-R64-RELATORIO.md`, `E7-R65-RELATORIO.md`, `E7-R66-RELATORIO.md`; `pareceres/PARECER-E7-R43-20261125.md` … `PARECER-E7-R66-20261126.md`; `evidencias/E7-R51/E7-R51-ATRIBUICAO.md`, `E7-R59/E7-R59-B{1,2,3}-receipts.jsonl`, `E7-R60/E7-R60-CONTRATO-MATMULNBITS.md`, `E7-R66/E7-R66-MATRIZ-DECISOES.md`, `E7-R66/E7-R66-QUADRO-GUSTAVO.md`.

---

## 4. Métricas e evolução (só medido; sem estimar o não medido)

| Marco | Condição | Tempo | Memória | Qualidade / NPU | Comparável? |
|---|---|---|---|---|---|
| R43 A 2º WAV (referência H1) | OnePlus, AC, ≤36 °C, 7 trechos, sessão quente | 41.415 ms p1 / 41.769 ms p2; ciclo 81.253/79.747 ms | VmHWM 2.492,6/2.453,7 MiB (passa) | paridade exata 12 WAVs | sim intra-par |
| R43 B1 residente 2º WAV | mesmo, editor vivo nos 2 WAVs | 30.199 ms p1 / 29.909 ms p2; **+27,74% mediana**; ciclo +23,49%/+22,34% | **3.435,1/3.422,1 MiB (reprova)**; salto +979 MiB ao abrir t200 residente | mesma paridade | sim, mas sem margem |
| R43 etapas quentes B1 p1 | `elapsedRealtime` entre `markStage`s | `editor` 14.650; `encoder_tensor` 5.758 (4.518 aberturas); `encoder_run` 4.003; `projector` 3.499; CTC 1.683; `copia_multilayer` 124; `decode` 14 | — | — | paredes, não `run` puro; não somar |
| R51 S89 / S130 perfiladas | PID 20770, BASIC/6T CPU, profiling ligado, fora do AC, `loadavg` 6–8 | S89 open 2.956 / run perfilado 1.256 / mat 214 / ctc 134 ms; S130 open 5.099 / run 2.073 / mat 506 / ctc 114 ms | VmHWM 2.041.264 / 2.145.248 KiB; PSS 1.886.591/1.951.276 KiB | 16/30 IDs; sem paridade texto/CTC vs referência; sem kernel NPU | diagnóstico, não latência de produto |
| R57 4 células | PID 4343, AC 35,2 °C, relógio **composto** | S89 1.676→1.520 (−9,31%); S130 2.341→2.341 (0); open ~5,5 s, prep 0–3 ms | VmHWM 2.023.020→2.194.536 KiB | digests iguais por forma (2 insumos) | **não** usar para triagem |
| R59 3 blocos isolados | PIDs 21236/25577/28204, AC 20,7–21,8 °C Δ≤0,1 | S89 deltas +18,27%/−1,16%/+1,01% mediana **+1,01%**; S130 +0,91%/−0,19%/+6,37% mediana **+0,91%**; mater 17–27 ms, fechar 0 | pico isolado 2.207.440 KiB (< teto; não é pico de pipeline) | mesmos digests R51; sem corpus | ordem fixa; 3 réplicas ≠ dispersão precisa |
| R60 host 4 micros | PC x86_64, ORT 1.25.1, fixture seed 20261126 FP16 M=1/4 | sem tempo (wiring) | — | **4/4 divergência** `max_abs` 0,012–0,018 / `rel` 0,005–0,007 >1e-3 | contrato, não paridade ARM64 |
| R61 host NumPy | PC x86_64, mesmos buffers | acesso encoder 65 M 66,15 ms; redução+colapso 28,75 ms; texto 30 M 13,15 ms; cópia 10 M 11,83 ms | — | 33/33 sintéticos no porte Python | não estima OnePlus |
| E2 R14 / R20 (NPU histórico) | arranjo antigo, não H1 atual | execução isolada rápida de prefixo/segmento | **3,93 GiB JIT e 3,88 GiB na reabertura**; sem EPContext AOT provado | troca de vencedor S75 com F4 | veda JIT; não prova CAP160/suporte W8A16 |
| R64 histórico | PID 27837, 7 trechos residente | — | **3.517.556 KiB** no `fim_abrir_encoder t200` (+371.828 KiB sobre teto); `VmPeak` 14.431.648 KiB | — | último T200, não primeiro fresco |
| R65 projetor quente B1 | 7 paredes de etapa | **3.499 ms = 3.250 (6×T400) + 249 (1×T200)** | — | sem paridade de output | parede, não `run` puro nem ganho |

Melhoria percebida sem medida objetiva: nenhuma alegada. Estado atual = referência H1 sem aceleração promovida, CPU e NPU.

---

## 5. Mapa de arquivos e código (por onde começar)

### 5.1. Núcleo do pipeline (snapshot E6-R23 em `D:/Projetos/granite-lab/build/E6-R23-resultados-20261121/lab/`)

* `granite-core/src/main/java/br/gov/sp/pcsp/launcher/GraniteNarEngine.kt` (152.999 B, SHA `1f8d98d3…`): `transcribeFile`→`transcribeFileInner`→`transcribeFeatures`→`transcribeChunk`; `GraniteNarCtc` L153–236 (`collapseLogits` L162–188, `collapseLogitsWithSpans` L196–228, `BLANK=100257`, guardas `(frameOffset+frames)*vocab<=limit` em `Long`); frontend L69–131; `garantirBucket`+`encoderPara`+`projectorPara` L2555–2557, L1700–1725, L2667–2686; `proj.run` L2668–2669 (`multilayer_features [1,bucket,4096]`); `llm.run` L2879 (`inputs_embeds/position_ids`, `logits`); colapso textual L2893–2907 com `frameOffset=textStart` antes de `close()`; `decodeByteLevel` + hashes. Stage `markStage`/`capture`/`instrumentoNs` embutidos nas paredes. Tuning: `GraniteEncoderTuning.kt` SHA `33cc31c9…` (sem global novo; `llmPara` H1 intacto).
* `app/src/main/java/br/gov/sp/pcsp/launcher/GraniteLabActivity.kt` (R63 12.644 B `B1FF08BC…`): `autoBench()` verifica plano antes do legado; sem plano, H1 idêntico.
* `app/.../GraniteE6R1Bench.kt` (snapshot `4bc57c9b…` 52.911 B; legado intacto na R62/R63): itera `tasks` (`job`/`verify`/`diag`/`probe`/`release`); R43/R51/R57/R59 usam este leitor. R62/R63 adicionam `GraniteE7R62Diag.kt` / `GraniteE7R63Dispatch.kt`+`GraniteE7R63Bench.kt` opt-in, sem misturar custos.
* Seams puros e NPU: `GraniteBinarySupport.kt:209` `readWav16kMonoChunk`; `GraniteNarCtc` como regra pura; `GraniteNarVocab.kt:16`; `GraniteNarSessionProbe.kt:49,:70,:103`; `GraniteNarPerfis.kt:38,:64`; `GraniteNarEpContext.kt:46`, engine `:1237`, `:1372` (só encoder acelerado usa contexto; projector/editor OFF); `QairtDependencyManager.kt:143` (`installedLibraryFiles` = presença, não carregamento); `GraniteEngine.kt:364` (enum CPU/GPU_QNN/NPU_QNN_HTP).

### 5.2. Sondas E7 (cópias seladas em `docs/especialista/granite/evidencias/E7-R*/`)

* R56/R58: `E7-R56-GraniteE7R56Sonda.kt` 761 linhas 35.187 B `59b36388…` (coordenador 4 células, reserva nonce, fonte pré-célula, `VmHWM` estrito, paridade digest, `close` em `finally`); `E7-R56-GraniteE7R56Bench.kt` 449 linhas 18.822 B `d1b28e32…` (`AmbienteReal`/`SessaoReal.preparar` fora do `run_ms`, `executar` = 1× `OrtSession.run`); R58 separa `runOrt`/`materializar`/`fecharResultado` (`Sonda.kt#L640-L704`, `Bench.kt#L331-L360`), contrato `E7-R58-CONTRATO-RECIBO.md`, RED→GREEN `E7-R58-RED-GREEN.md` (69 vs 17 ms).
* R60: `gen_micro.py` (extrai B/scales reais, 4 micros `__default`/`__candidata-acc4` M simbólico) → `run_contrato.py` (ORT 1.25.1 `CPUExecutionProvider`, tolerância 1e-3/1e-3) → `run_negativo.py`; `inspect_*.py`, `trace_inputs.py`, `strings_so*.py`; fixtures `targets.json` + `.npy` 4–8 MB + micros 8.519.996/4.260.159 B na raiz `D:/Projetos/granite-lab/build/E7-R60-resultados-20261126/`.
* R61: `E7-R61-ctc-oracle.py`, `E7-R61-test-ctc-equivalence.py` (33 casos), `E7-R61-ctc-argmax-neon.c` (escalar inseguro, NEON só esqueleto), `E7-R61-bench-ctc-host.py`, `E7-R61-host-bench.json`, `E7-R61-RELOGIOS-CTC.md`, `E7-R61-DUMPS-INVENTARIO.md` (zero dump íntegro), `E7-R61-PROVA-FOCAL.md`.
* R62/R63: `GraniteE7R62Diag.kt` 13.182 B `537bfcc9…` (9 fronteiras `get_bpe/get_multilayer/copia_multilayer/collapse_spans/fecha_encoder/get_logits_finais/collapse_final/fecha_editor/decode`, `inspecionar()` sem segundo buffer, `exportarFatia()` absoluta em blocos 64 KiB, teto `linhas×vocab×4`); `GraniteE7R63Dispatch.kt` 17.326 B `38B798C720BF…` (schema `sig-granite-e7r63-plan/v1`, reserva `e7r63-reserva.json`, valida WAV/SHA/pinos, 1/1/1 por despacho, `VmHWM` estrito); testes `GraniteE7R62DiagTest` 8/8 / `GraniteE7R63DispatchTest` 8/8 com `GraniteNarCtc` Kotlin original como oráculo.

### 5.3. Benchmarks, diagnósticos e logs

* Recibos/logs por bloco: `evidencias/E7-R43/logs/r43-p1-b1/e6r1-bench-log.txt` (marcos `mem_marker`, `encoder_out bpe_shape [100/50,100352]`, `llm_out [1,S,100352]`), `e6r1-bench-receipts.jsonl`; `evidencias/E7-R51/E7-R51-PERFIS.json`; `evidencias/E7-R59/E7-R59-B{1,2,3}-receipts.jsonl` + `E7-R59-PORTAO.json` + preflights `*-preflight-battery.txt` (`AC powered: true`, `temperature: 203/211/217`); `evidencias/E7-R60/E7-R60-host-contrato.json`; `evidencias/E7-R61/E7-R61-host-bench.json`; `D:/Projetos/granite-lab/build/E7-R*/host/*junit.xml`, `*-build-*.log`, `*apk*.log`, `E7-R*-APK-SHA.txt`, `E7-R*-test-entradas.py`.
* Documentos de decisão: `pareceres/PARECER-E7-R43…R66-*.md` (um por rodada; R47 arquiva CPU-2F; R52 fecha custódia; R57 retifica relógio; R59 encerra EXTENDED; R60 bloqueia W8A8; R61 bloqueia JNI; R62 bloqueia APK para campo; R63 bloqueia campo; R64 `bloqueada_em_recurso`; R65 encerra projetor; R66 encerra campanha).

Comece por: `GraniteNarEngine.kt` (fronteiras `transcribeChunk` + `GraniteNarCtc`), `E7-R66-MATRIZ-DECISOES.md` (tabela por hipótese), `E7-R51-ATRIBUICAO.md` (único perfil ARM64), `E7-R58-CONTRATO-RECIBO.md` + `E7-R58-RED-GREEN.md` (fronteira correta), `E7-R64-AUDITORIA-MEMORIA.md` (teto), `GraniteNarEpContext.kt` + `QairtDependencyManager.kt` (base NPU existente).

---

## 6. Diagnóstico atual (sem direcionar conclusão)

* **Resolvido:** medição honesta do `run` (`runOrt` isolado R58); paridade BASIC×EXTENDED em 2 replays R59; atribuição do custo (corpo domina, cabeça <12%); custódia/controle devolvido; validação v3 real R64.
* **Parcial:** ciclo de produto só na R43 (B1 rápido mas acima do teto); dispersão do `run` só com 3 réplicas de ordem fixa; CTC com paredes mapeadas mas sem custo puro; projetor com parede reconstituída mas sem `run` puro; NPU com histórico E2 e infra QNN mapeada mas sem EPContext AOT provado para o grafo atual.
* **Ainda existe:** 40 s leva ~30 s quente no melhor caso medido; pico >3 GiB em qualquer coexistência editor-residente + abertura de encoder; sem margem demonstrada para primeiro T200 fresco.
* **Gargalos comprovados:** corpo `MatMulNBits` 69–71% do `run` perfilado; aberturas de encoder/editor (4.518 ms em `encoder_tensor`, 3.990 ms editor tardio, 2.202 ms abertura T200 residente); cópia heap do `getFloatBuffer()` FLOAT no AAR pinado (prova `javap`); pico de sessão/arena/abertura (obrigatórios só ~70–110 MB; resto não limitado).
* **Suspeitos não confirmados (CPU e NPU):** custo puro de argmax/colapso no OnePlus; custo puro de `proj.run`; aritmética interna do `MatMulNBits` (FP16 interface ≠ prova); kernel ARM64 efetivo; primeiro T200 fresco ≤ teto; segmento HTP elegível (máscara/posições/cobertura/numerics/placement/RSS/DSP); ponte/sufixo/release NPU.
* **Descartadas:** cabeça como gargalo; `accuracy_level=4` como W8A8; EXTENDED como ganho reproduzível; residência sem quebrar coexistência; B0 como economia; soma de picos/divisão por sete; `VmHWM` ao vivo como prevenção de primeiro pico; strings/`MatMul_Q8`/aceitação de flag como prova de dispatch; NumPy/host como estimativa Android; `capture`/`timing` como liberação para JNI.
* **Limitações arquiteturais:** sem fallback silencioso; sem `.ort`/arena/afinidade sem prova Android; **sem JIT no aparelho**; sem 2 encoders/projetores residentes; sem KV-cache causal (outro contrato/modelo); sem misturar trechos numa atenção; `capture` nunca executou em campo; sem EPContext gerado no host para o editor atual.
* **Sem explicação:** causa da dispersão S89/B1 (1.177 vs 1.035/986 ms); qual alocação exata causa os 3.517.556 KiB; kernel ARM64 real.

Porque não andou: cada via CPU que reduzia tempo aumentava pico acima do teto, e cada via que reduzia pico não reduzia tempo de forma reproduzível; a via NPU não saiu do papel por falta de EPContext AOT, orçamento e observável de despacho — é exatamente o que deve ser explorado agora, sem repetir JIT, 4/8 blocos ou fallback silencioso.

---

## 7. Solicitação ao especialista (análise independente, crítica e fundamentada — CPU e NPU)

1. Revise evidências, métricas, hipóteses, decisões e implementações acima, priorizando fontes primárias.
2. Avalie criticamente o Plano E7 e aponte otimizações negligenciadas — inclusive fora do editor se o perfil indicar.
3. Verifique se investigamos os gargalos verdadeiros ou só sintomas (paredes vs `run` puro; pico vs estado estável; CPU vs NPU).
4. Aponte erros de diagnóstico, premissas equivocadas e limites metodológicos (ordem fixa, 1–3 réplicas, profiling como diagnóstico, host vs ARM64, `VmHWM` cumulativo, schema falso-positivo R63).
5. Avalie se otimizações deslocaram custo (abertura ↔ pico; cópia getter ↔ colapso; timing ↔ capture; sessão ↔ arena; CPU ↔ ponte NPU).
6. Investigue vias CPU inexploradas com base no código real (ex.: preparação/limpeza de tensores, `createTensor`/`close()`, ordem de abertura/fechamento por bucket, reutilização sem residência total, fusões/layouts ORT-CPU verificáveis no pinado, vetorização do colapso com prova de buffer, redução de materialização de `audio_embeds`/`logits`).
7. **Explore NPU de forma explícita e separada:** (a) onde um segmento AOT faria sentido (um bloco do corpo do editor, CTC, projetor ou encoder) a partir do perfil R51 e das formas S89/S130; (b) como gerar EPContext no host (formato/ferramenta compatível com ORT 1.29.0 e `libQnnHtp.so` pinados) sem JIT no aparelho; (c) máscara/posições úteis, cobertura por forma/bucket, placement estrito sem CPU dentro do segmento, pico RSS/DSP e custo `open+run+ponte+sufixo+release`; (d) numerics/IDs por forma e troca de vencedor (lição E2 R20); (e) coexistência sem encoder/editor concorrente (CPU-2F ou separação comprovada) e orçamento ≤9,5 s para a etapa do editor com folga ~205 MiB; (f) QNN GPU vs HTP quando houver justificativa; (g) o que refutaria cada proposta NPU.
8. Avalie alternativas arquiteturais só com justificativa (ex.: loteamento por bytes/vida útil sem reter nativos, separação de vidas sem purge genérico, segmentação que evite T200 com editor vivo) e diga o que refutaria cada uma.
9. Proponha testes objetivos e reproduzíveis (mesmo plano/hash/nonce/orçamento, reserva persistente, AC/foco/térmica/`VmHWM`, paridade por trecho e texto/CTC, controle positivo/negativo fora da medida, corridas de perfil separadas das corridas cronometradas) que confirmem ou descartem cada hipótese CPU e NPU.
10. Entregue soluções concretas CPU e NPU com arquivos, funções e intervalos a modificar; se repropuser via já testada e descartada (CPU-2F, EXTENDED/ALL/8T, W8A8, HTP-SEG/JIT, JNI/NEON, projetor isolado), explique o que diferencia sua proposta e por que produziria resultado diferente.
11. Priorize por ganho potencial × complexidade × risco de regressão × validabilidade objetiva (tempo, pico, paridade de corpus, térmica/controle, custo de integração NPU). Não faça recomendações genéricas (“use quantização”, “use NPU”, “otimize loops”).

---

## 8. Formato exigido da resposta do especialista

1. Diagnóstico técnico independente (o que é gargalo provado, suspeito e descartado, com prova), separando CPU e NPU.
2. Avaliação crítica das estratégias já usadas (o que manter, corrigir e abandonar).
3. Principais gargalos atuais, ordenados por evidência, com mapa de onde cada um mora no código.
4. Novas hipóteses CPU e **hipóteses NPU dedicadas** com fundamentação no código/recibos/perfis (sem hipótese sem âncora).
5. Oportunidades ainda não exploradas, incluindo NPU (segmento, EPContext AOT, placement, cobertura, ponte).
6. Propostas priorizadas CPU e NPU (matriz ganho × custo × risco × validação).
7. Arquivos/funções a modificar (caminho + símbolo + intervalo), incluindo `GraniteNarEpContext`, QNN/manifestos e pontos do motor se NPU for proposta.
8. Exemplos de código/pseudocódigo ou diff conceitual quando pertinente (sem reescrever o motor inteiro).
9. Estimativa fundamentada de potencial por proposta CPU e NPU (faixa, não número mágico; diga o que a sustentaria ou refutaria).
10. Riscos, limitações e regressões possíveis (memória, qualidade F01 202 pares, térmica, primeiro texto/cancelamento, manutenção, compatibilidade QAIRT/SoC, DSP).
11. Plano de testes/benchmarks para cada proposta CPU e NPU (insumos congelados por SHA, ordem balanceada, réplicas, relógios disjuntos, `VmHWM` + PSS, paridade exata, critério de parada; para NPU, controle todo-CPU, prova de despacho vs fallback fora da medida e custo de instrumentação fora da medida).
12. Plano de ação recomendado (sequência CPU primeiro/NPU depois ou em paralelo, portões go/no-go, o que **não** fazer).

---

## 9. Diretrizes para este relatório

* Use os arquivos reais, prompts/relatórios/pareceres, hashes, tamanhos, versões, métricas e mensagens de erro acima. Preserve nomes e caminhos.
* Não invente métricas, tempos, picos, ganhos NPU ou kernels. Se a informação não existe (ex.: custo puro de argmax no OnePlus, `run` puro do projetor, kernel ARM64, primeiro T200 fresco com margem, EPContext AOT do editor, despacho HTP efetivo), declare a lacuna.
* Não resuma o E7 como “otimizações de editor”; avalie criticamente cada trilha CPU e a trilha NPU não executada.
* Não confunda: R57 (composto) ≠ R58/R59 (isolado); `open+prep+run` ≠ ciclo; `VmHWM` de PID ≠ pico por braço; PSS ≠ pico; FP16 na interface ≠ aritmética interna; compilação ≠ execução; 134 ⊂ 202; presença de libs QNN ≠ carregamento/mapeamento; strings `i8mm/KleidiAI/sme` ≠ prova de via rápida.
* Não reescreva selos; correções são aditivas. Não autorize campo, build, ADB, E8/E9 ou reabertura; apenas proponha condições verificáveis para cada uma, com gate NPU explícito (sem JIT, um segmento AOT primeiro, controle cortado todo em CPU, forma fora de capacidade inelegível, roteamento explícito sem fallback silencioso).
