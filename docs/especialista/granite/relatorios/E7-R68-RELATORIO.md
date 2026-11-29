# Granite E7 R68 — build limpo e isolado do candidato P1 (com `libgranite_lab_heap.so` + telemetria da cauda)

**26/11/2026 · F10 · tentativa `E7-R68-20261126` · status: concluída para revisão
(só PC, zero ADB, sem instalação, sem execução no aparelho, sem pedido de janela).**
Ordem: [PROMPT-GRANITE-E7-R68-20261126.md](../prompts/PROMPT-GRANITE-E7-R68-20261126.md) ·
Base: [parecer R67](../pareceres/PARECER-E7-R67-20261126.md) e
[plano E7 §4](../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L52-L76).
Preservados pacotes selados R43–R67, controle `e6r23/12` (`f4bc3435…`), F01, Whisper e SIG de produção.
`GraniteEncoderTuning.kt` não alterado (hash `33cc31c9…bcd0`). Nenhum snapshot selado editado.

## 0. Tabela de decisão

| Pergunta da rodada | Resposta | Base |
|---|---|---|
| Árvore limpa e isolada a partir do controle `E6-R23`, sem resíduos CPU-2F/R62? | **sim** — cópia `E6-R23-resultados-20261121/lab/` (só leitura) → `E7-R68-resultados-20261126/lab-isolado/`; `externalNativeBuild` + `cpp/` intactos; zero `GraniteCpu2f*`/`GraniteE7R62Diag` | [diff](../evidencias/E7-R68/E7-R68-DIFF.txt), [logs](../evidencias/E7-R68/E7-R68-LOGS.txt) |
| Delta exclusivo P1 portado, zero mistura? | **sim** — 4 adicionados + 2 alterados, 0 removidos; `NarEngine` H1 via `transcribeFeaturesH1` byte a byte; `Bench` sem `cpu2f` | [diff](../evidencias/E7-R68/E7-R68-DIFF.txt) |
| Telemetria da cauda antecipada corrigida (`chunk_begin`/`timeline`/`frontend`)? | **sim** — antecipação emite os 3 eventos com `chunk = tailChunk.index` antes de `prepararEntradaEditor`; sem duplicar no laço | `GraniteNarEngine.kt` em `lab-isolado/`, [testes](../evidencias/E7-R68/E7-R68-TESTES-JVM.txt) |
| `montarChunks`/`stages_ms` recebem os 7 trechos? | **sim por construção** — `montarChunks`/`estagiosDe` já agregam por `chunk` a partir de `timeline`/`frontend`/`chunk_end`/`stage_ms`; com o fix, a cauda 6 entra nos dois | [testes](../evidencias/E7-R68/E7-R68-TESTES-JVM.txt) (`GraniteTailFirstTelemetryTest`: 7 trechos × 4 eventos 1× cada) |
| Teste JVM novo cobre os 7 trechos? | **sim** — `GraniteTailFirstTelemetryTest`: 4 testes, 0 falhas (canônico 7×4, `pause_*`, negativo R67 rejeitado, sem duplicata) | [testes](../evidencias/E7-R68/E7-R68-TESTES-JVM.txt) |
| Suíte JVM obrigatória verde? | **parcialmente** — P1 26/26 + app 14/14 verdes; core total 247 com 1 falha pré-existente ambiental (ver §4) | [testes](../evidencias/E7-R68/E7-R68-TESTES-JVM.txt) |
| Build local verificável (sem ADB), APK selado por SHA-256 com as 3 `.so`? | **sim** — `:app:assembleDebug` exit 0; `E7-R68-candidato.apk` 11.215.119 B, SHA `f6f3d4b8…afdc251`; 3 `.so` exatas + pin `f1caf544…` | [auditoria](../evidencias/E7-R68/E7-R68-AUDITORIA-SO.txt), [logs](../evidencias/E7-R68/E7-R68-LOGS.txt) |
| Ganho de tempo/memória declarado? | **não** — compilado ≠ testado com dublês ≠ medido no Android; campo exige aprovação do SHA exato + janela exclusiva | §4 |

## 1. Diff limpo vs `E6-R23` (prova de delta exclusivo)

Inventário completo em [E7-R68-DIFF.txt](../evidencias/E7-R68/E7-R68-DIFF.txt) (fontes; `build/`, `.gradle/`, `.kotlin/` excluídos):

- **Adicionados (5):** `granite-core/.../GraniteTailFirstPlan.kt`, `granite-core/.../GraniteTailFirstReceipt.kt` (cópias verbatim da R67), `granite-core/.../GraniteTailFirstPlanTest.kt`, `granite-core/.../GraniteTailFirstTraceTest.kt` (cópias verbatim), `granite-core/.../GraniteTailFirstTelemetryTest.kt` (novo R68, JVM puro sem `org.json`).
- **Alterados (2):** `granite-core/.../GraniteNarEngine.kt` (flag `debugTailFirstAcoustic`, `transcribeFileInner` P1 + fix telemetria, wrapper `transcribeFeatures` + `prepararEntradaEditor`/`executarEditor`, `transcribeFeaturesH1` = H1 do controle renomeado byte a byte), `app/.../GraniteE6R1Bench.kt` (opt-in `tail_first_acoustic`, recibo `tail_first_acoustic`/`ordem_execucao`/`editor_opens_por_wav`/`bucket_previsto_vs_calculado`, helpers `primeiraCaptura`/`contarOpensEditor`; sem `cpu2f`).
- **Removidos (0).** Sem `GraniteCpu2fOrchestrator.kt`, `GraniteCpu2fPlano.kt`, `GraniteE6R1Cpu2fH1.kt`, `GraniteE7R62Diag.kt`, sem `e7r62*`/`Cpu2f` no código (grep vazio), `GraniteEncoderTuning.kt` intacto.

Adaptação documentada vs R67: os guards P1 que citavam `e7r62Timing`/`e7r62Capture` foram removidos porque a base `E6-R23` não tem esses campos (não existem no controle); os guards válidos na base (`rota E2 R13`, `keep_t400_residente`) foram mantidos.

## 2. Correção da telemetria (R67 §2 → R68 §3)

Na antecipação em `transcribeFileInner`, antes de `prepararEntradaEditor(antecipada)`, o motor agora emite com `chunk = tailChunk.index`:

1. `CAPTURE {"stage":"chunk_begin","chunk":6,…}`,
2. `NAR trecho 7/7: … frames=…` + `CAPTURE {"stage":"timeline","chunk":6,…}` (com `pause_*` quando houver pausa),
3. `NAR etapa frontend: …ms` + `CAPTURE {"stage":"stage_ms","chunk":6,"name":"frontend",…}` (medindo `fe.compute(wavTail)` com `elapsedRealtime`).

O laço principal, ao executar `executarEditor(antecipada)`, **não** reemite esses três eventos — só `texts`/`ladosCtc`/`join_evidence`/`onChunk`/`chunk_end` na vez da cauda. `montarChunks` (agrega `timeline`+`frontend`+`interleave`+`chunk_end` por `chunk`) e `estagiosDe` (soma `stage_ms` por nome) passam a ver os 7 trechos sem mudança no `Bench`.

## 3. Resultados reais (PC, zero ADB)

- `GraniteTailFirstPlanTest`: 11 testes, 0 falhas (ver R67 §4, inalterado).
- `GraniteTailFirstTraceTest`: 11 testes, 0 falhas (ver R67 §4, inalterado).
- `GraniteTailFirstTelemetryTest` (novo): 4 testes, 0 falhas — canônico P1 7 trechos × (`chunk_begin`, `timeline`, `stage_ms(frontend)`, `chunk_end`) exatamente 1× cada; `timeline` com `pause_*` só onde há pausa; sequência quebrada R67 (cauda sem `begin`/`timeline`/`frontend`) rejeitada; sem duplicata entre antecipação e laço.
- Full `granite-core:testDebugUnitTest`: **247 testes, 1 falha, 0 erros** — P1 26/26; a falha única é `GraniteE2R13EditorBridgeTest.H0` (`FileNotFoundException: ../../host/capturas-e5/editor-pt_br_1552-embeds.f32`), fixture ausente no repo, teste não tocado pelo P1 (o dev R67 removeu o arquivo; o controle E6-R23 era verde em 21/11 quando a fixture existia).
- `app:testDebugUnitTest`: BUILD SUCCESSFUL, **14 testes, 0 falhas**.
- Comandos e exit codes reais em [logs](../evidencias/E7-R68/E7-R68-LOGS.txt); saída consolidada em [testes JVM](../evidencias/E7-R68/E7-R68-TESTES-JVM.txt).
- APK candidato: `D:/Projetos/granite-lab/build/E7-R68-resultados-20261126/E7-R68-candidato.apk` — `:app:assembleDebug` exit 0 (com `buildCMakeDebug[arm64-v8a]` compilando `heap_purge.c`), **11.215.119 bytes**, **SHA-256 `f6f3d4b880df782dd6461860b83ace066a145ca8c50aa31eaebc0cda4afdc251`**. Sem `adb`, sem instalação, sem execução, sem janela.

## 4. Auditoria física do APK e custódia

Auditoria por script real em [E7-R68-AUDITORIA-SO.txt](../evidencias/E7-R68/E7-R68-AUDITORIA-SO.txt) (exit 0): o APK contém **exatamente 3 `.so`** — `lib/arm64-v8a/libgranite_lab_heap.so` (5.272 B), `lib/arm64-v8a/libonnxruntime.so` (23.990.744 B, SHA pinado `f1caf5448b86fb5ab6584f26c219786dc3c807d20b2bc02667782c2dd3c7a32c` confere), `lib/arm64-v8a/libonnxruntime4j_jni.so` — as 3 do controle `e6r23/12`, sem extras `arm64-v8a`. A R67 tinha só 2 (faltava a heap); a R68 restaura a purga de heap da política A (`PURGE_CLOSE_EDITOR`).

- **Compilado ≠ testado com dublês ≠ medido no Android.** Nenhum ganho de tempo ou memória declarado a partir de JVM. P1 no aparelho exige aprovação explícita deste SHA-256 e janela exclusiva no OnePlus 15; `VmHWM ≤ 2.935.808 KiB` (triagem), teto `3.145.728 KiB`; paridade exata texto/CTC; `editor_opens=1`/WAV; primeiro texto do 40 s reportado como trade-off (+2,5–3,5 s) para decisão.
- Vedados mantidos: JIT HTP, prefixos 4/8 blocos, residência B1, 2 encoders, T400 forçado, KV-cache, mistura de trechos, `PRESERVE`/chunks, W4/W2, Vulkan/MNN, EXTENDED/ALL/8T resgate, fallback silencioso, E8/E9.
- Próximo passo após revisão: aprovar o SHA `f6f3d4b8…` + piloto A×P1 espelhado AB/BA ×2 (P2 micro-kernels + P3 prepack + P8(a) em trilhas PC independentes); repor a fixture `host/capturas-e5` ou arquivar `GraniteE2R13EditorBridgeTest.H0`.

## 5. Evidências

[Diff vs E6-R23](../evidencias/E7-R68/E7-R68-DIFF.txt) ·
[Auditoria `.so` do APK](../evidencias/E7-R68/E7-R68-AUDITORIA-SO.txt) ·
[Testes JVM](../evidencias/E7-R68/E7-R68-TESTES-JVM.txt) ·
[Logs/exit codes](../evidencias/E7-R68/E7-R68-LOGS.txt) ·
[JSON relatório](../evidencias/E7-R68/E7-R68-report.json) ·
[Validação](../evidencias/E7-R68/E7-R68-report-validation.txt) ·
[Log do validador](../evidencias/E7-R68/E7-R68-schema-check.log) ·
[Manifesto](../evidencias/E7-R68/E7-R68-SHA256.txt) ·
Brutos e APK: `D:/Projetos/granite-lab/build/E7-R68-resultados-20261126/`
