# R03 — Parecer Técnico do Especialista

**Data:** 2026-11-23  
**Rodada avaliada:** R03 (`Prévia Revisável Adaptativa C2 — Seams Puros e Pipeline`)  
**Relatório de entrada:** `docs/especialista/microfones/relatorios/R03_RELATORIO.md`  
**Plano mestre:** `docs/especialista/microfones/planos/PLANO_MESTRE_MICROFONE_VERMELHO.md`

---

## 1. Veredito

**APROVADA — liberado avanço para a Rodada 4 (`R04`).**

Todas as quatro frentes previstas para a `R03` foram entregues de forma limpa, modular e 100% APK-only, com cobertura de testes JVM específica (18 novos testes, total de **1.771 testes, 0 falhas**), todos os 6 gates do projeto/harness verdes e zero alterações em código nativo/C++ ou no WIP alheio da árvore.

A única pendência segue sendo puramente ambiental (execução da matriz on-device no PJA110 `100.114.88.45:5555`, que aguarda re-provisionamento autorizado de nativos/modelos), já programada para a **R05** unificada (`B0` vs `C1` vs `C2` vs `C2-700`).

---

## 2. Avaliação por frente

### Frente A — Perfis `C2`/`C2_700` e seam puro `LivePreviewPolicy.kt`: **APROVADA**
- `LiveStrategyProfiles.kt` passou a expor `B0` (`15 s / 3 s`), `C1` (`8 s / 1 s`), `C2` (`9 s / 1 s`, prévia ligada, promovido a `DEFAULT_LIVE_STRATEGY`) e `C2_700` (`9 s / 700 ms`, célula de sensibilidade), com `previewEnabled()` e suporte completo em `WhisperLabSeams` (`strategy=b0|c1|c2|c2_700`) sem recompilação.
- `LivePreviewPolicy.kt` implementou integralmente a política adaptativa acordada: EMAs (`alpha = 0,35`), intervalo `clamp(max(2000, 2.5 × emaPreviewMs), 2000, 6000)`, disjuntor com histerese (`queue ≥ 1`, `emaDefinitiveRtf > 0,80`, `emaPreviewMs > 2.500 ms`; retomada com `queue == 0` e `emaDefinitiveRtf < 0,65`), guarda de proximidade do teto (`remainingToMaxMs ≤ 1.500 ms`), exigência de fala nova (`≥ 1.000 ms`, ou `≥ 800 ms` com micro-pausa de `300..500 ms`), e `LivePreviewTextStabilizer` com recorte temporal (`endMs ≤ contextMs`), fallback por sufixo e LocalAgreement-2 leve.
- KDoc completo e registro atualizado em `MODULE-MAP.md` (validado por `check-module-map.ps1 -Quiet`).

### Frente B — Snapshot read-only e slot *latest-only* fora do spool: **APROVADA**
- `LiveVadSegmenter.kt` expôs `LiveOpenSpeechSnapshot` + `openSpeechSnapshot()`/`isInSpeech()` em modo estritamente *read-only*, provado por teste comparativo (`R03VadSnapshotTest`) sem alterar `buf`, `pos`, `frameCursor`, `nextWindowFloor`, `inSpeech` nem `stats()`.
- `LivePcmPipeline.kt` implementou a prévia fora do spool com prioridade estrita da fila definitiva, preempção dedicada (`previewPreempted`) disparada em `storeWindowCoreLocked`, `requestStop()` e `cancel()`, execução fora do `lock` (sem bloquear `feed()`), espera cooperativa `wait(250 ms)` sem busy-wait e contabilidade PCM (`isBalanced() == true`) intacta.
- **Vacina R02 respeitada:** `LiveTranscriptionCoordinator` recebeu `PreviewConfig` como objeto explícito (e `PreviewRunner` como interface), sem adicionar lambdas opcionais no final de assinaturas existentes.

### Frente C — Integração nos dois motores, publicação e telemetria: **APROVADA**
- **`Whisper.cpp`:** `transcribeLivePreviewCpp` usa `beamSize = 1, bestOf = 1, wordTimestamps = false` apenas nas prévias (mantendo intactos os parâmetros do usuário nos chunks definitivos), nunca chama `cancelTranscriptionOwned`, checa preempção antes e depois do JNI e limpa o WAV temporário no `finally`.
- **`Onnx RT`:** reutiliza o mesmo `decode` preparado (sem recarregar nem trocar hardware), combina `isPreempted() || deveCancelarChunkOrt(...)`, suprime `onPartialText` via `livePreviewRunning` durante a prévia para evitar colisão no slot transitório, e não contamina o disjuntor HTP em preempção (`zerarFalhasPermitido` recusa cancelamento).
- **Isolamento de estado e métricas:** a prévia nunca entra no `LiveTextCommitter`, nunca reescreve `COMMITTED`, e seu `wallMs` não entra em `liveDecodeWallMsTotal`, `liveDecodeWindowsCount` nem `LiveChunkTally`. Os eventos `clock_preview_start/end`, `live_preview_skipped` e `SOURCE_LIVE_PREVIEW` foram integrados e o `analyze_live_metrics.py` foi estendido preservando 100% de retrocompatibilidade com os JSONLs da R02.

### Frente D — Testes JVM e gates: **APROVADA**
- **18 novos testes JVM** (`R03PreviewPolicyTest`, `R03VadSnapshotTest`, `R03PipelinePreviewTest`, `R03AnalyzeMetricsTest`) cobrindo cadência/EMA, histerese, guardas, LocalAgreement-2, invariante read-only do snapshot, balanço PCM, preempção, worker lento (`RTF > 1`) e script de métricas.
- **Gates 100% verdes:** `:app:testDebugUnitTest` (**1.771 testes, 0 falhas, 0 erros, 3 skips**), `:app:lintDebug` (`-Xmx3g`), `:app:assembleDebug`, `-PwhisperLab=true :app:assembleDebug`, `validate-agent-harness.tests.ps1 -Quiet` e `check-module-map.ps1 -Quiet`.

---

## 3. Pontos de atenção carregados para a R04 e R05

1. **Unificação da camada visual na R04:** hoje `publishLiveTextNow`, `publishOrtPartialNow` e `publishLivePreviewNow` em `WhisperActivity.kt` ainda fazem `liveTranscriptText.setText(...)` + `setSelection(length)` sobre o texto inteiro sem distinção visual entre `COMMITTED` e `REVIEWABLE + DRAFT`. A `R04` deve resolver isso de uma vez, usando uma separação atômica `committed` × `reviewable` no `LiveTextCommitter` + `SpannableStringBuilder` + `editable.replace` apenas no sufixo + coalescência para parciais/prévias + preservação de scroll manual.
2. **Primeira janela curta em `C2`:** o comportamento observado na R03 (guarda `NEAR_MAX_SEGMENT` na 1ª janela de 2 s deixando o 1º texto sair direto pelo definitivo curto) é exatamente o desejado — não alterar.
3. **Churn real na R05:** o churn calculado no JSONL atual é uma estimativa por `|Δ chars|/5`. Na `R05`, cruzar o `fulltext`/export com a transcrição de referência PT-BR para WER real e churn exato por palavras.

---

## 4. Próximo passo

Liberada a **Rodada 4 (`R04`)**: `docs/especialista/microfones/prompts/R04_PROMPT_UI_CONFIRMADO_REVISAVEL.md`.
