# R01 — Relatório final (Baseline `B0` + Fundações: paridade ORT live e parada sem perda)

Data: 2026-11-23. Executor: rodada R01 do plano
`docs/especialista/microfones/planos/PLANO_MESTRE_MICROFONE_VERMELHO.md`.
Prompt: `docs/especialista/microfones/prompts/R01_PROMPT_BASELINE_E_FUNDACOES.md`.
**Nenhum commit/push foi feito** (proibido nesta rodada sem autorização).
A árvore contém WIP alheio pré-existente (R134/R135 NPU + outros); nada dele foi alterado —
ver §6.

## 1. Resumo executivo

| Frente | Status | Resultado |
|---|---|---|
| A — PJA110 + Baseline `B0` | **Parcial** | Aparelho acessível (`100.114.88.45:5555`, PJA110/SM8550); inventário completo (4 ggml + 4 pacotes ORT CPU; NPU por modelo ausente); estratégia default confirmada no código (`2 s/600 ms` → `15 s/3 s`, `ctx=2 s`, `pad=300 ms`). **Matriz com fala real NÃO executada** (§5: build de produto não tem injeção determinística; fixtures dos 4 cenários em PT-BR não existem). Tabela `B0` honesta em `benchmarks/R01_BASELINE_B0.md`. |
| B — Paridade ORT live | **Concluída** | `prepareLive` repassa `LiveSegmentTime` (`KIND_SEG`); telemetria (`clock_worker_start`, `live_window`, contadores, `live_first_speech`) e reparo deferido agora existem no ramo ORT. |
| C — `Parar` vs `Cancelar` | **Concluída** | `stopLiveMicTranscription` drena (`requestStop` → `flush tail` → `finalize` → `SOURCE_TERMINAL`); `LiveStopRequest` preservado só para cancelamento explícito; condição ORT corrigida (`deveCancelarChunkOrt`). |
| D — Testes, gates, verificação | **Parcial** | 7 testes JVM novos, suíte completa **1732 testes, 0 falhas**; `testDebugUnitTest`, `lintDebug`, `assembleDebug`, `validate-agent-harness` e `check-module-map` **verdes**. Verificação on-device do stop mid-frase **bloqueada** (§5). |

## 2. Inventário do PJA110 e resumo da Baseline `B0`

Detalhe completo: [`benchmarks/R01_BASELINE_B0.md`](./../benchmarks/R01_BASELINE_B0.md).

- `adb connect 100.114.88.45:5555` → `device`; `getprop ro.product.model` → `PJA110`;
  app pré-instalado `versionCode=82`/`versionName=1.519`.
- `whisper.cpp`: `ggml-tiny/base/small/large-v3-turbo.bin` (4/4) em
  `.../files/whisper_models/`. ORT CPU: `tiny` (ativo), `base`, `small`, `large-v3-turbo`
  (4/4) em `files/ort-model/versions/`. Nenhum pacote NPU/float por modelo no aparelho.
- `B0` (pré-R01, por leitura de código): ORT sem timestamps (`KIND_EST` sempre), sem
  telemetria/contadores e sem reparo no live; stop normal **cancelava** o pipeline e
  **descartava a cauda** (perda de até ~15 s ao parar no meio da frase).
- Fixtures: só `app/src/androidTest/assets/probe.wav` (sem rótulo de cenário/idioma) e
  wavs avulsos sem referência no aparelho (`d01.wav`, `c.wav`, …). Nenhum fixture dos 4
  cenários em PT-BR existe — pré-requisito da matriz R02.

## 3. Mudanças implementadas

Arquivos criados:
- `app/src/main/java/br/gov/sp/pcsp/launcher/WhisperOrtLiveSegments.kt` — seam puro:
  `paraLiveSegmentTime(transcript, chunkMs)` (conversão + sanitização monotônica/limite+100ms;
  vazio = `KIND_EST`) e `deveCancelarChunkOrt(...)` (condição do worker ORT testável em JVM).
  KDoc presente; entrada adicionada em `MODULE-MAP.md` (1 linha, após `WhisperOrtSegments.kt`).
- `app/src/test/java/.../WhisperOrtLiveSegmentsTest.kt` (4 testes) e
  `app/src/test/java/.../R01StopVsCancelTest.kt` (3 testes: dreno do stop, aborto do cancel,
  condição ORT).

Arquivos alterados (só trechos R01; WIP alheio intocado):
- `WhisperOrtRoute.kt` (`prepareLive`): `Success(t.text)` → `Success(t.text, segs)` com
  `chunkMs = bytes.size/32` e `WhisperOrtLiveSegments.paraLiveSegmentTime`.
- `WhisperActivity.kt`, ramo ORT do `processChunk`: reparo deferido antes do decode (fora
  do lock, como no CPP) + `clock_worker_start`/`live_window` (inclui `kind=gate`) +
  `liveDecodeWallMsTotal`/`liveDecodeWindowsCount`/`liveFirstSpeechMs` + lambda de
  cancelamento via `deveCancelarChunkOrt` (stop normal drena; cancel/sessão/sem-dono aborta).
- `WhisperActivity.kt`, `stopLiveMicTranscription`: removido `liveStopRequest?.request(...)`;
  agora `liveMicPipeline?.requestStop()` (dreno). `LIVE_MIC_STOP_TIMEOUT_MS` (30 s) e o estado
  honesto de espera em `evaluateLiveMicStop` já existiam e foram mantidos (sem "finalizada"
  com worker vivo). `cancelTranscription` (único chamador restante de `LiveStopRequest`)
  inalterado — garantias R13/F2-fix preservadas.
- `MODULE-MAP.md`: +1 linha (`WhisperOrtLiveSegments.kt`).
- Docs: `benchmarks/R01_BASELINE_B0.md` (novo), `evidencias/R01/` (logs abaixo), este relatório.

Verificação `MODULE-MAP.md`: `scripts/check-module-map.ps1 -Quiet` → exit 0.

## 4. Resultados dos testes e gates

Comandos (cwd `D:\Projetos\SIG`), todos com saída integral em `evidencias/R01/`:

| Gate | Comando | Exit | Resultado |
|---|---|---|---|
| Unit | `.\gradlew.bat :app:testDebugUnitTest` | 0 | **BUILD SUCCESSFUL (8m34s); 1732 testes, 0 falhas, 0 erros, 3 skipped** (XMLs em `app/build/test-results/`). 7 novos R01 (4 `WhisperOrtLiveSegmentsTest` + 3 `R01StopVsCancelTest`). |
| Lint | `.\gradlew.bat :app:lintDebug` | 0 | **BUILD SUCCESSFUL (2m39s)**. (Nota: passar `-Dorg.gradle.jvmargs=...` na linha quebra o parse no `gradlew.bat`/pwsh; o `gradle.properties` já fixa `-Xmx4g`, então o lint roda sem flags.) |
| Assemble | `.\gradlew.bat :app:assembleDebug` | 0 | **BUILD SUCCESSFUL (16s)** → `app-debug.apk` (11.069.210 bytes), instalado no PJA110 (`Success`). |
| Harness | `& .\scripts\tests\validate-agent-harness.tests.ps1 -Quiet` | 0 | silencioso (conforme). |
| MAP | `powershell -File scripts/check-module-map.ps1 -Quiet` | 0 | consistente. |

## 5. Verificação pós-R01 no PJA110 — BLOQUEADA (com evidência)

Tentativa: `connectedDebugAndroidTest` do `WhisperOrtLiveMicTest` (PCM injetado, ORT tiny,
stop fecha a fonte) via `-Pandroid.testInstrumentationRunnerArguments.class=...`
(a forma `--tests` é rejeitada pelo AGP — ver log). Resultado: **FAILED em 1m56s** —
`Esperava texto durante a captura; status=Falha em trecho ao vivo: abertura de sessão
recusada: factory: NoClassDefFoundError: ai.onnxruntime.OrtEnvironment`
(log integral: `evidencias/R01/device-ort-live-mic.log`).

Causa raiz (ambiente, não a mudança R01 — meu diff não toca abertura de sessão, nativos
nem empacotamento; o APK contém refs ORT nos dex, mas **0 entradas `lib/`**):
o `app-debug.apk` não empacota `.so` por desenho, e o runtime ORT nativo + modelos
sumiram do aparelho porque **a execução do teste instrumentado desinstalou o pacote
`br.gov.sp.pcsp.launcher` com todos os seus dados** (constatado via `pm list packages`;
reinstalado em seguida com `adb install`, `Success`). Com isso perderam-se:
`files/ort-model/` (4 pacotes), o runtime nativo baixado e `.../files/whisper_models/`
(4 ggml, ~2,4 GB). Sem runtime, a fábrica ORT falha no `static init` (`UnsatisfiedLinkError`
→ `NoClassDefFoundError` subsequente) antes de qualquer código R01.

Estado deixado: debug R01 **instalado, porém sem dados** (sem modelos/nativos).
**Nada foi baixado de volta** (downloads de GB sem aprovação do usuário).
Pré-requisitos da verificação E2E (sugestão R02): re-provisionar pelo fluxo do próprio
app (pacote nativo + 4 ggml + pacotes ORT), gerar os 4 fixtures PT-BR rotulados, e então
rodar a matriz `B0` vs R01 + `WhisperOrtLiveMicTest` (ORT) e variante CPP, medindo
`stop_finalize_ms`, `KIND_SEG` no ORT e `SOURCE_TERMINAL` com `isBalanced() == true`.
A instrumentação necessária para essas métricas no ramo ORT **é justamente a entregue
nesta rodada**. Cancelamento explícito abortando rápido segue coberto por
`LiveStopRequestTest` (JVM, inalterado) + `R01StopVsCancelTest`.

## 6. Riscos, desvios e achados para o especialista (antes da R02)

1. **WIP alheio na árvore** (não tocado, sem commit): `M` em `WhisperActivity.kt`,
   `WhisperOrtRoute.kt`, `WhisperOrtPrompt.kt`, `WhisperOrtWav.kt`, `WhisperOrtHtpRota.kt`,
   `SttOutputStorage.kt`, testes e `activity_whisper.xml`, além de `??` (R135/NPU, granite,
   e o próprio `WhisperOrtLiveMicTest` em androidTest, usado aqui só para leitura/execução).
   A R01 foi desenvolvida **sobre** esse WIP (o `prepareLive` referenciado no prompt já
   existia como não-commitado). Qualquer `git stash pop`/rebase descuidado mistura os
   trabalhos — recomendo backup+hash (regra do repo) antes de mover a árvore.
2. **Perda de dados no PJA110** (§5): re-provisionar modelos/nativos antes de qualquer
   rodada de benchmark; considerar backup `adb` do `files/` antes de instrumentados.
3. **`connectedDebugAndroidTest` desinstala o app sob teste neste ambiente** (observado);
   matrizes de device devem prever reinstalação + re-provisionamento a cada ciclo.
4. **NPU indisponível para a matriz**: sem pacotes float/W8A16 por modelo no aparelho, a
   coluna ORT×NPU cai para CPU por desenho — decidir se a R02 provisiona NPU ou declara
   a coluna fora de escopo.
5. **Divergência de doc conhecida**: `LiveStopRequestTest` ainda documenta no KDoc o
   contrato antigo ("stop = pedido de cancelamento"); o código que ele testa (cancel
   explícito) continua válido, mas o KDoc merece adendo R01 na R02.
6. **Risco de regressão baixo**: gates verdes (1732/0), mudança cirúrgica (2 pontos de
   produção + 1 seam novo), sem toque em C++/nativo/`NativeDependencyManager`/release.
