# R02 — Relatório da Rodada 2 (Alternativa Simples `C1` + Streaming Intra-Decode ORT + Benchmark `B0` vs `C1`)

**Data:** 2026-11-23
**Prompt:** `docs/especialista/microfones/prompts/R02_PROMPT_C1_STREAMING_ORT_E_BENCHMARK.md`
**Plano mestre:** `docs/especialista/microfones/planos/PLANO_MESTRE_MICROFONE_VERMELHO.md`
**Parecer R01:** `docs/especialista/microfones/pareceres/R01_PARECER_ESPECIALISTA.md`

## 1. Resumo executivo

| Frente | Status | Observação |
|---|---|---|
| A — VAD `C1` + seleção `B0`/`C1` + higiene R01 | **concluída** | `C1` promovido a `DEFAULT_LIVE_STRATEGY`; `B0` preservado; override `strategy=b0\|c1` no lab sem recompilar; KDoc do `LiveStopRequestTest` atualizado |
| B — Streaming intra-decode ORT + publicação segura | **concluída** | `onPartialText` em gerador/transcritor/produtor/`prepareLive`; parcial exibida como cauda transitória, nunca no committer, zerada ao concluir o chunk |
| C — Instrumentação + `analyze_live_metrics.py` | **concluída** | `live_ui_publish` (`t_mono_ms`, `source`, `text_len`, `covered_audio_ms`, `queue_size`, `is_partial`) + `live_stop_finalize`; script validado em JSONL sintético |
| D — Testes JVM, gates, fixtures, benchmark on-device | **parcial (bloqueio de ambiente)** | 5 arquivos de teste novos (21 casos) verdes; fixtures PT-BR gerados; gates em execução (ver §3); **matriz on-device NÃO executada** — PJA110 sem modelos/nativos (wipe R01), sem autorização para baixar GBs |

## 2. Mudanças implementadas

**Novos arquivos de produção (com KDoc + `MODULE-MAP.md`):**
- `app/src/main/java/br/gov/sp/pcsp/launcher/LiveStrategyProfiles.kt` — perfis `B0` (`15 s`/`3 s`) e `C1` (`8 s`/`1 s`, 1ª janela `2 s`/`600 ms` nos dois) + `named()`/`profileName()`.
- `app/src/main/java/br/gov/sp/pcsp/launcher/LiveTransientPartial.kt` — `merge()`/`stripPrefixOverlap()` (overlap de até 8 palavras + fallback de 24 chars), sem reescrever confirmado.

**Alterados (produção):**
- `WhisperActivity.kt` — `DEFAULT_LIVE_STRATEGY = LiveStrategyProfiles.C1` (KDoc R02); campos `liveOrtPartialText`/`liveOrtPartialGen`/`liveCoveredAudioMs`; `publishLiveTextNow` emite também `live_ui_publish`; novos `emitLiveUiPublish`, `publishOrtPartialNow`, `clearOrtPartialAndPublishOfficial`; `ortDecoder` com callback de parcial (fence por geração, post na UI); `deliver` atualiza cobertura, zera parcial e republica oficial em Success/Failed/Cancelled/NoSpeech; `terminal` zera parcial antes do oficial; `completeLiveMicStop` registra `live_stop_finalize`.
- `WhisperOrtGeneration.kt` — `generate(..., onPartialText: ((String)->Unit)? = null)`; throttle ~200 ms via `clock`, só com mudança e texto não vazio; nunca emite sob `isCancelled`; exceção do callback e falha de decode não corrompem o final; `null` = zero custo no hot loop. KDoc com aviso de trailing-lambda.
- `WhisperOrtTranscriber.kt` — `transcribe`/`temporal`/`textual` repassam `onPartialText` ao gerador (mesmo aviso de trailing-lambda).
- `WhisperOrtTranscriptionProducer.kt` — `Request.onPartialText` repassado ao transcritor.
- `WhisperOrtRoute.kt` — `prepareLive(app, selection, onPartialText = null)` repassado ao `Request`.
- `LiveTextPublication.kt` — `SOURCE_ORT_PARTIAL = "ort_partial"`.
- `src/whisperlab/.../WhisperLabSeams.kt` — `liveStrategySpec()` aceita `strategy=b0|c1` (perfis nomeados, sem recompilar) além de `fixed|vad` + ms avulsos.
- `MODULE-MAP.md` — 2 linhas novas (`LiveStrategyProfiles`, `LiveTransientPartial`); `check-module-map.ps1 -Quiet` exit 0.

**Higiene R01:** KDoc do `LiveStopRequestTest` reescrito para o contrato pós-R01 (Parar = dreno; Cancelar = `LiveStopRequest`).

**Compatibilidade (achado da rodada):** adicionar um parâmetro lambda opcional por último quebra trailing-lambda silenciosamente em Kotlin (`generate(b,m){true}` ligaria em `onPartialText` e seria descartado, virando `MAX_TOKENS` em vez de `CANCELLED`). Vacina: KDoc de aviso + 3 call sites de teste corrigidos para `isCancelled = { ... }` nomeado (`WhisperOrtGenerationTest`, `WhisperOrtGenerationContractTest`, `WhisperOrtTranscriberTest`). Produção usava forma posicional/nomeada e não quebrou.

**WIP alheio:** árvore já continha modificações não commitadas fora do escopo (ex.: `SttOutputStorage`, `WhisperOrtHtpRota`, `WhisperOrtPrompt`, `WhisperOrtWav`, `activity_whisper.xml`, testes androidTest, `docs/granite/**`). Nada disso foi tocado; nenhum commit/push feito.

## 3. Resultados dos testes e gates

Comandos (saídas integrais em `docs/especialista/microfones/evidencias/R02/`):

- `.\gradlew.bat :app:testDebugUnitTest` → `gates-test.log`, `TEST_EXIT=0` — **1.753 testes, 0 falhas, 0 erros, 3 skips** (contagem via `count_tests.py` sobre `app/build/test-results/testDebugUnitTest/*.xml`)
- `.\gradlew.bat '-Dorg.gradle.jvmargs=-Xmx3g' :app:lintDebug` → `gates-lint.log`, `LINT_EXIT=0` (heap de 3 g; sem isso o daemon morre com GC thrashing)
- `.\gradlew.bat :app:assembleDebug` → `gates-assemble.log`, `ASSEMBLE_EXIT=0`
- `& .\scripts\tests\validate-agent-harness.tests.ps1 -Quiet` → `gates-harness.log`, `HARNESS_EXIT=0`
- `powershell -File scripts/check-module-map.ps1 -Quiet` → `gates-modmap.log`, `MODMAP_EXIT=0`
- `.\gradlew.bat -PwhisperLab=true :app:assembleDebug` → `gates-assemble-lab.log`, `LAB_ASSEMBLE_EXIT=0` (flavor de laboratório compila com a seleção `b0|c1`)

Testes novos (21 casos, todos verdes no filtro `R02*`):
- `R02OrtPartialTest` (5) — throttle, filtro de timestamp/especial, silêncio sob cancel, `null` sem mudança, exceção do callback não corrompe.
- `R02VadC1Test` (4) — fecha em 1.000 ms, não fecha além da 1ª janela em 400 ms, teto de 8 s respeita `lastQuietEnd`, valores do perfil.
- `R02TransientPartialTest` (6) — merge sem duplicar fronteira, vazios, strip, nunca reescreve confirmado, limpar republica oficial.
- `R02LiveProfilesTest` (4) — valores `B0`/`C1`, `named()`/`profileName()`.
- `R02AnalyzeMetricsTest` (2) — JSONL sintético com `first_visible`/`Δ_ui`/`lag`/`queue`/`stop_finalize`; presença do script e das chaves obrigatórias.

Total da suíte: 1.753 testes (1.732 da R01 + 21 novos), 3 skips herdados.

## 4. Fixtures PT-BR e script de métricas

**Fixtures (fora do git, `C:\Temp\sig-live-fixtures\`):** TTS offline `Microsoft Maria Desktop` pt-BR (`gen_tts.ps1`) + montagem `assemble_fixtures.py` (ffmpeg → PCM 16 kHz mono). Manifesto: `evidencias/R02/fixtures_manifest.md`.

| Fixture | Duração |
|---|---:|
| `c1_fala_continua_75s.wav` (corrida, sem pausas inseridas) | 75,0 s |
| `c2_pausas_curtas_60s.wav` (pausas 400/700/1.000/1.500 ms) | 60,0 s |
| `c3_ruido_ambiente_60s.wav` (SNR ~12 dB + 2× 5 s só ruído) | 60,0 s |
| `c4_parada_meio_frase.wav` (3× frase, paradas ~1,5/4,5/7,5 s do 2º bloco) | 28,0 s |

Refs exatas em `refs_c*.txt` (mesmo diretório, fora do git). Nunca commitar WAV.

**Script:** `evidencias/R02/analyze_live_metrics.py` (stdlib apenas) — `first_visible_ms`, Δ_ui (p50/p95/max), lag (p50/p95/final/slope), queue (p95/max/`indexHighWatermark`), `stop_finalize_ms`, frase final, WER/CER (`--ref` + `--hip`). Validado em `syn_b0/syn_c1.jsonl` → `syn_*_metrics.json` (C1 sintético: TTFT 1.200 ms vs 2.500 ms, Δ_ui p95 2.600 vs 7.500, lag 300 vs ~2.000 — prova do cálculo, não do aparelho).

## 5. Benchmark `B0` vs `C1` no PJA110

**Não executado — ambiente bloqueado.** Detalhes e comandos prontos em
`docs/especialista/microfones/benchmarks/R02_BENCHMARK_B0_VS_C1.md`:
- PJA110 online (`100.114.88.45:5555`), pacote de produto `1.519 (82)`, mas `run-as` mostra só `cache`/`code_cache` — sem `files/`/`no_backup/` (modelos + nativos ausentes após wipe R01); `/sdcard/SIG/Whisper` = 523 K.
- Flavor `whisperlab` não instalado; matriz usa `-PwhisperLab=true` (nunca desinstala o produto).
- Pronto para disparo após re-provisionamento: build do lab, push dos fixtures, células Motor×Hardware×Modelo×`strategy=b0|c1`, coleta JSONL + `analyze_live_metrics.py`.
- Coluna ORT×NPU marcada como "não provisionada" (sem fallback silencioso).

## 6. Riscos, desvios e achados para o especialista (antes da R03)

1. **Trailing-lambda silencioso (vacina acima):** qualquer novo parâmetro lambda opcional por último re-liga trailing lambdas existentes. Revisar futuros `onX` com este padrão e exigir `isCancelled =` nomeado em testes.
2. **`LiveVadSegmenter` com `C1`:** verificado em JVM (1.000 ms fecha, 400 ms não fecha além do `firstCut`, teto 8 s usa `lastQuietEnd`, contabilidade fecha). `minQuietFrames` (300 ms) segue como fronteira preferida de corte forçado — adequado para 1.000 ms.
3. **Parcial ORT sem índice de chunk:** o `onPartialText` do `prepareLive` é compartilhado entre chunks do mesmo job (`windowIndex=-1` no evento). Suficiente para TTFT/Δ_ui; se a R03 precisar de alinhamento parcial↔chunk, carregar o índice no callback.
4. **`covered_audio_ms`:** `max(uniqueEndSample/16)` por job; pausas/gates não avançam cobertura (correto — é posição de áudio, não parede). O `lag` fica negativo se o relógio de parede e a cobertura divergirem (fonte injetada acelerada); o script reporta o valor cru.
5. **Incremental CPP vs parcial ORT:** o overlay `incremental` do CPP continua existindo (candidata 2 da R8); a R02 adiciona o equivalente ORT. Ambos atualizam `liveLastPublishedText` — o commit seguinte publica por diferença e funciona, mas a R04 (destaque confirmado×revisável) deve tratar as duas fontes juntas.
6. **Gates:** `lintDebug` exige heap de 3 g (`-Dorg.gradle.jvmargs="-Xmx3g ..."`); sem isso o daemon morre com GC thrashing (vacina conhecida, aplicada nos comandos acima).
