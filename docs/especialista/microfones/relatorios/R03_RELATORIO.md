# R03 — Relatório da Rodada 3 (Prévia Revisável Adaptativa `C2` — Seams Puros e Pipeline)

**Data:** 2026-11-23
**Prompt:** `docs/especialista/microfones/prompts/R03_PROMPT_PREVIA_ADAPTATIVA_C2.md`
**Plano mestre:** `docs/especialista/microfones/planos/PLANO_MESTRE_MICROFONE_VERMELHO.md`
**Parecer R02:** `docs/especialista/microfones/pareceres/R02_PARECER_ESPECIALISTA.md`

## 1. Resumo executivo (status por frente)

| Frente | Status | Observação |
|---|---|---|
| A — Perfis `C2`/`C2_700` + seam puro `LivePreviewPolicy` | **concluída** | `C2` promovido a `DEFAULT_LIVE_STRATEGY`; `C2_700` como célula de sensibilidade; `previewEnabled()` em `LiveStrategyProfiles`; `WhisperLabSeams` aceita `strategy=b0\|c1\|c2\|c2_700` + `livePreviewEnabled()`; `LivePreviewPolicy` (EMA, disjuntor com histerese, guardas, `SkipReason`) + `LivePreviewTextStabilizer` (contexto, sufixo, LocalAgreement-2) |
| B — Snapshot read-only + prévia latest-only fora do spool | **concluída** | `LiveOpenSpeechSnapshot` + `openSpeechSnapshot()`/`isInSpeech()` no `LiveWindowPlanner` (implementado no `LiveVadSegmenter`, read-only provado); `LivePcmPipeline.PreviewRequest`/`PreviewRunner`/`PreviewConfig`, `previewPreempted` dedicado, prioridade estrita da fila, execução fora do lock, `wait(250ms)` sem busy-wait, contabilidade intacta; `LiveTranscriptionCoordinator` repassa `PreviewConfig` (objeto explícito, sem lambda opcional) |
| C — Integração nos dois motores + publicação + telemetria | **concluída** | Política por job (só `C2`/`C2_700`; `B0`/`C1` idênticos à R02); `recordDefinitiveChunk` nos dois motores; ORT reusa o decode com `isPreempted() \|\| deveCancelarChunkOrt()` e `onPartialText` suprimido via `livePreviewRunning`; CPP via `transcribeLivePreviewCpp` (`beam=1/bestOf=1/wordTimestamps=false` só na prévia, sem `cancelTranscriptionOwned`, checa preempção antes/depois do JNI, limpa WAV no `finally`); publicação como cauda transitória no mesmo slot da R02 com fence por geração + `openStartSample`; reset + zero da cauda antes do oficial; `wallMs` de prévia fora de `liveDecodeWallMsTotal`/`LiveChunkTally`; eventos `clock_preview_start/end` + `live_preview_skipped` + `SOURCE_LIVE_PREVIEW`; `analyze_live_metrics.py` estendido com retrocompatibilidade R02 |
| D — Testes JVM, gates, script, sem benchmark on-device | **concluída (código/local) / pendente de aparelho** | 18 testes novos R03 verdes; suíte total 1.771 testes, 0 falhas; 6 gates verdes; script validado em JSONL sintético `C2` + retrocompatível com `syn_b0/syn_c1` da R02; matriz `B0` vs `C1` vs `C2` vs `C2-700` no PJA110 **não executada** (aparelho aguarda re-provisionamento autorizado — mesma ressalva ambiental da R02, R05 unificada) |

## 2. Arquivos criados e alterados (KDoc + `MODULE-MAP.md`)

**Novos de produção (KDoc acima da 1ª declaração + linha em `MODULE-MAP.md`):**
- `app/src/main/java/br/gov/sp/pcsp/launcher/LivePreviewPolicy.kt` — `LivePreviewPolicy` (cadência EMA, disjuntor, guardas, `SkipReason`/`Decision`) + `LivePreviewTextStabilizer` (LocalAgreement-2 leve).

**Alterados (produção):**
- `LiveStrategyProfiles.kt` — `C2` (9 s / 1 s, prévia ligada, novo default), `C2_700` (700 ms), `C2_NAME`/`C2_700_NAME`, `named()`/`profileName()` estendidos, `previewEnabled()`.
- `LiveVadSegmenter.kt` — `LiveOpenSpeechSnapshot` (data class pura) + `openSpeechSnapshot()`/`isInSpeech()` no `LiveWindowPlanner` e implementação read-only no `LiveVadSegmenter`.
- `LivePcmPipeline.kt` — `PreviewRequest`/`PreviewRunner`/`PreviewConfig`, `previewConfig`, `previewPreempted` + preempção em `storeWindowCoreLocked`/`requestStop`/`cancel`, `buildPreviewRequestLocked` (até 1 s de contexto real), `workerLoop` com prioridade estrita + `wait(250ms)`, `isPreviewPreempted()`; contabilidade nunca tocada por prévias.
- `LiveTranscriptionCoordinator.kt` — repasse de `preview: PreviewConfig?` (objeto explícito; vacina R02 respeitada — nenhum lambda opcional novo).
- `LiveTextPublication.kt` — `SOURCE_LIVE_PREVIEW = "live_preview"`.
- `WhisperActivity.kt` — `DEFAULT_LIVE_STRATEGY = C2`; campos `livePreviewPolicy/Stabilizer/Gen/OpenStart/Text/Running/OrtDecodeForPreview`; `publishLivePreviewNow` + `clearLiveTransientAndResetPreview`; `livePreviewRunning` suprime `onPartialText` durante prévia ORT; `runLivePreviewOnce`/`ortDecoderForPreview`/`runLivePreviewOrt`/`transcribeLivePreviewCpp`; `recordDefinitiveChunk` nos dois motores; reset/zero da cauda no deliver/terminal/cancel; `wallMs` de prévia fora dos totais definitivos.
- `src/whisperlab/.../WhisperLabSeams.kt` — `liveStrategySpec()` aceita `c2`/`c2_700` (via `named()`), novo `livePreviewEnabled()`.
- `MODULE-MAP.md` — linha nova `LivePreviewPolicy.kt` + atualização das linhas `LiveStrategyProfiles`/`LivePcmPipeline`/`LiveVadSegmenter`/`LiveTranscriptionCoordinator`; `check-module-map.ps1 -Quiet` exit 0.

**Novos de teste (18 casos, sem `MODULE-MAP` por desenho):**
- `R03PreviewPolicyTest.kt` (8) — clamp 2 s..6 s + EMA, histerese (`QUEUE_NON_EMPTY`, `RTF_HIGH`/`PREVIEW_SLOW`, retomada com RTF rápido), `NEAR_MAX_SEGMENT`, `MIN_NEW_SPEECH` + antecipação 800 ms com micro-pausa, `DISABLED`/`NOT_IN_SPEECH`/`COOLDOWN`, recorte por timestamp, fallback por sufixo, LocalAgreement-2 + reset.
- `R03VadSnapshotTest.kt` (3) — `null` fora de fala, recorte fiel (inclui limite `maxAudioSamples` e `remainingToMaxMs`), read-only absoluto (emissões/pendência/silêncio/`stats()` idênticos com/sem snapshots).
- `R03PipelinePreviewTest.kt` (5) — perfis `B0`/`C1`/`C2`/`C2_700` + `previewEnabled`; balanço `isBalanced()` com prévias + `watermark ≤ 2` + `shouldRun` só com fila vazia; preempção (enqueue + `requestStop` setam `isPreviewPreempted`, dreno sem perda); worker lento (`RTF > 1` pausa, fila não cresce por prévias).
- `R03AnalyzeMetricsTest.kt` (2) — JSONL sintético com prévia (`preview_count/preempted/skipped/churn`) + presença das chaves novas e retrocompatibilidade no script R03.

**Evidências (`docs/especialista/microfones/evidencias/R03/`):**
- `analyze_live_metrics.py` (estendido da R02: `live_preview` como parcial, `preview_count/preempted/skipped_by_reason/churn`, retrocompatível), `syn_c2.jsonl` → `syn_c2_metrics.json` (prévia: `preview_count=2`, `skipped={cooldown:1}`, churn 6 chars), `syn_b0_metrics.json`/`syn_c1_metrics.json` (R02: `preview_count=0`, sem crash), `gates-test.log`, `gates-lint.log`, `gates-assemble.log`, `gates-assemble-lab.log`, `gates-harness.log`, `gates-modmap.log`.

## 3. Comandos, exit codes e contagem de testes

Comandos (saídas integrais em `evidencias/R03/`):

- `.\gradlew.bat :app:testDebugUnitTest` → `gates-test.log`, `TEST_EXIT=0` — **1.771 testes, 0 falhas, 0 erros, 3 skips** (via `count_tests.py` sobre `app/build/test-results/testDebugUnitTest/*.xml`; 1.753 da R02 + 18 novos da R03).
- `.\gradlew.bat '-Dorg.gradle.jvmargs=-Xmx3g' :app:lintDebug` → `gates-lint.log`, `LINT_EXIT=0`.
- `.\gradlew.bat :app:assembleDebug` → `gates-assemble.log`, `ASSEMBLE_EXIT=0`.
- `.\gradlew.bat -PwhisperLab=true :app:assembleDebug` → `gates-assemble-lab.log`, `LAB_EXIT=0`.
- `& .\scripts\tests\validate-agent-harness.tests.ps1 -Quiet` → `gates-harness.log`, `HARNESS_EXIT=0`.
- `powershell -File scripts/check-module-map.ps1 -Quiet` → `gates-modmap.log`, `MODMAP_EXIT=0`.
- `python .../R03/analyze_live_metrics.py .../R03/syn_c2.jsonl --out .../syn_c2_metrics.json` → `SCRIPT_EXIT=0` (`preview_count=2`).
- `python .../R03/analyze_live_metrics.py .../R02/syn_b0.jsonl --out .../syn_b0_metrics.json` → `EXIT=0` (`preview_count=0`, retrocompatível); idem `syn_c1`.

Testes novos (18, todos verdes no filtro `R03*` antes da suíte cheia):
- `R03PreviewPolicyTest` (8), `R03VadSnapshotTest` (3), `R03PipelinePreviewTest` (5), `R03AnalyzeMetricsTest` (2).

## 4. Contrato da prévia (política, snapshot, preempção, CPP/ORT)

- **`LivePreviewPolicy`**: EMAs `alpha=0.35`; intervalo `clamp(max(2000, 2.5×emaPreviewMs), 2000, 6000)`; pausa em `queue≥1` / `emaDefinitiveRtf>0.80` / `emaPreviewMs>2500`; retoma em `queue==0` + `emaDefinitiveRtf<0.65` (+ `emaPreviewMs≤2200` ou chunk definitivo rápido/recuperação 10 s); `decide()` exige `inSpeech`, `queue==0`, `!stopping&&!cancelled`; guarda `remainingToMaxMs≤1500` (`NEAR_MAX_SEGMENT`); fala nova `≥1000 ms` (ou `≥800 ms` com `quietRunMs∈300..500`); `SkipReason`: `DISABLED/QUEUE_NON_EMPTY/RTF_HIGH/PREVIEW_SLOW/NEAR_MAX_SEGMENT/MIN_NEW_SPEECH/COOLDOWN/NOT_IN_SPEECH`.
- **`LiveOpenSpeechSnapshot`**: `(openStartSample, snapshotEndSample, lastSpeechEndSample, quietRunMs=quietRun×20, remainingToMaxMs, pcm, pcmStartSample)`; `null` fora de fala; cópia dos últimos `min(pos-coreStart, maxAudioSamples)` (ex.: 8 s) sem tocar em `buf/pos/frameCursor/nextWindowFloor/inSpeech/stats` (prova read-only em `R03VadSnapshotTest`).
- **Preempção**: `AtomicBoolean previewPreempted` dedicado; setado em `storeWindowCoreLocked` (chunk definitivo novo), `requestStop()`, `cancel()`; zerado antes de cada prévia; `isPreempted()` entregue ao runner; execução da prévia fora do `lock` (`feed()` nunca bloqueia); espera sem busy-wait (`wait(250ms)` em fala com prévia, `wait()` caso contrário; `notifyAll` só em chunk novo ou transição `inSpeech:false→true`).
- **Integração CPP**: `transcribeLivePreviewCpp` deriva cópia de `liveSettings` com **`beamSize=1, bestOf=1, wordTimestamps=false`** (definitivos intactos); **nunca** chama `cancelTranscriptionOwned`; checa `isPreempted()` antes do JNI e logo após (descarta se preemptada); limpa o WAV no `finally`.
- **Integração ORT**: reusa o mesmo `decode` preparado (sem recarregar, sem trocar hardware) com `isCancelled = { isPreempted() || deveCancelarChunkOrt(...) }`; `onPartialText` suprimido por `livePreviewRunning` durante a prévia; preempção devolve `Cancelled` e **não** incrementa o disjuntor HTP (`zerarFalhasPermitido` recusa cancelamento — sem `registrarSucesso` nem contagem de falha).
- **Publicação**: `SOURCE_LIVE_PREVIEW`; estabilizador contra `committer.displayText()` (recorte `endMs≤contextMs` + `stripPrefixOverlap` + LocalAgreement-2 no mesmo `openStartSample`); cauda transitória no mesmo slot da R02 com fence por geração + `openStartSample`; nunca no `committer`, nunca reescreve `COMMITTED`; `wallMs` de prévia fora de `liveDecodeWallMsTotal`/`liveDecodeWindowsCount`/`LiveChunkTally`; reset + zero da cauda antes do oficial (deliver/terminal/cancel).

## 5. Nativo e WIP alheio

- **Nenhum arquivo nativo/C++ alterado**: sem `whisper_jni.cpp`/`libsig_whisper.so`, sem `NativeDependencyManager.kt`, sem geração/republicação de ZIPs; sem benchmark on-device (sem `connectedDebugAndroidTest`, sem baixar modelos). Verificação: `git diff --stat` da rodada só toca `*.kt`/`*.md`/`*.py`/`*.log`/`*.jsonl`/`*.json` listados no §2.
- **WIP alheio preservado**: a árvore já continha modificações fora do escopo (ex.: `SttOutputStorage`, `WhisperOrtHtpRota`, `WhisperOrtPrompt`, `WhisperOrtWav`, `activity_whisper.xml`, testes `SttOutputStorage`/`Tokenizer`, `androidTest`, `docs/granite/**`, `docs/especialista/whisper/npu/**`). Nada disso foi tocado; nenhum `git add`/`commit`/`push` foi feito (todos os artefatos R03 estão no working tree como untracked/modified, mesma disciplina da R02).

## 6. Riscos, decisões e pontos para a R04

1. **Vacina trailing-lambda (R02) respeitada**: nenhum lambda opcional novo no fim de assinatura existente; a prévia usa `PreviewConfig` (objeto explícito) e `PreviewRunner` (interface) — `check-module-map` + compilação + testes confirmam.
2. **Colisão parcial ORT × prévia**: suprimimos `onPartialText` durante a prévia ORT e compartilhamos o slot transitório (prévia invalida a parcial anterior; commit/falha/cancel/terminal zeram ambas + resetam o estabilizador). A R04 deve tratar as duas fontes juntas no sufixo `REVIEWABLE+DRAFT` (`SpannableStringBuilder` + `MainTextCoalescer` + `editable.replace` só no sufixo, sem saltar scroll manual).
3. **Primeira janela curta**: o snapshot usa `effectiveMaxSegmentSamples()` (2 s na 1ª janela em `C2`), então `remainingToMaxMs` cai rápido na 1ª janela e a guarda `NEAR_MAX_SEGMENT` espera o definitivo — comportamento desejado (1º texto cedo via definitivo curto, prévias nas janelas longas).
4. **Churn do script é estimativa**: o JSONL do lab não carrega o texto final (só `text_len`), então `preview_churn` é `|Δ chars|/5` por par no mesmo `open_start`; a R05 (matriz completa com referência) deve cruzar com o `fulltext`/export para WER real e churn em palavras.
5. **Sem telemetria de aparelho nesta rodada**: `clock_preview_*`/`live_preview_skipped` só existem no flavor `whisperlab` (no APK normal são no-op); a matriz `B0` vs `C1` vs `C2` vs `C2-700` (fala contínua, pausas curtas, ruído, parada no meio da frase + térmica 3–5 min) fica para a **R05** após re-provisionamento do PJA110 — nada nesta rodada depende de aparelho.

Ao finalizar este relatório, **parar** e aguardar o parecer do especialista e o prompt da `R04` (UI Confirmado × Revisável + Coalescência Incremental).
