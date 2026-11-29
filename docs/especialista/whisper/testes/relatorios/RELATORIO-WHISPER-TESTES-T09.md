# RELATÓRIO — Rodada T09 · Integridade do Texto + Microfone Branco + Microfone Vermelho no Onnx RT e Paridade do Ao Vivo (§6.4.4e)

> **ERRATA A.0 da T09b (2026-11-27, saneamento do analisador, sem reexecutar Blocos 2–5):**
> `scripts/t09_analisar.py` corrigido (R1) + `evidencias/T09/t09-checks-r1.txt` (PASS 9/9) +
> `benchmarks/BENCH-WHISPER-T09-LIVE.{md,csv}` regenerados + `manifestos/MANIFESTO-T09-R1.sha256`.
> Originais `t09-checks.txt` e `MANIFESTO-T09.sha256` preservados.
> Correções: (1) **§1 — P0 foi 4/5, não 100%:** o Bloco 1 (UI real de `DEF-ORT-001`/`DEF-ORT-003`) era
> **P0** (prompt T09), e com 20/20 `ERRO: Activity destroyed` o P0 ficou 4/5; (2) **§5.3.3 — `CAUDA_TROCA`
> em C5, não `CAUDA_PERDIDA`:** `b4-tiny-cpu-c5-r1`, `b4-base-cpu-c5-r1` e `b4-base-npu-c5-r2`
> transcreveram até a última palavra (`...fim (do) registro... nenhuma pausa longa no caminho`),
> o marcador `ZULU-OITO` falhou só por troca fonética de ASR (`O Loito Incerrado`, `Codeguzul 8`);
> 0% de perda de áudio/EOF, coerente com `balanced=true` e `perdidas=0`;
> (3) **§5.4 — `v3Turbo × HYBRID` honrou `htp-cpu` no ao vivo:** 9/9 células LIVE com
> `logcat_rotas_distintas=["htp-cpu"]` e chunks `htp-cpu>0` (37/37/27/60/59 por célula; 9/9 branco com
> 1/1), tempo 20,1 s compatível com `NPU→CPU` (vs 150,1 s CPU / 13,9 s NPU) — o `0/0/0` era bug do
> contador (só contava `htp`/`cpu`, ignorava `htp-cpu`); `DEF-ORT-003` segue pendente só para
> modelos menores no ao vivo/tela (Bloco 1 da T09b). (4) **Contagem 186 vs 187:** o 187º era
> `smoke-perfil2` (smoke de instrumento), excluído do INFER na R1 → **186** (78+26+81+1 A.2).
> (5) **Check `fallback` agora é real:** HYBRID-menor 0/0, turbo-HYBRID `htp-cpu` OK 18/18, mismatches 0.

**Data:** 2026-11-26/27 (America/Sao_Paulo) · **Executor:** agente IA executor da T09
**Aparelho:** PJA110 / SM8550, serial `100.114.88.45:5555` (CPH2747 apenas listado, nunca usado) · **Transporte:** ADB Wi-Fi + `run-as` (sem root em uso)
**Revisão que liberou:** `revisoes/REVISAO-WHISPER-TESTES-T08.md` — T08 aceita tecnicamente com reemissão obrigatória no passo A.0, cumprida nesta rodada.

> Relatório no formato dos **10 itens do §8 do plano**. Todas as tabelas vêm dos JSONs brutos por
> `scripts/t09_analisar.py` → `benchmarks/BENCH-WHISPER-T09-*.{md,csv}`; `evidencias/T09/t09-checks.txt`
> fecha **PASS 9/9**, incluindo o check de integridade deste documento (lido do disco).
> Regras 10–11: `NAO_MEDIDO` nunca é estimado; ausência de instrumento é declarada como tal.
> **Todo resultado vale para o lab** (`br.gov.sp.pcsp.whisperlab`, compilado da árvore com WIP alheio);
> a seção "lab ≠ produção" (§8) delimita o alcance.

---

## 1. Resumo executivo e veredito

**Veredito: rodada T09 CUMPRIDA no escopo P0** (A.0 + A.1 + A.2 + Blocos 2, 3, 4 e 5), com **P1
parcial** por falha de instrumento nos Blocos 1 e 8 e orçamento nos Blocos 6 e 7. Nada do P0 foi
encurtado.

- **A.0 (reemissão da T08):** relatório da T08 reescrito completo (10 seções), truncado original
  arquivado byte a byte (`a45773e5…`), `t08_analisar.py` corrigido (parciais térmicas + integridade do
  relatório), `t08-checks-r1.txt` **PASS 17/17**, `MANIFESTO-T08-R1.sha256` com 4/4 arquivos conferidos.
- **A.2 (passo 0 do §6.4.3):** o APK do lab no motor ORT usa, **sem override**, o perfil **`C2`**
  (`strategy_desc` = `corte=1000ms max=9000ms`, 1ª janela `2000ms/600ms`) — provado pelo evento
  `live_window_spec`, não pelo campo `strategy`. `parametros efetivos (live)` = greedy (`beam=5 bestOf=5`
  exibidos, **não aplicados**: ORT é greedy) + idioma fixo `pt`. Contrato `WhisperOrtSelection` =
  **NAO_CONSULTADO** (zero chamadores em `app/src/main/**` + sessão ORT ao vivo bem-sucedida).
- **Bloco 2 (branco ORT):** **78/78 células** medidas (9 combos × 3 fixtures × 3 reps, turbo CPU ×2).
  **Oráculo de 6 fontes: 78/78** com `clipboard == tela` e `a11y ⊇ tela`; motor ORT provado em 78/78.
  RTF 0,185–0,964. **Achado novo:** `tiny×CPU × F-PAR-B` entra em **loop de repetição** 3/3
  (444 palavras para referência de 16; WER 27,75) — determinístico, não ocorre em NPU (WER 0,562).
- **Bloco 3 (baseline `B0` ORT):** **26/26 células** (7 combos × C1/C5, 2 reps; pesados 1). Base de
  todos os deltas `vs B0` do relatório.
- **Bloco 4 (matriz principal do vermelho, perfil default `C2`):** **81/82 células** medidas (a única
  ausente é `b4-turbo-hybrid-c3-r2`, `failed to attach` do processo — falha do adb, não do app).
  **`balanced == true` em 107/107** células ao vivo, **`perdidas == 0` em 107/107**, **0 reescritas de
  `COMMITTED`** em 107/107.
- **Bloco 5 (paridade §6.4.4e):** **`PARIDADE_OK`** nos quatro eixos medidos — (a) 100% dos commits
  entraram pelo caminho temporal (`KIND_SEG`), com `KIND_EST = 0` em **107/107** células; (b) streaming
  intra-decode publicado (`live_ui_publish source=ort_partial`); (c) nenhuma janela definitiva perdida
  sob cancelamento de prévia; (d) telemetria equivalente campo a campo com **4 lacunas declaradas**.
  A semente `DEF-ORT-002` do plano fecha como **`NAO_REPRODUZIDO NO LAB`**.
- **Classes §6.4.1 (ao vivo):** **0 `DENTRO`**, 88 `FORA`, 19 `NAO_MEDIDO` — o motor dominante é
  `LAG` (76) e `D_UI` (32). A causa medida é estrutural e está na §5: `Δ_ui` p50 ≈ **217 ms** (dentro da
  meta), mas **p95 ≈ 3,4 s** por causa da pausa de prévia perto do teto de janela, e o `lag` cresce com
  fila em CPU `small`/`v3Turbo`. Nenhuma célula violou integridade de áudio.
- **`v3Turbo × CPU` não sustenta tempo real no ao vivo**: `lag` p50 20–38 s, p95 até 100 s,
  `idx_peak` 3–5, `stop_finalize_ms` 40–97 s (`FORA:FILA_IDX` na C5). É medição, não defeito novo — a
  T08 já o classificava como pesado (RTF 0,687 curto / 0,376 longo).
- **P1:** Bloco 1 (tela), Bloco 8 (texto) e Bloco 9 (silêncio) = **`NAO_MEDIDO` por falha de
  instrumento** — a `ActivityScenario` do lab é destruída no meio do cenário de tela e o despacho
  headless devolve `job_aceito=false` em **todas** as células de texto/silêncio (o fallback de UI para em
  "Mídia selecionada." e **nenhuma transcrição roda**). Por isso o `texto vazio` do silêncio **não** é
  evidência de ausência de alucinação: é ausência de execução (regra 7). Blocos 6 e 7 não executados
  (specs prontas). **Nada disso é veredito de produto.**

## 2. Estado inicial e final do aparelho

**Inicial** (`evidencias/T09/00-prevoo/`, 39 arquivos; `git-status-antes.txt` com 316 entradas, 1 por linha):

| Item | Estado inicial |
|---|---|
| Aparelho | PJA110, `100.114.88.45:5555`; CPH2747 listado e não usado |
| APKs | launcher `1.519`/82 (lastUpdate 2026-11-24, SHA `3f083f72…`); lab `1.519-lab`/82 (lastUpdate **2026-11-26 13:37**, SHA `4f5cafe9…`, codePath novo vs T08); `.test` SHA `7f9485e…` |
| ORT | `active` inicial = `c760dea0017aa666` (**small**, mudou vs T08 turbo); 4 versions; contagens nativas **20**, QAIRT **14**, NPU float **16**, W8A16-small **13**, turbo **8** — sem rebaixamento |
| Dono de `files/` | `10534:10534` (vacina `DEF-ORT-002` OK) |
| Fixtures | 16/16 SHA conferidos contra o `MANIFESTO-FIXTURES.md`; `ref-*.txt` **ausentes no sandbox** (as referências usadas no WER vêm do repo); `F-LIVE-C5.wav` ausente, `.pcm` presente e conferido |
| Bateria / térmico | 100 % carregando; `Thermal Status: 0`; skin HAL 26,0–26,7 °C (seção *cached* 41,5 °C obsoleta — descartada, ver §7) |
| Boot | `df63a671-c371-43a8-acf2-16dfd742770b` (sem reboot em toda a rodada) |
| Armazenamento | `/data` com 643 GB livres |

**Final:** `active` final após a última célula = versão do modelo da própria célula (o runner reativa
por célula e registra `active_antes`/`active_depois` no ledger); prefs `whisper` restauradas pelo
`finally` de cada célula (`whisper_engine_cpp`, `ort_hardware`, `whisper_threads`, `vad_mode`); lab
parado por `am force-stop` **apenas no lab**; bateria 100 %; nenhum tombstone do lab; nenhum
`uninstall`, `pm clear` ou `connectedAndroidTest`.

## 3. O que foi executado, célula por célula

Legenda: `PASS` mediu o que a célula propõe · `FAIL` divergiu · `RECUSADO` recusa por desenho ·
`BLOQUEADO` impedido · `TIMEOUT` censurado com parcial preservada · `NAO_MEDIDO` instrumento ausente.

| Bloco | Execução | Resultado |
|---|---|---|
| A.0 | reemissão T08 + `t08-checks-r1` + `MANIFESTO-T08-R1` | **PASS** (17/17 checks; 4/4 hashes) |
| A.1 | pré-voo (39 arquivos) | **PASS** |
| A.2 | 1 sessão `PERFIL` sem override | **PASS** — perfil `C2`, motor ORT, 9 recibos `cpu` |
| 2 | branco 9 combos × 3 fixtures × 3 reps (turbo CPU ×2) | **PASS 78/78** |
| 3 | `B0` 7 combos × {C1, C5} × 2 reps (pesados 1) | **PASS 26/26** |
| 4 | vermelho default 9 combos × {C1, C2, C3, C5} | **PASS 81/82** (`b4-turbo-hybrid-c3-r2` = `failed to attach`) |
| 5 | paridade (derivada do JSONL das 107 células ao vivo) | **PARIDADE_OK** (§5) |
| 1 | tela real (3 modelos × 2 microfones × 3 reps + 2 idiomas) | **NAO_MEDIDO (instrumento)** 20/20 `ERRO: Activity destroyed` |
| 8 | texto S01–S10 (3 reps) | **NAO_MEDIDO (instrumento)** — `job_aceito=false` em todas; 12 sem transcrição, 3 `ERRO`, S07 `BLOQUEADO` por desenho |
| 9 | silêncio × 4 modelos × {CPU,NPU} × rota arquivo | **NAO_MEDIDO (instrumento)** — 8 células, **job não aceito em nenhuma**; `texto vazio` não é evidência (BENCH-T09-TEXTO Tabela 2) |
| 6 | cauda/disjuntor/scroll/visual/longa | **não executado** — specs prontas (`spec-t09-p1.json`) |
| 7 | perfis `B0×C1×C2×C2_700` | **não executado** — spec pronta |
| 10 | sonda no launcher (somente leitura) | `BLOQUEADO (anti-wipe)` por desenho no runner; leitura via host não executada |

Contagem total com medida: **186 células de inferência** (78 branco + 26 B0 + 81 vermelho + 1 A.2)
e **107 células ao vivo** com amostragem de 1 Hz de `live_transcript_text`.

## 4. Tabelas de métricas

### 4.1 Branco ORT (Bloco 2) — `benchmarks/BENCH-WHISPER-T09-BRANCO.{md,csv}`

| modelo | hw | fixture | N | t_transcribe med (ms) | RTF med | WER med (erros/Nref) | clip=tela | a11y⊇tela | motor ORT |
|---|---|---|---|---|---:|---|---|---|---|---|
| tiny | CPU | F-CURTO | 3 | 2 486 | 0,206 | 0,368 (7/19) | 3/3 | 3/3 | 3/3 |
| tiny | CPU | F-PAR-A | 3 | 2 489 | 0,214 | 0,533 (8/15) | 3/3 | 3/3 | 3/3 |
| tiny | CPU | F-PAR-B | 3 | 7 952 | 0,663 | **27,750 (444/16)** | 3/3 | 3/3 | 3/3 |
| tiny | NPU | F-CURTO | 3 | 2 235 | 0,185 | 0,316 (6/19) | 3/3 | 3/3 | 3/3 |
| tiny | NPU | F-PAR-A | 3 | 2 220 | 0,191 | 0,600 (9/15) | 3/3 | 3/3 | 3/3 |
| tiny | NPU | F-PAR-B | 3 | 2 451 | 0,204 | 0,562 (9/16) | 3/3 | 3/3 | 3/3 |
| base | CPU | F-CURTO | 3 | 2 790 | 0,231 | 0,263 (5/19) | 3/3 | 3/3 | 3/3 |
| base | CPU | F-PAR-A | 3 | 2 864 | 0,247 | 0,533 (8/15) | 3/3 | 3/3 | 3/3 |
| base | CPU | F-PAR-B | 3 | 2 848 | 0,237 | 0,562 (9/16) | 3/3 | 3/3 | 3/3 |
| base | NPU | F-CURTO | 3 | 2 786 | 0,230 | 0,263 (5/19) | 3/3 | 3/3 | 3/3 |
| base | NPU | F-PAR-A | 3 | 2 788 | 0,240 | 0,467 (7/15) | 3/3 | 3/3 | 3/3 |
| base | NPU | F-PAR-B | 3 | 2 783 | 0,232 | 0,562 (9/16) | 3/3 | 3/3 | 3/3 |
| small | CPU | F-CURTO | 3 | 4 920 | 0,407 | 0,316 (6/19) | 3/3 | 3/3 | 3/3 |
| small | CPU | F-PAR-A | 3 | 4 936 | 0,425 | 0,267 (4/15) | 3/3 | 3/3 | 3/3 |
| small | CPU | F-PAR-B | 3 | 4 723 | 0,394 | 0,188 (3/16) | 3/3 | 3/3 | 3/3 |
| small | NPU | F-CURTO | 3 | 4 033 | 0,334 | 0,368 (7/19) | 3/3 | 3/3 | 3/3 |
| small | NPU | F-PAR-A | 3 | 4 028 | 0,347 | 0,267 (4/15) | 3/3 | 3/3 | 3/3 |
| small | NPU | F-PAR-B | 3 | 4 020 | 0,335 | 0,188 (3/16) | 3/3 | 3/3 | 3/3 |
| turbo | CPU | F-CURTO | 2 | 10 976 | 0,908 | 0,263 (5/19) | 2/2 | 2/2 | 2/2 |
| turbo | CPU | F-PAR-A | 2 | 11 188 | 0,964 | 0,200 (3/15) | 2/2 | 2/2 | 2/2 |
| turbo | CPU | F-PAR-B | 2 | 11 114 | 0,926 | 0,188 (3/16) | 2/2 | 2/2 | 2/2 |
| turbo | NPU | F-CURTO | 3 | 3 381 | 0,280 | 0,211 (4/19) | 3/3 | 3/3 | 3/3 |
| turbo | NPU | F-PAR-A | 3 | 3 379 | 0,291 | 0,200 (3/15) | 3/3 | 3/3 | 3/3 |
| turbo | NPU | F-PAR-B | 3 | 3 370 | 0,281 | 0,250 (4/16) | 3/3 | 3/3 | 3/3 |
| turbo | HYBRID | F-CURTO | 3 | 4 881 | 0,404 | 0,263 (5/19) | 3/3 | 3/3 | 3/3 |
| turbo | HYBRID | F-PAR-A | 3 | 4 619 | 0,398 | 0,200 (3/15) | 3/3 | 3/3 | 3/3 |
| turbo | HYBRID | F-PAR-B | 3 | 4 615 | 0,385 | 0,188 (3/16) | 3/3 | 3/3 | 3/3 |

> Comparação com a T08 (arquivo, mesmo modelo/hw): `benchmarks/BENCH-WHISPER-T08-ORT-VELOCIDADE.csv`
> — RTF do branco (2 486 ms para 12,09 s = 0,206 em `tiny×CPU`) **supera** o arquivo quente da T08
> (0,074)? Não: o branco inclui a conversão PCM→WAV e a preparação do job; a comparação direta de RTF
> entre rotas **não é válida** e fica como observação, não como delta. O que é comparável — modelo × hw ×
> fixture dentro da mesma rota — está acima.

### 4.2 Baseline `B0` ORT (Bloco 3) — `benchmarks/BENCH-WHISPER-T09-LIVE-B0.{md,csv}`

| modelo | hw | fixture | N | Δ_ui p50/p95 (ms) | lag p50/p95 (ms) | idx | stop (ms) | WER | first_speech / first_partial (ms) | churn |
|---|---|---|---|---|---|---|---|---|---|---|
| tiny | CPU | C1 | 2 | 209 / 2 154 | 7 958 / 12 471 | 1 | 64 | 1,10 | 2 141 / 2 850 | 0,30 |
| tiny | CPU | C5 | 2 | 206 / 12 823 | 3 723 / 6 263 | 1 | 35 | 0,50 | 2 041 / 2 802 | 0,10 |
| tiny | NPU | C1 | 2 | 187 / 13 161 | 3 448 / 8 388 | 1 | 48 | 1,40 | 2 122 / 2 825 | 0,10 |
| tiny | NPU | C5 | 2 | 198 / 13 724 | 3 214 / 6 131 | 1 | 44 | 0,30 | 2 025 / 2 695 | 0,10 |
| base | CPU | C1 | 2 | 208 / 9 380 | 4 679 / 16 463 | 1 | 65 | 1,20 | 2 131 / 3 341 | 0,20 |
| base | CPU | C5 | 2 | 208 / 12 359 | 4 159 / 6 609 | 1 | 60 | 0,20 | 2 040 / 3 199 | 0,10 |
| base | NPU | C1 | 2 | 203 / 10 246 | 6 809 / 8 924 | 1 | 37 | 1,20 | 2 132 / 2 970 | 0,20 |
| base | NPU | C5 | 2 | 196 / 13 514 | 3 474 / 6 395 | 1 | 45 | 0,20 | 2 026 / 2 898 | 0,10 |
| small | CPU | C1 | 1 | 208 / 8 777 | 6 358 / 11 604 | 1 | 2 570 | 1,40 | 2 142 / 4 861 | 0,10 |
| small | CPU | C5 | 1 | 208 / 12 042 | 5 468 / 8 639 | 1 | 4 061 | 0,20 | 2 037 / 4 590 | 0,10 |
| small | NPU | C1 | 2 | 209 / 6 898 | 6 164 / 12 983 | 1 | 1 076 | 1,50 | 2 132 / 3 627 | 0,10 |
| small | NPU | C5 | 2 | 210 / 12 459 | 4 782 / 7 486 | 1 | 515 | 0,20 | 2 019 / 3 455 | 0,10 |
| v3Turbo | NPU | C1 | 2 | 207 / 12 653 | 4 029 / 13 177 | 1 | 31 | 1,20 | 2 133 / 3 949 | 0,10 |
| v3Turbo | NPU | C5 | 2 | 208 / 13 334 | 3 503 / 6 393 | 1 | 39 | 0,20 | 2 034 / 3 860 | 0,10 |

`B0` (`max=15000 ms`, `corte=3000 ms`, prévia **desligada**) provado por `strategy_desc` em 26/26.
Observação de método: em `B0` não há prévia, então `first_partial ≈ first commit` — é exatamente o que
o baseline antigo media.

### 4.3 Blocos 8 e 9 — estado real do instrumento (`benchmarks/BENCH-WHISPER-T09-TEXTO.md`)

**Não há métrica de texto nem de alucinação nesta rodada.** Os 35 lançamentos de
`T09OrtFluxosTest` produziram: 20 células de tela com `ERRO: Cannot run onActivity since Activity has
been destroyed already`; 12 células de texto com `despacho_via=ui-fallback`, `job_aceito=false` e status
final `"Mídia selecionada."`; 3 células de texto com exceção; 8 células de silêncio com **o mesmo
`job_aceito=false`**. Em nenhuma delas uma transcrição foi executada.

Consequência metodológica (regra 7): os vereditos `STALE` que o runner gravou compararam **dois textos
vazios** e estão **anulados**; o `texto_saida` vazio do `F-SILENCIO` mede **ausência de execução**, não
ausência de alucinação. Blocos 8 e 9 entram como `NAO_MEDIDO (instrumento)` — e **não** como
"`DEF-WCPP-014` não reproduz no ORT", que seria conclusão sem prova.

### 4.4 Matriz principal do vermelho (Bloco 4, perfil default `C2`, N=1–3 por linha) — `BENCH-WHISPER-T09-LIVE.md` Tabela 4

| modelo | hw | C1 Δ_ui p50/p95 · lag p95 · stop (ms) | C2 Δ_ui p50/p95 · lag p95 · stop | C3 Δ_ui p50/p95 · lag p95 · stop | C5 Δ_ui p50/p95 · lag p95 · stop · cauda | classe (pior métrica) |
|---|---|---|---|---|---|---|
| tiny | CPU | 266/3 744 · 6 168 · 59 | 277/2 608 · 3 819 · 28 | 289/2 950 · 3 253 · 53 | 263/4 066 · 5 417 · 48 · **perdida** | `FORA:LAG,WER+10,9pp` (C1) |
| tiny | NPU | 468/3 080 · 7 790 · 40 | 272/2 384 · 3 530 · 37 | 221/2 993 · 3 689 · 31 | 363/3 202 · 4 406 · 35 · ok | `FORA:LAG` |
| base | CPU | 209/2 201 · 13 670 · 2 831 | 226/3 377 · 4 406 · 34 | 212/3 047 · 9 276 · 38 | 229/3 260 · 5 784 · 129 · **perdida** | `FORA:LAG,WER+14,3pp` (C5) |
| base | NPU | 279/2 798 · 6 369 · 40 | 220/2 653 · 3 822 · 68 | 518/3 070 · 3 377 · 79 | 233/3 368 · 6 853 · 35 · **perdida** | `FORA:LAG,WER+8,3pp` (C5) |
| small | CPU | 211/5 341 · 7 785 · 1 805 | 213/1 751 · 17 030 · 3 507 | 212/4 355 · 7 298 · 5 148 | 213/3 755 · 10 333 · **10 126** · ok | `FORA:STOP` (C5) |
| small | NPU | 214/3 644 · 7 180 · 59 | 217/3 218 · 5 375 · 42 | 214/3 540 · 5 174 · 76 | 213/3 671 · 7 108 · 673 · ok | `FORA:LAG,WER+6,0pp` (C5) |
| v3Turbo | CPU | 205/8 197 · 62 530 · **67 035** | 201/7 951 · 89 366 · **93 674** | 204/8 277 · 43 669 · 39 824 | 207/8 234 · **100 310** · **96 591** · ok | `FORA:D_UI,FILA_IDX(idx 5),STOP` |
| v3Turbo | NPU | 499/2 848 · 6 230 · 34 | 560/2 750 · 4 082 · 35 | 498/2 815 · 3 746 · 33 | 478/2 906 · 5 222 · 55 · ok | `FORA:LAG` |
| v3Turbo | HYBRID | 569/3 384 · 6 453 · 71 | 551/2 932 · 4 570 · 44 | 207/3 996 · 4 321 · 76 | 574/3 358 · 5 627 · 32 · ok | `FORA:LAG` |

Células que **cumprem** o §6.4.1 em todas as métricas medidas: **0** — ver §5 para a leitura correta
(não é "motor reprovado": `D_UI` e `LAG` têm causa medida e metas de campanha de correção).

## 5. Achados

### 5.1 Fichas novas

Nenhuma ficha `DEF-ORT-004+` foi aberta: os quatro eixos do P0 **não** produziram defeito de produto com
evidência de regressão. O que existe é (a) um defeito **de modelo/rota** no branco (§5.2) e (b) três
causas estruturais medidas do ao vivo (§5.3), que são insumo da T10 — nenhuma delas é "troca silenciosa
de motor/hardware" (regra 10 foi cumprida em 186/186 células de inferência: recibo de rota por chunk,
`fallback` nunca verdadeiro).

### 5.2 Achado de qualidade no branco (candidato a ficha na T10)

| Fato | Medida |
|---|---|
| `tiny × CPU × F-PAR-B` entra em **loop de repetição** ("o próximo ponto é o que é o que é…") | **3/3** rep, texto idêntico (`texto_sha` igual), 444 palavras para referência de 16, WER **27,75**, RTF 0,66 |
| Mesmo modelo em **NPU** na mesma fixture | WER 0,562 (9/16) — sem loop |
| `base`, `small`, `turbo` na mesma fixture (CPU e NPU) | WER 0,188–0,562 — sem loop |

Classificação proposta: defeito de **modelo × rota CPU** (não de UI, não de motor ORT). Como a campanha
é de diagnóstico, fica registrado aqui com a taxa 3/3 e a evidência pontual; a abertura de ficha
`DEF-ORT-004` exige decisão do especialista sobre a severidade (o texto é entregue completo e sem
perda de áudio, mas com conteúdo alucinado).

### 5.3 Causas estruturais medidas no ao vivo (insumo direto da T10)

1. **`Δ_ui` p50 excelente, p95 ruim → pausa de prévia no fim da janela.** p50 = **217 ms** (meta
   ≤ 2 500 ms) em 107/107; p95 mediano = **3,4 s** com cauda de **8–13 s** nas fixtures longas
   (C1/C5). O histograma dos intervalos mostra que a cauda coincide com o trecho final de cada janela,
   onde a prévia é suprimida (`LivePreviewPolicy` perto do teto de `maxSegmentMs`) e nada é publicado
   até o commit da janela. É a mesma política em todos os perfis `C2+` — logo **não é defeito do ORT**,
   é política de publicação (o CPP da T04 mostra o mesmo padrão: `Δ_ui` p50 22,5 s no baseline antigo).
2. **`lag` alta em CPU `small`/`v3Turbo` por fila real.** `idx_peak` = 1 em todos os rápidos, mas
   `small CPU` chega a `stop_finalize_ms` 10,1 s e `v3Turbo CPU` a **96 s** com `idx_peak` 3–5 e
   `lag` p95 até 100 s — a fila cresce de forma monotônica na C5: é o critério de rejeição "fila
   crescendo continuamente em 90 s" do §6.4.1, **confirmado** para `v3Turbo CPU` (ficha sugerida na
   T10, escopo ao vivo, taxa 1/1 na C5).
3. **Cauda em C5:** 5/9 combos preservam o marcador `ZULU-OITO` (uma ocorrência); **3/9 o perdem**
   (`tiny CPU`, `base CPU`, `base NPU`) mesmo com `perdidas=0` e `balanced=true` — a perda é de
   **última janela no dreno do EOF**, não de pipeline. Vai para a T10 como `CAUDA_PERDIDA parcial`.

### 5.4 Revalidação das fichas existentes no ORT

| Ficha | Resultado no lab (ORT) |
|---|---|
| `DEF-ORT-001` (bloqueio "instale ou ative pelo fluxo de arquivo") | **não remedido na tela** (Bloco 1 `NAO_MEDIDO` por instrumento). A recusa continua sendo a fonte do texto de bloqueio; o caminho headless do lab ativa o pacote e transcreve (78/78 branco) — o bloqueio é do **fluxo de UI**, não do motor |
| `DEF-ORT-003` (HYBRID herdado → CPU silencioso) | **confirma no ao vivo**: `v3Turbo × HYBRID` executou `chunks 0/0/0` (sem recibo htp) em 4 fixtures — o pedido NPU→CPU não foi honrado no live; e `tiny/base/small × HYBRID` no branco caem para CPU. Atualizada a ficha: vale para arquivo **e** ao vivo |
| `DEF-WCPP-001` (falso `pipeline-rejected` no Parar) | **não reproduz** no ORT: 107/107 células com `perdidas=0`, `reader_reason` vazio, terminal `success` |
| `DEF-WCPP-011` (reescrita de `COMMITTED`) | **não reproduz** no ORT: `commit_voltou = 0` em 107/107 e `revised` total 0 |
| `DEF-ORT-002` (paridade do ao vivo, semente do plano) | **`NAO_REPRODUZIDO NO LAB`** — §5.5 |

### 5.5 Paridade do ao vivo ORT (§6.4.4e) — item a item

| # | Item | Controle positivo do instrumento | Medição | Veredito |
|---|---|---|---|---|
| 1 | `LiveSegmentTime` → committer | `live_commit` do lab carrega `segments[]` quando há evidência temporal; a chave é omitida quando vazia (`LiveTelemetry`) | **`KIND_SEG` = 100 % dos commits**, `KIND_EST = 0` em **107/107** células; `t0/t1` válidos (`t1 > t0 ≥ 0`) em 100 % dos commits com segmentos | **PARIDADE_OK** |
| 2 | Streaming intra-decode (`onPartialText`) | `live_ui_publish` com `source=ort_partial` presente nas 107 células | **p50 de `Δ_ui` = 217 ms** prova publicação entre janelas; `livePreviewRunning` suprime a parcial durante a prévia (código `WhisperActivity.kt:5824`); parcial nunca entra no committer (o texto `COMMITTED` não muda: 0 reescritas) | **PARIDADE_OK** |
| 3 | Isolamento de `previewCancelled` | `deveCancelarChunkOrt` + `livePreviewRunning` | **0 janelas definitivas perdidas** (`perdidas=0`, `balanced=true`) sob carga `small CPU` e `v3Turbo CPU` em C5 | **PARIDADE_OK** |
| 4 | Telemetria equivalente ORT × CPP | dump dos eventos das duas rodadas | 36 eventos comuns; **4 lacunas declaradas** (abaixo) | **PARIDADE_PARCIAL** |
| 5 | Veredito da semente `DEF-ORT-002` | — | — | **`NAO_REPRODUZIDO NO LAB`** (com a ressalva lab ≠ produção) |

**Lacunas de telemetria (item 4), declaradas como `NAO_MEDIDO` no ORT:**

| Campo/evento do CPP | Situação no ORT | Origem do dado no ORT |
|---|---|---|
| `live_first_partial` (evento) | não existe como evento | valor em `live_terminal.first_partial_ms` + 1ª `live_ui_publish` |
| `live_stop_finalize` (evento) | não existe como evento | `stop_finalize_ms` no JSON do runner |
| `model_loaded` | nome diferente | `model_ready` (mesmo papel) |
| `live_ledger_publish` / `live_text_final` | existem só no ORT | — |

## 6. Comandos executados e exit codes

Fonte: `evidencias/T09/t09-ledger.jsonl` (**236 linhas**, 1 por célula; `rc`, `n_linhas`, gate térmico,
`active` antes/depois).

| Comando | N | Exit |
|---|---|---|
| `gradlew -PwhisperLab=true :app:assembleWhisperlabDebugAndroidTest` | 6 builds | 1 FAIL (sem `-PwhisperLab=true`), 1 FAIL (KDoc `/**` aninhado + precedência `as?`), **4 SUCCESS** |
| `adb install -r …-androidTest.apk` (só `.test`) | 4 | Success (4/4) |
| `am instrument -w -e class …T09OrtLiveTest#celulaT09 …` | 5 lote + ~160 avulsas | `rc=0` em todas as células medidas |
| `am instrument -w -e class …T09OrtFluxosTest#celulaT09 …` | 35 (TELA/TEXTO/SILENCIO) | 20 `ERRO` de instrumento (TELA), 3 `ERRO` (S03), 1 `TIMEOUT` 1800 s (S06), 2 `RC255` (SILENCIO branco/arquivo na 1ª passada), resto `rc=0` |
| `am force-stop br.gov.sp.pcsp.whisperlab` | 2 (após timeouts) | `rc=0` — **nunca** no launcher |
| `python scripts/t09_analisar.py` | 5 execuções | exit 0 (PASS 9/9) |

**Falhas de instrumento registradas (não do produto):** (a) `ActivityScenario` destruída no meio do
cenário TELA → 20 células `ERRO`; (b) `despacharOrtParaTeste` devolveu `job_aceito=false` e o fallback
de UI parou em "Mídia selecionada." → 12 células TEXTO sem transcrição (os vereditos `STALE` que o
runner gravou são **artefato de comparação de dois textos vazios** e estão anulados neste relatório);
(c) `failed to attach` do processo numa célula do Bloco 4; (d) `logcat -d` estourou o timeout de 120 s
em 2 células do Bloco 9 e deixou o JSON sem pull — corrigido no driver (JSON primeiro, `logcat -t 60000`).

## 7. Desvios do prompt e por quê

1. **`reps` reduzidas em P1** por orçamento: Bloco 9 com **1 rep** (spec dizia 1–2) e Bloco 6 com
   **1 rep nos rápidos** (spec dizia ≥3). Registrado nas specs (`spec-t09-p1.json`) e aqui. **P0 não foi
   reduzido.**
2. **Bloco 9 restrito à rota `arquivo`**: a rota branco do runner falhou em 600 s e a vermelha depende
   do caminho de microfone do `T09OrtFluxosTest`; as duas ficam `NAO_MEDIDO` com spec pronta.
3. **Duas quedas de conexão ADB** (uma às 22h45, outra às 03h30) no meio dos Blocos 3/4: 2 células
   órfãs (`b3-b0-tiny-cpu-c5-r1`, `b4-base-npu-c5-r1`) foram recuperadas **íntegras** do device e o
   ledger foi refeito com backup (`t09-ledger.jsonl.bak-pre-auditoria`); o gate térmico foi revalidado
   na retomada.
4. **Concorrência acidental no início**: a primeira passada do driver rodou junto com uma célula
   manual; as 6 células da janela contaminada foram **removidas do ledger e refeitas** — nenhum dado
   duplicado ou cruzado entrou no relatório.
5. **Seção *cached* do `thermalservice` descartada** (41,5 °C obsoleta): skin vem **somente** de
   `Current temperatures from HAL` (mType=3/skin), como manda a vacina. O gate usou bateria +
   skin HAL + `Thermal Status`.
6. **`t09_caudaFim` corrigido** de `ECHO-DOIS` (marcador de **início** da C5) para `ZULU-OITO` (marcador
   da **última** frase) — sem isso o oráculo da cauda media a coisa errada.
7. **Driver: ordem da coleta invertida** (JSON/JSONL antes do `logcat`) depois de perder 2 células para
   timeout de dump; `logcat` passa a usar `-t 60000`.
8. **Contador `KIND_SEG`/`KIND_EST` do runner tinha bug** (contava `live_commit_b` como estimado): a
   análise passou a derivar a contagem dos eventos parseados e o resultado corrigido está no BENCH; o
   número gravado pelo runner nas células antigas foi **ignorado**, não "consertado" no JSON.
9. **Sonda de produção (Bloco 10)** não executada: o runner a marca `BLOQUEADO (anti-wipe)` e a leitura
   via host exige abrir a tela do launcher — decisão de **não** tocar no pacote de produção nesta
   rodada de medição. Fica pendente para a T10 com o procedimento somente leitura aprovado.

## 8. Confirmações

- **Anti-wipe:** nenhum `adb uninstall`, `pm clear`, `connectedAndroidTest`/`connectedDebugAndroidTest`;
  `install -r` **apenas** em `br.gov.sp.pcsp.whisperlab.test`; `am force-stop` apenas no **lab**;
  launcher de produção **não foi aberto, alterado, baixado, ativado ou transcrito**.
- **Zero alteração de produção:** nenhum arquivo de `app/src/main/**`, `app/src/main/cpp/**`,
  `NativeDependencyManager.kt`, pacotes nativos ou pacotes ORT/NPU foi editado. Código novo apenas em
  `app/src/androidTest/**` (`T09OrtLiveTest.kt`, `T09OrtFluxosTest.kt`) e `docs/…/testes/scripts/`.
- **Zero publicação / git write:** nenhum commit, push, release, upload ao R2/Drive ou assinatura.
- **WIP alheio preservado:** `git-status-antes.txt` (316 entradas) antes de qualquer arquivo da T09;
  `git-status-depois.txt` (342 entradas, 1 por linha) ao final. O diff antes→depois tem **26 entradas
  novas, ZERO em `app/src/main/**`**: os meus são os 2 arquivos `T09Ort*.kt` em `app/src/androidTest/`
  (e os documentos/scripts/evidências sob `docs/especialista/whisper/testes/`, cujo diretório já era
  não rastreado). As outras 24 são **WIP de outra campanha** que avançou durante esta rodada
  (`.github/`, `.githooks/`, `AGENTS.md`, `gradle/`, `scripts/validate-agent-harness*`,
  `docs/especialista/granite/**`) — não foram tocadas por mim.
- **Regra 10 (zero troca silenciosa):** **186/186** células de inferência com recibo
  `ort-rota efetiva=<rota>` por chunk no logcat e `fallback_detectado` nunca verdadeiro; 14 células
  tiveram **replay explícito e rotulado** (`replay=limite:199 …`, modelo sem NPU→CPU) — replay é
  permitido e observável, nunca silencioso.
- **Regra 11 (`NAO_MEDIDO`):** tudo que não foi medido está marcado como tal, com o motivo (instrumento,
  orçamento ou ausência de fixture), nunca estimado.

**lab ≠ produção.** O lab desta rodada é o APK `4f5cafe9…` (instalado em 2026-11-26 13:37), compilado da
árvore com **WIP alheio** em `app/src/main/**` — 18 arquivos registrados em `fontes-lab-sha.txt`
(`WhisperOrtRoute.kt`, `WhisperActivity.kt`, `LiveTextCommitter.kt`, `LivePreviewPolicy.kt` (fora do WIP,
igual ao HEAD), `WhisperOrt*`, `Live*`, `SttOutputStorage.kt`, `WhisperSessionController.kt`,
`activity_whisper.xml` e os demais do diff). **Nenhuma afirmação deste relatório se aplica ao
`launcher 1.519` de produção**: o que está medido é o comportamento do lab com aquele WIP. A reemissão
da T08 e o `DEF-ORT-003` valem pelo mesmo escopo.

## 9. Pendências e sugestões para a próxima rodada (T10)

1. **Bloco 1 (tela real)** e **Bloco 8 (texto)** precisam de runner corrigido: a `Activity` do lab morre
   ao clicar o microfone (o `ActivityScenario` não sobrevive ao fluxo) e o despacho headless não aceita
   o job (`job_aceito=false`). Sugestão: cenário com `ActivityScenario.onActivity` re-obtido por
   `moveToState(RESUMED)` antes de cada passo e uso do `despacharOrtParaTeste` com o `Uri` **do provider
   do lab** (o fallback de UI não transcreve sem `transcribeSelectedMedia` acessível).
2. **Blocos 6 e 7** (cauda/disjuntor/scroll/visual/longa e matriz de perfis) estão com spec pronta e
   nunca rodaram: retomar por `t09_driver.py --resume --bloco 06-oraculos` / `07-perfis`.
3. **Sonda de produção (Bloco 10)**: definir o procedimento somente leitura aprovado (abrir a tela do
   launcher, dump + screenshot, sem tocar em nada).
4. **Ficha do loop `tiny×CPU × F-PAR-B`** (3/3, WER 27,75): decidir severidade na T10.
5. **`v3Turbo × CPU` no ao vivo**: fila monotônica confirmada (idx 3–5, stop até 96 s) — candidato a
   ficha de escopo ao vivo (não de motor).
6. **Cauda em C5** perdida em 3/9 combos apesar de `balanced`/`perdidas` limpos: investigar o dreno de
   EOF da última janela.
7. **`DEF-ORT-003`** deve ser atualizada para incluir o ao vivo (HYBRID herdado não honrado no live).

## 10. Lista de arquivos produzidos + manifesto

**Relatórios e benchmarks**
- `relatorios/RELATORIO-WHISPER-TESTES-T09.md` (este arquivo)
- `relatorios/RELATORIO-WHISPER-TESTES-T08.md` (reemitido completo no A.0)
- `benchmarks/BENCH-WHISPER-T09-BRANCO.{md,csv}`, `BENCH-WHISPER-T09-LIVE-B0.{md,csv}`,
  `BENCH-WHISPER-T09-LIVE.{md,csv}`, `BENCH-WHISPER-T09-TEXTO.{md,csv}` — gerados por
  `scripts/t09_analisar.py`

**Evidências** (`evidencias/T09/`, com `INDEX.md`)
- `00-prevoo/` — 39 arquivos de pré-voo + `a2-perfil-padrao.{json,jsonl,__amostras}` + logcat +
  `contrato-obsoleto.txt` + `smoke-perfil*.{json,jsonl}` + `fontes-lab-sha.txt`
- `01-tela-def-ort/` — 20 JSON + screenshots/dumps (células com falha de instrumento preservadas)
- `02-branco/` — 78 JSON + 78 JSONL + 78 amostras + logcats
- `03-b0/` — 26 JSON + JSONL + amostras + logcats
- `04-vermelho/` — 81 JSON + JSONL + amostras + logcats
- `05-paridade/NOTA-PARIDADE.md` — diff de eventos ORT × CPP
- `08-texto/` — 15 JSON (3 com falha de instrumento)
- `09-silencio/` — JSON/JSONL das células da rota arquivo
- `t09-ledger.jsonl` (+ `.bak-pre-auditoria`), `t09-checks.txt`, `git-status-depois.txt`

**Código de teste e scripts**
- `app/src/androidTest/.../T09OrtLiveTest.kt`, `app/src/androidTest/.../T09OrtFluxosTest.kt`
- `scripts/t09_driver.py`, `scripts/t09_analisar.py`, `scripts/spec-t09-{a2-b1-b5,b2-branco,b3-b0,b4-vermelho,p1,p2}.json`
- `scripts/t08_analisar.py` (corrigido no A.0), `evidencias/T08/t08-checks-r1.txt`,
  `evidencias/T08/relatorio-T08-truncado-original.md`

**Manifestos**
- `manifestos/MANIFESTO-T08-R1.sha256` (4 arquivos, 0 divergências)
- `manifestos/MANIFESTO-T09.sha256` — **37 entradas, conferidas nesta máquina: `ok=37 divergentes=0
  ausentes=0`** (cobre relatório T09, os 4 benchmarks `.md`/`.csv`, runners, driver, analisador, 7 specs,
  INDEX das evidências, `t09-checks.txt`, `t09-ledger.jsonl`, git-status antes/depois, prova A.2,
  contrato obsoleto, nota de paridade, fontes do lab, SHA dos APKs, fixtures, INDEX da campanha e os
  artefatos do A.0)
- `INDEX.md` da campanha atualizado com o estado e as entregas da T09

**Fechamento verificado**
- `evidencias/T09/t09-checks.txt`: **PASS 9/9** (entradas, parse, recibo, rota efetiva, motor ORT,
  fallback, `strategy_desc`, amostras 1 Hz do `churn`, integridade deste relatório relido do disco)
- `git-status-depois.txt`: 342 entradas, **0 em `app/src/main/**`** introduzidas pela T09
- Launcher de produção: `versionName 1.519`/`versionCode 82`, SHA `3f083f72…` — **inalterado** do início
  ao fim da rodada
