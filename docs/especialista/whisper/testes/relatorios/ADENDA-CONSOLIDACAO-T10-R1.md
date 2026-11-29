# Adenda R1 à consolidação A+B (erratas A1–A5 + correções de totais)

Derivada de `REVISAO-WHISPER-TESTES-T10.md`. Não edita nenhum selado; corrige o
instrumento (`scripts/t10_r1_consolidar.py`, testes, matrizes R1). Lab ≠ produção.

## Errata A1 — falso DENTRO

- `b4-small-cpu-c1-r1/r2` (`BENCH-WHISPER-T09-LIVE.csv#L52-L53`): classe legada
  `DENTRO` → R1 `NAO_MEDIDO` (cauda `-1/NA` não provada; ΔWER −49,50pp descritivo,
  áudio 73.960 vs B0 75.000; deriva/série 1Hz não vinculada; lag p95 7.785 sem
  teto de 4 s para pesados). Sem violação demonstrada e sem gate completo.
- Regra R1 (§6.4.1–§6.4.6, por métrica): `FORA` = violação demonstrada (D_UI
  p50>4500/p95>7500, STOP>6000, TTFT>5000, idx>3, perdidas>0, churn>0,25 com
  cadência vinculada); `NAO_MEDIDO` = gate não demonstrado sem violação;
  `DENTRO` = todos os aplicáveis demonstrados. ΔWER só pareado (mesma fixture +
  mesmo audio_ms + mesmo n_ref + mesma B0); C1/C5 com bytes diferentes = descritivo.

## Errata A2 — denominador e população

- `2/194/73` (269 linhas T10) = contagem de linhas misturadas, não taxa de
  conformidade: 95 T04-LIVE + 107 T09-LIVE + 17 ORACULOS (reais) + 26 T09-B0 +
  12 T04-B0 agg + 8 PERFIS + 4 planejados.
- R1 canônico: **EXEC 218 + QAR 1** (`b6-retry-tiny-cpu-c4`, quarentena
  proveniência incerta, fora do numerador). B0 como REF/enriquecimento por
  `run_id` (26 T09 por rep + 12 T04 agregadas); 8 PERFIS como join WER-only nos
  8 b7 (`c1` vs `c2_700`); 4 planejados Bloco 7 turbo como `NAO_MEDIDO (ambiente)`.
- IDs: `EXEC:<MOTOR>-LIVE-<CAMP>-<modelo>-PED<hw>-EFE<hw>-<fixture>-<VAD>-<rep>`;
  `REF:B0-*`, `ENR:PERFIL-*`, `PLAN:*`, `QAR:*`. Resumos por motor × hardware
  **efetivo e pedido** × modelo, com bases `N_exec` vs `N_linhas` separadas.
- Resultado R1 (EXEC): **FORA 136, NAO_MEDIDO 82** (+ QAR 1). `DENTRO 0`:
  nenhuma rep tem todos os gates demonstrados com série/cadência vinculada —
  leitura estrita, não pessimismo. Reclassificadas vs T10: b4 ×2 + divergências
  de motivo (ex. `b6-turbo-npu-c4` agora com `DEF-ORT-007` explícito).

## Errata A3 — controles sobre dados reais

- Varreduras `True` fixo eliminadas; detectores lêem CSVs + JSONs T09b:
  CN1 S02 (3 passos B CPP + `ort-route-*/2` → REJEITADAS);
  CN2 12 UI-inf (branco/vermelho, `t09b-checks.txt#L7`, EP inferido
  `t09b_analisar.py#L297-L307` → NAO provado);
  CN3 `b6-turbo-npu-c4` (NPU→CPU, chunks 0/0/0/0 → FORA divergência explícita);
  replay 14 T09 (`limite:199:` sem trecho/job → INCONCLUSIVOS, `replay_valido`
  exige motivo + trecho/job + recibo/rota);
  CN4 vazios (21 T09 + `b8-s07-r1` BLOQUEADO anti-wipe → NAO_MEDIDO);
  CN5 A/A (S01–S10 mesma fixture → frescor INCONCLUSIVO);
  CN6 `balanced=True` 17/17 sem meio-fala → não prova cauda.
- `htp-cpu` aceito só comprovado (HYBRID + turbo + chunk htp/htp-cpu>0 + recibo
  `ort-route-*`): T09 9× `b4-turbo-hybrid-*` (rota OK, SLO FORA:LAG por prova
  própria); T09b 0. HYBRID sem chunk = rota efetiva registrada, sem crédito.
- Silêncio: texto observado preservado (28/28, sistemático por modelo); EPs dos
  12 inferidos zerados (rota `NAO_MEDIDO`). Verde = detector funcionando.

## Errata A4 — velocidade

- Alias `LONGO`/`F-LONGO` → canônico `LONGO` + `label_original`; fantasma
  `F-LONGO N=0` eliminado. Prova T08: fria RTF 0,078 (`l-turbo-hybrid-longo-fria`,
  `usada_no_resumo=True`) + quentes 0,068/0,070/0,069 (mediana **0,069**).
- 78 medições T09-branco fora da matriz de arquivo →
  `BENCH-WHISPER-T10-R1-BRANCO-SUPLEMENTO.csv` (timer `Parar→resumo`,
  `T09OrtLiveTest.kt#L212-L231`), nunca `arquivo-headless`/inferência pura.
- Estratos: E1 frio (T01 + T08 fria), E2 recarga (T02, `reuso_contexto=False`),
  E3 sessão reutilizada (T08 quente, `cache_hit=True`). T01/T02 não agrupados sem
  prova de APK/fixture/config/timer. Speedup só E1×E1 ou E3×E3, mesma fixture e
  cronômetro (inferência×inferência, e2e×e2e). ORT quente × WCPP fria não é speedup.
- Negativas fora das medianas: OpenCL turbo RECUSADO (T01 3 + T02 14, guarda),
  ANR DEF-WCPP-006, NAO_ENGAJADO, warmups/controles (T02 29, T08 24+1).
  Timer original de `rtf`, mediana/min/max + N válido por métrica, WER/CER com
  contagens/denominadores/exclusões, preferências vs threads reais separados.

## Errata A5 — proveniência

- `perfil_VAD` pedido vs efetivo separados; efetivo por `strategy_desc`
  (B0 15000/3000, C1 8000/1000, C2 9000/1000, c2_700 corte 700); WCPP usa perfil
  T04 (nunca `N/A`). 90 vazios legados resolvidos ou `NAO_MEDIDO` com motivo.
- `trilha-entrada.jsonl`: 219 vínculos id→origem/SHA/rota (SHA das 3 fontes live;
  recibo/job/trecho quando o CSV dispõe; lacunas declaradas, não completadas com
  outro APK/modelo/fase).
- Mapa T01–T09b: R1 (T10 15/15, T08-R1 4/4, T09-R1 5/5, T09b 34/35) prevalece;
  divergências legadas = versão historicamente substituída. T02/T03: `aguarda
  revisão` (sem parecer formal; CSV/JSONL + errata `t03_errata_t02_35.py`).

## Totais corrigidos

| Matriz | Legado T10 | R1 |
|---|---|---|
| Velocidade (arquivo pronto) | 117 grupos (incl. 27 branco + 1 fantasma F-LONGO) | **101 grupos** + suplemento 78 |
| Conformidade | 269 linhas: DENTRO 2 / FORA 194 / NAO_MEDIDO 73 | **219 canônicas: FORA 136 / NAO_MEDIDO 82 (+QAR 1)** |
| DENTRO | 2 (falsos b4) | 0 (estrito; b4 → NAO_MEDIDO) |
| Replays admitidos | 14 (string não vazia) | 0 (14 INCONCLUSIVOS, listados) |
| UI-inf creditados | 0 listados ("75/75") | 12 listados, sem crédito |
| Checks | 47/47 (2 varreduras `True` fixo) | **57/57 sobre dados reais** |
