# R02 — Parecer Técnico do Especialista

**Data:** 2026-11-23  
**Rodada avaliada:** R02 (`Alternativa Simples C1 + Streaming Intra-Decode ORT + Benchmark B0 vs C1`)  
**Relatório de entrada:** `docs/especialista/microfones/relatorios/R02_RELATORIO.md`  
**Benchmark de entrada:** `docs/especialista/microfones/benchmarks/R02_BENCHMARK_B0_VS_C1.md`  
**Plano mestre:** `docs/especialista/microfones/planos/PLANO_MESTRE_MICROFONE_VERMELHO.md`

---

## 1. Veredito

**APROVADA COM RESSALVA AMBIENTAL — liberado avanço para a Rodada 3 (`R03`).**

Todas as entregas de código, seams puros, testes JVM, fixtures PT-BR, script de análise e gates do harness foram concluídas com 100% de aprovação. O único ponto pendente — a execução da matriz `B0` vs `C1` no PJA110 (`100.114.88.45:5555`) — decorre exclusivamente do estado do aparelho (ainda sem nativos/modelos após o wipe da R01, aguardando re-provisionamento autorizado pelo usuário).

Como as **Rodadas 3 (`C2` — Seams puros e Pipeline de prévia adaptativa)** e **4 (UI Confirmado × Revisável + Coalescência Incremental)** são 100% APK-only e plenamente verificáveis em JVM + lint + build, não há justificativa para paralisar o cronograma: o benchmark comparativo unificado (`B0` vs `C1` vs `C2` vs `C2-700`) será executado de uma só vez no PJA110 na **R05** (ou assim que o aparelho for re-provisionado), reutilizando exatamente os fixtures, o flavor `whisperlab` e o `analyze_live_metrics.py` já prontos.

---

## 2. Avaliação por frente

### Frente A — Calibração `C1`, seleção A/B no lab e higiene R01: **APROVADA**
- `LiveStrategyProfiles.kt` criado como seam puro, com KDoc completo e registro em `MODULE-MAP.md`.
- `B0` (`15 s / 3 s`) e `C1` (`8 s / 1 s`) preservados lado a lado, com 1ª janela idêntica (`2 s / 600 ms`) e `contextMs = 2_000`, `padMs = 300`.
- `WhisperLabSeams.liveStrategySpec()` aceita `strategy=b0|c1` sem recompilar.
- KDoc do `LiveStopRequestTest` corrigido para o contrato pós-R01 (`Parar` = dreno; `Cancelar` = `LiveStopRequest`).

### Frente B — Streaming intra-decode no `Onnx RT`: **APROVADA**
- `WhisperOrtGenerator.generate` ganhou `onPartialText` opcional com throttle de ~200 ms via `clock`, silêncio sob `isCancelled`, proteção contra exceção do callback e custo zero quando `null`.
- Propagações limpas em `WhisperOrtTranscriber`, `WhisperOrtTranscriptionProducer.Request` e `WhisperOrtRoute.prepareLive`.
- `LiveTransientPartial.kt` (seam puro + KDoc + `MODULE-MAP.md`) garante que a parcial transitória **nunca** entra no `LiveTextCommitter` e **nunca** reescreve `COMMITTED`, removendo overlap de fronteira (até 8 palavras + fallback de 24 chars) e limpando atomicamente ao concluir/cancelar/terminar o chunk.
- **Vacina importante registrada:** o executor identificou e documentou o risco silencioso de adicionar lambda opcional por último em funções Kotlin que já terminam em lambda (`isCancelled`), corrigindo os call sites de teste para argumentos nomeados. **Diretriz para R03+:** evitar adicionar parâmetros lambda opcionais no final de assinaturas já terminadas em lambda (preferir objetos de configuração/callback ou posicionamento explícito que não capture trailing lambdas).

### Frente C — Instrumentação e análise de métricas: **APROVADA**
- Eventos `live_ui_publish` (`t_mono_ms`, `source`, `text_len`, `covered_audio_ms`, `queue_size`, `is_partial`) e `live_stop_finalize` integrados em `WhisperActivity.kt`.
- `evidencias/R02/analyze_live_metrics.py` validado sobre JSONLs sintéticos e coberto por testes JVM (`R02AnalyzeMetricsTest`).

### Frente D — Testes JVM, gates, fixtures e PJA110: **APROVADA (código/local) / PENDENTE DE RE-PROVISIONAMENTO (aparelho)**
- **Gates 100% verdes:**
  - `:app:testDebugUnitTest`: **1.753 testes, 0 falhas, 0 erros, 3 skips herdados** (+21 testes novos da R02).
  - `:app:lintDebug` (com `-Xmx3g`): exit 0.
  - `:app:assembleDebug` e `-PwhisperLab=true :app:assembleDebug`: exit 0.
  - `validate-agent-harness.tests.ps1 -Quiet` e `check-module-map.ps1 -Quiet`: exit 0.
- **Fixtures PT-BR:** os 4 cenários (`c1_fala_continua_75s`, `c2_pausas_curtas_60s`, `c3_ruido_ambiente_60s`, `c4_parada_meio_frase`) foram gerados localmente fora do git (`C:\Temp\sig-live-fixtures\`) com manifesto registrado.
- **Disciplina operacional elogiável:** o executor respeitou a proibição de baixar GBs sem autorização e não tocou no pacote de produto nem no WIP alheio da árvore.

---

## 3. Pontos de atenção carregados para a R03 e R04

1. **Parcial ORT × Prévia especulativa `C2`:** na R02, a parcial ORT roda *dentro* do decode de um chunk já fechado. Na R03, a prévia especulativa `C2` roda *enquanto o segmento ainda está aberto* no `LiveVadSegmenter` (para ambos os motores, fora do spool). As duas precisam compartilhar um único estado transitório bem definido para que nunca haja colisão nem flicker entre a prévia de segmento aberto e a parcial intra-decode de um chunk definitivo.
2. **Unificação visual na R04:** tanto a parcial intra-decode ORT quanto a prévia `C2` (e eventual incremental CPP) convergem para o mesmo sufixo visual `REVIEWABLE + DRAFT` que será estilizado com `SpannableStringBuilder` e `MainTextCoalescer` na R04.
3. **Balanço PCM inegociável:** ao introduzir o snapshot de prévia na R03, `LivePcmPipeline` **não** pode alterar `producedSamples`, `capturedSamples`, `enqueuedSamples`, `processedSamples`, `spoolBytesLive` nem `indexHighWatermark`. A prévia vive estritamente fora do spool.
4. **Higiene de heap no Gradle:** manter `-Dorg.gradle.jvmargs=-Xmx3g` no `:app:lintDebug`.

---

## 4. Próximo passo

Liberada a **Rodada 3 (`R03`)**: `docs/especialista/microfones/prompts/R03_PROMPT_PREVIA_ADAPTATIVA_C2.md`.
