# REVISÃO — O1-R1 · Recusa visível, ativação no microfone, `HYBRID` e hardware real

**Veredito: aceita com ressalvas. As 4 fichas (`DEF-ORT-008`, `001`, `003`, `006`) foram confirmadas como `CORRIGIDA_NO_LAB`, e a O1-R2 está liberada.** A prova principal é o aparelho: as falhas reproduzidas na T10-B (RED) voltaram GREEN com o APK novo nas células G1–G6. Não houve publicação, mudança de default nem commit. **Lab ≠ produção.**

## 1. Verificação independente

- O [relatório](../relatorios/RELATORIO-WHISPER-CORRECAO-O1-R1.md) tem as seções `## 1.`–`## 10.`.
- [MANIFESTO-O1-R1](../manifestos/MANIFESTO-O1-R1.sha256): **155/157**. Divergem `o1r1-checks.txt` e `o1r1-ledger.jsonl`, editados **depois** do selo (o próprio checks diz "157/157"). As versões atuais estão seladas em [MANIFESTO-O1-R1-REVISAO](../manifestos/MANIFESTO-O1-R1-REVISAO.sha256); o original foi preservado.
- Escopo do código: o patch próprio mexe só em `WhisperActivity.kt` (+479/−29), `WhisperResumo.kt` (+64/−2), `WhisperOrtRoute.kt` (+4) e `MODULE-MAP.md` (+3). Entraram ainda 3 seams novos, 5 testes e o runner `O1R1DeviceTest.kt`. Nada fora do escopo e nenhum código alheio revertido.
  - O patch não incluía os arquivos novos; o complemento está em [patch-arquivos-novos.diff](../evidencias/O1-R1-revisao/patch-arquivos-novos.diff), com 9 arquivos.
- Gates:
  - `testDebugUnitTest` 1818 → **1848** testes, 0 falhas.
  - `lintDebug`, `assembleDebug`, `-PwhisperLab` e `check-module-map` com `EXIT=0`.
  - **`validate-agent-harness.tests.ps1 -Quiet`: `EXIT=0` na minha reexecução, sobre a mesma árvore** ([registro](../evidencias/O1-R1-revisao/harness-rerun-revisao.txt)). O `EXIT 1` do executor (`NativeCommandError`) não vinha de WIP alheio, como o relatório dizia; era da invocação. **Os 6 gates estão verdes.**
- Fiação conferida no código:
  - `WhisperHybridDecision` é consultado nas três rotas: arquivo (`WhisperActivity.kt:2619`), branco (`:5175`) e vermelho (`:5726`).
  - A decisão de pacote, `WhisperOrtPackageDecision`, também cobre as três: `:2607`, `:5155` e `:5708`.
  - Na recusa, o status final vem de `liveRecusaTextoFinal` (`:6080-6081`, `:6331-6339`) e não é mais sobrescrito.
- G5: o logcat tem 32× `ort-rota efetiva=htp` e 1× `cpu`, então o cartão `CPU+NPU (HTP FP16)` corresponde aos recibos.

## 2. Ressalvas (nenhuma bloqueia o aceite)

1. **RED só de compilação.** Os 4 RED unitários falham por `Unresolved reference`, porque o seam ainda não existia, e não por uma asserção contra o comportamento antigo. A prova de comportamento desta rodada é o par RED T10-B → GREEN no aparelho. **Na O1-R2, o RED unitário tem de falhar por asserção sobre o código existente.**
2. **Rótulo da tela ainda converte.** `ortHardware()` (`WhisperActivity.kt:1740-1749`) continua usando `effectiveParaModelo`. Com `HYBRID` salvo e `tiny`, o rótulo/menu mostra `CPU`, enquanto o job recusa com "NPU→CPU não existe". Como não há execução silenciosa, isso fica como inconsistência de UI para a O1-R3.
3. **`NPU` sem pacote → `CPU` sem aviso** foi preservado por contrato. Ainda é um fallback silencioso de hardware e entra na O2, junto com a memória de falhas da HTP.
4. **G5 reproduziu `DEF-WCPP-001` no ORT.** O status ficou `parcial … — pipeline recusou leitura` e o ledger da sessão registra `terminal=ERROR`, mas o cartão diz `Status: Concluído`. É a contradição cartão×status já catalogada; vale como evidência para a O2. O cartão também pôs `CPU` antes de `NPU` mesmo com 1 de 33 trechos em CPU (polimento para a O1-R3: ordenar pela rota dominante e indicar a contagem).
5. **§9 do relatório.** O relatório põe `DEF-WCPP-011` na O1-R2; pelo [plano](../planos/PLANO-CORRECAO-O1.md), ela é da O1-R3.

## 3. Decisão

- **Fichas `DEF-ORT-008`, `DEF-ORT-001`, `DEF-ORT-003` e `DEF-ORT-006`:** `CORRIGIDA_NO_LAB`. O fechamento definitivo vem com o aceite da O1 (regressão nos 4 modelos, na O1-R3).
- **[O1-R2 liberada](../prompts/PROMPT-WHISPER-CORRECAO-O1-R2.md).** A causa do falso S02 já está localizada: o runner histórico `T09bOrtFluxosTest.kt` despacha **sempre** por `despacharOrtParaTeste` (`:874`), mesmo no passo com `motorCpp=true` (`:358`, `:650-654`). Por isso o passo "CPP" registrava `ort-route-…`.
