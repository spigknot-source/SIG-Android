# Granite Lab — E7 R52: confirmar o controle, sem forward

**F10 · tentativa `E7-R52-20261125`.** Primeiro crie `todo_write`: ler o APK instalado, comparar com o controle e, só se divergir, reinstalar o backup conferido. Leia o [parecer R51](<../pareceres/PARECER-E7-R51-20261125.md>).

Esta rodada não mede, não abre sessão e não executa forward. Não reinstale a sonda, não reabra CPU-2F, F01, ORT-CPU, A8, NPU, Vulkan, E8 ou E9, e não toque no Whisper.

## Prova

- No CPH2747 `100.108.27.64:5555`, sem assumir a tela: `pm path` de `br.gov.sp.pcsp.granitelab.e2r17` e SHA-256 do `base.apk` instalado. Arquive stdout e stderr. O controle exigido é `f4bc3435cf0b6787d0a50f1b46629093db7104d4ef37b0f304975ca835391f4`, 11.195.563 B. `versionName=e6r23` não distingue os APKs.
- Se o hash conferir, pare. Se divergir, reinstale somente o backup local `D:/Projetos/granite-lab/build/E7-R51-resultados-20261125/backup-controle/apk-controle-pre-r51.apk`, depois de recalcular o SHA no host. Confira de novo o `base.apk` no aparelho e arquive as duas saídas. Não lance a Activity.

**Relatório obrigatório:** `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R52-RELATORIO.md`, evidências em `evidencias/E7-R52/`, JSON schema v3 + `FormatChecker` e manifesto com o JSON na primeira linha e o Markdown coberto. Diga explicitamente qual hash ficou instalado. Sem isso, ORT-CPU não começa.
