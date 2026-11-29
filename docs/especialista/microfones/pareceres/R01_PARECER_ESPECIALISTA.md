# Parecer do Especialista — Revisão da Rodada 1 (`R01`)

**Data:** 2026-11-23  
**Documento revisado:** [R01_RELATORIO.md](../relatorios/R01_RELATORIO.md) e [R01_BASELINE_B0.md](../benchmarks/R01_BASELINE_B0.md)  
**Veredito:** **APROVADA COM RESSALVA OPERACIONAL** (fundações de código e gates 100% aprovados; medição on-device de `B0` e prova E2E de parada adiadas para a `R02` por bloqueio de ambiente).

---

## 1. Avaliação técnica do que foi entregue

### Aprovado integralmente
1. **Frente B (Paridade ORT live):**
   - [WhisperOrtLiveSegments.kt](../../../../app/src/main/java/br/gov/sp/pcsp/launcher/WhisperOrtLiveSegments.kt) foi bem isolado como seam puro (sem Android/I/O), com KDoc e registro em `MODULE-MAP.md`.
   - `paraLiveSegmentTime` converte `startSeconds`/`endSeconds` para ms relativos ao chunk (`chunkMs = bytes.size / 32L`, correto para PCM16 mono 16 kHz), descarta brancos/negativos/invertidos, ordena monotonicamente e respeita a folga de `100 ms` do `LiveTextCommitter`.
   - Em [WhisperOrtRoute.kt](../../../../app/src/main/java/br/gov/sp/pcsp/launcher/WhisperOrtRoute.kt), `prepareLive` agora devolve `LiveChunkResult.Success(t.text, segs)`, colocando o ORT no caminho temporal (`KIND_SEG`) com fallback seguro para `KIND_EST` quando a lista vier vazia.
   - Em [WhisperActivity.kt](../../../../app/src/main/java/br/gov/sp/pcsp/launcher/WhisperActivity.kt), o ramo ORT live ganhou paridade de reparo deferido (fora do lock do pipeline), portão `zero-digital` com `kind="gate"`, `clock_worker_start`, `live_first_speech`, `first_window_ready`, contadores (`liveDecodeWallMsTotal`, `liveDecodeWindowsCount`) e `live_window`.
2. **Frente C (Separação `Parar` vs `Cancelar`):**
   - `stopLiveMicTranscription()` agora chama `liveMicPipeline?.requestStop()` (acionando `LiveVadSegmenter.flush()` → `kind="tail"` → dreno → `committer.finalize()` → `SOURCE_TERMINAL`), mantendo `LIVE_MIC_STOP_TIMEOUT_MS` e `evaluateLiveMicStop()` sem nunca anunciar "finalizada" com worker vivo.
   - `cancelTranscription()` preserva `LiveStopRequest` (`pipeline.cancel()` + `committer.cancel()` + `SOURCE_CANCEL_DROP`), mantendo as garantias R13/F2-fix.
   - `WhisperOrtLiveSegments.deveCancelarChunkOrt(...)` corrige exatamente o bug apontado no diagnóstico: permite drenar o chunk em voo e a cauda no ORT durante parada normal, abortando apenas em cancelamento explícito, troca de sessão ou ausência de dono.
3. **Qualidade e gates:**
   - 7 testes JVM novos (`WhisperOrtLiveSegmentsTest` + `R01StopVsCancelTest`); suíte total **1.732 testes, 0 falhas**.
   - `lintDebug`, `assembleDebug`, `validate-agent-harness.tests.ps1 -Quiet` e `check-module-map.ps1 -Quiet` todos com exit 0.
   - WIP alheio na árvore preservado intacto e nenhum commit/push feito.

### Bloqueios / pendências honestamente reportados (e ações corretivas)
1. **Perda dos dados do app no PJA110 (`100.114.88.45:5555`):**
   - **Causa raiz:** executar `connectedDebugAndroidTest` contra o pacote `br.gov.sp.pcsp.launcher` desinstalou o pacote e apagou ~2,4 GB de modelos `ggml`, pacotes ORT e bibliotecas nativas baixadas.
   - **Vacina operacional a partir da R02:** **proibido** executar `connectedDebugAndroidTest` contra `br.gov.sp.pcsp.launcher`. Toda execução determinística de laboratório no aparelho deve usar o flavor isolado **`whisperlab`** (`-PwhisperLab=true`, com `applicationId` próprio) ou mecanismo que não desinstale o pacote de produto.
   - **Provisionamento:** o executor agiu corretamente ao não baixar GBs sem autorização. Antes da matriz on-device da `R02`, o usuário precisa re-provisionar (ou autorizar o re-provisionamento) dos nativos e modelos no PJA110.
2. **Ausência dos 4 fixtures PT-BR rotulados:**
   - Confirmado que não existem fixtures prontos para os 4 cenários (fala contínua ≥ 60 s, pausas curtas 400–1.500 ms, ruído ambiente, parada no meio de frase).
   - **Ação na R02:** gerar/organizar os 4 fixtures PT-BR determinísticos **fora do git** (ex.: diretório local de trabalho + push para o aparelho no teste), versionando apenas o manifesto e as transcrições de referência em `evidencias/R02/`.
3. **Coluna ORT × NPU ausente no PJA110:**
   - Como não há pacotes NPU por modelo no dispositivo, a matriz de `R02` focará em **`Whisper.cpp` (CPU / Vulkan)** e **`Onnx RT` (CPU)**, mantendo a coluna **`Onnx RT` (NPU)** registrada como pendente de provisionamento NPU (sem fallback silencioso para CPU disfarçado de NPU).
4. **Dívida menor de documentação:**
   - Atualizar o KDoc de `LiveStopRequestTest` na `R02` para refletir a separação pós-R01 (`Parar` normal = dreno; `Cancelar` explícito = `LiveStopRequest`).

---

## 2. Decisão para a próxima rodada (`R02`)

Liberada a **`R02` — Alternativa Simples (`C1`) + Streaming Intra-Decode ORT + Instrumentação e Benchmark `B0` vs `C1`**.

Prompt formal salvo em: [R02_PROMPT_C1_STREAMING_ORT_E_BENCHMARK.md](../prompts/R02_PROMPT_C1_STREAMING_ORT_E_BENCHMARK.md).
