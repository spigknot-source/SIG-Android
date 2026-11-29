# CONSOLIDAÇÃO DA FASE A — Whisper.cpp no SIG Android (T01–T05)

Rodada T06 · puramente analítica, sem execução no aparelho.
Tabelas quantitativas geradas por `scripts/t06_consolidar.py` (PASS 64/64 em
`evidencias/T06/consolidacao-checks.txt`) a partir dos 9 CSVs oficiais.
Detalhe linha a linha em `evidencias/T06/tabelas-consolidadas.md`.

Estado da campanha: T05 aceita (`revisoes/REVISAO-WHISPER-TESTES-T05.md`).
T02/T03 entregues, aguardando revisão do especialista (não existem
`revisoes/REVISAO-WHISPER-TESTES-T02.md` nem `T03.md` em disco — os pareceres
citados abaixo são os realmente existentes: T01, T04 e T05).

---

## 1. Sumário executivo da Fase A (T01–T05)

**O que funciona bem.** Rota arquivo é rápida e íntegra nos modelos pequenos:
`tiny`-CPU F-CURTO RTF mediano 0,230 (rápido 0,191), `base`-Vulkan rápido RTF
0,348 com WER 0,368, `small`-Vulkan rápido RTF 0,896; `clipboard==tela` em 22/22
no microfone branco; 0 reescritas COMMITTED em 937 comparações no caminho de
arquivo (T03); 20 sessões sem vazamento (T05 B1); 12/12 transições de
motor/backend sem fallback (T05 B2); cauda da parada preservada em 45/45 checks
(31 `CAUDA_OK` + 14 `CAUDA_TROCA`, 0 `CAUDA_PERDIDA`).

**O que está quebrado.** O microfone vermelho não cumpre os SLOs do §6.4.1 em
quase nenhuma célula: 94/95 reps `FORA` (até `tiny`-Vulkan: TTFT 3,6–5,8 s,
Δ_ui p95 5,5–12,7 s, lag p95 até 7,5 s). `base`-CPU não acompanha o tempo real
(`DEF-WCPP-005`, `idx_peak` 10, `stop_finalize` 150–171 s no C5). `v3Turbo` ao
vivo é inviável (RTF ≈ 15×, 33 `main_stall`, PSS 2,3 GB — `DEF-WCPP-012`).
Reparo de região retida reescreve trecho COMMITTED em 47/95 reps
(`DEF-WCPP-011`). Modelo inválido não gera erro explícito (`DEF-WCPP-013`).
Silêncio puro sempre alucina rótulo fixo (`DEF-WCPP-014`). OpenCL causa ANR e
está bloqueado (`DEF-WCPP-006`).

**Volume executado no PJA110 (SM8550): 557 registros instrumentados** — T01 39
+ T02 218 + T03 97 passos + T04 117 reps (73 run_ids) + T05 41 células + 20
sessões + 25 iters térmicas — além dos 15 passos de integridade e sondas da T01.
Zero crash, zero ANR em T05; 5 ANRs só em células OpenCL da T02 (bloqueadas por
desenho a partir da T04).

**Prontidão do Whisper.cpp:** pronto para arquivo e microfone branco nos
modelos `tiny`/`base`/`small` com os defaults do §4; **não pronto** para
microfone vermelho em tempo real (nenhuma célula `DENTRO`) nem para `v3Turbo` ao
vivo; OpenCL vetado até a correção do `DEF-WCPP-006`.

---

## 2. Matrizes consolidadas (geradas pelo script)

### Tabela 1 — Arquivo (Velocidade × Qualidade)

Ver `evidencias/T06/tabelas-consolidadas.md` (§Tabela 1, 38 linhas
modelo×backend×fixture×perfil + 1b threads + 1c beam).

Análise. (a) Vulkan ganha da CPU em `base` (+17 %), `small` (+40 %) e `v3Turbo`
(+30 %) no curto; `tiny` a CPU ainda vence por ~9 % no curto, mas perde no
longo por 68 % — efeito de `t_load` diluído no áudio longo (F-LONGO 294 s:
RTF cai ~metade vs curto). (b) Perfil rápido (`beam=1/best_of=1`): `base`
melhora WER 0,526→0,368 (CPU e Vulkan) — o feixe menor corta a deriva do
marcador `ALFA-SETE→façete`; em `tiny`/`small` o rápido piora o WER
(0,263→0,421 e 0,368→0,421): feixe 1 cobra qualidade onde o modelo já é fraco.
(c) OpenCL é sempre outlier lento (`small` curto 17,7→7,5 mesmo no rápido) e
foi recusado em 14/14 `v3Turbo`. (d) Achado de método da T02: o produto libera
o modelo ao fim de cada job (`WhisperActivity.kt:4715` `releaseLoadedModel()`),
logo 218/218 reps recarregaram o modelo — **não existe "quente" por reuso de
contexto**; a T01 também nunca mediu quente (39/39 `model_cache_hit=false`).
(e) Threads CPU: `small` escala até 7 (31606→18857 ms, 2→7 threads); `tiny`
satura em 4–6; `threads=8` é clampado para 7 (`threads_capacity=7`). (f) O
impacto real do `C2` padrão do APK aparece na Tabela 3: é o perfil intermediário
entre B0 e C1, e virou o default medido em 62/95 reps.

### Tabela 2 — Microfone Branco

Ver tabelas consolidadas §Tabela 2 (11 run_ids, 22 reps) + §2b (silêncio).

Análise. Branco está `DENTRO` em integridade: `clipboard==tela` 22/22, RTF
`tiny` 0,23–0,36, `base` 0,37–0,55, `small` 1,1–1,8, `turbo`-VK 6,2–6,4; WER
0,105–0,40 conforme modelo. Em `F-SILENCIO` (T05 B7, 14 células × 2 reps):
28/28 não-vazias com rótulo fixo por modelo (`tiny [MÚSICA]`, `base [MÚSICA DE
FUNDO]`, `small [Som de fio]`, `turbo ...`) — `DEF-WCPP-014`. Acúmulo
`rep2 = 2× rep1` em 3/14 células (branco `tiny`/`small`/`base`-Vulkan: palavras
[1,2], [3,6], [3,6]) — mesma família do `DEF-WCPP-002`/`014`, entra na Onda 3
com gate de silêncio (`no_speech_threshold`/energia).

### Tabela 3 — Microfone Vermelho (conformidade §6.4.1)

Ver tabelas consolidadas §Tabela 3 (95 reps) + §3b (baseline B0, 12 células).

Análise. 94/95 `FORA`, 1 `NAO_MEDIDO` (sem terminal). Por modelo (C1/C5):
`tiny` TTFT 3,4–8,7 s, Δ_ui 2,7–15,5 s, stop 2–133 s, WER C1≈1,2/C5≈0,24;
`base` TTFT 5,3–11 s, stop 14–171 s, `idx_peak` até 10, WER 1,15/0,14–0,23;
`small` TTFT 11–29 s, stop 26–282 s, WER 1,0/0,07; `v3Turbo` C4-VK 418 s para
28 s (RTF ≈ 15×), TTFT 68 s, stop 379 s, PSS 2,3 GB. Nota de leitura do WER C1:
`c1_75s.pcm` repete o parágrafo 3–4× sem pausa contra referência de 1× + trailer
(`evidencias/T05/00-prevoo/nota-C1-WER.md`) — WER 1,0–1,4 ali é inserção por
referência parcial, não ASR; a comparação válida é ΔWER vs B0 (F-LIVE-C5, ref
integral: WER 0,07–0,24). VAD: B0 tem Δ_ui 10–23 s; C1 explode `base`-CPU no C5
(stop 133–171 s); **C2 (`9000/1000`, default do produto) é o intermediário** e
foi o perfil de 62/95 reps; C2_700 indistinguível (±10 %). Cauda: 45 checks,
0 `CAUDA_PERDIDA` (hipótese de perda refutada); `CAUDA_TROCA` (14) é erro de
reconhecimento com `balanced=true`, não perda.

### Tabela 4 — Robustez e Ciclo de Vida (T05)

Ver tabelas consolidadas §Tabela 4 (7 blocos, 41 células).

Análise. B1: 20/20 sem vazamento (arquivo Δ+37 MB dente-de-serra com GC,
vermelho Δ+3,6 MB; critério >50 MB monotônico não atingido). B2: 12/12 OK,
`releaseLoadedModel()` pós-turbo derruba 410 MB (arquivo) e 1,7 GB (live, pico
2,3 GB) — prova de que o reuso quente é impossível por desenho. B3: 16/16 sem
crash/ANR/tombstone, mas sem erro explícito (arquivo estaciona em "Mídia
selecionada.", live em "tiny pronto.") → `DEF-WCPP-013`; **`fallback=True` nas
8 negativas Vulkan é mecânico (nada executou) e está rotulado `NAO_ENGAJADO`,
não é fallback real**. B4: sonda detecta chmod/bloqueio 6/6, mas a reação no
próprio diretório de saída é `NAO_MEDIDO` (segurança do dispositivo). B5:
turbo-VK 4/4, pico ≈2,25 GB sem OOM/VK_ERROR — teto conhecido, não prova de
uso. B6: térmica inconclusiva (Δ≤1 °C, noite fria, `thermal_status=0`) —
**degradação térmica do RTF é `NAO_MEDIDO`**. B7: ver Tabela 2b.

---

## 3. Catálogo priorizado de defeitos da Fase A

Ver tabelas consolidadas §Tabela 5 (14 fichas, ordem Severidade × frequência).
`DEF-ORT-001` (S1, ficha-semente) é fronteira com a Fase B, não entra no ranking
da Fase A.

**Família A — integridade de texto e estado de UI:** `DEF-WCPP-002` (S2,
caracterizado T03: só reproduz retenção de clipboard, `EXPORT_STALE` pós-Limpar,
`ARQUIVO≠TELA` pós-`recreate`/rotas vivas), `007` (S2, Limpar só View),
`008` (S3, órfão pós-recreate), `009` (S3, rotas vivas sem sessão),
`010` (S4, `output_file_name` oculto), `011` (S2, reescrita COMMITTED 47/95) +
conexão com o acúmulo `BRANCO rep2 = 2×` da `014`.

**Família B — ciclo de vida, erro explícito e estabilidade:** `DEF-WCPP-001`
(S2, rótulo "parcial" em 13/17 paradas no meio da fala), `006` (S3, ANR
OpenCL 5/5), `012` (S2, turbo ao vivo inviável), `013` (S2, modelo inválido sem
erro explícito).

**Família C — desempenho, qualidade e transparência de métricas:**
`DEF-WCPP-003` (S3, 3 relógios ambíguos), `004` (S3, WER tiny/base),
`005` (S3, chunk `base`-CPU com RTF≈1), `014` (S3, alucinação em silêncio).

**Hipóteses refutadas na Fase A:** (a) perda de cauda ao clicar Parar no meio
da fala — 0 `CAUDA_PERDIDA` em 45 checks (T04); (b) vazamento de
memória/FDs/threads em 20 sessões — refutado na T05 B1 (Δpss dente-de-serra,
fds −2/+4); (c) OOM de `v3Turbo` Vulkan — sem crash até 2,25 GB (T05 B5);
(d) "quente" por reuso de contexto — refutado pelo `releaseLoadedModel()` por
desenho (T02, 218/218 sem reuso).

---

## 4. Recomendação de defaults (Whisper.cpp no SM8550 / Adreno 740)

| Modelo | Arquivo | Branco | Vermelho (ao vivo) |
|---|---|---|---|
| `tiny` | CPU, threads 4, perfil **padrão** (rápido piora WER 0,263→0,421) | CPU (RTF~0,26, WER~0,1–0,4) | Vulkan + C2 se precisar de latência; sem SLO `DENTRO` — uso com aviso |
| `base` | **Vulkan, rápido** (`beam=1/best_of=1`: WER 0,526→0,368, RTF 0,348) | CPU ou Vulkan (RTF~0,5) | Vulkan + C2; **CPU proibido** (`DEF-WCPP-005`, idx 10, stop 171 s) |
| `small` | **Vulkan**, padrão ou rápido (0,896–1,032); threads 7 na CPU quando sem GPU | Vulkan (RTF~1,2–1,8) | Vulkan + C2 apenas; CPU 11–29 s TTFT — só offline |
| `v3Turbo` | Vulkan, só arquivo (RTF 4,3–6,3) | Vulkan com aviso (RTF~6,3) | **bloqueado com aviso explícito** (`DEF-WCPP-012`) |

Transversais: **OpenCL removido/bloqueado** na UI (`DEF-WCPP-006`, 5/5 ANR);
perfil VAD default **C2 (`9000/1000`)** (C2_700 sem ganho; C1 só com gate);
**gate de silêncio** (`no_speech_threshold`/energia, `DEF-WCPP-014`) nas três
rotas antes de exibir/copiar; **sem cache quente entre jobs** — manter o
`releaseLoadedModel()` (`WhisperActivity.kt:4715`) e dimensionar `t_load`
(190 ms tiny … 3 s turbo) em cada job.

---

## 5. Roteiro de correções da Fase A (execução pós-T10)

**Onda 1 — P0 (integridade, crash/ANR, contratos).**
- `DEF-WCPP-011` — `LiveTextCommitter.kt` (committer; fronteira em
  `WhisperActivity.kt:6022`): nunca reescrever `STATE_COMMITTED`; aceite: 0
  reescritas em bateria ≥95 reps (oráculo T03 S10); teste: instrumentação
  `LiveCommitterNoRewriteTest` + unitário do committer.
- `DEF-WCPP-013` — `WhisperActivity.kt` (fluxo de provisionamento, cf.
  `DEF-ORT-001` em `:4801–4806`): erro explícito para modelo
  ausente/vazio/truncado/corrompido nas duas rotas; aceite: 16/16 com mensagem
  (bateria B3); teste: instrumentação com os 4 corrompimentos.
- `DEF-WCPP-012` — `WhisperActivity.kt` (despacho live): bloquear `v3Turbo` ao
  vivo com aviso explícito; aceite: tentativa retorna aviso, nenhum job iniciado;
  teste: unitário de gate + instrumentação de recusa.
- `DEF-WCPP-006` — remover/bloquear OpenCL da UI até correção do ANR; aceite:
  nenhuma célula OpenCL executável; teste: unitário de disponibilidade.
- `DEF-WCPP-001` — `WhisperActivity.kt:5636` (`stop_finalize_ms`) + cartão de
  status: rótulo fiel "Concluído (X amostras)/Parcial real"; aceite: 0 rótulos
  falsos em 17 paradas no meio da fala; teste: instrumentação Parar×fim.
- `DEF-WCPP-002/007/008/009` — `WhisperActivity.kt:3128,4037` (`lastSession`),
  `RemoteSttActivity.kt:6596`, `WhisperActivity.kt:438` (`output_file_name`):
  limpar sessão junto com a View, invalidar Export sem sessão; aceite: bateria
  T03 97/97 sem `STALE`/`ARQUIVO≠TELA`/`EXPORT_STALE`; teste: `T03*` permanente.

**Onda 2 — P1 (latência ao vivo, SLOs §6.4.1, qualidade).**
- `DEF-WCPP-005` — chunk `base`-CPU: limitar janela/dispensar CPU-base ao vivo
  (default §4 já proíbe); aceite: `idx_peak ≤ 3`, `stop_finalize ≤ 6 s` em C5;
  teste: bateria C5 `base`-VK.
- `DEF-WCPP-003` — unificar os 3 relógios do cartão (`captura≥áudio≥decode`,
  T04); aceite: rótulos auto-explicativos; teste: unitário de formatação.
- `DEF-WCPP-004` — qualidade `tiny`/`base` PT-BR (beam rápido default no `base`);
  aceite: WER curto `base` ≤ 0,40 com marcador ≥ 6/9; teste: regressão WER.

**Onda 3 — P2 (polimento, silêncio, otimizações).**
- `DEF-WCPP-014` + acúmulo rep2 — gate de silêncio nas 3 rotas; aceite: 28/28
  vazios ou marcados `SILENCIO`; teste: bateria F-SILENCIO permanente.
- `DEF-WCPP-010` — exibir `output_file_name` após sucesso; aceite: 100 % dos
  passos com nome verificável; teste: asserção de visibilidade.

---

## 6. Lacunas `NAO_MEDIDO` da Fase A e decisões de escopo

| Lacuna | Onde | Decisão |
|---|---|---|
| Fase quente longa (9 células `lq-*`, spec pronta) | T02 | **Reteste futuro** se a Fase B mudar o ciclo de vida do modelo; hoje impossível por desenho (`releaseLoadedModel`) |
| `audio_ctx`/janela efetiva | T04 | **Aceito como limite** (terminal não expõe; inferir por `threads/beam` é proibido) |
| OpenCL ao vivo | T04 | **Aceito como limite** (bloqueado por `DEF-WCPP-006`; reteste só pós-correção) |
| Turbo sem terminal (2 censuras) | T04 | **Aceito como limite** (classe `SEM_TERMINAL`; T05 B5 cobre o teto de memória) |
| Reação à falha de escrita no próprio dir de saída | T05 B4 | **Aceito como limite** (segurança do dispositivo; sonda cobre a detecção) |
| Degradação térmica do RTF sob calor real | T05 B6 | **Reteste futuro** (Δ≤1 °C em noite fria; repetir no verão ou com carga) |
| P3 DocumentsUI / P03 sonda produção | T01/T03 | **Reteste futuro** (fora do escopo Whisper.cpp; T07–T09 cobrem ORT) |
| `rtf_nativo` (6 reps T02 sem `t_compute_terminal_ms`) | T02 | **Aceito como limite** (nunca inferido; RTF medido cobre) |
| Scroll com overflow (S11) | T03 | **Reteste futuro** (conteúdo < viewport; gerar fixture > 863 px) |

---

## 7. Fronteira com a Fase B (Onnx RT) e regras permanentes de harness

**Checklist das 7 vacinas (obrigatórias da T07 em diante):**
1. driver único + kill por PID/cmdline via `Get-CimInstance` (nunca `adb kill-server` cego);
2. `files/` em `run-as` (nunca caminho absoluto do app);
3. `chown UID:ext_data_rw` pós-`cp` como root;
4. backup com gate de tamanho+SHA antes de qualquer escrita no aparelho;
5. `esperar_morte` pós-`force-stop` antes do próximo passo;
6. parcial-antes-da-limpeza (salvar JSONL/parcial antes de qualquer `clear`);
7. `resfriar()` com bateria+skin+status antes de bateria térmica.
Regra transversal de nomenclatura: `fallback=True` mecânico sem execução vira
**`NAO_ENGAJADO`**, nunca "fallback".

**Gancho T07:** `DEF-ORT-001` em `WhisperActivity.kt:4798–4807` (verificado: as
mensagens "Selecione um modelo Onnx RT…" em `:4801` e "Instale ou ative…" em
`:4806`) + ausência de provisionamento do pacote ORT no aparelho — primeiro
alvo da Fase B é reproduzir o bloqueio e provisionar o pacote antes de qualquer
benchmark.
