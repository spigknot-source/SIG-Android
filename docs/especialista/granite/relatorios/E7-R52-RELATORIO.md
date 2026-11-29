# Granite E7 R52 — controle devolvido por leitura, sem forward

**25/11/2026 · F10 · tentativa `E7-R52-20261125` · status: concluída para revisão.**
Ordem: [PROMPT-GRANITE-E7-R52-20261125.md](../prompts/PROMPT-GRANITE-E7-R52-20261125.md) ·
[parecer R51](../pareceres/PARECER-E7-R51-20261125.md) ·
[relatório R51](E7-R51-RELATORIO.md).
Esta rodada não mede, não abre sessão e não executa forward. Nenhuma sonda reinstalada, nenhuma frente vedada tocada (CPU-2F, F01, ORT-CPU, A8, NPU, Vulkan, E8, E9, Whisper).

## 0. Decisão

| Pergunta | Resposta |
|---|---|
| **Hash que ficou instalado?** | **`f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4`** (64 hex), `11.195.563 B`, pacote `br.gov.sp.pcsp.granitelab.e2r17`, `e6r23/12` |
| **Confere com o controle?** | **Sim.** Instalado == backup local `apk-controle-pre-r51.apk` (mesmo SHA e mesmos bytes, recalculado no host) == canônico E6-R23 |
| **Reinstalou?** | **Não** — proibido pelo próprio prompt quando confere; nenhuma `Activity` lançada |
| **Lacuna do parecer R51 fechada?** | **Sim para este instante.** A saída do `sha256sum` do `base.apk`, que faltava na R51, está agora arquivada com stdout/stderr |

**Ressalva:** o hash escrito no prompt R52 (`f4bc3435…db7104d4…`) tem 63 hex — falta um `1` (`...db71014d...` é o correto). O valor probante é o de 64 hex acima. `versionName=e6r23` não distingue os APKs.

## 1. Prova (leitura apenas, sem assumir a tela)

- `pm path` → `package:/data/app/~~2TDiEUYU1CKFeZU7VZ2UxA==/br.gov.sp.pcsp.granitelab.e2r17-Xg3X8NyyTk5OiNT8KqqGdw==/base.apk` ([stdout](../evidencias/E7-R52/E7-R52-pm-path-stdout.txt) · stderr vazio).
- `sha256sum base.apk` → `f4bc3435…391f4` ([stdout](../evidencias/E7-R52/E7-R52-sha256-stdout.txt) · stderr vazio).
- `stat -c %s` → `11195563` ([stdout](../evidencias/E7-R52/E7-R52-stat-size-stdout.txt)).
- `dumpsys package` → `versionName=e6r23`, `versionCode=12` ([dump](../evidencias/E7-R52/E7-R52-dumpsys-package-stdout.txt)).
- Backup recalculado no host → mesmo SHA, mesmos bytes ([SHA](../evidencias/E7-R52/E7-R52-backup-host-sha256.txt) · [stat](../evidencias/E7-R52/E7-R52-backup-host-stat.txt)).

## 2. Evidências

[Execução](../evidencias/E7-R52/E7-R52-EXECUCAO.md) ·
[Relatório JSON](../evidencias/E7-R52/E7-R52-report.json) ·
[Validação](../evidencias/E7-R52/E7-R52-report-validation.txt) ·
[Manifesto](../evidencias/E7-R52/E7-R52-SHA256.txt)

JSON schema v3 + `FormatChecker` (`erros=0`); manifesto com o JSON na primeira linha e este Markdown coberto.

Devolvido para parecer. **ORT-CPU pode prosseguir a partir deste selo.**
