# BENCH-WHISPER-T10-R2-CONFORMIDADE (gerado por `scripts/t10_r2_consolidar.py`)

> R2 host-only. Uma linha canonica por execucao real (EXEC+QAR); B0 como referencia/enriquecimento;
> 8 PERFIS como enriquecimento dos 8 b7; `2/194/73` era contagem legada de linhas misturadas, nao taxa.
> Classificacao §6.4.1 por motor x hw pedido/efetivo x modelo, rapido vs pesado (CPU puro small/turbo; HYBRID/NPU->CPU rapido; WCPP turbo-Vulkan pesado).

EXEC: 218 + QAR 1 = 219 (95 T04 + 107 T09-LIVE + 16 ORACULOS EXEC + 1 QAR).
Classes R2 (EXEC): FORA=194, NAO_MEDIDO=24 (+QAR 1).
Reclassificadas vs T10 legada: 35.

## Populacao (EXEC/QAR/REF/ENR/PLAN)

| Conjunto | N | Papel |
|---|---|---|
| EXEC T04-LIVE (WCPP) | 95 | execucao real |
| EXEC T09-LIVE (ORT) | 107 | execucao real |
| EXEC T09b-ORACULOS (ORT) | 16 | execucao real |
| QAR b6-retry-tiny-cpu-c4 | 1 | quarentena proveniencia incerta |
| REF T09-LIVE-B0 | 26 | baseline por rep (enriquece, nao +26 execucoes) |
| REF T04-LIVE-B0 | 12 | baseline agregada (referencia, sem classe) |
| ENR T09b-PERFIS | 8 | WER-only, join nos 8 b7 |
| PLAN Bloco 7 turbo | 4 | protocolo nao executado (NAO_MEDIDO ambiente) |

## Resumo por motor x hardware pedido x hardware efetivo x modelo (EXEC; QAR fora do numerador)

| motor | hw_pedido | hw_efetivo | modelo | classe_motor | N_exec | DENTRO | FORA | NAO_MEDIDO | QAR |
|---|---|---|---|---|---|---|---|---|---|
| ORT | CPU | CPU | base | rapido | 15 | 0 | 14 | 1 | 0 |
| ORT | CPU | CPU | small | pesado | 9 | 0 | 3 | 6 | 0 |
| ORT | CPU | CPU | tiny | rapido | 16 | 0 | 12 | 4 | 0 |
| ORT | CPU | CPU | turbo | pesado | 6 | 0 | 6 | 0 | 0 |
| ORT | HYBRID | NPU->CPU | turbo | rapido | 9 | 0 | 9 | 0 | 0 |
| ORT | NPU | CPU | turbo | pesado | 1 | 0 | 1 | 0 | 0 |
| ORT | NPU | NPU FP16 | base | rapido | 23 | 0 | 16 | 7 | 0 |
| ORT | NPU | NPU FP16 | tiny | rapido | 15 | 0 | 11 | 4 | 0 |
| ORT | NPU | NPU W8A16 | small | rapido | 15 | 0 | 15 | 0 | 0 |
| ORT | NPU | NPU W8A16 | turbo | rapido | 14 | 0 | 12 | 2 | 0 |
| WCPP | CPU | CPU | base | rapido | 15 | 0 | 15 | 0 | 0 |
| WCPP | CPU | CPU | small | pesado | 5 | 0 | 5 | 0 | 0 |
| WCPP | CPU | CPU | tiny | rapido | 13 | 0 | 13 | 0 | 0 |
| WCPP | CPU | CPU | turbo | pesado | 1 | 0 | 1 | 0 | 0 |
| WCPP | Vulkan | Vulkan | base | rapido | 23 | 0 | 23 | 0 | 0 |
| WCPP | Vulkan | Vulkan | small | rapido | 18 | 0 | 18 | 0 | 0 |
| WCPP | Vulkan | Vulkan | tiny | rapido | 19 | 0 | 19 | 0 | 0 |
| WCPP | Vulkan | Vulkan | turbo | pesado | 1 | 0 | 1 | 0 | 0 |

## Detalhamento b4-small-cpu-c1-r1/r2 (regras gerais, sem hardcoded DENTRO)

b4-small-cpu-c1-r1: NAO_MEDIDO (NAO_MEDIDO:DWER-descritivo(audio/entrada nao equivalente),cauda(nao provada),lag/deriva(serie 1Hz nao vinculada) | pesado); b4-small-cpu-c1-r2: NAO_MEDIDO (NAO_MEDIDO:DWER-descritivo(audio/entrada nao equivalente),cauda(nao provada),lag/deriva(serie 1Hz nao vinculada) | pesado)

Queda em NAO_MEDIDO pelas regras gerais (cauda nao provada + DWER descritivo + deriva/serie ausente); lag p95 sem teto de 4 s para pesados.

## Detalhamento b6-turbo-npu-c4 (regras gerais, sem hardcoded FORA)

b6-turbo-npu-c4: FORA (FORA:TTFT=9071>5000,D_UI_p95=8462>7500,STOP=20816>6000,DIVERGENCIA NPU pedido/CPU efetivo | NAO_MEDIDO:DWER(sem B0 pareado),cauda(nao provada),lag/deriva(serie 1Hz nao vinculada) | pesado)

Queda em FORA pelas regras gerais (divergencia NPU->CPU + TTFT/D_UI/STOP alem dos tetos de pesado + cauda nao provada visivel no motivo).

## A3 - controles sobre dados reais (detector funcionando, nao celulas verdes)

- CN1 S02: 3 passos B (IDs b8-s02-r1,b8-s02-r2,b8-s02-r3) rotulo CPP + recibo ort-route -> REJEITADAS como prova de troca.
- CN2 UI-inf: 12 branco/vermelho T09b sem recibo (IDs b9-base-cpu-bra-r1,b9-base-cpu-ver-r1,b9-base-npu-bra-r1,b9-base-npu-ver-r1,b9-small-cpu-bra-r1,b9-small-npu-bra-r1,b9-tiny-cpu-bra-r1,b9-tiny-cpu-ver-r1,b9-tiny-npu-bra-r1,b9-tiny-npu-ver-r1,b9-v3Turbo-cpu-bra-r1,b9-v3Turbo-npu-bra-r1; t09b-checks UI-inf=12) -> motor/EP NAO provado, rota=NAO_MEDIDO.
- CN3 b6-turbo-npu-c4: NPU pedido/CPU efetivo, chunks 0/0/0/0 -> DIVERGENCIA explicita FORA (DEF-ORT-007, causa aberta).
- Replay: 14 com replay>0 sem trecho/job correlacionado (IDs b3-b0-base-npu-c1-r1,b3-b0-base-npu-c1-r2,b3-b0-small-npu-c1-r1,b3-b0-small-npu-c1-r2,b4-base-npu-c2-r1,b4-base-npu-c2-r2,b4-base-npu-c2-r3,b4-base-npu-c5-r2...) -> INCONCLUSIVOS (motivo generico).
- Vazios: 1 (IDs b8-s07-r1) sem execucao -> NAO_MEDIDO, sem credito de ausencia.
- A/A: 2 grupos com texto identico (ex. ('b8-s01-hybtiny-r1', 'b8-s01-tinycpu-r1', 'b8-s01-tinycpu-r2')) -> frescor INCONCLUSIVO (sem PASS por A/A).
- CN6 balanced/EOF: 17/17 ORACULOS balanced=True sem parada meio-fala -> NAO prova cauda.
- htp-cpu: COMPROVADO 9/9 (IDs b4-turbo-hybrid-c1-r1,b4-turbo-hybrid-c1-r2,b4-turbo-hybrid-c1-r3,b4-turbo-hybrid-c2-r1...) T09; T09b 0 (HYBRID sem chunk = rota efetiva sem credito).
- Silencio: texto observado preservado; EPs inferidos dos 12 sem credito (rota NAO_MEDIDO).

## VAD efetivo

Por `strategy_desc` (max/corte): B0=15000/3000, C1=8000/1000, C2=9000/1000, c2_700=corte 700.
WCPP usa perfil T04 (nunca `N/A`); ORT por assinatura efetiva ou NAO_MEDIDO com motivo.

## Regra de delta pareado

DWER so comparavel com mesma fixture + mesmo audio_ms + mesmo n_ref + mesma B0 de campanha.
C1/C5 com bytes diferentes: descritivo, `dwer_provado=False`. `DWER>+1,0pp` pareado -> FORA.

## Classe por §6.4.1 (limites aplicados)

Rapidos (ORT NPU/HYBRID/NPU->CPU, ORT CPU tiny/base, WCPP tiny/base/CPU/Vulkan nao-pesado): TTFT<=3000, D50<=2500, D95<=4000, lag p95<=4000, idx<=2, stop<=3000.
Pesados (ORT CPU small/turbo, WCPP CPU small/turbo + turbo Vulkan): TTFT<=5000, D50<=4500, D95<=7500, idx<=3, stop<=6000, lag sem teto (exige serie/nao-deriva para DENTRO).
Ambas: perdidas==0, balanced==true, committed==0, churn<0.25, CAUDA_PERDIDA/PARCIAL->FORA, DWER>+1pp pareado->FORA, divergencia NPU->CPU ou HYBRID-menor->CPU->FORA.
Desempate: violacao provada->FORA (com NAO_MEDIDO visiveis); senao gate sem prova->NAO_MEDIDO; DENTRO so com todos provados.

