# RELATORIO-WHISPER-TESTES-T10-R2 — fechamento quantitativo host-only (R1-1 a R1-5)

## 1. Resumo executivo e veredito

R2 host-only sana R1-1 a R1-5 sem tocar selados/app: `scripts/t10_r2_consolidar.py` novo
+ 12 testes de integração RED→GREEN OK; `BENCH-WHISPER-T10-R2-VELOCIDADE` (101 grupos
arquivo pronto + suplemento branco 78) e `BENCH-WHISPER-T10-R2-CONFORMIDADE`
(219 canônicas: EXEC 218 + QAR 1 → FORA 194 / NAO_MEDIDO 24); checks PASS 66/66
sobre dados reais com 14 mismatches explícitos (replays sem correlação, nunca dobrados
em 0). B1/B2/B3 permanecem `BLOQUEADO (ADB unauthorized na T10)` por ordem do prompt
(sem ADB, sem CPH2747). Nenhuma correção de produção, default ou release liberada;
lab ≠ produção. Aguardar revisão do especialista; sem nova rodada de aparelho/código/publicação.

## 2. Estado inicial/final do aparelho e do lab

Sem consulta nesta R2 — informações do aparelho **não verificadas** (marcadas como tal).
Último estado conhecido (T10, `evidencias/T10/t10-ledger.jsonl`): PJA110
`100.114.88.45:5555` `unauthorized` em 2 tentativas; CPH2747 presente porém proibido
para Whisper. B1→B2→B3 pendentes até transporte PJA110 já autorizado; sem diagnosticar
autorização nem pedir interação no celular. Lab: WIP preservado (`git-status-antes.txt`
10882 linhas → `git-status-depois.txt` após entregáveis, mesmos `M` + apenas arquivos
novos `*T10-R2*`/`t10_r2_*` + pasta `evidencias/T10-R2/`); árvore da campanha segue
untracked; nenhum stash/stage/commit/push/assinatura/publicação.

## 3. O que executou por verificação de host e respectivos status/motivo

- A5 manifestos (host, sem ADB): T10 15/15 CONFORME; T08-R1 4/4; T09-R1 5/5;
T09b 34/35 +1 divergente (`INDEX.md` global, snapshot preservado) e 0 ausentes
(resolução raiz `app/...` + `docs/...`); T08/T09 originais historicamente substituídos
(vale R1). T02/T03 sem parecer formal → `aguarda revisão` (CSV/JSONL+erratas).
- A1/A2: 219 canônicas revalidadas coluna a coluna §6.4.1 por motor×hw pedido/efetivo×modelo
(rapido vs pesado, CPU puro small/turbo; HYBRID/NPU->CPU rápido); `b4-small-cpu-c1-r1/r2`
→NAO_MEDIDO e `b6-turbo-npu-c4`→FORA pelas regras gerais; 8 PERFIS como enriquecimento;
QAR 1 quarantined; 14 replays INCONCLUSIVOS.
- A3: S02 3 passos B REJEITADOS (CPP+recibo ORT); 12 UI-inf sem crédito (rota NAO_MEDIDO);
`b6-turbo-npu-c4` divergência explícita FORA; A/A-balanced-EOF sem crédito; htp-cpu só
comprovado (9/9 T09 COMPROVADO, T09b 0).
- A4: alias LONGO único (HYBRID 1 fria + 3 quentes; sem fantasma F-LONGO N=0); 78 branco
ao suplemento (Parar→resumo, nunca arquivo-headless); estratos E1/E2/E3; 101 grupos;
timer rtf por fonte declarado (T08 t_total/dur; T01/T02 t_transcribe/dur); comparações
só mesmo estrato/cronômetro/fixture.
- Testes: 12 integração RED→GREEN OK em tmp (duplicata, b4→FORA, S02 faltante, UI-inf
incompleto, balanced quebrado, F-LONGO fantasma, branco extra, oráculos extra, teto
pesado em rápido, vel duplicata, htp quebrado + zero check True); consolidador PASS
66/66. B1/B2/B3: não executados (sem ADB nesta R2).

## 4. Métricas e links para tabelas R2, contagens por motor×hw pedido/efetivo×modelo, classes §6.4.1 e VAD

- Velocidade: `benchmarks/BENCH-WHISPER-T10-R2-VELOCIDADE.{md,csv}` (101 grupos: T01 E1 +
T02 E2 + T08 E1/E3; cronômetro e timer por linha; threads perfil vs efetivos) +
`BENCH-WHISPER-T10-R2-BRANCO-SUPLEMENTO.csv` (78, Parar→resumo). Por estrato e origem
gerados do disco; exclusões preservadas (RECUSADO OpenCL turbo, ANR DEF-WCPP-006,
warmups/controles).
- Conformidade: `benchmarks/BENCH-WHISPER-T10-R2-CONFORMIDADE.{md,csv}` (219; EXEC
FORA 194 / NAO_MEDIDO 24 + QAR 1; DENTRO 0 estrito). Resumo motor×hw pedido×hw efetivo×modelo
com N_exec/DENTRO/FORA/NAO_MEDIDO/QAR e população EXEC/QAR/REF/ENR/PLAN; b4/b6 detalhados;
A3 com listas nominais (S02 3, UI-inf 12, replays 14, vazios 1, A/A 2 grupos, htp 9/9).
- VAD: efetivo por `strategy_desc` (B0/C1/C2/c2_700), WCPP por perfil T04 (nunca N/A);
0 NAO_MEDIDO inexplicados. `dwer_provado` só pareado (mesma fixture+audio+n_ref+B0);
DWER>+1pp pareado→FORA. Trilha: `evidencias/T10-R2/trilha-entrada.jsonl` (398 vínculos
conf+vel+sup com path+SHA, recibo ou NAO_MEDIDO com motivo, T04 0/1→CPU/Vulkan).

## 5. Achados DEF-* e, separadamente, defeitos do instrumento R1-1 a R1-5

- Catálogo 21 fichas mantido (ver `ADENDA-PLANO-CORRECAO-T10-R2.md`): O1
002/007/008/009/011 + ORT-001/003/006; O2 001/006/012/013 + ORT-002/005/007; O3
003/004/005/010/014 + ORT-004; cada ficha com Onda/Observável/RED/Positivo/Negativo/
Fronteira/GREEN/Regressões/Escopo APK; errata das 5 trocadas (001 meio-fala parcial,
003 3 relógios, 004 WER tiny/base, 010 output_file_name oculto, ORT-002 files root-owned);
decisões T10 para 002/011/ORT-001/003/006/007 preservadas. Severidade inalterada.
- Instrumento R1-1 a R1-5 sanados (ver `ADENDA-CONSOLIDACAO-T10-R2.md`): R1-1 49+ FORA
restaurados (136→194) sem hardcode; R1-2 unicidade 219/219 e 101/101 + MDs 100% gerados;
R1-3 0 check True, htp/UI-inf/S02/replays/vazios/AA/T08-139-139/T09b-34-35/trilha-398;
R1-4 12 integração RED→GREEN via pipeline real em tmp; R1-5 21 fichas completas.
Checks verdes = detector funcionando, nunca células verdes.

## 6. Comandos e exit codes efetivamente obtidos

- `python docs/especialista/whisper/testes/scripts/t10_r2_consolidar.py` → `R2: vel=101
sup=78 conf=219 (EXEC=218 QAR=1)` + `checks: PASS (66/66); mismatches=14` (rc=0).
- `python docs/especialista/whisper/testes/scripts/t10_r2_consolidar_test.py -q` →
`Ran 12 tests OK` (rc=0; ~16–18 s; cada teste executa `executar_pipeline` em tmp).
- `python C:\Temp\check_selados.py` (antes) → T10 15/15, T08-R1 4/4, T09-R1 5/5,
T09b 34/35 (só INDEX.md global), T10-R1 17/17 (rc=0).
- `git status --porcelain -uall` → antes 10882 linhas e depois após entregáveis
(ver `evidencias/T10-R2/git-status-*.txt`); diff zero edição em `app/`, zero edição
em selados, apenas novos `*T10-R2*`/`t10_r2_*`.
- Re-hash do disco para `MANIFESTO-T10-R2.sha256` → validado 100% (excluído o próprio
manifesto); sem ADB/build/publicação (host-only).

## 7. Desvios, limitações e recortes retidos

- Sem ADB nesta R2 (prompt §0 e parecer R1): B1/B2/B3 bloqueados, sem reexecutar
benchmarks no aparelho, sem usar CPH2747; sem diagnosticar autorização nem pedir
interação. Lab ≠ produção sempre.
- Pesados nunca DENTRO sem série 1 Hz vinculada (lag/deriva + churn/cadência exigem
prova temporal ausente nos CSVs) — leitura estrita, não pessimismo; DENTRO 0.
- DWER só pareado (mesma fixture+audio+n_ref+B0); C1/C5 com bytes diferentes descritivo.
- T02/T03 seguem `aguarda revisão` (sem parecer formal; CSV/JSONL+erratas).
- Bloco 7 turbo 4 planejados `NAO_MEDIDO (ambiente)`; PERFIS WER-only; B0 só referência.
- Nenhum teste usa áudio real; sem alterar `app/`, pacotes, APKs, defaults ou dependências.

## 8. Confirmações: anti-wipe, nenhuma edição de produção/publicação, zero check True e preservação do WIP/histórico

- Anti-wipe: sem `uninstall`/`pm clear`/`connectedDebugAndroidTest` no launcher; `b8-s07-r1`
BLOQUEADO anti-wipe segue NAO_MEDIDO (não vira PASS); kill-9 não executado.
- Nenhuma edição de produção/publicação: sem stash/stage/commit/push/assinatura/release;
sem alterar `app/`, pacotes, APKs, defaults ou dependências; sem build Android.
- Zero `check(..., True, ...)` e zero tautologia (`>=0`, `in {}`) em
`t10_r2_consolidar.py` (verificado por grep; 66 checks todos falseáveis).
- Preservação WIP/histórico: selados T01–T10-R1 byte a byte intactos (T10 15/15,
T08-R1 4/4, T09-R1 5/5, T09b 34/35, T10-R1 17/17); antes→depois zero edição em
selados e `app/`; apenas arquivos novos R2; validação no script antes de gravar
(alvos com prefixo T10-R2).

## 9. Pendências: sondas B1→B2→B3 só com ADB já autorizado; critérios para a campanha de correção futura

- B1→B2→B3 da T10 seguem `BLOQUEADO (ADB unauthorized na T10)` até existir transporte
PJA110 já autorizado; não repetir tentativas sem mudança de condição nem solicitar
interação no aparelho.
- Correção futura por ficha (ver adenda R2): RED reproduzível + Positivo/Negativo/
Fronteira + GREEN objetivo + regressões nos menores + escopo lab/produção, com 6 gates
(`:app:testDebugUnitTest`, `:app:lintDebug`, `:app:assembleDebug`,
`-PwhisperLab=true :app:assembleDebug`, `validate-agent-harness -Quiet`,
`check-module-map -Quiet`); cada ficha só fecha com RED+GREEN+gates+evidência; sem mudar
default/release sem aprovação.

## 10. Arquivos produzidos e manifesto MANIFESTO-T10-R2.sha256 verificado

- `scripts/t10_r2_consolidar.py` e `scripts/t10_r2_consolidar_test.py`
- `benchmarks/BENCH-WHISPER-T10-R2-VELOCIDADE.{md,csv}`,
`benchmarks/BENCH-WHISPER-T10-R2-BRANCO-SUPLEMENTO.csv`,
`benchmarks/BENCH-WHISPER-T10-R2-CONFORMIDADE.{md,csv}`
- `relatorios/ADENDA-CONSOLIDACAO-T10-R2.md` e `relatorios/ADENDA-PLANO-CORRECAO-T10-R2.md`
- `evidencias/T10-R2/` (`git-status-antes.txt`, `git-status-depois.txt`,
`t10-r2-ledger.jsonl`, `t10_r2_consolidar_checks.txt`, `trilha-entrada.jsonl`,
`listas-a3.md`, `INDEX.md`)
- `relatorios/RELATORIO-WHISPER-TESTES-T10-R2.md` (este arquivo; 10 itens §8 em ##1.–##10.,
relido do disco na integra, sem corte).
- `manifestos/MANIFESTO-T10-R2.sha256` (re-hash do disco após todas as gravações,
validado 100%, excluído o próprio manifesto).
