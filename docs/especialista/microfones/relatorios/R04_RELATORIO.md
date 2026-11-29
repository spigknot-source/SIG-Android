# R04 — Relatório da Rodada 4 (UI Confirmado × Revisável + Coalescência Incremental)

**Data:** 2026-11-23
**Prompt:** `docs/especialista/microfones/prompts/R04_PROMPT_UI_CONFIRMADO_REVISAVEL.md`
**Plano mestre:** `docs/especialista/microfones/planos/PLANO_MESTRE_MICROFONE_VERMELHO.md`
**Parecer R03:** `docs/especialista/microfones/pareceres/R03_PARECER_ESPECIALISTA.md`

## 1. Resumo executivo (status por frente)

| Frente | Status | Observação |
|---|---|---|
| A — Separação `committed` × `reviewable` + seam puro `LiveTranscriptRenderer.kt` | **concluída** | `displayParts()` atômico no `LiveTextCommitter`; `compose()`/`computePatch()`/`shouldAutoScroll()` + `LiveRenderedTranscript`/`LiveEditPatch` sem `android.*`, sem marcadores |
| B — Coalescência na main com bypass definitivo | **concluída** | `LiveTranscriptCoalescer` (180 ms, last-wins, `flushNow` imediato, fence `reset()`/`cancelPending()`), mesmo padrão `MainTextCoalescer` (relógio/agendador injetáveis) |
| C — Integração `WhisperActivity` (spans + incremental + scroll + cópia limpa) | **concluída** | Três rotas unificadas via renderizador; `COMMITTED` normal `#FFB8F7FF`, `REVIEWABLE+TRANSIENT` `#88B8F7FF` itálico; `editable.replace` só no sufixo; auto-scroll só no rodapé; cópia/compartilha texto puro |
| D — Testes JVM, gates, sem benchmark on-device | **concluída (código/local) / pendente de aparelho** | 22 testes novos R04 verdes; suíte total 1.793 testes, 0 falhas; 6 gates verdes; matriz `B0` vs `C1` vs `C2` vs `C2-700` no PJA110 **não executada** (mesma ressalva ambiental R02/R03, fica para a R05) |

## 2. Arquivos criados e alterados (KDoc + `MODULE-MAP.md`)

**Novo de produção (KDoc acima da 1ª declaração + linha em `MODULE-MAP.md`):**
- `app/src/main/java/br/gov/sp/pcsp/launcher/LiveTranscriptRenderer.kt` — `LiveTranscriptRenderer` (`compose`/`computePatch`/`shouldAutoScroll`, `LiveRenderedTranscript`/`LiveEditPatch`) + `LiveTranscriptCoalescer` (classe auxiliar no mesmo arquivo, conforme permitido pelo prompt).

**Alterados (produção):**
- `LiveTextCommitter.kt` — `DisplayParts(committed, reviewable)` + `displayParts()` sob `synchronized(lock)`, na ordem exata de `displayText()` ignorando `STATE_HELD`; invariante `join == displayText()`.
- `WhisperActivity.kt` — imports `Typeface`/`SpannableStringBuilder`/`Spanned`/`ForegroundColorSpan`/`StyleSpan`; campos `liveLastCommittedEndOffset`, `liveTranscriptCoalescer`, `liveUserTouchingTranscript`; `OnTouchListener` sem consumo; `button_clear` reseta fronteira/publicado/coalescedor; `onDestroy` cancela pendência; `publishLiveTextNow` (bypass `flushNow`), `publishOrtPartialNow`/`publishLivePreviewNow` (coalescidos 180 ms), `applyLivePatch`/`computeLiveShouldAutoScroll`/`ensureLiveTranscriptCoalescer`; incremental do lab via mesmo renderizador; reset por geração no início do job (UI + worker).
- `MODULE-MAP.md` — linha nova `LiveTranscriptRenderer.kt` + atualização da linha `LiveTextCommitter.kt` (`displayParts` R04); `check-module-map.ps1 -Quiet` exit 0 (reconfirmado após `git reset` do staged, com os novos como untracked — o script lista `--cached --others`).

**Novo de teste (22 casos, sem `MODULE-MAP` por desenho):**
- `app/src/test/java/br/gov/sp/pcsp/launcher/R04TranscriptUiTest.kt` — `displayParts` (5), `compose` (4), `computePatch` (5), `shouldAutoScroll` (4), `LiveTranscriptCoalescer` (4).

**Evidências (`docs/especialista/microfones/evidencias/R04/`):**
- `gates-test.log`, `gates-test-r04filter.log`, `gates-lint.log`, `gates-assemble.log`, `gates-assemble-lab.log`, `gates-harness.log`, `gates-modmap.log`.

## 3. Comandos, exit codes e contagem de testes

Comandos (saídas integrais em `evidencias/R04/`):

- `.\gradlew.bat :app:testDebugUnitTest --tests "br.gov.sp.pcsp.launcher.R04TranscriptUiTest"` → `gates-test-r04filter.log`, `FILTER_EXIT=0` — **22/22** (`TEST-...R04TranscriptUiTest.xml`: tests=22 failures=0 errors=0).
- `.\gradlew.bat :app:testDebugUnitTest` → `gates-test.log`, `TEST_EXIT=0` — **1.793 testes, 0 falhas, 0 erros, 3 skips** (via `app/build/test-results/testDebugUnitTest/*.xml`; 1.771 da R03 + 22 novos da R04).
- `.\gradlew.bat '-Dorg.gradle.jvmargs=-Xmx3g' :app:lintDebug` → `gates-lint.log`, `LINT_EXIT=0`.
- `.\gradlew.bat :app:assembleDebug` → `gates-assemble.log`, `ASSEMBLE_EXIT=0`.
- `.\gradlew.bat -PwhisperLab=true :app:assembleDebug` → `gates-assemble-lab.log`, `LAB_EXIT=0`.
- `& .\scripts\tests\validate-agent-harness.tests.ps1 -Quiet` → `gates-harness.log`, `HARNESS_EXIT=0`.
- `powershell -File scripts/check-module-map.ps1 -Quiet` → `gates-modmap.log`, `MODMAP_EXIT=0`.

Testes novos (22, todos verdes no filtro `R04*` antes da suíte cheia):
- `displayParts` (5): só `COMMITTED` pós-`finalize`; `COMMITTED`+`REVIEWABLE` com invariante; `STATE_HELD` oculto; pós-`finalize` (`reviewable == ""`); pós-`cancel` (`reviewable == ""`, committed preservado).
- `compose` (4): só committed (`hasRevisable == false`); committed+reviewable+transient (dedup + offsets + zero marcadores); só transient (1ª fala); cauda totalmente duplicada (sem revisável extra).
- `computePatch` (5): `NoOp`; `ReplaceSuffix` (só transient muda, `startOffset == currentCommittedEnd`); `ReplaceSuffix` (committed cresce monotônico); `FullReplace` (`forceFullReplace`); `FullReplace` (reparo altera prefixo).
- `shouldAutoScroll` (4): rodapé sem toque → `true`; rolou para cima → `false`; cabe na tela → `true`; tocando → `false`.
- `LiveTranscriptCoalescer` (4): rajada 5 prévias → 1+1 last-wins; `flushNow` cancela pendente e publica já; `cancelPending` descarta timer; troca de geração descarta timer atrasado.

## 4. Contrato visual e incremental (`displayParts`, `LiveTranscriptRenderer`, coalescência, bypass, scroll, cópia limpa)

- **`displayParts()`**: percorre `timeline` na ordem de `displayText()` ignorando `STATE_HELD`. Contínuo `COMMITTED` do início até a primeira `REVIEWABLE` → `committed`; demais visíveis a partir da primeira `REVIEWABLE` → `reviewable` (inclui eventual `COMMITTED` tardio por reparo parcial). Invariante `join(' ') == displayText()`; pós-`finalize()`/`cancel()` → `reviewable == ""`.
- **`compose(committed, reviewable, transientTail)`**: base oficial `committed [+ reviewable]`; `stripPrefixOverlap(base, tail)` remove overlap de fronteira; concatena com `' '`. `committedEndOffset = committed.length`; `revisableStartOffset` = início do bloco revisável após separador (ou `full.length` quando `hasRevisable == false`); `revisableEndOffset = full.length`. Nunca insere `[...]`/`...`.
- **`computePatch(currentText, currentCommittedEnd, next, forceFullReplace)`**: `NoOp` se texto+fronteira iguais; `ReplaceSuffix(start=currentCommittedEnd, replacement=next.fullText.substring(start))` se `next.committedEnd >= currentCommittedEnd`, comprimentos bastam e prefixo `[0, currentCommittedEnd)` igual (garante `[0, currentCommittedEnd)` jamais tocado); senão `FullReplace`.
- **Render na `WhisperActivity` (`applyLivePatch`)**: `ReplaceSuffix` remove `ForegroundColorSpan`/`StyleSpan` em `[start, len)`, `editable.replace(start, len, styledSuffix)` com spans só em `[revisableStart-start, revisableEnd-start)`; `FullReplace` monta `SpannableStringBuilder` com spans só em `[revisableStart, revisableEnd)` e `setText`. `COMMITTED` = estilo normal `#FFB8F7FF` sem span; `REVIEWABLE+TRANSIENT` = `ForegroundColorSpan(0x88B8F7FF)` + `StyleSpan(ITALIC)`, `SPAN_EXCLUSIVE_EXCLUSIVE`. `liveLastCommittedEndOffset = next.committedEndOffset`; `liveLastPublishedText = next.fullText`.
- **Coalescência**: transitórias (`ORT_PARTIAL`, `LIVE_PREVIEW`) via `requestTransient(gen)` — 1ª publica já (TTFT livre), rajada <180 ms colapsa no timer (só a última roda, lendo o campo mais recente na emissão). Definitivas (`COMMIT`, `REPAIR`, `TERMINAL`, `CANCEL_DROP`) via `flushNow(gen)` — cancelam pendente e publicam já na main. `reset(gen)` no início do job; `cancelPending()` no stop/cancel/`onDestroy`/limpar. Geração divergente descartada em todos os caminhos + `whisperSession.isCurrent(gen)` e `liveOrtPartialGen`/`livePreviewGen`.
- **Scroll**: `computeLiveShouldAutoScroll()` antes da mutação (`scrollY`, `viewHeight = height-padding`, `contentHeight = layout.height ?: lineCount×lineHeight`, `tolerance = lineHeight×2`, `userTouching` do `OnTouchListener` que retorna `false`). `autoScroll && !hasSelection()` → `setSelection(len)`; senão preserva `scrollY`/seleção (nunca `setSelection` forçado). `height<=0`/sem layout → `!userTouching`.
- **Terminal/cancel 100% limpos**: `compose(..., null)` com `reviewable == ""` → `hasRevisable == false` → nenhum span; `CANCEL_DROP` com `forceFullReplace = true`. Guardas em `publishLiveTextNow` recusam `TERMINAL` sem `terminalNormal` e `TERMINAL`/`CANCEL_DROP` com `hasRevisable`.
- **Cópia/compartilha/exportação em texto limpo**: `copyTranscriptToClipboard()`/`shareTranscript()` já usam `text.toString().trim()` (spans descartados pelo `toString()`); nenhum ponto novo lê spans. `button_clear` reseta `liveLastCommittedEndOffset = 0`, `liveLastPublishedText = null`, cancela coalescedor, reseta estabilizador e zera caudas. Fluxos de arquivo (lote/gravação) continuam `setText(String)` puro (limpa spans) e são exclusivos do live; próximo job live limpa a tela e zera a fronteira.
- **Vacina R02 (trailing-lambda) respeitada**: nenhum lambda opcional novo no fim de assinatura existente; `PreviewConfig`/`PreviewRunner` intactos; `LiveTranscriptCoalescer` é classe nova com `now`/`postDelayed` injetáveis (testes JVM) e `requestTransient(gen, action)`/`flushNow(gen, action)` sem defaults lambda em API existente.

## 5. Nativo e WIP alheio

- **Nenhum arquivo nativo/C++ alterado**: sem `whisper_jni.cpp`/`libsig_whisper.so`, sem `NativeDependencyManager.kt`, sem geração/republicação de ZIPs; sem `connectedDebugAndroidTest`, sem baixar modelos. Verificação: `git diff --name-only` não lista `*.cpp`/`*.h`/`NativeDependency*`/`*.so`/`whisper_jni` (`NATIVE_CHECK_DONE`).
- **WIP alheio preservado**: a árvore já continha modificações fora do escopo (ex.: `SttOutputStorage`, `WhisperOrt*`, `LivePcmPipeline`, `LiveVadSegmenter`, `activity_whisper.xml`, testes `SttOutputStorage`/`Tokenizer`, `androidTest`, `docs/granite/**`, `docs/especialista/whisper/npu/**`). Nada disso foi tocado; nenhum `git commit`/`git push` foi feito; o único `git add` (para a checagem do mapa) foi desfeito com `git reset` — estado final com os novos como untracked (`LiveTranscriptRenderer.kt`, `R04TranscriptUiTest.kt`) e os alterados como modified, mesma disciplina da R02/R03.

## 6. Riscos, decisões e pontos para a **R05**

1. **Primeira publicação transitória é imediata** (`lastPublishAt == null` → `emitNow`): TTFT de prévia/parcial preservado; só rajadas colapsam. Se a R05 medir TTFT no aparelho e vir +180 ms sistemático, o culpado não é este coalescedor (provar com `clock_preview_start/end` vs `live_ui_publish` no JSONL).
2. **Incremental do lab migrou para o mesmo renderizador** (spans + `ReplaceSuffix`, sem `live_ui_publish`, eventos próprios intactos). Em produção (`incrementalPartialEnabled() == false`) o caminho é morto; no flavor lab ele agora também preserva scroll — a R05 deve conferir que `live_first_incremental_partial` não andou.
3. **Colar (`pasteTranscript`) continua `append` puro**: o próximo publish live substitui o sufixo a partir de `liveLastCommittedEndOffset` (o colado é descartado se for posterior à fronteira). Comportamento herdado, documentado aqui para não virar "bug" na R05.
4. **Churn real na R05**: o `analyze_live_metrics.py` (R02/R03) não conhece `LiveTranscriptRenderer`; a matriz `B0` vs `C1` vs `C2` vs `C2-700` no PJA110 deve cruzar `fulltext`/export com referência PT-BR para WER real e churn em palavras, com térmica 3–5 min — nada nesta rodada depende de aparelho.
5. **Risco de `Editable.replace` com `SpannableStringBuilder`**: testado via JVM (offsets), mas E2E no aparelho (R05) deve conferir visualmente `COMMITTED` branco normal vs `REVIEWABLE+TRANSIENT` translúcido itálico, rolagem manual preservada durante fala contínua, e cópia sem itálico/duplicação.

Ao finalizar este relatório, **parar** e aguardar a revisão do especialista e o prompt da `R05` (benchmark comparativo completo `B0` vs `C1` vs `C2` vs `C2-700` no PJA110).
