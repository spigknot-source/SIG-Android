# R135 — Integracao do aceite SM8550 na main local e fecho de governanca (sem release)

- Data: 2026-11-23 (America/Sao_Paulo).
- Ordem: `docs/especialista/whisper/npu/prompts/PROMPT-WHISPER-NPU-RODADA135.md` (quatro tarefas T01–T04).
- Base: revisao R134 (`docs/especialista/whisper/npu/revisoes/REVISAO-WHISPER-NPU-RODADA134.md`) + auditoria (`revisao-rodada134-2026-11-23/AUDITORIA-INDEPENDENTE-R134.json`). Aceite tecnico no SM8550 (PJA110) FECHADO (R133 + R134).
- Decisao do usuario (23/11/2026, Opcao A): integrar `npu/r134-fecho-aceite-sm8550` (`2180ddf`) na `main` local, rodar o gate completo sobre o codigo integrado e fechar as ressalvas de governanca da R134, **sem bump de versao, sem release, sem push e sem mexer no R2**. Apos a integracao, o usuario testa na pratica e so entao autoriza a nova release.
- Pinos: `main = origin/main = cd6fc00709b5d869fc8ee980c73dd8daf6103674` (82 / 1.519; APK publicado `03b613b07ffdc1f1468ce75aefcb234fc49cdc6a7ab715250c7dab6aafee9d2b`). Branch: `2180ddf` (ancestralidade `cd6fc00 -> a9b1877 -> bbd97fe -> a077e55 -> 2180ddf`).
- Resultado: `main` local integrada no commit `4bf079e1060b1c0e49fba5853d0bb0e275731186` (merge `--no-ff` de `2180ddf` sobre `8f268b1`); `origin/main` intacto em `cd6fc00`; nenhum push, bump, tag, release ou toque no R2.
- Orcamento (ledger `T04/EVENTOS-R135.jsonl`, tetos Gradle 3+1 / APKs 0 / sessoes 0 / 2 h): abertura + 3 reservas + 3 fins + fatos, 0 recusas, 0 orfas. Gradle: merge-hook (r135-gradle-001) + gate (r135-gradle-002) + validate-harness (r135-gradle-003) = 3 consumidos, 1 reserva restante (usada no commit de fecho, ver T04). APKs 0, sessoes 0. Janela 08:55–09:1x (< 2 h).

## T01 — Preservacao de WIP alheio e integracao na `main` local — OK

- Estado antes: `git status --porcelain=v1` com 3 modificados (`MODULE-MAP.md`, `app/src/main/java/br/gov/sp/pcsp/launcher/WhisperOrtHtpRota.kt`, `docs/especialista/whisper/npu/planos/PLANO-WHISPER-NPU.md`) + 35 nao rastreados (28 granite E7-R18..R21 + 7 whisper: HANDOFF-SESSAO-NOVA-R134, PROMPT R134/R135, REVISAO R133/R134 + 2 pastas de auditoria). `HEAD` = `8f268b1` (2 commits de reorg a frente de `origin/main`).
- Backup: 38/38 arquivos copiados para `D:\tmp\r135-wip-backup\` (fora do repo) com lista e SHA-256 de cada um **antes** de qualquer alteracao (`T01/WIP-SHA-ANTES.txt`, LF). Prova: `29728912… MODULE-MAP.md`, `0bcbb4ac… WhisperOrtHtpRota.kt`, `935b42db… PLANO-WHISPER-NPU.md` + 35 SHAs.
- Limpeza minima: `git checkout --` nos 3 rastreados (arvore rastreada limpa; nao rastreados nao bloqueiam merge e foram mantidos). Ancestralidade provada no bruto (4× exit 0): `cd6fc00->a9b1877`, `a9b1877->bbd97fe`, `bbd97fe->a077e55`, `a077e55->2180ddf` (`T01/ANCESTRALIDADE.txt`, `GIT-LOG-CD6FC-2180DDF.txt`).
- Merge: `git merge --no-ff npu/r134-fecho-aceite-sm8550` → 1 conflito `add/add` em `docs/especialista/whisper/npu/relatorios/RELATORIO-WHISPER-NPU-RODADA131.md` (163 linhas nos dois lados; unica diferenca: link da auditoria R130 — HEAD `../../revisoes/revisao-rodada130-…` (layout pos-reorg, correto) vs branch `../../revisao-rodada130-…` (caminho pre-reorg)). Resolucao: `checkout --ours` + `add` (preserva layout da main; conteudo por bytes igual, 11266 vs 11257). Commit `4bf079e` pelo hook com rc=0 (gate do hook sobre a mesma arvore).
- Pos-merge: `git log --oneline cd6fc00..HEAD` (28 commits: 2 reorg + 25 R129–R134 + merge) e `git diff --stat cd6fc00..HEAD` em `T01/`; **nenhum** arquivo proibido alterado em producao: `UPDATE.md` raiz, `NativeDependencyManager`, `QairtDependencyManager`, `Granite*`, `app/build.gradle` (versionCode/versionName), codigo nativo e `AGENTS.md`/`.hermes-*` — diff de `app/src/main` contem so os 30 arquivos Whisper NPU da R129–R134 (+ `WhisperSelectors.kt`, `DownloadPlanDialog.kt`, etc.); ocorrencias de "Granite/UPDATE/CMake" no diff sao so copias historicas dentro de `docs/especialista/*/evidencias|revisoes` (reorg + EVs das rodadas), nunca producao.
- Restauracao: os 3 rastreados de volta do backup por cima do merge; comprovacao no bruto `SHA-256 antes == SHA-256 depois` em **38/38** (`T01/WIP-SHA-DEPOIS.txt`, `RESTORE-OK:38/38`). WIP alheio 100% preservado (granite, MODULE-MAP, WhisperOrtHtpRota, PLANO + docs R133/R134).

## T02 — Gate completo sobre o codigo integrado — VERDE

Sobre a `main` local integrada em arvore rastreada limpa (WIP alheio em stash temporario `R135-WIP-temp-para-T02`, com `pop` apos o gate; brutos em `T02/`):

- `.\gradlew.bat :app:testDebugUnitTest :app:lintDebug :app:assembleDebug` → rc=0, `BUILD SUCCESSFUL in 18s` (`T02/GATE-gradlew.log`; 52 tasks, 1 executed + 51 up-to-date — o hook do merge ja rodara o mesmo gate sobre o mesmo commit `4bf079e`, resultados validos para esta arvore).
- Testes unitarios: 182 XMLs em `app/build/test-results/testDebugUnitTest/`, **1717 testes, 0 falhas, 0 erros**, 3 skipped (`T02/RESUMO-T02-R135.json`).
- `lintDebug`: rc=0 dentro do mesmo build (sem violacao que quebre o build).
- `& .\scripts\validate-agent-harness.ps1` → rc=0, `PASS: 2 etapa(s)`, `sig-module-map/v1 pass 211/211/0/0/0` (`T02/GATE-validate-harness.log`, inclui `module-map-consistency`).
- `& .\scripts\tests\validate-agent-harness.tests.ps1 -Quiet` → rc=0, saida vazia (silenciosa com `-Quiet` = PASS) (`T02/GATE-validate-tests.log`, 0 bytes).
- APK gerado: `app/build/outputs/apk/debug/app-debug.apk`, 11.062.653 bytes, SHA-256 `77330442b6ea9dce843ba1aa72ddf741a671edfc95a71150b094b77c79ce7d00` (debug local nao assinado de release; nenhum APK publicado, nenhum install — teto APKs 0 respeitado).
- Fecha a ressalva R134-T02/`2180ddf`: o gate completo (`test+lint+assemble` + harness) agora rodou sobre o codigo final integrado (inclui o seam `limiteHtp: Int? = null` no small), com hook verde no commit de merge.

## T03 — Fechamento documental da R134 e baseline final da 82 — OK

- Copia plana R134 (`T03/R134-COPIA-PROVA.txt`): `T05/comum/RELATORIO-R134.md|.txt` da EV selada em `D:\tmp\r134\wt` → `docs/especialista/whisper/npu/relatorios/RELATORIO-WHISPER-NPU-RODADA134.md|.txt`, SHA-256 `33c95238fefcb2a21405385eaf037215448ae8889e901f40cfe668160c534ddb` nos 4 (fonte==destino, md==txt). EV da R134 **nao editada**.
- Baseline final da 82 (`T03/BASELINE-final-82.json`, script `whisper-lab-r133-baseline.py --rotulo final-82`, somente leitura via `adb exec-out`, sem escrita no aparelho): aparelho `1164a04`, `ro.product.model=PJA110`, SoC `SM8550` (kalama); CPH2747 (`oneplus15:5555`) presente na bancada e **recusado por nome** (nenhum comando nele). Leitura fecha a ressalva pos-`cancelamento` da R134 (ultima sessao 07:42:10 sem baseline apos):
  APK `03b613b07ffdc1f1468ce75aefcb234fc49cdc6a7ab715250c7dab6aafee9d2b`, `versionName 1.519` / `versionCode 82`, `lastUpdateTime 2026-11-22 15:59:42` (anterior a rodada), `shared_prefs/whisper.xml 0511056c…` (171 B), `whisper_ort_htp.xml 0e6c0827…` (143 B), `files/ort-model/active a76c7fc77498b3f2`, `no_backup/whisper-npu` versoes `["3"]` (turbo v3, manifesto `sig-whisper-npu-pacote/v1`), `no_backup/qairt` versoes `["v1"]`, `validade.ok=true / acao=seguir / problemas=[]`.
- Nenhum Gradle/APK/sessao nesta tarefa (0/0/0).

## T04 — Fecho e selo da R135

- Ledger (`T04/EVENTOS-R135.jsonl`): abertura (tetos + pins + decisao Opcao A) + reserva/fim do merge-hook (r135-gradle-001, rc0, commit `4bf079e`) + reservas/fins do gate (r135-gradle-002/003, rc0) + fato T03 + fatos de fecho; **0 reservas orfas, 0 recusas mecanicas, 0 autorizacoes extras** (dentro dos tetos, sem precisar de arquivo de autorizacao). Reconciliacao com os logs, o relatorio e o selo: cada `reserva` tem seu `fim` com o rc do bruto correspondente.
- Relatorio: este `RELATORIO-WHISPER-NPU-RODADA135.md` (+ `.txt` byte-identico) em `evidencias/evidencias-rodada135-2026-11-23/comum/` e copia plana byte-identica em `docs/especialista/whisper/npu/relatorios/RELATORIO-WHISPER-NPU-RODADA135.md|.txt`.
- Raiz da pasta da rodada: `LISTA-SHA-R135.json`, `MANIFESTO-SHA256.txt` (`sha256sum -c`: 0 FAILED), `SIDECAR-R135.json` e **um** `SELO-R135.json` por ultimo, sem ciclo de hash (manifesto lista os conteudos T01–T04/comum; manifesto/sidecar/selo fora da lista; selo carrega os hashes do manifesto + relatorios + `head_produto 4bf079e`).
- Ressalvas R134, uma a uma: (1) gate completo sobre `2180ddf` + hook verde — FECHADA (T02); (2) layout `relatorios/` + `SELO/MANIFESTO` na raiz — FECHADA (copia plana R134 + esta rodada no layout exigido); (3) `logcat-threadtime-pid.log` com dumps acumulados — observacao tecnica sem bloqueio, registrada; (4) higiene/WIP — FECHADA (T01, 38/38). Nenhuma EV selada anterior foi editada (incluindo R134); nenhum arquivo existente foi movido; nenhuma pasta nova de tipo criada.

## Confirmacoes explicitas (ordem R135 §T04.4)

- `main` local integrada em `4bf079e` (merge de `2180ddf` sobre `8f268b1`); `origin/main` intacto em `cd6fc00` (verificado no bruto; `ahead 28`, sem push).
- Sem bump de versao (`versionCode/versionName` e `UPDATE.md` intocados), sem release/tag/APK assinado, sem R2, sem `--no-verify`/`--force`, sem install no aparelho nem sessao instrumentada.
- Pronto para o teste pratico do usuario: o proximo passo autorizado e abrir a release (bump + push + publicacao) somente apos o teste pratico, em rodada propria.

## Veredito

**INTEGRADA E SELADA.** Aceite SM8550 continua FECHADO; governanca da R134 100% fechada sobre o codigo integrado; `main` local pronta para o teste pratico do usuario.
