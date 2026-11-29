# Rodada 3 (`R03`) — Prévia Revisável Adaptativa (`C2`): Seams Puros, Snapshot fora do Spool e Integração nos Motores

Você é o **executor técnico** da **Rodada 3 (`R03`)** do plano de melhoria da transcrição local ao vivo (microfone vermelho) do SIG Android.

**Documentos de referência obrigatórios:**
- Plano mestre: `D:\Projetos\SIG\docs\especialista\microfones\planos\PLANO_MESTRE_MICROFONE_VERMELHO.md`
- Parecer da R02: `D:\Projetos\SIG\docs\especialista\microfones\pareceres\R02_PARECER_ESPECIALISTA.md`
- Relatório da R02: `D:\Projetos\SIG\docs\especialista\microfones\relatorios\R02_RELATORIO.md`
- Regras do repositório: `D:\Projetos\SIG\AGENTS.md` e `D:\Projetos\SIG\MODULE-MAP.md`

---

## 1. Regras inegociáveis desta rodada

1. **100% APK-only (Kotlin):** não alterar C++/JNI (`whisper_jni.cpp`, `libsig_whisper.so`), não alterar `NativeDependencyManager.kt`, não gerar/republicar ZIPs nativos.
2. **Sem troca silenciosa de motor ou hardware:** nunca fazer fallback de NPU→CPU ou ORT→CPP para cumprir metas de latência.
3. **Sem benchmark on-device nesta rodada:** o PJA110 aguarda re-provisionamento autorizado pelo usuário (a matriz completa `B0` vs `C1` vs `C2` vs `C2-700` rodará na `R05`). **Não** baixar modelos, **não** rodar `connectedDebugAndroidTest` contra `br.gov.sp.pcsp.launcher`.
4. **Não tocar no WIP alheio da árvore** e **não fazer commit/push**.
5. **Vacina contra trailing-lambda silencioso (lição R02):** ao estender funções Kotlin que já terminam em parâmetro lambda, **não** adicionar novo parâmetro lambda opcional no final (usar objeto de configuração/callback ou posicionamento que não quebre chamadas existentes).
6. **Todo arquivo `.kt` novo de produção** exige KDoc acima da primeira declaração e linha correspondente em `MODULE-MAP.md` (validado por `scripts/check-module-map.ps1 -Quiet`).
7. **Organização dos artefatos:** salvar tudo em `D:\Projetos\SIG\docs\especialista\microfones\` nas subpastas corretas:
   - Evidências (logs de teste, lint, build, harness): `docs\especialista\microfones\evidencias\R03\`
   - Relatório final obrigatório: `docs\especialista\microfones\relatorios\R03_RELATORIO.md`
8. **Parar ao final da rodada:** entregue o relatório e aguarde o parecer do especialista e o prompt da `R04`.

---

## 2. Objetivos da Rodada 3 (`R03`)

Implementar a arquitetura completa da abordagem principal **`C2`** no plano de dados/pipeline/motores (deixando o polimento visual `SpannableStringBuilder` + `MainTextCoalescer` + `editable.replace` para a `R04`):

### Frente A — Perfis `C2` / `C2-700` + Seam puro `LivePreviewPolicy.kt`

1. **Estender `LiveStrategyProfiles.kt` e `WhisperLabSeams.kt`:**
   - Manter `B0` (`15 s / 3 s`, `previewEnabled = false`) e `C1` (`8 s / 1 s`, `previewEnabled = false`).
   - Adicionar:
     - **`C2`** (novo padrão de `DEFAULT_LIVE_STRATEGY`): `firstSegmentMs = 2_000`, `firstSilenceCutMs = 600`, `maxSegmentMs = 9_000`, `silenceCutMs = 1_000`, `contextMs = 2_000`, `padMs = 300`, com prévia adaptativa habilitada (`previewEnabled = true`).
     - **`C2_700`** (célula de sensibilidade para a R05): idêntico ao `C2`, exceto `silenceCutMs = 700`, `previewEnabled = true`.
   - Em `WhisperLabSeams.kt`, permitir selecionar `strategy=b0|c1|c2|c2_700` sem recompilar, expondo também se o perfil selecionado habilita prévia especulativa (ex.: `LiveStrategyProfiles.previewEnabled(strategy)` ou `ProfileSpec`).

2. **Criar seam puro `LivePreviewPolicy.kt`** (sem Android, sem I/O; KDoc + `MODULE-MAP.md`):
   - **Cadência adaptativa por EMA:**
     - Mantém `emaPreviewMs` (média móvel exponencial do `wallMs` das prévias, ex.: `alpha = 0.35`) e `emaDefinitiveRtf` (EMA de `wallMs / uniqueAudioMs` dos chunks definitivos, `alpha = 0.35`).
     - Intervalo dinâmico entre prévias:
       $$\Delta_{\text{preview}} = \text{clamp}\big(\max(2000\text{ ms},\; (2{,}5 \times \text{emaPreviewMs})\text{ ms}),\; 2000\text{ ms},\; 6000\text{ ms}\big)$$
   - **Disjuntor com histerese (auto-throttling):**
     - **Pausa** prévias quando `queueSize >= 1` **OU** `emaDefinitiveRtf > 0.80` **OU** `emaPreviewMs > 2_500L`.
     - **Retoma** prévias somente quando `queueSize == 0` **E** `emaDefinitiveRtf < 0.65` (e `emaPreviewMs <= 2_200L` ou após período de recuperação/novo chunk definitivo rápido).
     - Quando uma prévia é pulada, retornar um motivo explícito (`SkipReason`: `DISABLED`, `QUEUE_NON_EMPTY`, `RTF_HIGH`, `PREVIEW_SLOW`, `NEAR_MAX_SEGMENT`, `MIN_NEW_SPEECH`, `COOLDOWN`, `NOT_IN_SPEECH`) para telemetria.
   - **Regras de disparo (`decide(...)`):**
     - Exige `inSpeech == true`, `queueSize == 0`, `!stopping && !cancelled`.
     - **Guarda de proximidade do teto:** se `remainingToMaxSegmentMs <= 1_500L`, pular (`NEAR_MAX_SEGMENT`) — espera fechar o segmento definitivo e decodifica uma vez só.
     - **Fala nova mínima:** exige pelo menos `1_000 ms` de áudio de fala novo desde a última prévia daquele mesmo segmento aberto (`openStartSample`); se houver micro-pausa detectada (`quietRunMs in 300..500`), pode antecipar com `>= 800 ms` de fala nova (desde que respeitado o cooldown/disjuntor).
     - Se não houve fala nova suficiente (silêncio estacionário ou já coberto), pular (`MIN_NEW_SPEECH`).
   - **Reconciliação de prefixo + LocalAgreement-2 leve (`LivePreviewTextStabilizer` no mesmo arquivo ou classe auxiliar pura):**
     - Ao receber `(rawText, segments, contextMs, officialDisplayText, openStartSample)`:
       1. Se `segments` não estiver vazio e `contextMs > 0`, descartar segmentos que terminam inteiramente dentro do contexto (`endMs <= contextMs`).
       2. Aplicar `LiveTransientPartial.stripPrefixOverlap(officialDisplayText, filteredText)` como fallback para remover repetição na fronteira com o texto já publicado pelo `committer`.
       3. **LocalAgreement-2 leve:** dentro do mesmo `openStartSample`, comparar as palavras normalizadas da prévia anterior (`prevWords`) com a atual (`currWords`). Preservar o maior prefixo comum (`stablePrefix`) e anexar a cauda divergente (`volatileTail`), evitando oscilações desnecessárias em palavras já concordantes.
       4. Resetar estado quando `openStartSample` muda ou quando um chunk definitivo é entregue (`reset()`).

---

### Frente B — Snapshot Read-Only fora do Spool (`LiveVadSegmenter` + `LivePcmPipeline` + `LiveTranscriptionCoordinator`)

1. **`LiveWindowPlanner` e `LiveVadSegmenter.kt`:**
   - Definir uma data class pura `LiveOpenSpeechSnapshot`:
     - `openStartSample: Long` (início absoluto do segmento de fala aberto, `coreStart`)
     - `snapshotEndSample: Long` (posição atual `pos`)
     - `lastSpeechEndSample: Long` (`lastSpeechEnd`)
     - `quietRunMs: Long` (duração atual de frames não-fala em andamento, `quietRun * 20L`)
     - `remainingToMaxMs: Long` (quanto falta para atingir `effectiveMaxSegmentSamples()`)
     - `pcm: ByteArray` (cópia read-only dos últimos até `maxAudioSamples` do trecho aberto)
     - `pcmStartSample: Long` (amostra absoluta onde começa `pcm`)
   - Adicionar em `LiveWindowPlanner` com implementação default:
     ```kotlin
     fun openSpeechSnapshot(maxAudioSamples: Int): LiveOpenSpeechSnapshot? = null
     ```
   - Implementar em `LiveVadSegmenter`:
     - Retorna `null` se `!inSpeech || coreStart < 0L || pos <= coreStart`.
     - Faz cópia **estritamente read-only** de `buf` sem modificar `bufBytes`, `bufStart`, `pos`, `frameCursor`, `nextWindowFloor`, `inSpeech` nem qualquer campo de `LivePlanStats`.
     - Limita o recorte aos últimos `min(pos - coreStart, maxAudioSamples)` samples (ex.: até 8 s de fala aberta).

2. **`LivePcmPipeline.kt` e `LiveTranscriptionCoordinator.kt`:**
   - Introduzir suporte opcional a prévia *latest-only* fora do spool (configurável via objeto de opções/handler explícito — **sem** adicionar lambda opcional por último):
     - `PreviewRequest(pcm: ByteArray, openStartSample: Long, pcmStartSample: Long, snapshotEndSample: Long, contextSamples: Int, lastSpeechEndSample: Long, quietRunMs: Long, remainingToMaxMs: Long)`
     - `PreviewRunner`: interface com `runPreview(request: PreviewRequest, isPreempted: () -> Boolean)` e `shouldRunPreview(snapshot: LiveOpenSpeechSnapshot, queueSize: Int): LivePreviewPolicy.Decision` (ou avaliação delegada ao `LivePreviewPolicy` injetado).
   - **Regras obrigatórias do `workerLoop()`:**
     1. **Prioridade estrita para `queue`:** se `queue.isNotEmpty()`, o worker **sempre** consome `queue.removeFirst()` e processa o chunk definitivo. Prévias nunca entram na `queue` e nunca gravam arquivo no spool.
     2. **Contabilidade intacta:** prévias **nunca** alteram `producedSamples`, `capturedSamples`, `enqueuedSamples`, `processedSamples`, `okSamples`, `silenceSamples`, `failedSamples`, `cancelledSamples`, `lostSamples`, `spoolBytesLive`, `spoolBytesPeak` ou `indexHighWatermark`. `counters().isBalanced()` deve continuar sempre `true`.
     3. **Preempção imediata:** manter um `AtomicBoolean` dedicado `previewPreempted` para a prévia em voo. Sempre que:
        - um novo chunk definitivo for enfileirado em `storeWindowCoreLocked`, **OU**
        - `requestStop()` for chamado, **OU**
        - `cancel()` for chamado,
        setar `previewPreempted.set(true)` e chamar `lock.notifyAll()`.
     4. **Execução fora do lock:** montar o `PreviewRequest` (anexando até `1_000 ms` de contexto real de `plannerHistory` imediatamente anterior a `pcmStartSample`) sob `lock`, liberar o `lock`, e executar a prévia fora do `lock`. Assim `feed()` nunca bloqueia por causa da prévia.
     5. **Espera sem busy-wait:** quando `queue.isEmpty() && !stopping && !cancelled && !workerShouldExit`:
        - se prévia estiver habilitada e o planejador estiver em fala (`inSpeech`), usar `lock.wait(250L)` (ou o menor tempo até o próximo disparo elegível, limitado a 250 ms) para reavaliar a cadência;
        - se prévia estiver desabilitada ou não estiver em fala, usar `lock.wait()` normalmente (acordado por `feed()` quando novos bytes chegam ou quando um chunk é enfileirado).
        - Atenção: quando `feed()` recebe novos bytes e `previewEnabled` está ativo e o planejador entrou em `inSpeech`, acordar o worker (`lock.notifyAll()`) somente se o worker estiver dormindo esperando fala (evitar tempestade de `notifyAll` a cada 128 ms se não necessário, ou acordar na transição `inSpeech: false -> true`).

---

### Frente C — Integração nos dois motores (`Whisper.cpp` e `Onnx RT`) em `WhisperActivity.kt`

1. **Perfil e política por job:**
   - Em `startLiveMicTranscription`, instanciar `LivePreviewPolicy` somente quando o perfil selecionado tiver `previewEnabled == true` (em `B0` e `C1`, prévia fica totalmente desligada — comportamento idêntico à R02).
   - Alimentar `policy.recordDefinitiveChunk(uniqueAudioMs, wallMs)` ao fim de cada chunk definitivo (em ambos os motores: `Whisper.cpp` e `Onnx RT`).

2. **Execução da prévia no `Onnx RT`:**
   - Invoca o mesmo `decode` já preparado (sem recarregar modelo e sem trocar de hardware), passando `isCancelled = { isPreempted() || deveCancelarChunkOrt(...) }`.
   - **Nota sobre ORT streaming intra-decode:** durante uma prévia ORT, o callback `onPartialText` não precisa ser disparado (ou deve respeitar a mesma fence de geração/preempção); o foco da prévia ORT é entregar o resultado ao final da janela curta com preempção instantânea por token se um chunk definitivo chegar.
   - Confirmar que preempção de prévia via `isPreempted()` devolve `Cancelled` e **não** incrementa o contador de falhas do disjuntor HTP (`zerarFalhasPermitido`).

3. **Execução da prévia no `Whisper.cpp`:**
   - Criar helper dedicado `transcribeLivePreviewCpp(...)` que deriva uma cópia de `liveSettings` com **`beamSize = 1`, `bestOf = 1`, `wordTimestamps = false`** (mantendo intactos `liveSettings` dos chunks definitivos!).
   - **NÃO** chamar `cancelTranscriptionOwned` da sessão para preemptar uma prévia CPP (evita corrida de consumo de cancel no chunk definitivo seguinte). Verificar `isPreempted()` antes de chamar o JNI e logo após o retorno; se preemptada, descartar o resultado sem publicar.
   - Limpar o arquivo WAV temporário da prévia no `finally`.

4. **Publicação segura e sem colisão:**
   - Adicionar `LiveTextPublication.SOURCE_LIVE_PREVIEW = "live_preview"`.
   - Ao receber texto de prévia não preemptada:
     - Passar pelo `LivePreviewTextStabilizer` contra `committer.displayText()`.
     - Publicar como cauda transitória (reaproveitando o mesmo slot transitório da R02, com fence por `sessionGeneration` e por `openStartSample`/sequência).
     - **Nunca** inserir prévia no `LiveTextCommitter` e **nunca** reescrever `COMMITTED`.
   - Ao entregar chunk definitivo em `deliver` (ou em `terminal` / `cancel`):
     - Resetar o `LivePreviewTextStabilizer` e zerar a cauda transitória atomicamente antes de publicar o texto oficial do `committer`.
   - Não somar `wallMs` de prévia em `liveDecodeWallMsTotal`, `liveDecodeWindowsCount` nem `LiveChunkTally` (manter estatísticas definitivas puras).

5. **Telemetria (lab) e evolução do script de métricas:**
   - Emitir eventos no lab:
     - `clock_preview_start` (`open_start`, `audio_ms`, `context_ms`, `t_start_mono`)
     - `clock_preview_end` (`open_start`, `audio_ms`, `wall_ms`, `preempted`, `text_len`, `ema_preview_ms`, `next_interval_ms`)
     - `live_preview_skipped` (`reason`, `queue_size`, `ema_rtf`, `ema_preview_ms`)
   - Atualizar/criar `docs\especialista\microfones\evidencias\R03\analyze_live_metrics.py` (mantendo retrocompatibilidade total com JSONLs da R02) para também reportar `preview_count`, `preview_preempted`, `preview_skipped_by_reason` e estimativa de `preview_churn` (palavras alteradas entre prévias consecutivas no mesmo segmento).

---

### Frente D — Testes JVM e Gates completos

1. **Criar suíte de testes unitários da R03 (`R03*Test.kt`):**
   - `R03PreviewPolicyTest.kt`:
     - Cadência adaptativa (`clamp` 2 s..6 s) e atualização de EMA.
     - Disjuntor com histerese (`queue >= 1`, `RTF > 0.80`, `emaPreviewMs > 2500` pausam; `RTF < 0.65` + `queue == 0` retoma).
     - Guarda `remainingToMaxMs <= 1500` (`NEAR_MAX_SEGMENT`) e `MIN_NEW_SPEECH` (silêncio estacionário não re-dispara).
     - Recorte de contexto por timestamp (`endMs <= contextMs`), fallback por sufixo, e estabilidade LocalAgreement-2 entre prévias sucessivas + reset no commit.
   - `R03VadSnapshotTest.kt`:
     - `openSpeechSnapshot` retorna `null` fora de fala e devolve recorte fiel durante fala.
     - Prova de **read-only absoluto**: chamar `openSpeechSnapshot` repetidamente durante `accept()` produz exatamente os mesmos `PlannedWindow`s, `pendingSamples`, `skippedSilenceSamples` e `LivePlanStats` de uma execução sem snapshots.
   - `R03PipelinePreviewTest.kt`:
     - Balanço PCM: `counters().isBalanced() == true`, `spoolBytesLive == 0`, `processedSamples` e `indexHighWatermark` não inflados por prévias.
     - Prioridade estrita: com item na `queue`, prévia nunca roda.
     - Preempção: entrada de chunk definitivo ou `requestStop()` seta `isPreempted() == true` imediatamente e drena a cauda definitiva sem perda.
     - Worker lento (`RTF > 1`): disjuntor suspende prévias automaticamente e a fila não cresce por causa de prévias.
     - `LiveStrategyProfiles`: cobertura de `B0`, `C1`, `C2`, `C2_700` e `previewEnabled`.

2. **Executar todos os gates obrigatórios** (gravando logs em `docs\especialista\microfones\evidencias\R03\`):
   - `.\gradlew.bat :app:testDebugUnitTest`
   - `.\gradlew.bat '-Dorg.gradle.jvmargs=-Xmx3g' :app:lintDebug`
   - `.\gradlew.bat :app:assembleDebug`
   - `.\gradlew.bat -PwhisperLab=true :app:assembleDebug`
   - `& .\scripts\tests\validate-agent-harness.tests.ps1 -Quiet`
   - `powershell -File scripts/check-module-map.ps1 -Quiet`

---

## 3. Entregável obrigatório ao final da R03

Produzir `D:\Projetos\SIG\docs\especialista\microfones\relatorios\R03_RELATORIO.md` contendo:
1. Resumo executivo (status por frente).
2. Lista de arquivos criados e alterados (com confirmação de KDoc e `MODULE-MAP.md`).
3. Comandos executados, exit codes e contagem total de testes JVM (anteriores + novos da R03).
4. Resumo do contrato de `LivePreviewPolicy`, `LiveOpenSpeechSnapshot`, preempção e integração CPP/ORT (confirmando que `Whisper.cpp` usa `beam=1/best_of=1/wordTimestamps=false` só na prévia e que `Onnx RT` não contamina o disjuntor HTP ao preemptar).
5. Confirmação explícita de que nenhum arquivo nativo/C++ foi alterado e que o WIP alheio foi preservado.
6. Riscos, decisões tomadas e pontos de atenção para a **R04 (UI Confirmado × Revisável + Coalescência Incremental)**.

Ao finalizar o relatório, **pare** e aguarde o parecer do especialista e o prompt da `R04`.
