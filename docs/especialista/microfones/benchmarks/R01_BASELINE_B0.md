# Baseline `B0` — código pré-R01 no PJA110 (medida + inventário)

Data: 2026-11-23. Aparelho: **PJA110** (`100.114.88.45:5555`, `adb` OK, `get-state=device`).
App instalado (debug R01): `app-debug.apk` (11.069.210 bytes, build pós-R01 para o gate;
o comportamento `B0` abaixo é o do código **antes** das mudanças R01, registrado por leitura
de código + estado do aparelho — ver §5 sobre o que NÃO foi medido com fala real).

## 1. Inventário do PJA110

- Modelo: `PJA110` (OnePlus, SM8550). `dumpsys` pós-instalação: `versionCode=82`, `versionName=1.519`
  (lido antes da instalação do debug; o APK debug instalado mantém o mesmo `versionCode`).
- `whisper.cpp` (dir externo `.../files/whisper_models/`): `ggml-tiny.bin`, `ggml-base.bin`,
  `ggml-small.bin`, `ggml-large-v3-turbo.bin` — **4/4 presentes**.
- `Onnx RT` CPU (`files/ort-model/versions/`, `active=a76c7fc77498b3f2` = tiny):
  `whisper-tiny` (a76c…), `whisper-base` (f05b…), `whisper-small` (c760…),
  `whisper-large-v3-turbo` (773d…) — **4/4 presentes**. Pacote NPU/float por modelo
  **não encontrado** no aparelho (`files/` não lista `whisper-npu-float/*` nem HTP por modelo);
  rota NPU cai para CPU por desenho quando o pacote do modelo não está verificado.
- Estratégia live default (`WhisperActivity.DEFAULT_LIVE_STRATEGY`, inalterada na R01):
  `VadSegment(contextMs=2000, padMs=300, silenceCutMs=3000, maxSegmentMs=15000,
  firstSegmentMs=2000, firstSilenceCutMs=600)` — 1ª janela `2 s/600 ms`, demais `15 s/3 s`,
  `ctx=2 s`, `pad=300 ms`. Spool cap default 256 MB (`DEFAULT_LIVE_SPOOL_MAX_BYTES`).
- Teto de stop: `LIVE_MIC_STOP_TIMEOUT_MS=30_000 ms`, poll 500 ms; dreno do reader
  com `liveMicDrainTimeoutMs` (ver `stopAndAwait`).

## 2. Comportamento `B0` (pré-R01) — o que a R01 muda

| # | Ponto | `B0` (antes) | Pós-R01 |
|---|---|---|---|
| 1 | Timestamps no ORT live | `WhisperOrtRoute.prepareLive` devolvia `LiveChunkResult.Success(t.text)` **sem** `segments` → committer sempre no caminho estimado (`KIND_EST`) no ORT | repassa `retrieval.segments` → `LiveSegmentTime` (`WhisperOrtLiveSegments`, monotônico/sanitizado) → `KIND_SEG` quando válido |
| 2 | Telemetria ORT live | ramo ORT não emitia `clock_worker_start`/`live_window`, não atualizava `liveDecodeWallMsTotal`/`liveDecodeWindowsCount`/`liveFirstSpeechMs` | paridade com o CPP (inclui `kind=gate` no portão zero-digital) |
| 3 | Reparo deferido ORT | passe de reparo só rodava no CPP (`transcribeLiveChunk`) e no terminal; ORT não reparava entre chunks | reparo deferido antes de cada decode ORT + no terminal (fora do lock do pipeline) |
| 4 | `stopLiveMicTranscription` | chamava `liveStopRequest?.request()` = `pipeline.cancel()` + cancel nativo (CPP) → **cauda pendente descartada, até ~15 s perdidos ao parar no meio da frase**; lambda do ORT (`!liveMicActive || ...`) abortava o chunk em voo no dreno | `pipeline.requestStop()` → `flush()` emite cauda `kind="tail"` + dreno + `finalize()` + `SOURCE_TERMINAL`; condição ORT via `deveCancelarChunkOrt` (drena no stop normal, aborta no cancel/troca de sessão) |
| 5 | Cancelamento explícito | `cancelTranscription` → `LiveStopRequest` → `cancel` + `SOURCE_CANCEL_DROP` (correto) | **inalterado** (R13/F2-fix preservado) |

## 3. Tabela `B0` por Motor × Hardware × Modelo × Cenário

Cenários-alvo: fala contínua (≥ 60 s sem pausas ≥ 3 s) · pausas curtas (~400–1.500 ms) ·
ruído ambiente · parada no meio da frase. Métricas-alvo: `first_visible_ms` (TTFT),
`Δ_ui` (p50/p95/max), `lag`, `indexHighWatermark`/`spoolBytesPeak`, WER/CER ou
observação de cortes, `stop_finalize_ms`, perda/preservação da última frase.

**Status honesto: a matriz completa com fala real NÃO foi executada nesta rodada.**
Motivo: o APK normal (produto) tem `WhisperLabSeams.isLab() == false` (inerte) — não há
injeção determinística de PCM no build de produto; a matriz determinística exige o flavor
`whisperlab` (`-PwhisperLab=true`, `applicationId` próprio) ou sessão manual de microfone
no aparelho remoto, nenhum dos dois executado na R01. Os fixtures existentes foram
inventariados (§4) e a instrumentação necessária (`clock_worker_start`, `live_window`,
`live_commit`, `live_first_speech`, `live_terminal_tipado`, contadores do pipeline)
**passa a existir também no ramo ORT a partir desta rodada**, o que destrava a medição
da matriz na R02.

| Motor × HW × Modelo | Cenário | first_visible_ms | Δ_ui p50/p95/max | lag / fila | qualidade | stop_finalize_ms | última frase |
|---|---|---|---|---|---|---|---|
| CPP × CPU × tiny/base/small/v3Turbo | fala contínua | não medido (R02) | não medido (R02) | não medido (R02) | n/a | n/a (stop c/ perda em `B0` por construção, §2-4) | **perdida se no tail** (`B0`) |
| CPP × Vulkan × tiny/base/small/v3Turbo | idem | não medido (R02) | não medido | não medido | n/a | n/a | **perdida se no tail** (`B0`) |
| ORT × CPU × tiny/base/small/turbo | idem | não medido (R02) | não medido | não medido | n/a (+ `KIND_EST` em `B0`) | n/a | **perdida se no tail** (`B0`) |
| ORT × NPU × tiny/base/small/turbo | idem | n/a — pacote NPU por modelo ausente no aparelho (cai p/ CPU) | — | — | — | — | — |
| pausas curtas / ruído / parada mid-frase (todos) | — | não medido (R02) | — | — | — | — | `B0`: parada mid-frase descarta a cauda (ver §2-4) |

Expectativa qualitativa `B0` (por construção do código, não medição): em fala contínua sem
pausas ≥ 3 s, a tela congela por até `15 s + fila + inferência` após a 1ª janela; `lag`
deriva; `indexHighWatermark ≥ 1` sob RTF > 1.

## 4. Fixtures existentes (inventário exato)

- `app/src/androidTest/assets/probe.wav` — fixture do teste instrumentado
  `WhisperOrtLiveMicTest` (ORT tiny, PCM injetado, stop fecha a fonte). **Não é PT-BR
  rotulado por cenário.**
- No aparelho (`run-as .../files/`): `d01.wav` (548.972 B), `d01.mp3`, `c.wav`, `t.wav`,
  `a17-cwav-30016.wav`, `dreno-falso.mp3` — **sem rótulo de cenário** (contínua/pausas/
  ruído/parada) e sem transcrição de referência; nenhum cobre nominalmente os 4 cenários
  em PT-BR.
- Nenhum fixture `≥ 60 s de fala contínua`, `pausas 400–1.500 ms`, `ruído ambiente` ou
  `parada mid-frase` foi localizado no repo ou no aparelho. **A R02 precisa gerar/
  rotular esses 4 fixtures (PT-BR) antes da matriz.**

## 5. Evidências salvas em `evidencias/R01/`

- `gates-test.log` — `:app:testDebugUnitTest` (BUILD SUCCESSFUL).
- `gates-lint.log` — `:app:lintDebug` (BUILD SUCCESSFUL).
- `gates-assemble.log` — `:app:assembleDebug` (BUILD SUCCESSFUL).
- `gates-harness.log` — `validate-agent-harness.tests.ps1 -Quiet` (exit 0, sem saída).
- `device-ort-live-mic.log` — `connectedDebugAndroidTest` do `WhisperOrtLiveMicTest`
  (ver relatório; primeira tentativa com `--tests` é rejeitada pelo AGP, rerun com
  `-Pandroid.testInstrumentationRunnerArguments.class=...`).
- `baseline_b0/` — reservado para JSONL/logs redigidos da matriz (vazio na R01 pelos
  motivos do §3; a instrumentação ORT desta rodada garante os eventos na R02).
