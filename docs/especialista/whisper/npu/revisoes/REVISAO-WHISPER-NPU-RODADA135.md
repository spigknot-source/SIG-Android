# Revisão da Rodada 135 — Whisper NPU (Integração na `main` local e fecho de governança, sem release)

- **Data:** 2026-11-23 (America/Sao_Paulo).
- **Ordem auditada:** [PROMPT-WHISPER-NPU-RODADA135.md](<../prompts/PROMPT-WHISPER-NPU-RODADA135.md>).
- **Relatório auditado:** [RELATORIO-WHISPER-NPU-RODADA135.md](<../relatorios/RELATORIO-WHISPER-NPU-RODADA135.md>) (`e600f223…`, `.txt` byte-idêntico).
- **EV selada auditada:** [SELO-R135.json](<../evidencias/evidencias-rodada135-2026-11-23/SELO-R135.json>).
- **Auditoria independente (bruto):** [AUDITORIA-INDEPENDENTE-R135.json](<./revisao-rodada135-2026-11-23/AUDITORIA-INDEPENDENTE-R135.json>).

## Veredito

**ACEITA COM RESSALVA OPERACIONAL NA WORKING TREE.**

O commit de integração **`4bf079e1060b1c0e49fba5853d0bb0e275731186`** na `main` local, o gate completo (1.717 testes, 0 falhas, 0 erros, `lintDebug` rc=0, `validate-agent-harness` 211/211), o `app-debug.apk` gerado (`77330442…`), a cópia plana da R134 (`33c95238…`), a baseline final da 82 no PJA110 e o selo/layout da EV R135 estão **100% íntegros no bruto**. `origin/main` permanece intacto em `cd6fc00` (82 / 1.519), sem bump, tag, release, push ou alteração no R2.

**Ressalva operacional imediata (descoberta no bruto):** na restauração do backup de "WIP alheio" em T01, o executor restaurou **por cima do merge `4bf079e`** dois arquivos que não eram WIP alheio, mas **sobras antigas da própria frente Whisper NPU (R130)**:
1. `MODULE-MAP.md` (`blob d373383c…`, idêntico a `19a8127`/`4efa742` da R130) — removeu 3 entradas (`WhisperNpuFalha.kt`, `WhisperNpuDialogoPromocao.kt`, `WhisperNpuSnapshot.kt`), o que quebra `module-map-consistency`.
2. `app/src/main/java/br/gov/sp/pcsp/launcher/WhisperOrtHtpRota.kt` (`blob a3d6db7b…`, versão R130) — reverteu **384 linhas** do `HEAD` integrado `4bf079e`, removendo B1–B6, N1/N2/N4/N5, snapshots e migração de legado no disco.

O `app-debug.apk` já compilado (`app/build/outputs/apk/debug/app-debug.apk`, `77330442…`) **não foi afetado**, pois T02 rodou com stash temporário sobre a árvore limpa de `4bf079e`. Porém, **antes de qualquer novo build local ou da rodada de release**, esses dois arquivos devem ser restaurados para `HEAD`:
```powershell
git checkout -- MODULE-MAP.md app/src/main/java/br/gov/sp/pcsp/launcher/WhisperOrtHtpRota.kt
```
(preservando integralmente `PLANO-WHISPER-NPU.md` e todos os arquivos Granite; o backup original segue salvo em `D:\tmp\r135-wip-backup\`).

---

## Auditoria por tarefa (no bruto)

| Tarefa | Parecer | Comprovação independente |
|---|---|---|
| **T01** | **Aceita com ressalva operacional** | Ancestralidade `cd6fc00 → a9b1877 → bbd97fe → a077e55 → 2180ddf → 4bf079e` e `8f268b1 → 4bf079e` comprovada (`6/6`). Merge `--no-ff` limpo (`4bf079e`), conflito único em `RELATORIO-WHISPER-NPU-RODADA131.md` resolvido com `--ours` preservando o layout pós-reorg. Em `8f268b1..HEAD` (499 arquivos; 30 em `app/src/main/`): **0** arquivos proibidos (`UPDATE.md`, `app/build.gradle`, `NativeDependencyManager`, `QairtDependencyManager`, `Granite*`, `cpp/`, `native-dependencies/`, `AGENTS.md`, `.hermes-*`). `versionCode 82` / `versionName "1.519"` e `origin/main = cd6fc00` intocados. Ressalva: sobras R130 de `MODULE-MAP.md` e `WhisperOrtHtpRota.kt` restauradas por engano sobre o merge na working tree. |
| **T02** | **ACEITA** | Executado sobre árvore limpa de `4bf079e` (stash temporário): `app/build/test-results/testDebugUnitTest/` conferido no bruto com **182 XMLs, 1.717 testes, 0 falhas, 0 erros, 3 skipped**; `lintDebug` rc=0; `validate-agent-harness.ps1` `PASS: 2 etapa(s)` (`sig-module-map/v1 pass 211/211/0/0/0`); `validate-agent-harness.tests.ps1 -Quiet` rc=0 (0 bytes); `app-debug.apk` no disco (`11.062.653` bytes, SHA-256 `77330442…`) confere byte a byte com o selo. **Fecha definitivamente a ressalva R134-T02 (`2180ddf`).** |
| **T03** | **ACEITA** | Cópia plana R134 em `relatorios/RELATORIO-WHISPER-NPU-RODADA134.md|.txt` conferida **4/4 byte-idêntica** (`33c95238…`) contra a EV selada em `D:\tmp\r134\wt` (não editada). Baseline `T03/BASELINE-final-82.json` via `adb exec-out` no PJA110 (`1164a04`, CPH2747 recusado): APK `03b613b0…`, `1.519` (`82`), `whisper.xml 0511056c…`, `whisper_ort_htp.xml 0e6c0827…`, `ort_model_active a76c7fc77498b3f2`, `whisper-npu ["3"]`, `qairt ["v1"]`, `validade.ok=true`. **Fecha definitivamente a ressalva pós-`cancelamento` da R134.** |
| **T04** | **ACEITA** | Manifesto `MANIFESTO-SHA256.txt` conferido: **18/18 OK, 0 FAILED, 0 unlisted, 0 ciclo de hash**. `LISTA-SHA-R135.json`, `MANIFESTO-SHA256.txt`, `SIDECAR-R135.json` e `SELO-R135.json` na **raiz** da pasta da rodada. Relatório R135 **4/4 byte-idêntico** (`e600f223…`) em `comum/` e `relatorios/`. Raiz de `docs/especialista/whisper/npu/` limpa (apenas `INDEX.md`, `MAPA-ORGANIZACAO.csv`, `desfazer-organizacao.py`). Ledger `T04/EVENTOS-R135.jsonl`: 10 eventos, 3 reservas × 3 fins rc=0, 0 órfãs, 0 recusas, 0 APKs, 0 sessões, duração `1.163,6 s` (~19,4 min < 2 h). |

---

## Próximo passo

A `main` local (`4bf079e`) e o `app-debug.apk` (`77330442…`) estão prontos para o **teste prático do usuário**. Assim que o usuário concluir o teste prático e der o OK, abriremos a rodada de release (bump conforme `UPDATE.md`, limpeza prévia das duas sobras R130 na working tree caso ainda presentes, push e publicação sem mexer no R2), seguida pelas frentes **Vulkan** (com arquivos organizados em subpastas tipificadas de `docs/especialista/whisper/vulkan/`) e **OnePlus 15 (SM8850)**.
