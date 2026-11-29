# Ordem R135 — integrar npu/r134-fecho-aceite-sm8550 na main local e fechar governança (sem release)

Projeto `D:\Projetos\SIG`. **Quatro tarefas, T01–T04.** Leia a [revisão R134](<../revisoes/REVISAO-WHISPER-NPU-RODADA134.md>) e a [auditoria](<../revisoes/revisao-rodada134-2026-11-23/AUDITORIA-INDEPENDENTE-R134.json>). O aceite técnico no SM8550 (PJA110) está **fechado** (R133 + R134). O usuário escolheu a **Opção A** em 23/11/2026: integrar `npu/r134-fecho-aceite-sm8550` (`2180ddf`) na `main` local, rodar o gate completo sobre o código integrado e fechar as ressalvas de governança da R134, **sem bump de versão, sem release, sem push e sem mexer no R2**. Após a integração, o usuário vai testar na prática para então autorizar a nova release.

## Regra permanente — to-do list do harness (obrigatória)

Use a **to-do list do harness** durante toda a rodada, mantendo **um item por tarefa** (`T01`, `T02`, `T03`, `T04`), atualizado a cada avanço ou bloqueio.

## Onde guardar o que você produzir (obrigatório)

**Todos** os arquivos produzidos devem ficar nas subpastas adequadas de `docs/especialista/whisper/npu/`, conforme o [INDEX](<../INDEX.md>) e o [MAPA-ORGANIZACAO.csv](<../MAPA-ORGANIZACAO.csv>). **Nada na raiz de `docs/especialista/whisper/npu/`.**

| Documento | Pasta obrigatória |
|---|---|
| Pasta da rodada (`T01/`…`T04/`, `comum/`, e na **raiz** da pasta da rodada: `MANIFESTO-SHA256.txt`, lista SHA, sidecar e `SELO-R135.json`) | `docs/especialista/whisper/npu/evidencias/evidencias-rodada135-<data>/` |
| Cópia plana do relatório R135 (`RELATORIO-WHISPER-NPU-RODADA135.md` e `.txt`) | `docs/especialista/whisper/npu/relatorios/` |
| Cópia plana pendente do relatório R134 (`RELATORIO-WHISPER-NPU-RODADA134.md` e `.txt`) | `docs/especialista/whisper/npu/relatorios/` |
| Adendo, errata ou nota solta (`ADENDO-*`, `ERRATA-*`, `NOTA-*`), se houver | `docs/especialista/whisper/npu/adendos/` |
| Handoff, se houver (`HANDOFF-*`) | `docs/especialista/whisper/npu/handoffs/` |
| Manifesto ou lista SHA fora da pasta da rodada (`MANIFESTO-*`, `SHA256-*`), se houver | `docs/especialista/whisper/npu/manifestos/` |

Atenção à ressalva da R134: **`SELO-R135.json` e `MANIFESTO-SHA256.txt` ficam na raiz de `evidencias/evidencias-rodada135-<data>/`**, nunca dentro de `T04/`. Não edite nenhuma EV selada anterior (incluindo R134). Não crie pasta nova de tipo nem mova arquivos existentes.

## Pinos, limites e salvaguardas

- `main = origin/main = cd6fc00709b5d869fc8ee980c73dd8daf6103674` (82 / 1.519; APK publicado `03b613b07ffdc1f1468ce75aefcb234fc49cdc6a7ab715250c7dab6aafee9d2b`).
- Branch a integrar: `npu/r134-fecho-aceite-sm8550` (`2180ddf`, com ancestralidade `cd6fc00` → `a9b1877` → `bbd97fe` → `a077e55` → `2180ddf`).
- **Proibições absolutas nesta rodada:**
  - **Não** fazer `git push`.
  - **Não** fazer bump de versão nem alterar `UPDATE.md` / `versionCode` / `versionName`.
  - **Não** criar tag, release no GitHub, APK assinado de release nem tocar no R2.
  - **Não** usar `--no-verify` nem `--force`.
  - **Não** alterar `NativeDependencyManager`, `QairtDependencyManager`, código nativo, Granite, `AGENTS.md`/`.hermes-*` ou pinos publicados.
  - **Não** instalar APK no aparelho nem executar testes instrumentados (esta rodada é de integração e governança).
- **Só PJA110 (para a leitura de baseline em T03):** aceite `100.114.88.45:5555` ou serial `1164a04` **somente** após confirmar `ro.product.model=PJA110` e SoC SM8550; recuse `CPH2747` (`100.108.27.64`) por nome. Leitura exclusivamente via `adb exec-out`, sem escrita no aparelho.
- **Contas mecânicas:** use `scripts/whisper-lab-orcamento.py` em ledger novo da R135 (`T04/EVENTOS-R135.jsonl`). Tetos: **Gradle 3 + 1; APKs 0; sessões 0; 2 h**.

## T01 — Preservação de WIP alheio e integração na `main` local

1. Em `D:\Projetos\SIG`, registre `git status --porcelain=v1` e `git rev-parse HEAD` antes de qualquer alteração.
2. Se houver WIP alheio na árvore de trabalho de `D:\Projetos\SIG`:
   - faça backup completo dos arquivos alterados/não rastreados fora do escopo Whisper NPU, gravando a lista e o SHA-256 de cada arquivo **antes**;
   - limpe a árvore apenas o necessário para integrar com segurança;
   - **após** a integração na `main` local, restaure integralmente o WIP alheio e comprove no bruto `SHA-256 antes == SHA-256 depois` para 100% dos arquivos.
3. Prove a ancestralidade `cd6fc00` → `a9b1877` → `bbd97fe` → `a077e55` → `2180ddf` e integre `npu/r134-fecho-aceite-sm8550` na `main` local (`git merge --ff-only` se `main` estiver em `cd6fc00`, ou merge limpo preservando o histórico, sem reescrever commits).
4. Registre `git log --oneline cd6fc00..HEAD` e `git diff --stat cd6fc00..HEAD`, confirmando que nenhum arquivo de `NativeDependencyManager`, `QairtDependencyManager`, Granite ou `UPDATE.md` foi alterado.

## T02 — Gate completo sobre o código integrado

1. Sobre a `main` local integrada (em árvore limpa ou em worktree limpa do `HEAD` integrado, caso o WIP alheio já tenha sido restaurado), execute o gate completo pelo ledger:
   - `.\gradlew.bat :app:testDebugUnitTest :app:lintDebug :app:assembleDebug`
   - `& .\scripts\validate-agent-harness.ps1`
   - `& .\scripts\tests\validate-agent-harness.tests.ps1 -Quiet`
2. Arquive as saídas completas em `T02/` e registre: contagem de testes unitários (0 falhas, 0 erros), resultado do `lintDebug`, resultado do `validate-agent-harness.ps1` (inclusive `module-map-consistency`), e o caminho + SHA-256 do `app-debug.apk` gerado.

## T03 — Fechamento documental da R134 e baseline final da 82

1. Copie o relatório final da R134 (`T05/comum/RELATORIO-R134.md` e `.txt` da EV selada em `D:\tmp\r134\wt`) para `docs/especialista/whisper/npu/relatorios/RELATORIO-WHISPER-NPU-RODADA134.md` e `RELATORIO-WHISPER-NPU-RODADA134.txt`, provando no bruto que o SHA-256 é byte-idêntico ao da EV da R134 (`33c95238…`), sem editar a EV da R134.
2. No PJA110 (somente se conectado e confirmado `ro.product.model=PJA110`; se offline, registre como bloqueio informativo sem bloquear T01/T02), grave a baseline **somente leitura** da 82 via `adb exec-out` (`T03/BASELINE-final-82.json`), fechando a ressalva pós-`cancelamento` da R134: APK `03b613b0…`, `1.519`, `shared_prefs/whisper.xml` (`0511056c…`), `whisper_ort_htp.xml`, `files/ort-model/active`, `no_backup/whisper-npu` e `no_backup/qairt`.

## T04 — Fecho e selo da R135

1. Reconcilie o ledger (`T04/EVENTOS-R135.jsonl`) com os logs, relatório e selo.
2. Gere o relatório final `RELATORIO-WHISPER-NPU-RODADA135.md` e `.txt` **byte-idênticos** em `evidencias/evidencias-rodada135-<data>/comum/` **e** entregue a cópia plana em `docs/especialista/whisper/npu/relatorios/RELATORIO-WHISPER-NPU-RODADA135.md` e `.txt`.
3. Gere na **raiz de `evidencias/evidencias-rodada135-<data>/`**: lista SHA, `MANIFESTO-SHA256.txt` verificado com `sha256sum -c` (0 falhas), sidecar e **um** `SELO-R135.json` por último, sem ciclo de hash.
4. Confirme explicitamente no relatório: `main` local integrada, `origin/main` intocado, sem bump/release/R2, pronto para o teste prático do usuário.
