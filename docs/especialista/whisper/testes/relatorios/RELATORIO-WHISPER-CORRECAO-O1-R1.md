# RELATÓRIO — O1-R1 · Recusa visível, ativação no microfone, `HYBRID` sem troca silenciosa e hardware real

## 1. Resumo executivo e veredito por ficha

| Ficha | Veredito |
|---|---|
| DEF-ORT-008 | CORRIGIDA_NO_LAB |
| DEF-ORT-001 | CORRIGIDA_NO_LAB |
| DEF-ORT-003 | CORRIGIDA_NO_LAB |
| DEF-ORT-006 | CORRIGIDA_NO_LAB |

As 4 recusas/roteamentos passam a ser explícitos no lab `br.gov.sp.pcsp.whisperlab`, sem troca silenciosa e sem mensagem engolida. Prova de aparelho G1–G6: 6/6 PASS.

## 2. Estado inicial e final do aparelho e do lab

- Inicial (pré-voo `evidencias/O1-R1/00-prevoo/`): lab 1.519-lab v82 (2026-11-26, SHA `4f5cafe9…`), `active=773ded06d55ed782` (turbo), `whisper.xml` `ort_hardware=NPU`, `whisper_ort_htp.xml` falhas turbo=3 / small=1, `files/` `u0_a534:771`, bateria 100% / 20,6 °C, skin 37,6 °C, Thermal Status 0. Launcher 1.519 (2026-11-24) intacto.
- Instalado (C): `app-whisperlab-debug.apk` SHA `78d3dad3…` e, após o B4-fix, SHA `D1089E77…`, ambos com `install -r`; launcher segue 1.519 de 2026-11-24 (`aparelho/launcher-intacto.txt`, `depois-instalar.txt`).
- Final (`aparelho/02-estado-final.txt`): `active=773ded06d55ed782`, `whisper.xml` = pré-voo, `whisper_ort_htp.xml` falhas 3/1 intacto (não zerado — O2), térmica HAL 29,5 °C / Status 0. Restauração via `WhisperOrtPackageInstaller.ativar()` + prefs (`zrestore-r1` OK).

## 3. O que foi executado, ficha a ficha e célula a célula, com status e motivo

- B1 DEF-ORT-008: `WhisperLiveRecusaPolicy` puro + `liveRecusaTextoFinal`; recusa de carga preserva o motivo integral (com `FALHAS_CONSECUTIVAS` quando HTP), cancel continua cancelado; `completeLiveMicStop()` nunca escreve "finalizada" sem `model_ready`.
- B2 DEF-ORT-001: `WhisperOrtPackageDecision` único; arquivo/branco/vermelho oferecem ATIVAR (sem redownload, auto-inicia na mesma seleção) / BAIXAR / Bloquear com motivo; recusar mantém estado.
- B3 DEF-ORT-003: `WhisperHybridDecision` interno puro; HYBRID em menor recusa "NPU→CPU não existe para `<modelo>`" com escolha CPU/NPU (NPU só com pacote pronto); escolha salva a pref só no toque; turbo+HYBRID inalterado.
- B4 DEF-ORT-006: `hardwareDe` estendido (FP16/W8A16/htp/htp-cpu) + `rotuloEfetivo`/`comporHardware`; `prepareLive(onRotaEfetiva)`, `liveRotasEfetivas`/`liveModeloOrtId`, 6 cartões do ao vivo no efetivo (multirrota com `+`); B4-fix preservou `GPU (QNN enc) + CPU (dec)`.
- G1 (vermelho tiny inativo): oferta ATIVAR visível; após aceitar, `Ouvindo…`, `model_ready` + terminal; cartão `NPU (HTP FP16)`. PASS r4 (`G1/g1-r4.json`).
- G2 (branco tiny inativo): oferta ATIVAR; gravação + `NPU (HTP FP16)` Concluído. PASS (`G2/g2-r1.json`).
- G3 (vermelho turbo NPU falhas=3): `Erro no modelo: … FALHAS_CONSECUTIVAS`, nunca "finalizada"; cartão `indisponível` genuíno. PASS (`G3/g3-r1.json`).
- G4 (HYBRID+tiny, branco+vermelho): recusa explícita com CPU/NPU/Cancelar; pref intacta; CPU prossegue, Cancelar não inicia job. PASS duplo (`G4/g4b-r1.json`, `G4/g4v-r1.json`; desvio D1 documentado).
- G5 (vermelho base NPU): 51 s, 10 trechos, replay `cpu` à mostra; cartão `CPU+NPU (HTP FP16)`. PASS (`G5/g5-r1.json`).
- G6 (regressão): arquivo base CPU A→B SUCCESS/hw CPU + cartão CPU; vermelho base CPU cartão CPU. PASS (`G6/g6a-r1.json`, `G6/g6v-r1.json`).

## 4. Tabela RED → GREEN por ficha e células de aparelho

| Ficha | RED | GREEN |
|---|---|---|
| 008 | `red/b1-RED.log` EXIT 1 (`Unresolved WhisperLiveRecusaPolicy`) | `red/b1-GREEN.log` + `b1-GREEN-ampliado.log` EXIT 0 |
| 001 | `red/b2-RED.log` EXIT 1 (`Unresolved`) | `red/b2-GREEN-final.log` EXIT 0 |
| 003 | `red/b3-RED.log` EXIT 1 (`Unresolved`) | `red/b3-GREEN-final.log` EXIT 0 |
| 006 | `red/b4-RED.log` EXIT 1 (`Unresolved comporHardware`); `11-testDebugUnitTest-regates.log` 2 falhas (híbrido lab) | `red/b4-GREEN-final.log` EXIT 0; `b4-fix-GREEN3.log` EXIT 0; `11-testDebugUnitTest-final2.log` EXIT 0 (1848/0/0/3) |
| G1–G6 | RED T10-B (`b2-tela-inativo`, `b3-turbo-npu-c4-*`, `b2-hyb-tiny`, `b1-s08-tripla`, `b1-s01-base-cpu`) | 6/6 PASS (`aparelho/G1..G6/`, JSON + `-sessao.jsonl` + dump + logcat) |

## 5. Achados: fichas atualizadas, efeitos colaterais, defeito novo

- Nenhuma ficha selada foi editada; nenhum defeito novo aberto. Efeito colateral encontrado e corrigido dentro do escopo B4: composição multirrota devolvia `indisponível` (G1 r3) e a normalização ameaçava o rótulo `GPU (QNN enc) + CPU (dec)` (2 falhas no re-gate) — ambos corrigidos no seam com testes (`WhisperResumoComposicaoO1R1Test`, 5 casos).
- Desvio D1 (G4): pref `HYBRID` herdada gravada direto para simular herança do turbo (menu desabilita a opção); anterior restaurada; documentado em `G4/*.json`.

## 6. Comandos e exit codes reais

- `testDebugUnitTest` antes: EXIT 0 (1818/0/0/3). Final: EXIT 0 (1848/0/0/3) — `gates/11-testDebugUnitTest-final2.log`.
- `lintDebug` (GRADLE_OPTS 3g/768m): EXIT 0 — `gates/12-lintDebug-regates.log` (primeira invocação com `-D` quebrou por espaço; retry documentado).
- `assembleDebug`: EXIT 0; `-PwhisperLab=true assembleDebug`: EXIT 0 — `gates/13,14-regates.log`.
- `validate-agent-harness.tests.ps1 -Quiet`: EXIT 1 por WIP alheio (script modificado no antes + warning CRLF) — `gates/05-harness.log`; registrado, sem mexer em código alheio.
- `check-module-map.ps1 -Quiet`: EXIT 0 — `gates/16-modulemap-regates.log`.
- Instalação: `adb -s 100.114.88.45:5555 install -r` do APK lab (SHA `78d3dad3…`, depois `D1089E77…` pós-fix); launcher intacto.

## 7. Desvios do prompt e por quê

- D1 (G4): herança HYBRID simulada por gravação direta da pref (menu bloqueia a opção inválida por desenho); anterior restaurada e documentada; sem impacto no produto.
- G5 com fallback `cpu` à mostra (composição `CPU+NPU (HTP FP16)`): é o contrato B4 (sem esconder fallback), não desvio.
- Re-gates 1–4+6 após o B4-fix (árvore mudou pós-gates): exigido pelo próprio fechamento; harness segue 1 por WIP alheio.

## 8. Confirmações: anti-wipe, launcher intacto, zero publicação, WIP alheio preservado, sem commit

- Sem `uninstall`/`pm clear`/`connected*Test`; só `install -r` em whisperlab/.test; CPH2747 intocado; `whisper_ort_htp.xml` inalterado.
- Launcher 1.519/2026-11-24 intacto antes/depois. Zero stage/commit/stash/push/publicação; `git-status-antes/depois` arquivados; patch próprio contra a baseline; WIP alheio (inclui Granite E7-R26..31 e harness modificado) não revertido nem formatado.

## 9. Pendências para O1-R1? Não há — para O1-R2 e O2

- O1-R2: `DEF-WCPP-002/007/008/009` (+ conserto do instrumento S02), `DEF-WCPP-011` + regressão/aceite O1.
- O2 (com HTP 3 preservada): memória de falhas visível (motivo + "tentar NPU de novo", expiração/reset), sem desligar a NPU para sempre em silêncio; `DEF-ORT-007` segue com hipótese aberta.

## 10. Lista de arquivos produzidos + manifesto

- Código: `WhisperLiveRecusaPolicy.kt`, `WhisperOrtPackageDecision.kt`, `WhisperHybridDecision.kt` (+ `WhisperResumo.kt`, `WhisperOrtRoute.kt`, `WhisperActivity.kt`, `MODULE-MAP.md`).
- Testes: `WhisperLiveRecusaPolicyTest`, `WhisperOrtPackageDecisionTest`, `WhisperHybridDecisionTest`, `WhisperResumoEfetivoO1R1Test`, `WhisperResumoComposicaoO1R1Test`; runner de aparelho `O1R1DeviceTest.kt` (novo, históricos intactos).
- Evidências: `evidencias/O1-R1/` (`00-prevoo/`, `baseline/`, `red/`, `gates/`, `aparelho/G1..G6/`, `git-status-*.txt`, `patch-proprio.diff`, `o1r1-ledger.jsonl`, `o1r1-checks.txt`, `INDEX.md`) + `manifestos/MANIFESTO-O1-R1.sha256` (re-hash validado 100%).
