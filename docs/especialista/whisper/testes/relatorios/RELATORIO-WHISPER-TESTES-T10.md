# RELATORIO-WHISPER-TESTES-T10 — consolidacao-base host-only (sem device)

Rodada T10, 100% host, sem adb util, sem tocar T01–T09b, sem git write.
Leituras fatiadas; bench e checks relidos do disco; lab intacto.

## 1. Resumo executivo e veredito

Consolidacao-base entregue: 47/47 checks PASS em evidencias/T10/t10_consolidar_checks.txt,
18 testes OK, 269 linhas de conformidade por rep e 117 grupos de velocidade (115 N>0 + 2
NAO_MEDIDO). Medianas-ancora: WCPP base/cpu F-CURTO RTF 0.495 WER 0.526; ORT base/CPU CURTO
RTF 0.095 WER 0.263. Texto/UX: oraculos T03 70/97, branco T04 22/22, ORT parciais 007/008,
009/010 nao revalidadas. Conformidade §6.4.1: DENTRO 2, FORA ~213, NAO_MEDIDO ~54 em 269 linhas.
Secao B (device) BLOQUEADA por ADB unauthorized. Veredito: pronta para revisao do especialista,
sem afirmacao alem do disco, sem default/release tocados.

## 2. Estado inicial e final do aparelho e do lab

Inicial: PJA110 100.114.88.45:5555 esperado para B1/B2/B3; CPH2747 presente na bancada mas
proibido para Whisper; lab T01–T09b selado; 2 pulls turbo T09b pendentes no aparelho.
Final: PJA110 unauthorized em 2 tentativas (02:30 BRT 28/11/2026), nenhuma celula device
executada; lab intacto, nenhum T01–T09b editado; SHAs dos artefatos de entrada relidos do
disco sem divergencia de presenca/contagem; WIP preservado. Aparelho inalterado; nada
instalado, removido ou publicado pela T10.

## 3. O que foi executado celula por celula

Nenhuma celula device na T10. Executado no host: 47 checks do consolidar
(t10_consolidar_checks.txt: indice selado, checks T08 17/17, T09 9/9, T09b 10/10, leitura de
ledgers T02/T03/T08/T09/T09b, existencia de CSVs, unicidade exec-real 0 duplicadas, joins com
fonte_jsonl, escrita VELOCIDADE 117 grupos e CONFORMIDADE 269 linhas, 6 controles negativos
CN1–CN6 REJEITADOS, 2 varreduras CN2/CN3, mismatches 0, escrita dos .md 151/44 linhas).
18 testes OK (controles + varreduras + joins). 269 linhas de conformidade por rep com VAD provado.
B1/B2/B3: BLOQUEADO ADB (unauthorized), zero repeticao T02/T08/T09 no aparelho.

## 4. Metricas, benches e conformidade por classe

Benches gerados pelo consolidar:
- benchmarks/BENCH-WHISPER-T10-VELOCIDADE.md (151 linhas; 115 grupos N>0 + 2 NAO_MEDIDO;
  ORT 75, WCPP 40; regras: warmups/invalidos/duplicados/parciais fora da mediana, inferencia x
  e2e separados, cache provado x processo reaproveitado, threads reais ORT NAO_MEDIDO).
- benchmarks/BENCH-WHISPER-T10-CONFORMIDADE.md (44 linhas; N=269 por rep).
Classe §6.4.1: violacao comprovada vira FORA; sem violacao mas sem evidencia vira NAO_MEDIDO;
DENTRO so com todos os gates. Totais T10: DENTRO 2, FORA ~213, NAO_MEDIDO ~54 (269 linhas).
VAD: strategy_desc provado por rep; balanced nao prova texto/cauda/descarte; WER sem B0
equivalente nao da delta; C1/C5 com bytes diferentes e descritivo; B0 referencia sem classe.
Controles CN1–CN6 todos REJEITADOS como esperado; varredura NPU-pedido/CPU-efetivo 1 linha com
motivo fallback; branco/live ORT so contam com recibo ort-route (T08 138/138, T09 186/186,
T09b 75/75).

## 5. Achados DEF novos e atualizados

Catalogo T10: 21 fichas WCPP-001..014 + ORT-001..007. ORT-007 candidato causa aberta
(live NPU v3Turbo nao inicia em C1 longa; C4 com fallback cpu). Semente de paridade
diferente de DEF-ORT-002. Rotulo Hardware indisponivel (ORT-006) diferente de roteamento
(motor com recibo, so rotulo mente). Atualizacoes T09b (linhas 89–102 do indice):
DEF-ORT-001 revalidado na tela; DEF-ORT-003 reproduzido no ORT arquivo com rota CPU e recibo;
DEF-ORT-004 novo loop tiny-CPU F-PAR-B reproduzido 2/2; DEF-ORT-005 novo rascunho v3Turbo-CPU
live com lag p95 ~100 s; DEF-ORT-006 nova rotulo 100% rotas; DEF-ORT-007 candidato;
DEF-WCPP-007/008 parciais no ORT; DEF-WCPP-009/010 nao revalidados; DEF-WCPP-014 reproduz no
ORT 28/28. Ondas: O1 integridade/roteamento (002/007/008/009/011 + ORT-001/003/006),
O2 erro/recusa/estabilidade (001/006/012/013 + ORT-002/005/007),
O3 qualidade/silencio/polimento (003/004/005/010/014 + ORT-004). Validacao futura em producao
so definida, nunca executada; lab diferente de producao sempre.

## 6. Comandos e exit codes

Consolidar host: python scripts/t10_consolidar.py — rc=0 (47/47 PASS, escreve VELOCIDADE 117
grupos + CONFORMIDADE 269 linhas + .md 151/44). Suite de testes do consolidar — rc=0
(18 testes OK). Leitura de checks/benches do disco — rc=0 (sem edicao T01–T09b).
ADB: adb connect 100.114.88.45:5555 — unauthorized (2 tentativas 02:30 BRT 28/11/2026),
secao B BLOQUEADA; nenhum pull/exec device; CPH2747 nao usado para Whisper. Nenhum git write.

## 7. Desvios do plano

Host-only integral: sem T02/T08/T09 repetidos no aparelho; sem celula device; sem sondas
novas; sem re-medicao turbo-NPU (0/8 ambiente, Bloco 7). Threads reais ORT seguem NAO_MEDIDO
(nunca estimado). T02/T03 aguardam revisao formal (CSV/JSONL + erratas como insumo, nao
parecer). Producao nao validada. 2 pulls turbo T09b seguem pendentes por falta de ADB.
Nenhum desvio de escrita: T01–T09b intactos.

## 8. Confirmacoes e salvaguardas

Anti-wipe confirmado (BLOQUEADO na coluna motivo; S07 kill-9 nao executado na T10).
Zero dado de producao (so fixtures/headless/runner do lab). Zero publicacao (sem R2/release/
mirror; defaults §4 intactos). WIP preservado (nenhum stash/backup/restore necessario; 2 pulls
pendentes seguem no aparelho). Sem chave/segredo em artefato. Controles negativos CN1–CN6
confirmam que prova invalida e REJEITADA. Mismatches 0, nunca dobrados.

## 9. Pendencias e sugestoes de correcao

Pendencias: (a) B1/B2/B3 device BLOQUEADOS (requer ADB authorized); (b) 2 pulls turbo T09b
pendentes; (c) resumo/export pos-limpar (007), lastSession/Export pos-recreate e job LONGO
(008), lastSession/export/output_file_name (009/010) sem prova no runner — gap de instrumento;
(d) ORT-007 confirmar causa com motivo+escopo+roota; (e) T02/T03 pareceres formais; (f) producao
nunca validada. Sugestoes: seguir PLANO-CORRECAO-WHISPER.md em ondas O1>O2>O3 com criterio de
aceite por ficha e regressao RED->GREEN (assert exato + negativo + positivo + fronteira +
4 gates: testDebugUnitTest, lintDebug, validate-agent-harness -Quiet, check-module-map -Quiet),
sem mudar default/release; HYBRID replay so com motivo+escopo+roota; lab diferente de producao
em todo delta.

## 10. Lista de arquivos e manifesto

Entregáveis T10 (caminhos relativos a `docs/especialista/whisper/testes/`):
- `relatorios/CONSOLIDACAO-FASES-A-B.md` — consolidação velocidade/qualidade/texto/UX/conformidade/limites.
- `relatorios/PLANO-CORRECAO-WHISPER.md` — ondas O1>O2>O3, aceite e regressões RED→GREEN por ficha.
- `relatorios/RELATORIO-WHISPER-TESTES-T10.md` — este arquivo (10 títulos `## 1.`–`## 10.`).
- `benchmarks/BENCH-WHISPER-T10-VELOCIDADE.md` + `.csv` (117 grupos + cabeçalho = 118 linhas).
- `benchmarks/BENCH-WHISPER-T10-CONFORMIDADE.md` + `.csv` (269 linhas por rep + cabeçalho = 270 linhas).
- `scripts/t10_consolidar.py` — consolidador host (47 checks) + `scripts/t10_consolidar_test.py` (18 testes).
- `evidencias/T10/t10_consolidar_checks.txt` — stdout do consolidador (47/47).
- `evidencias/T10/t10-ledger.jsonl` — ledger host da T10 (consolidar + testes + 2 tentativas ADB).
- `evidencias/T10/t10-checks.txt` — 10 checks T10 (este selo, PASS 10/10).
- `evidencias/T10/INDEX.md` — índice do escopo T10.
- `evidencias/T10/git-status-antes.txt` + `git-status-depois.txt` — WIP antes/depois.
- `manifestos/MANIFESTO-T10.sha256` — selo SHA-256 (LF, validado 100%, 0 divergências).
Nenhum SHA inventado: todos relidos do disco.
