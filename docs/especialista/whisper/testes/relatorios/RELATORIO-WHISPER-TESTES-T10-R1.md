# RELATORIO-WHISPER-TESTES-T10-R1 — saneamento host-only (A1–A5)

## 1. Resumo executivo e veredito

R1 host-only saneia o instrumento sem tocar selados: `scripts/t10_r1_consolidar.py`
novo + 17 testes host OK; `BENCH-WHISPER-T10-R1-VELOCIDADE` (101 grupos arquivo
pronto + suplemento branco 78) e `BENCH-WHISPER-T10-R1-CONFORMIDADE`
(219 canônicas: EXEC 218 + QAR 1 → FORA 136 / NAO_MEDIDO 82); checks
**PASS 57/57** sobre dados reais com 14 mismatches explícitos (replays sem
correlação, nunca dobrados em 0). B1/B2/B3 não executados nesta rodada por ordem
do prompt (sem ADB): `BLOQUEADO (ADB unauthorized na T10)`. Nenhuma correção de
produto, default ou release liberada; lab ≠ produção.

## 2. Estado inicial/final do aparelho e do lab

Sem consultanesta R1 — informações de aparelho **não verificadas**. Último estado
conhecido (T10, `evidencias/T10/t10-ledger.jsonl#L2-L5`): PJA110
`100.114.88.45:5555` `unauthorized` em 2 tentativas (02:30 BRT 28/11/2026);
CPH2747 presente mas proibido para Whisper. B1→B2→B3 pendentes até transporte
PJA110 já autorizado; sem diagnosticar autorização nem pedir interação no celular.
Lab: 41 `M` + resto untracked preservados; árvore da campanha segue untracked.

## 3. O que executou por célula ou verificação de host e respectivos status/motivo

- A5 manifestos: T10 15/15 CONFORME; T08-R1 4/4; T09-R1 5/5; T09b 34/35 (só INDEX
  global); originais T08/T09 historicamente substituídos (vale R1). T02/T03 sem
  parecer formal → `aguarda revisão` (CSV/JSONL + errata `t03_errata_t02_35.py`).
- A1/A2: 219 canônicas revalidadas coluna a coluna; `b4-small-cpu-c1-r1/r2`
  DENTRO→NAO_MEDIDO; 8 PERFIS como enriquecimento (não +8 linhas); QAR 1
  quarantined; 14 replays INCONCLUSIVOS.
- A3: S02 3 passos B REJEITADOS; 12 UI-inf sem crédito; `b6-turbo-npu-c4`
  divergência explícita FORA; A/A-balanced-EOF sem crédito; htp-cpu só comprovado.
- A4: alias LONGO único (HYBRID 1 fria 0,078 + 3 quentes mediana 0,069); 78 branco
  ao suplemento (Parar→resumo); estratos E1/E2/E3; 101 grupos + 78 suplemento.
- Testes: 17 OK; consolidador PASS 57/57 (2ª rodada; 1ª FAIL 56/57 por check
  estreito corrigido). B1/B2/B3: não executados (sem ADB nesta R1).

## 4. Métricas e links para tabelas, classes da §6.4.1 e perfil VAD comprovado ou não medido por linha ao vivo

- Velocidade: `benchmarks/BENCH-WHISPER-T10-R1-VELOCIDADE.{md,csv}` (101 grupos:
  T01 E1 + T02 E2 + T08 E1/E3; cronômetro por linha; threads reais ORT NAO_MEDIDO)
  + `BENCH-WHISPER-T10-R1-BRANCO-SUPLEMENTO.csv` (78, Parar→resumo).
  Âncoras: turbo HYBRID LONGO fria RTF 0,078; quentes mediana 0,069.
- Conformidade: `benchmarks/BENCH-WHISPER-T10-R1-CONFORMIDADE.{md,csv}` (219;
  EXEC FORA 136 / NAO_MEDIDO 82 + QAR 1; DENTRO 0 estrito). Colunas §6.4.1–§6.4.6
  revalidadas; `dwer_provado` só pareado (mesma fixture + audio_ms + n_ref + B0);
  VAD efetivo por `strategy_desc` (B0/C1/C2/c2_700), WCPP por perfil T04;
  `b6-turbo-npu-c4` FORA com DEF-ORT-007; 12 UI-inf rota NAO_MEDIDO.
- Trilha: `evidencias/T10-R1/trilha-entrada.jsonl` (219 vínculos id→origem/SHA/rota).

## 5. Achados DEF-* e, separadamente, defeitos do instrumento A1–A5, com evidência e severidade de produto quando aplicável

Catálogo 21 fichas mantido (sem código nesta rodada; ver
`ADENDA-PLANO-CORRECAO-T10-R1.md`): 002 coesão job/gen/fixture em todas as saídas;
011 invariância COMMITTED; ORT-001 ativar-na-UI sem redownload; ORT-003 recusar
HYBRID inválido; ORT-006 resumo = recibo; ORT-007 hipótese aberta (causa: seleção/
admissão HTP/início/transporte). Severidade de produto: inalterada da T10 (ondas
O1>O2>O3 como rascunho). Instrumento A1–A5: sanados nesta R1 (ver
`ADENDA-CONSOLIDACAO-T10-R1.md` e `auditoria-A1-A5.md`); checks verdes = detector
funcionando, nunca células verdes.

## 6. Comandos e exit codes efetivamente obtidos

- `python docs/especialista/whisper/testes/scripts/t10_r1_consolidar_test.py -q` → `rc=0`, `Ran 17 tests OK`.
- `python docs/especialista/whisper/testes/scripts/t10_r1_consolidar.py` (1ª) → `rc=1`, `FAIL (56/57)` (check híbrido estreito).
- `python docs/especialista/whisper/testes/scripts/t10_r1_consolidar.py` (2ª) → `rc=0`, `PASS (57/57)`, `vel=101 sup=78 conf=219 (EXEC=218 QAR=1)`, `mismatches=14`.
- Nenhum `adb`, nenhum build Android, nenhum áudio real (host-only por ordem).

## 7. Desvios, limitações e recortes retidos

- Sem ADB nesta R1 (prompt §0): B1/B2/B3 não executados; aparelho não verificado.
- T02/T03 `aguarda revisão` (sem parecer formal; CSV/JSONL + erratas).
- Recibo/job/trecho por execução só quando o CSV dispõe; lacunas declaradas
  (`trilha-entrada.jsonl`), nunca completadas com outro APK/modelo/fase.
- 2 pulls turbo T09b seguem no aparelho (T10 §9); produção nunca validada
  (lab ≠ produção); threads reais ORT NAO_MEDIDO; scroll/visual/5-min-longas
  NAO_MEDIDO. DENTRO 0 reflete estrito (série/cadência não vinculada), não
  pessimismo.

## 8. Confirmações: anti-wipe, nenhuma edição de produção/publicação e preservação do WIP/histórico

Anti-wipe cumprido: nenhum `uninstall`/`pm clear`/`connectedDebugAndroidTest`
contra o launcher, nenhum `install -r` fora do lab, nenhum `force-stop` fora do
lab, CPH2747 intocado para Whisper, nenhum `kill-server`/reboot/root. Zero edição
de produção (`app/` intocado; só `scripts/t10_r1_consolidar*.py` novos e
`docs/especialista/whisper/testes/`). Zero publicação/escrita em git (sem commit,
push, tag, release, assinatura). Selados T01–T10 byte a byte intactos (A5);
R1 só em nomes/pasta distintos; `git-status-antes.txt` (10832 linhas) antes de
criar arquivos R1; WIP alheio (41 `M`) preservado.

## 9. Pendências: sondas B1→B2→B3 da T10 só com ADB já autorizado; critérios para a correção futura

- B1/B2/B3 device `BLOQUEADO (ADB unauthorized na T10)` até transporte PJA110 já
  autorizado; sem repetir tentativas sem mudança de condição.
- 2 JSONs turbo T09b no aparelho (`b7-v3Turbo-c1-c2_700-r1`, `b7-v3Turbo-c4-check-r1`)
  + pulls pendentes; DEF-WCPP-007/008 parciais; DEF-ORT-007 causa aberta;
  turbo-live-NPU 0/8 NAO_MEDIDO (ambiente).
- Correção futura por ficha: RED/positivo/negativo/fronteira → GREEN, seis gates
  (`testDebugUnitTest`, `lintDebug`, `assembleDebug`, `-PwhisperLab=true`,
  `validate-agent-harness -Quiet`, `check-module-map -Quiet`); sem defaults,
  sem promoção/release.

## 10. Arquivos produzidos e manifesto verificado

17 entradas em `manifestos/MANIFESTO-T10-R1.sha256` (LF, re-hash do disco,
validado após gravação; exclui o próprio manifesto):
`scripts/t10_r1_consolidar.py`, `scripts/t10_r1_consolidar_test.py`,
`benchmarks/BENCH-WHISPER-T10-R1-VELOCIDADE.{md,csv}`,
`benchmarks/BENCH-WHISPER-T10-R1-BRANCO-SUPLEMENTO.csv`,
`benchmarks/BENCH-WHISPER-T10-R1-CONFORMIDADE.{md,csv}`,
`relatorios/ADENDA-CONSOLIDACAO-T10-R1.md`,
`relatorios/ADENDA-PLANO-CORRECAO-T10-R1.md`,
`relatorios/RELATORIO-WHISPER-TESTES-T10-R1.md`,
`evidencias/T10-R1/git-status-{antes,depois}.txt`,
`evidencias/T10-R1/t10_r1_consolidar_checks.txt` (PASS 57/57),
`evidencias/T10-R1/t10-r1-ledger.jsonl` (13 eventos),
`evidencias/T10-R1/trilha-entrada.jsonl` (219),
`evidencias/T10-R1/auditoria-A1-A5.md`, `evidencias/T10-R1/INDEX.md`.
Histórico T01–T10 intacto; R1 selada aqui; parada após entrega, aguardando revisão.
