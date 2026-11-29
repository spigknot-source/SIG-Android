# Parecer Técnico do Especialista — Revisão da Rodada 4 (`R04`)

**Data:** 2026-11-23  
**Avaliador:** Especialista em reconhecimento de fala local e transcrição incremental (Whisper)  
**Relatório avaliado:** `docs/especialista/microfones/relatorios/R04_RELATORIO.md`  
**Prompt de referência:** `docs/especialista/microfones/prompts/R04_PROMPT_UI_CONFIRMADO_REVISAVEL.md`  
**Plano mestre:** `docs/especialista/microfones/planos/PLANO_MESTRE_MICROFONE_VERMELHO.md`

---

## Veredito: **APROVADA**

Todas as 4 frentes planejadas para a `R04` (100% APK-only) foram entregues com aderência integral ao contrato de UI, arquitetura limpa de seam puro e 100% dos gates verdes. A pilha completa de código das Fases 1 e 2 (`R01`–`R04`) está pronta para a validação empírica comparativa no PJA110 na **`R05`**.

---

## 1. Avaliação por frente

| Frente | Avaliação | Evidência verificada |
|---|---|---|
| **A — `displayParts()` + `LiveTranscriptRenderer.kt`** | **Aprovada** | `LiveTextCommitter.displayParts()` atômico sob `synchronized(lock)` preservando exatamente a ordem de `displayText()`, ignorando `STATE_HELD` e garantindo `reviewable == ""` após `finalize()`/`cancel()`. `LiveTranscriptRenderer.kt` sem `android.*`, com KDoc acima da 1ª declaração e registrado em `MODULE-MAP.md`. `compose()`, `computePatch()` (`NoOp`/`ReplaceSuffix`/`FullReplace`) e `shouldAutoScroll()` implementados conforme especificado. |
| **B — Coalescência na main (`LiveTranscriptCoalescer`)** | **Aprovada** | Intervalo de `180 ms`, *last-wins* para rajadas transitórias (`SOURCE_ORT_PARTIAL`, `SOURCE_LIVE_PREVIEW`), emissão imediata na primeira publicação (`lastPublishAt == null`, preservando TTFT), `flushNow()` imediato para eventos definitivos (`COMMIT`, `REPAIR`, `TERMINAL`, `CANCEL_DROP`) e fence de geração/teardown (`reset()`/`cancelPending()`). Relógio e agendador injetáveis testados em JVM. |
| **C — Integração em `WhisperActivity.kt`** | **Aprovada** | Três rotas (`publishLiveTextNow`, `publishOrtPartialNow`, `publishLivePreviewNow`) unificadas via `applyLivePatch(...)`. `COMMITTED` em `#FFB8F7FF` normal (sem spans extras) e `REVIEWABLE + TRANSIENT` em `#88B8F7FF` + itálico (`SPAN_EXCLUSIVE_EXCLUSIVE`). `ReplaceSuffix` limpa spans antigos só em `[start, length)` e chama `editable.replace(start, length, styled)`, sem tocar `[0, liveLastCommittedEndOffset)`. Auto-scroll verificado antes da mutação (`computeLiveShouldAutoScroll()`), sem `setSelection` forçado quando o usuário rolou para cima ou está tocando. Cópia e compartilhamento em texto puro (`text.toString().trim()`). Guardas explícitas garantem `hasRevisable == false` em `TERMINAL`/`CANCEL_DROP`. |
| **D — Testes JVM e gates** | **Aprovada** | **22 testes novos** em `R04TranscriptUiTest.kt` (todos verdes); suíte total em **1.793 testes, 0 falhas, 0 erros, 3 skips** (`1.771` da R03 + `22` novos). Todos os 6 gates (`testDebugUnitTest`, `lintDebug -Xmx3g`, `assembleDebug`, `-PwhisperLab=true :app:assembleDebug`, `validate-agent-harness.tests.ps1 -Quiet`, `check-module-map.ps1 -Quiet`) com exit 0. Zero alteração nativa/C++ e WIP alheio preservado. |

---

## 2. Verificação de pontos críticos de engenharia

1. **Invariante de promoção sem mudança de texto (`finalize()`):** verificado diretamente em `LiveTranscriptRenderer.computePatch` e `WhisperActivity.applyLivePatch`. Quando `finalize()` promove `REVIEWABLE` para `COMMITTED` mantendo `fullText` idêntico, `currentCommittedEnd != next.committedEndOffset` impede `NoOp`, dispara `ReplaceSuffix(start = currentCommittedEnd, ...)`, remove os spans antigos do sufixo e recoloca o texto sem spans — deixando a tela final 100% em `#FFB8F7FF` normal sem reescrever o prefixo já confirmado.
2. **Vacina R02 (trailing-lambda):** respeitada integralmente (nenhuma assinatura existente alterada com lambda opcional no fim).
3. **Observação sobre `pasteTranscript` e incremental do lab:** ambos os comportamentos documentados na §6 do relatório são aceitáveis e bem delimitados; na `R05` faremos a verificação visual real de `Editable.replace` com `SpannableStringBuilder`, rolagem manual e cópia limpa diretamente no PJA110.

---

## 3. Decisão e direcionamento para a Rodada 5 (`R05`)

Com toda a base de código (`B0`, `C1`, `C2`, `C2_700`, paridade ORT, dreno no stop, streaming intra-decode ORT, prévia revisável adaptativa e UI confirmado × revisável) concluída e coberta por **1.793 testes JVM**, a **`R05`** foca exclusivamente na **validação empírica comparativa no PJA110 (`100.114.88.45:5555`)**:

1. **Pré-checagem do aparelho (somente leitura)** + uso estrito do flavor isolado `whisperlab` (`-PwhisperLab=true`, **nunca** `connectedDebugAndroidTest` contra `br.gov.sp.pcsp.launcher`).
2. **Matriz comparativa `B0` vs `C1` vs `C2` vs `C2_700`** separada por **Motor × Hardware × Modelo** nos 4 cenários PT-BR determinísticos (`C:\Temp\sig-live-fixtures\`).
3. **Verificação visual/UI E2E** (cores/itálico confirmado × revisável, preservação de scroll manual, cópia limpa, terminal sem spans) e **corrida de estabilidade térmica (3–5 min)**.
4. **Avaliação objetiva contra os SLOs e critérios de rejeição** do Plano Mestre §2, para embasar o parecer final go/no-go (e decidir se a `R06` será otimização nativa `audio_ctx` no `Whisper.cpp` ou fechamento limpo do plano).

**Próximo passo:** executar o prompt `docs/especialista/microfones/prompts/R05_PROMPT_BENCHMARK_COMPLETO_PJA110.md`.
