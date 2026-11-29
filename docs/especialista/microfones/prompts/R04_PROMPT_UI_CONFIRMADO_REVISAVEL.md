# Rodada 4 (`R04`) — UI Confirmado × Revisável + Coalescência Incremental

Você é o **executor** da **Rodada 4 (`R04`)** do plano mestre de melhorias do microfone vermelho (transcrição local ao vivo no SIG Android).

- **Plano mestre:** `docs/especialista/microfones/planos/PLANO_MESTRE_MICROFONE_VERMELHO.md`
- **Parecer da rodada anterior:** `docs/especialista/microfones/pareceres/R03_PARECER_ESPECIALISTA.md`
- **Relatório da rodada anterior:** `docs/especialista/microfones/relatorios/R03_RELATORIO.md`

> **Regra de ouro de organização:** todos os documentos, logs e evidências gerados por você devem ser gravados sob `D:\Projetos\SIG\docs\especialista\microfones\` nas subpastas corretas (`relatorios\`, `evidencias\R04\`). Ao terminar esta rodada, entregue obrigatoriamente o relatório detalhado em `D:\Projetos\SIG\docs\especialista\microfones\relatorios\R04_RELATORIO.md` e **pare**, aguardando revisão e o prompt da `R05`.

---

## Objetivo da Rodada 4

Eliminar o `setText(...)` de tela inteira e o salto forçado de scroll na transcrição ao vivo (`WhisperActivity.kt`), entregando:
1. **Distinção visual clara** entre texto já confirmado (`COMMITTED`, normal `#FFB8F7FF`) e texto ainda revisável/provisório (`REVIEWABLE` do `LiveTextCommitter` + cauda transitória `SOURCE_ORT_PARTIAL` / `SOURCE_LIVE_PREVIEW`, em `#88B8F7FF` + *itálico*), sem inserir nenhum marcador textual artificial no conteúdo copiável.
2. **Atualização incremental no sufixo** (`editable.replace(...)` apenas após o prefixo `COMMITTED` estável) + **coalescência** na main thread (~150–200 ms) para rajadas de prévias/parciais, com **bypass/flush imediato** para eventos definitivos (`commit`, `repair`, `terminal_final`, `cancel_drop_incremental`).
3. **Preservação do scroll manual** (auto-scroll só quando o usuário já está no rodapé) e garantia de **cópia/compartilhamento/exportação em texto limpo** (sem spans nem duplicações).

**Escopo desta rodada:** **100% APK-only** (Kotlin + testes JVM + gates). Não há benchmark on-device nesta rodada (a matriz completa `B0` vs `C1` vs `C2` vs `C2-700` no PJA110 fica para a `R05`).

---

## Regras inegociáveis

1. **Nenhuma mudança nativa/C++:** não alterar `whisper_jni.cpp`, `libsig_whisper.so`, `NativeDependencyManager.kt`, nem gerar/republicar ZIPs nativos.
2. **Zero troca silenciosa de motor/hardware** e **zero alteração na lógica de segmentação/inferência** aprovada nas R01–R03.
3. **Zero reescrita de `COMMITTED`:** o trecho já confirmado no `EditText` não pode ser substituído quando apenas o sufixo revisável/prévia muda (exceto em reset/limpeza explícita ou reparo que altere uma região anterior já exibida).
4. **Harness e `MODULE-MAP.md`:** todo novo arquivo `.kt` de produção exige KDoc acima da primeira declaração e entrada correspondente em `MODULE-MAP.md`.
5. **Vacina R02 (trailing-lambda):** não adicionar parâmetros lambda opcionais no final de assinaturas Kotlin que já terminam em lambda; preferir objetos de configuração/interfaces explícitas.
6. **Não rodar `connectedDebugAndroidTest` contra `br.gov.sp.pcsp.launcher`** e não baixar modelos/nativos.
7. **Preservar WIP alheio na árvore:** não tocar em arquivos fora do escopo e não fazer `git commit`/`git push`.

---

## Frentes de trabalho

### Frente A — Separação atômica `committed` × `reviewable` e seam puro `LiveTranscriptRenderer.kt`

1. **`LiveTextCommitter.kt`:**
   - Adicionar um método thread-safe atômico (sob `synchronized(lock)`):
     ```kotlin
     data class DisplayParts(val committed: String, val reviewable: String)
     fun displayParts(): DisplayParts
     ```
   - Regra de separação: percorrer `timeline` na ordem exata de `displayText()` (ignorando `STATE_HELD`). Todas as palavras `STATE_COMMITTED` contínuas do início até antes da primeira palavra `STATE_REVIEWABLE` formam `committed`; as demais palavras visíveis a partir da primeira `STATE_REVIEWABLE` formam `reviewable`.
   - **Invariante obrigatória:** juntar `committed` e `reviewable` com `' '` (quando ambos não vazios) deve ser **idêntico** a `displayText()` em todos os estados (`onWindow`, `completeRepair`, `finalize`, `cancel`). Após `finalize()` ou `cancel()`, `reviewable` é sempre `""`.

2. **Novo seam puro `LiveTranscriptRenderer.kt`** (área C em `MODULE-MAP.md`, sem imports `android.*`, com KDoc acima da 1ª declaração):
   - **`LiveRenderedTranscript`:**
     ```kotlin
     data class LiveRenderedTranscript(
         val fullText: String,
         val committedEndOffset: Int,
         val revisableStartOffset: Int,
         val revisableEndOffset: Int,
     ) {
         val hasRevisable: Boolean get() = revisableEndOffset > revisableStartOffset
     }
     ```
   - **`compose(committed: String, reviewable: String, transientTail: String?): LiveRenderedTranscript`:**
     - Junta `committed` e `reviewable` (base oficial).
     - Se `transientTail` não for vazia, remove overlap de fronteira contra a base oficial reutilizando `LiveTransientPartial.stripPrefixOverlap(officialBase, transientTail)` e concatena com `' '` no sufixo revisável.
     - Calcula exatamente `committedEndOffset` (= `committed.length`), `revisableStartOffset` (início do bloco revisável após eventual espaço separador) e `revisableEndOffset` (= `fullText.length`).
     - Nunca insere marcadores artificiais (`[...]`, `...`, etc.) no `fullText`.
   - **`LiveEditPatch` + `computePatch(currentText: String, currentCommittedEnd: Int, next: LiveRenderedTranscript, forceFullReplace: Boolean = false): LiveEditPatch`:**
     - `NoOp` — quando `currentText == next.fullText` e `currentCommittedEnd == next.committedEndOffset` (evita trabalho de UI e re-aplicação de spans).
     - `ReplaceSuffix(val startOffset: Int, val replacement: String)` — quando `!forceFullReplace`, `next.committedEndOffset >= currentCommittedEnd`, `currentText.length >= currentCommittedEnd` e o prefixo `next.fullText.substring(0, currentCommittedEnd)` é igual a `currentText.substring(0, currentCommittedEnd)`. Nesse caso, `startOffset = currentCommittedEnd` e `replacement = next.fullText.substring(currentCommittedEnd)` — garantindo que `[0, currentCommittedEnd)` (texto `COMMITTED`) **jamais** é tocado!
     - `FullReplace(val fullText: String)` — nos demais casos (texto vazio/limpo, `SOURCE_CANCEL_DROP`, ou reparo que alterou texto antes de `currentCommittedEnd`).
   - **`shouldAutoScroll(scrollY: Int, viewHeight: Int, contentHeight: Int, tolerancePx: Int, userTouching: Boolean): Boolean`:**
     - Retorna `false` se `userTouching == true`.
     - Retorna `true` se `contentHeight <= viewHeight` ou `(scrollY + viewHeight) >= (contentHeight - tolerancePx.coerceAtLeast(0))`.

---

### Frente B — Coalescência na main thread com bypass para eventos definitivos

1. Criar ou integrar um publicador coalescido específico para o transcript ao vivo (pode ser um seam puro `LiveTranscriptCoalescer.kt` ou classe auxiliar dentro de `LiveTranscriptRenderer.kt`, reaproveitando o mesmo padrão de `MainTextCoalescer.kt` com relógio e agendador injetáveis para testes JVM):
   - **Intervalo de coalescência:** `180 ms` (faixa 150–200 ms) para atualizações transitórias (`SOURCE_ORT_PARTIAL`, `SOURCE_LIVE_PREVIEW`).
   - **Last-wins:** rajadas dentro da janela de 180 ms colapsam na publicação mais recente.
   - **Bypass / flush imediato:** publicações definitivas (`SOURCE_COMMIT`, `SOURCE_REPAIR`, `SOURCE_TERMINAL`, `SOURCE_CANCEL_DROP`) cancelam qualquer timer pendente e publicam imediatamente na main thread (sem atrasar TTFT, commit, reparo, parada ou cancelamento).
   - **Fence de geração / teardown:** `reset()`/`cancelPending()` cancela callbacks pendentes no início de novo job, no stop/cancel e em `onDestroy()`.

---

### Frente C — Integração na `WhisperActivity.kt` (Spannable + Incremental + Scroll + Cópia Limpa)

Inspecionar `WhisperActivity.kt` (em especial `publishLiveTextNow`, `publishOrtPartialNow`, `publishLivePreviewNow`, `clearLiveTransientAndResetPreview`, handlers dos botões de copiar/compartilhar/limpar do `live_transcript_clipboard_actions` e ciclo de vida `onDestroy`/início de job) e aplicar:

1. **Renderização única com `SpannableStringBuilder`:**
   - Cores/estilos:
     - `COMMITTED` (`[0, committedEndOffset)`): cor padrão da View (`#FFB8F7FF`, sem span extra — mantém o estilo normal do `EditText`).
     - `REVIEWABLE + TRANSIENT` (`[revisableStartOffset, revisableEndOffset)`): `ForegroundColorSpan(0x88B8F7FF.toInt())` + `StyleSpan(Typeface.ITALIC)` com `Spanned.SPAN_EXCLUSIVE_EXCLUSIVE`.
   - Ao aplicar `ReplaceSuffix(startOffset, replacement)`:
     - Usar `val editable = liveTranscriptText.text` (`Editable`), remover spans antigos no intervalo `[startOffset, editable.length)` (para não acumular spans órfãos), chamar `editable.replace(startOffset, editable.length, styledSuffix)` e reaplicar os spans apenas sobre `[next.revisableStartOffset, next.revisableEndOffset)`.
   - Ao aplicar `FullReplace(fullText)`:
     - Montar `SpannableStringBuilder(fullText)` com os spans apenas em `[revisableStartOffset, revisableEndOffset)` e atribuir ao `EditText`.
   - Guardar `liveLastCommittedEndOffset: Int` por geração (zerado ao iniciar novo job, limpar tela ou cancelar).

2. **Preservação do scroll manual:**
   - Rastrear se o usuário está tocando/arrastando o `liveTranscriptText` (ex.: `OnTouchListener` leve sem consumir o evento, `return false`) e verificar `LiveTranscriptRenderer.shouldAutoScroll(...)` **antes** da mutação do `Editable` (com tolerância de ~2 linhas, ex.: `liveTranscriptText.lineHeight * 2`).
   - Se `shouldAutoScroll == true`: posicionar o scroll/seleção no final apenas se o usuário não tiver uma seleção ativa (`!liveTranscriptText.hasSelection()`).
   - Se `shouldAutoScroll == false`: **não** chamar `setSelection(length)` nem forçar scroll ao fim, preservando o `scrollY` atual para que o usuário consiga ler o texto confirmado acima enquanto a fala continua!

3. **Unificação das três rotas de publicação + telemetria preservada:**
   - `publishLiveTextNow` (commit / repair / terminal / cancel_drop): zera/cancela pendência transitória, aplica `flushNow` imediato via renderizador (usando `committer.displayParts()`, `transientTail = null`), atualiza `liveLastPublishedText` e emite `clock_ui_publish` + `live_ui_publish` (`is_partial = false`) exatamente como antes.
   - `publishOrtPartialNow` e `publishLivePreviewNow`: passam pelo coalescer (~180 ms) com fence de geração (`whisperSession.isCurrent(gen)`), montam `LiveTranscriptRenderer.compose(parts.committed, parts.reviewable, transientTail)`, aplicam o patch incremental e emitem `clock_ui_publish` + `live_ui_publish` (`is_partial = true`) quando há publicação efetiva na tela.
   - Garantir que `SOURCE_TERMINAL` e `SOURCE_CANCEL_DROP` deixam o texto 100% sem spans itálicos/translúcidos (`hasRevisable == false`).

4. **Cópia, compartilhamento, limpeza e exportação em texto limpo:**
   - Conferir todos os pontos que leem `liveTranscriptText` (botões `button_copy_transcript`, `button_share_transcript`, `button_clear_transcript`, exportação/salvamento).
   - Garantir que a cópia/compartilhamento extrai texto puro (`liveTranscriptText.text?.toString().orEmpty()`), sem spans nem artefatos, e que `button_clear_transcript` reseta `liveLastCommittedEndOffset = 0`, `liveLastPublishedText = null` e o coalescer.

---

### Frente D — Testes JVM, Gates e Evidências

1. **Testes JVM novos** (ex.: `R04TranscriptUiTest.kt` em `app/src/test/java/br/gov/sp/pcsp/launcher/`):
   - `LiveTextCommitter.displayParts()`:
     - só `COMMITTED`;
     - `COMMITTED` + `REVIEWABLE` (invariante `join == displayText()`);
     - presença de `STATE_HELD` (oculto em ambos);
     - após `finalize()` (`reviewable == ""`, tudo em `committed`);
     - após `cancel()` (`reviewable == ""`, `committed` preservado).
   - `LiveTranscriptRenderer.compose(...)`:
     - só committed (`hasRevisable == false`);
     - committed + reviewable + transientTail (dedup de fronteira + offsets exatos + zero marcadores artificiais);
     - só transientTail (1ª fala antes do 1º commit).
   - `LiveTranscriptRenderer.computePatch(...)`:
     - `NoOp` quando texto e fronteira não mudam;
     - `ReplaceSuffix` quando só `transientTail` ou `reviewable` muda (`startOffset == currentCommittedEnd`, prefixo `COMMITTED` intocado);
     - `ReplaceSuffix` quando `committed` cresce monotonicamente (`startOffset == currentCommittedEnd`);
     - `FullReplace` quando `forceFullReplace = true` (cancel/reset) ou quando reparo altera trecho antes de `currentCommittedEnd`.
   - `LiveTranscriptRenderer.shouldAutoScroll(...)`:
     - no rodapé sem toque → `true`;
     - usuário rolou para cima → `false`;
     - conteúdo cabe na tela sem scroll → `true`;
     - usuário tocando/arrastando → `false`.
   - `LiveTranscriptCoalescer` (ou equivalente):
     - rajada de 5 prévias em < 180 ms colapsa em 1 publicação inicial + 1 final (last-wins);
     - `flushNow` (commit/terminal/cancel) cancela pendente e publica imediatamente;
     - `cancelPending` / troca de geração descarta timer atrasado.

2. **Gates obrigatórios (salvar logs completos em `docs/especialista/microfones/evidencias/R04/`):**
   - `.\gradlew.bat :app:testDebugUnitTest`
   - `.\gradlew.bat '-Dorg.gradle.jvmargs=-Xmx3g' :app:lintDebug`
   - `.\gradlew.bat :app:assembleDebug`
   - `.\gradlew.bat -PwhisperLab=true :app:assembleDebug`
   - `& .\scripts\tests\validate-agent-harness.tests.ps1 -Quiet`
   - `powershell -File scripts/check-module-map.ps1 -Quiet`

---

## Entregável obrigatório da Rodada 4

Salvar o relatório detalhado em **`D:\Projetos\SIG\docs\especialista\microfones\relatorios\R04_RELATORIO.md`** contendo:
1. Resumo executivo (status por frente A–D).
2. Lista completa de arquivos criados e alterados (confirmando KDoc e `MODULE-MAP.md`).
3. Comandos executados, exit codes, contagem total de testes e novos testes da R04 (com referência aos logs em `evidencias/R04/`).
4. Descrição objetiva do contrato visual e incremental (`displayParts`, `LiveTranscriptRenderer`, coalescência, bypass definitivo, preservação de scroll e cópia limpa).
5. Confirmação explícita de que nenhum arquivo nativo/C++ foi alterado e de que o WIP alheio foi preservado.
6. Riscos, decisões e pontos de atenção para a **R05** (benchmark comparativo completo `B0` vs `C1` vs `C2` vs `C2-700` no PJA110).

Ao finalizar o relatório, **pare** e aguarde a revisão do especialista e o prompt da `R05`.
