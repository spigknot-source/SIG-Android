# Campanha de testes — Whisper local (SIG Android)

Plano: [planos/PLANO-TESTES-WHISPER.md](planos/PLANO-TESTES-WHISPER.md)
Aparelho: PJA110 / SM8550 — `adb connect 100.114.88.45:5555`

| Pasta | Conteúdo |
|---|---|
| `planos/` | plano mestre |
| `prompts/` | prompts das rodadas (especialista) |
| `revisoes/` | pareceres sobre cada rodada (especialista) |
| `relatorios/` | relatórios das rodadas (executor) |
| `evidencias/T<NN>/` | evidências brutas por rodada (executor) |
| `benchmarks/` | tabelas de velocidade/qualidade (executor) |
| `defeitos/` | fichas `DEF-*` e índice (executor) |
| `fixtures/` | manifesto e referências das fixtures (áudio fora do git) |
| `scripts/` | scripts de host da campanha |
| `manifestos/` | SHA-256 dos entregáveis por rodada |
| `checklists/`, `handoffs/` | apoio |

## Rodadas

| Rodada | Fase | Tema | Prompt | Relatório | Revisão | Estado |
|---|---|---|---|---|---|---|
| T01 | A — Whisper.cpp | Abertura, provisionamento, harness, smoke, sonda do bug de texto | [prompt](prompts/PROMPT-WHISPER-TESTES-T01.md) | [relatório](relatorios/RELATORIO-WHISPER-TESTES-T01.md) | [revisão](revisoes/REVISAO-WHISPER-TESTES-T01.md) | **aceita com ressalvas** |
| T02 | A | Benchmark de velocidade (arquivo pronto, curto e longo) | [prompt](prompts/PROMPT-WHISPER-TESTES-T02.md) | [relatório](relatorios/RELATORIO-WHISPER-TESTES-T02.md) | — | **entregue parcial — aguarda revisão** |
| T03 | A | Integridade do texto exibido (bateria profunda) | [prompt](prompts/PROMPT-WHISPER-TESTES-T03.md) | [relatório](relatorios/RELATORIO-WHISPER-TESTES-T03.md) | — | **entregue — aguarda revisão** |
| T04 | A | Microfone branco e vermelho | — | [relatório](relatorios/RELATORIO-WHISPER-TESTES-T04.md) | [revisão](revisoes/REVISAO-WHISPER-TESTES-T04.md) | **aceita com ressalvas** |
| T05 | A | Robustez e ciclo de vida | [prompt](prompts/PROMPT-WHISPER-TESTES-T05.md) | [relatório](relatorios/RELATORIO-WHISPER-TESTES-T05.md) | [revisão](revisoes/REVISAO-WHISPER-TESTES-T05.md) | **aceita** |
| T06 | A | Consolidação Whisper.cpp | [prompt](prompts/PROMPT-WHISPER-TESTES-T06.md) | [relatório](relatorios/RELATORIO-WHISPER-TESTES-T06.md) · [consolidação](relatorios/CONSOLIDACAO-FASE-A.md) | [revisão](revisoes/REVISAO-WHISPER-TESTES-T06.md) | **aceita com ressalva** |
| T07 | B — Onnx RT | Bloqueio “Instale ou ative…” e provisionamento | [prompt](prompts/PROMPT-WHISPER-TESTES-T07.md) | [relatório](relatorios/RELATORIO-WHISPER-TESTES-T07.md) | [revisão](revisoes/REVISAO-WHISPER-TESTES-T07.md) | **aceita com ressalvas** |
| T08 | B | Benchmark de velocidade Onnx RT | [prompt](prompts/PROMPT-WHISPER-TESTES-T08.md) | [relatório](relatorios/RELATORIO-WHISPER-TESTES-T08.md) | [revisão](revisoes/REVISAO-WHISPER-TESTES-T08.md) | **aceita** (A.0 cumprido na T09) |
| T09 | B | Texto + microfones no Onnx RT | [prompt](prompts/PROMPT-WHISPER-TESTES-T09.md) | [relatório](relatorios/RELATORIO-WHISPER-TESTES-T09.md) | [revisão](revisoes/REVISAO-WHISPER-TESTES-T09.md) | **aceita com ressalvas** (Blocos 2–5 válidos; A.0/T09b para saneamento + Blocos 1/6/7/8/9/10) |
| T09b | B | Saneamento T09 + UI, texto, silêncio, oráculos, perfis e sonda | [prompt](prompts/PROMPT-WHISPER-TESTES-T09b.md) | [relatório](relatorios/RELATORIO-WHISPER-TESTES-T09b.md) | [revisão](revisoes/REVISAO-WHISPER-TESTES-T09b.md) | **aceita parcialmente no lab** (P0 com lacunas) |
| T10 | A+B | Consolidação, diligências focais e plano de correção | [prompt](prompts/PROMPT-WHISPER-TESTES-T10.md) | [relatório](relatorios/RELATORIO-WHISPER-TESTES-T10.md) | [revisão](revisoes/REVISAO-WHISPER-TESTES-T10.md) | **host aceito parcialmente**; fechamento quantitativo retido; B1–B3 bloqueados (ADB) |
| T10-R1 | A+B | Saneamento da consolidação e adenda ao plano (host, sem ADB) | [prompt](prompts/PROMPT-WHISPER-TESTES-T10-R1.md) | [relatório](relatorios/RELATORIO-WHISPER-TESTES-T10-R1.md) | [revisão](revisoes/REVISAO-WHISPER-TESTES-T10-R1.md) | **retida para R2** (R1-1 a R1-5); selados preservados |
| T10-R2 | A+B | Fechamento quantitativo e plano das 21 fichas (host, sem ADB) | [prompt](prompts/PROMPT-WHISPER-TESTES-T10-R2.md) | [relatório](relatorios/RELATORIO-WHISPER-TESTES-T10-R2.md) | [revisão](revisoes/REVISAO-WHISPER-TESTES-T10-R2.md) | **aceita com ressalva sanada no parecer**; fechamento quantitativo concluído; B1–B3 movidos para T10-B |
| T10-B | A+B | Diligências focais no PJA110 (B1 → B2 → B3) | [prompt](prompts/PROMPT-WHISPER-TESTES-T10-B.md) | [relatório](relatorios/RELATORIO-WHISPER-TESTES-T10-B.md) | [revisão](revisoes/REVISAO-WHISPER-TESTES-T10-B.md) | **aceita com ressalvas**; diagnóstico encerrado; nova ficha [DEF-ORT-008](defeitos/DEF-ORT-008.md); O1 = 9 fichas |

## Campanha de correção — Onda O1

Plano: [planos/PLANO-CORRECAO-O1.md](planos/PLANO-CORRECAO-O1.md) — 9 fichas em 3 rodadas.

| Rodada | Fichas | Prompt | Relatório | Revisão | Estado |
|---|---|---|---|---|---|
| O1-R1 | `DEF-ORT-008`, `001`, `003`, `006` | [prompt](prompts/PROMPT-WHISPER-CORRECAO-O1-R1.md) | [relatório](relatorios/RELATORIO-WHISPER-CORRECAO-O1-R1.md) | [revisão](revisoes/REVISAO-WHISPER-CORRECAO-O1-R1.md) | **aceita com ressalvas**; 4 fichas `CORRIGIDA_NO_LAB`; 6/6 gates |
| O1-R2 | `DEF-WCPP-002`, `007`, `008`, `009` + instrumento S02 | [prompt](prompts/PROMPT-WHISPER-CORRECAO-O1-R2.md) | [relatório](relatorios/RELATORIO-WHISPER-CORRECAO-O1-R2.md) | [revisão](revisoes/REVISAO-WHISPER-CORRECAO-O1-R2.md) | **aceita com ressalvas**; 007/008/009 corrigidas; 002 parcial; nova [DEF-WCPP-015](defeitos/DEF-WCPP-015.md) (diagnóstico na revisão §2) |
| O1-R3 | `DEF-WCPP-015`, `DEF-WCPP-011`, resíduos O1-R1 + aceite da O1 | [prompt](prompts/PROMPT-WHISPER-CORRECAO-O1-R3.md) | [relatório](relatorios/RELATORIO-WHISPER-CORRECAO-O1-R3.md) | [revisão](revisoes/REVISAO-WHISPER-CORRECAO-O1-R3.md) | **rodada aceita; Onda O1 não fechada**: 015/011 corrigidas; regressão [DEF-ORT-009](defeitos/DEF-ORT-009.md) (diagnóstico na revisão §2); matriz manual |
| O1-R4 | Fechamento: `DEF-ORT-009`, NPU do ORT, matriz gerada da evidência, veredito único | [prompt](prompts/PROMPT-WHISPER-CORRECAO-O1-R4.md) | [relatório](relatorios/RELATORIO-WHISPER-CORRECAO-O1-R4.md) | [revisão](revisoes/REVISAO-WHISPER-CORRECAO-O1-R4.md) | **rodada aceita; O1 `NAO_ACEITA`** (correto): 009/006/003/008 fechadas; nova [DEF-WCPP-016](defeitos/DEF-WCPP-016.md) (diagnóstico na revisão §2); 10 linhas "por desenho" refutadas |
| O1-R5 | `DEF-WCPP-016` + 10 pendências medíveis + veredito final da O1 | [prompt](prompts/PROMPT-WHISPER-CORRECAO-O1-R5.md) | [relatório](relatorios/RELATORIO-WHISPER-CORRECAO-O1-R5.md) | [revisão](revisoes/REVISAO-WHISPER-CORRECAO-O1-R5.md) | **aceita — Onda O1 `ACEITA_NO_LAB`** (58 PASS / 0 FAIL / 3 por desenho); código da O1 ainda não commitado |

## Entregas da T01 (2026-11-24)

| Entrega | Caminho |
|---|---|
| Relatório (10 itens do plano §8) | [relatorios/RELATORIO-WHISPER-TESTES-T01.md](relatorios/RELATORIO-WHISPER-TESTES-T01.md) |
| Benchmark smoke (4 modelos × 3 backends) | [benchmarks/BENCH-WHISPER-T01-SMOKE.md](benchmarks/BENCH-WHISPER-T01-SMOKE.md) · [.csv](benchmarks/BENCH-WHISPER-T01-SMOKE.csv) |
| Catálogo de defeitos | [defeitos/INDICE-DEFEITOS.md](defeitos/INDICE-DEFEITOS.md) — `DEF-WCPP-001..005`, `DEF-ORT-001` |
| Fixtures (origem, SHA, duração) | [fixtures/MANIFESTO-FIXTURES.md](fixtures/MANIFESTO-FIXTURES.md) |
| Harness reutilizável (T02–T05) | `scripts/t01_harness.py` + `scripts/t01_*.ps1` |
| Índice das evidências | [evidencias/T01/INDEX.md](evidencias/T01/INDEX.md) |
| Manifesto SHA-256 dos entregáveis | [manifestos/MANIFESTO-T01.sha256](manifestos/MANIFESTO-T01.sha256) |

Estado do aparelho ao fim da T01: launcher **intacto** (SHA-256 `3f083f72…c6a2`), 4 modelos ggml
provisionados no launcher e no lab, laboratório (`br.gov.sp.pcsp.whisperlab` + `.test`) instalado com a
`.so` v15. Nenhum commit, nenhuma publicação.

## Entregas da T02 (2026-11-25)

| Entrega | Caminho |
|---|---|
| Relatório (10 itens do plano §8) | [relatorios/RELATORIO-WHISPER-TESTES-T02.md](relatorios/RELATORIO-WHISPER-TESTES-T02.md) |
| Benchmark de velocidade (4 modelos × 3 backends × 2 perfis × curto/longo) | [benchmarks/BENCH-WHISPER-T02-VELOCIDADE.md](benchmarks/BENCH-WHISPER-T02-VELOCIDADE.md) · [.csv](benchmarks/BENCH-WHISPER-T02-VELOCIDADE.csv) |
| Defeito novo | [defeitos/DEF-WCPP-006.md](defeitos/DEF-WCPP-006.md) — ANR OpenCL |
| Driver de host reutilizável (T03–T05) | `scripts/t02_driver.py` + `scripts/spec-t02-*.json` |
| Runner de benchmark | `app/src/androidTest/.../T02BenchmarkTest.kt` |
| Índice das evidências | [evidencias/T02/INDEX.md](evidencias/T02/INDEX.md) |
| Manifesto SHA-256 dos entregáveis | [manifestos/MANIFESTO-T02.sha256](manifestos/MANIFESTO-T02.sha256) |

**Estado da T02:** matriz curta **completa** (24 células); matriz longa com **fase fria completa**
(11 células, 9 medidas) e **fase quente bloqueada por bateria** (13 %). Spec retomável em
`scripts/spec-t02-longa-quente-orc.json`. Nenhum commit, nenhuma publicação, launcher intacto.

**Achado de método que corrige a leitura da T01:** o produto libera o modelo ao fim de cada job
(`WhisperActivity.kt:3068`), então **não existe "quente" por reuso de contexto** — 218/218 repetições
da T02 recarregaram o modelo. A T01 também nunca mediu quente (39/39 com `model_cache_hit=false`).

## Entregas da T03 (2026-11-25)

| Entrega | Caminho |
|---|---|
| Relatório (10 itens do plano §8) | [relatorios/RELATORIO-WHISPER-TESTES-T03.md](relatorios/RELATORIO-WHISPER-TESTES-T03.md) |
| Benchmark de texto (15 cenários × 3 reps, oráculo de 6 fontes) | [benchmarks/BENCH-WHISPER-T03-TEXTO.md](benchmarks/BENCH-WHISPER-T03-TEXTO.md) · [.csv](benchmarks/BENCH-WHISPER-T03-TEXTO.csv) |
| Defeitos novos + DEF-WCPP-002 caracterizada | [defeitos/DEF-WCPP-007.md](defeitos/DEF-WCPP-007.md) · [008](defeitos/DEF-WCPP-008.md) · [009](defeitos/DEF-WCPP-009.md) · [010](defeitos/DEF-WCPP-010.md) · [002](defeitos/DEF-WCPP-002.md) (§8) |
| Índice de defeitos (+ seção T03) | [defeitos/INDICE-DEFEITOS.md](defeitos/INDICE-DEFEITOS.md) |
| Saneamento T02 (errata §3.5 + DEF-WCPP-006 5/5) | relatório T02 §3.5 · [ficha](defeitos/DEF-WCPP-006.md) · `evidencias/T03/tabela-35-gerada.md` |
| Driver de host + analisador + specs | `scripts/t03_driver.py`, `t03_analisar.py`, `spec-t03-*.json` |
| Runner de integridade | `app/src/androidTest/.../T03TextIntegrityTest.kt` |
| Índice das evidências | [evidencias/T03/INDEX.md](evidencias/T03/INDEX.md) |
| Manifesto SHA-256 dos entregáveis | [manifestos/MANIFESTO-T03.sha256](manifestos/MANIFESTO-T03.sha256) |

Estado do aparelho ao fim da T03: bateria 100 %, bateria ≤ 36 °C, launcher
**intacto** (nenhum `uninstall`/`pm clear`; só `install -r` no `.test` do lab).
Nenhum commit, nenhuma publicação. P03 `BLOQUEADO` documentado (20 evidências).

## Entregas da T04 (2026-11-25/26)

| Entrega | Caminho |
|---|---|
| Relatório (10 itens do §8 do prompt T04) | [relatorios/RELATORIO-WHISPER-TESTES-T04.md](relatorios/RELATORIO-WHISPER-TESTES-T04.md) |
| Baseline B0 (12 triplas, medianas) | [benchmarks/BENCH-WHISPER-T04-LIVE-B0.md](benchmarks/BENCH-WHISPER-T04-LIVE-B0.md) · [.csv](benchmarks/BENCH-WHISPER-T04-LIVE-B0.csv) |
| Matriz ao vivo + oráculos (73 run_ids, medianas + classe) | [benchmarks/BENCH-WHISPER-T04-LIVE.md](benchmarks/BENCH-WHISPER-T04-LIVE.md) · [.csv](benchmarks/BENCH-WHISPER-T04-LIVE.csv) |
| Microfone branco (11 run_ids, medianas) | [benchmarks/BENCH-WHISPER-T04-BRANCO.md](benchmarks/BENCH-WHISPER-T04-BRANCO.md) · [.csv](benchmarks/BENCH-WHISPER-T04-BRANCO.csv) |
| Fichas novas (reparo COMMITTED; turbo main_stall) | [defeitos/DEF-WCPP-011.md](defeitos/DEF-WCPP-011.md) · [DEF-WCPP-012](defeitos/DEF-WCPP-012.md) |
| Fichas atualizadas (001 taxa · 003 relógios · 004 WER · 005 definitivo · 009) | [defeitos/](defeitos/) + [ÍNDICE-DEFEITOS (seção T04)](defeitos/INDICE-DEFEITOS.md) |
| Fixture F-LIVE-C5 (121 s + ref + manifesto) | [fixtures/ref-F-LIVE-C5.txt](fixtures/ref-F-LIVE-C5.txt) · `MANIFESTO-FIXTURES.md` |
| Saneamento T03 (S05 OK=9; DEF-002 937) | relatório T03 · `DEF-WCPP-002.md` (sem reexecutar) |
| Runner + driver + analisador + manual + specs + manifesto | `scripts/t04_*.py/ps1`, `spec-t04-*.json`, `app/src/androidTest/.../T04LiveTest.kt` |
| Índice das evidências | [evidencias/T04/INDEX.md](evidencias/T04/INDEX.md) |
| Manifesto SHA-256 dos entregáveis (836 entradas, verificado) | [manifestos/MANIFESTO-T04.sha256](manifestos/MANIFESTO-T04.sha256) |

Estado do aparelho ao fim da T04: bateria 100 %, launcher **intacto** (nenhum
`uninstall`/`pm clear`/`connectedDebugAndroidTest` no launcher; só `install -r`
no `.test`). Nenhum commit, nenhuma publicação. 2 censuras documentadas
(`v-turbo-vk-c1`, `v-turbo-cpu-c4`).

## Entregas da T05 (2026-11-26)

| Entrega | Caminho |
|---|---|
| Relatório (10 itens do plano §8) | [relatorios/RELATORIO-WHISPER-TESTES-T05.md](relatorios/RELATORIO-WHISPER-TESTES-T05.md) |
| Revisão (aceita) | [revisoes/REVISAO-WHISPER-TESTES-T05.md](revisoes/REVISAO-WHISPER-TESTES-T05.md) |
| Benchmark de robustez (41/41 células, 7 blocos) | [benchmarks/BENCH-WHISPER-T05-ROBUSTEZ.md](benchmarks/BENCH-WHISPER-T05-ROBUSTEZ.md) · [.csv](benchmarks/BENCH-WHISPER-T05-ROBUSTEZ.csv) · [sessões](benchmarks/BENCH-WHISPER-T05-SESSOES.csv) · [térmica](benchmarks/BENCH-WHISPER-T05-TERMICA.csv) |
| Fichas novas (modelo inválido sem erro explícito; alucinação em silêncio) | [defeitos/DEF-WCPP-013.md](defeitos/DEF-WCPP-013.md) · [DEF-WCPP-014.md](defeitos/DEF-WCPP-014.md) |
| Índice de defeitos (+ seção T05 + saneamento T04) | [defeitos/INDICE-DEFEITOS.md](defeitos/INDICE-DEFEITOS.md) |
| Nota `C1-WER` (desalinhamento de referência T04) | [evidencias/T05/00-prevoo/nota-C1-WER.md](evidencias/T05/00-prevoo/nota-C1-WER.md) |
| Runner + driver + analisador + 7 specs | `app/src/androidTest/.../T05RobustezTest.kt`, `scripts/t05_driver.py`, `scripts/t05_analisar.py`, `scripts/spec-t05-b*.json` |
| Índice das evidências | [evidencias/T05/INDEX.md](evidencias/T05/INDEX.md) |
| Manifesto SHA-256 dos entregáveis (365 entradas, verificado) | [manifestos/MANIFESTO-T05.sha256](manifestos/MANIFESTO-T05.sha256) |

Estado do aparelho ao fim da T05: launcher **intacto**, modelos restaurados com
SHA-256 conferido (16/16), sem tombstone novo, nenhum commit/publicação.
**T05 aceita — T06 (consolidação da Fase A) liberada.**

## Entregas da T06 (2026-11-26)

| Entrega | Caminho |
|---|---|
| Consolidação da Fase A (§§1–7) | [relatorios/CONSOLIDACAO-FASE-A.md](relatorios/CONSOLIDACAO-FASE-A.md) |
| Relatório (10 itens do plano §8) | [relatorios/RELATORIO-WHISPER-TESTES-T06.md](relatorios/RELATORIO-WHISPER-TESTES-T06.md) |
| Gerador/validador reproduzível (PASS 64/64) | `scripts/t06_consolidar.py` |
| Tabelas consolidadas 1–5 (geradas) | [evidencias/T06/tabelas-consolidadas.md](evidencias/T06/tabelas-consolidadas.md) |
| Log das verificações + git status antes/depois | [evidencias/T06/](evidencias/T06/) |
| Manifesto SHA-256 dos entregáveis | [manifestos/MANIFESTO-T06.sha256](manifestos/MANIFESTO-T06.sha256) |

Estado ao fim da T06: aparelho **não tocado** (rodada de host); launcher e
modelos no estado final da T05; nenhum commit, nenhuma publicação.
**T06 aceita com ressalva documental menor — Fase A fechada; T07 (Onnx RT) liberada.**

## Entregas da T07 (2026-11-26)

| Entrega | Caminho |
|---|---|
| Relatório (10 itens do plano §8) | [relatorios/RELATORIO-WHISPER-TESTES-T07.md](relatorios/RELATORIO-WHISPER-TESTES-T07.md) |
| Tabelas geradas 1–7 + checks 13/13 | [evidencias/T07/tabelas-t07.md](evidencias/T07/tabelas-t07.md) · [evidencias/T07/t07-checks.txt](evidencias/T07/t07-checks.txt) |
| Fichas (DEF-ORT-001 provada; DEF-ORT-002 nova S2) | [defeitos/DEF-ORT-001.md](defeitos/DEF-ORT-001.md) · [defeitos/DEF-ORT-002.md](defeitos/DEF-ORT-002.md) · [índice](defeitos/INDICE-DEFEITOS.md) |
| Testes instrumentados Bloco 1–3 | pp/src/androidTest/.../T07OrtBloco1Test.kt, T07OrtBloco2Test.kt, T07OrtBloco3Test.kt |
| Analisador reproduzível | scripts/t07_analisar.py |
| Índice das evidências | [evidencias/T07/INDEX.md](evidencias/T07/INDEX.md) |
| Manifesto SHA-256 dos entregáveis (verificado) | [manifestos/MANIFESTO-T07.sha256](manifestos/MANIFESTO-T07.sha256) |

Estado ao fim da T07: launcher **intacto** (somente leitura); whisperlab com nativas v15 + QAIRT v1 + 4 ORT + 4 NPU provisionados; nenhum commit, nenhuma publicação.
**T07 aceita com ressalvas documentais menores — T08 (benchmark Onnx RT) liberada.**

## Entregas da T08 (2026-11-26)

| Entrega | Caminho |
|---|---|
| Relatório (truncado em §4 — reemissão §5–§10 no A.0 da T09) | [relatorios/RELATORIO-WHISPER-TESTES-T08.md](relatorios/RELATORIO-WHISPER-TESTES-T08.md) |
| Revisão (aceita tecnicamente; ressalva documental bloqueante) | [revisoes/REVISAO-WHISPER-TESTES-T08.md](revisoes/REVISAO-WHISPER-TESTES-T08.md) |
| Benchmark de velocidade Onnx RT (curto, longo, threads) | [benchmarks/BENCH-WHISPER-T08-ORT-VELOCIDADE.md](benchmarks/BENCH-WHISPER-T08-ORT-VELOCIDADE.md) · [.csv](benchmarks/BENCH-WHISPER-T08-ORT-VELOCIDADE.csv) |
| Ficha nova (`DEF-ORT-003`, S2 — `HYBRID` herdado em modelos menores) | [defeitos/DEF-ORT-003.md](defeitos/DEF-ORT-003.md) · [índice](defeitos/INDICE-DEFEITOS.md) |
| Runner + analisador | `app/src/androidTest/.../T08OrtBenchmarkTest.kt`, `scripts/t08_analisar.py` |
| Índice das evidências + checks (15/15) + ledger | [evidencias/T08/INDEX.md](evidencias/T08/INDEX.md) · [t08-checks.txt](evidencias/T08/t08-checks.txt) |
| Manifesto SHA-256 dos entregáveis (150/150 verificadas) | [manifestos/MANIFESTO-T08.sha256](manifestos/MANIFESTO-T08.sha256) |

Estado ao fim da T08: launcher **intacto**; 138/138 células admitidas (114 válidas + 24 warmups) + 1 controle; 0 fallback silencioso; nenhum commit, nenhuma publicação.
**T08 aceita tecnicamente com ressalva documental bloqueante — T09 (texto + microfones no Onnx RT + paridade §6.4.4e) liberada, condicionada ao passo A.0.**


## Entregas da T09 (2026-11-26/27)

| Item | Caminho |
|---|---|
| Relatório (10 seções §8) | [relatorios/RELATORIO-WHISPER-TESTES-T09.md](relatorios/RELATORIO-WHISPER-TESTES-T09.md) |
| Revisão (aceita com ressalvas; T09b liberada) | [revisoes/REVISAO-WHISPER-TESTES-T09.md](revisoes/REVISAO-WHISPER-TESTES-T09.md) |
| A.0 — T08 reemitida completa (10 seções) | [relatorios/RELATORIO-WHISPER-TESTES-T08.md](relatorios/RELATORIO-WHISPER-TESTES-T08.md) · truncado original em [evidencias/T08/relatorio-T08-truncado-original.md](evidencias/T08/relatorio-T08-truncado-original.md) |
| A.0 — checks R1 (17/17) + manifesto R1 | [evidencias/T08/t08-checks-r1.txt](evidencias/T08/t08-checks-r1.txt) · [manifestos/MANIFESTO-T08-R1.sha256](manifestos/MANIFESTO-T08-R1.sha256) |
| Benchmarks (gerados por `scripts/t09_analisar.py`) | [BRANCO](benchmarks/BENCH-WHISPER-T09-BRANCO.md) · [LIVE-B0](benchmarks/BENCH-WHISPER-T09-LIVE-B0.md) · [LIVE](benchmarks/BENCH-WHISPER-T09-LIVE.md) · [TEXTO](benchmarks/BENCH-WHISPER-T09-TEXTO.md) (+ `.csv` de cada) |
| Evidências | [evidencias/T09/INDEX.md](evidencias/T09/INDEX.md) · [t09-checks.txt](evidencias/T09/t09-checks.txt) (PASS 9/9) · `t09-ledger.jsonl` (236 linhas) |
| Runner + scripts | `app/src/androidTest/.../T09OrtLiveTest.kt`, `T09OrtFluxosTest.kt`; `scripts/t09_driver.py`, `scripts/t09_analisar.py`, `scripts/spec-t09-*.json` |
| Manifesto SHA-256 dos entregáveis (37/37 verificadas) | [manifestos/MANIFESTO-T09.sha256](manifestos/MANIFESTO-T09.sha256) |

Estado ao fim da T09: launcher de produção **não tocado**; 186 células válidas de inferência com recibo de rota
ORT (`CPU`/`NPU FP16`/`NPU W8A16`/`NPU→CPU`), `balanced=true` e `perdidas=0` em 107/107 células ao vivo,
0 reescritas de `COMMITTED`; paridade do ao vivo `PARIDADE_OK` nos eixos medidos; nenhum commit,
nenhuma publicação.
**T08 encerrada (A.0 aprovado); T09 aceita com ressalvas — rodada complementar T09b liberada antes da T10.**


## Entregas da T09b (2026-11-27, pronta para revisão — R1 saneamento + Blocos 1/8/9/6enx/7enx/10)

| Item | Caminho |
|---|---|
| Relatório (10 seções §8) | [relatorios/RELATORIO-WHISPER-TESTES-T09b.md](relatorios/RELATORIO-WHISPER-TESTES-T09b.md) (final; veredito: pronta para revisão) |
| Saneamento A.0 da T09 | `scripts/t09_analisar.py` corrigido (R1) · [evidencias/T09/t09-checks-r1.txt](evidencias/T09/t09-checks-r1.txt) (PASS 9/9) · [BENCH-WHISPER-T09-LIVE](benchmarks/BENCH-WHISPER-T09-LIVE.md) regenerado · errata no topo do relatório T09 · [manifestos/MANIFESTO-T09-R1.sha256](manifestos/MANIFESTO-T09-R1.sha256) (5/5) |
| Benchmarks T09b (gerados por `scripts/t09b_analisar.py`) | [TEXTO](benchmarks/BENCH-WHISPER-T09b-TEXTO.md) · [SILENCIO](benchmarks/BENCH-WHISPER-T09b-SILENCIO.md) · [ORACULOS](benchmarks/BENCH-WHISPER-T09b-ORACULOS.md) · [PERFIS](benchmarks/BENCH-WHISPER-T09b-PERFIS.md) (+ `.csv` de cada) |
| Evidências | `evidencias/T09b/` (`00-prevoo/`, `01-tela-def-ort/`, `06-oraculos/`, `07-perfis/`, `08-texto/`, `09-silencio/`, `10-sonda-producao/`) · `t09b-checks.txt` (PASS 10/10) · `t09b-ledger.jsonl` (109 linhas) · `git-status-depois.txt` |
| Runner + scripts | `app/src/androidTest/.../T09bOrtFluxosTest.kt` (novo; `T09OrtFluxosTest.kt` intacto); `scripts/t09b_*.py` |
| Fichas | [DEF-ORT-004](defeitos/DEF-ORT-004.md) · [DEF-ORT-005](defeitos/DEF-ORT-005.md) · [DEF-ORT-006](defeitos/DEF-ORT-006.md) · [DEF-ORT-007](defeitos/DEF-ORT-007.md) (candidato) · DEF-ORT-001/003 revalidadas · DEF-WCPP-014 reproduz no ORT |
| Manifesto SHA-256 dos entregáveis | `manifestos/MANIFESTO-T09b.sha256` (validado, 0 divergências) |

**T09b aceita parcialmente no lab** — [parecer do especialista](revisoes/REVISAO-WHISPER-TESTES-T09b.md). A.0 aceito; bloqueio do branco com pacote ORT inativo reproduzido. A troca ORT↔CPP do S02 não foi provada e a igualdade em A/A não prova frescor do texto. Preservado o [índice histórico selado](evidencias/T09b/INDEX-CAMPANHA-ENTREGA.md), correspondente à entrada `INDEX.md` no manifesto T09b.

**T10 liberada:** [prompt de consolidação A+B](prompts/PROMPT-WHISPER-TESTES-T10.md), com diligências focais para a tela, o microfone e o turbo NPU. Sem correção, mudança de default ou publicação.
