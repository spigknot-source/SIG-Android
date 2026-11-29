# BENCH-WHISPER-T10-R1-CONFORMIDADE (gerado por `scripts/t10_r1_consolidar.py`)

> R1 host-only. Uma linha canonica por execucao real (EXEC=218 + QAR=1); B0 como referencia/enriquecimento;
> 8 PERFIS como enriquecimento dos 8 b7; `2/194/73` era contagem legada de linhas misturadas, nao taxa.

EXEC: 218 (95 T04 + 107 T09-LIVE + 16 ORACULOS) + QAR 1 (b6-retry-tiny-cpu-c4).
Classes R1 (EXEC): FORA=136, NAO_MEDIDO=82.
Reclassificadas vs T10 legada: 78.

## A1 — b4-small-cpu-c1-r1/r2

Legada `DENTRO` -> R1 `NAO_MEDIDO`: cauda `-1/NA` nao provada (fixture C1 fora do oraculo C4/C5);
DW `-49,50pp` descritivo (audio 73960 vs B0 75000, bytes diferentes); deriva/serie 1Hz nao vinculada;
lag p95 7785 sem teto de 4s para pesados (small+CPU=pesado). Sem violacao demonstrada, sem gate completo.

## A2 — populacao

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

## A3 — controles sobre dados reais (detector funcionando, nao celulas verdes)

- CN1 S02: 3 passos B (b8-s02-r1/r2/r3) rotulo CPP + recibo ort-route-*/2 -> REJEITADAS como prova de troca.
- CN2 UI-inf: 12 branco/vermelho T09b sem recibo (t09b-checks UI-inf=12) -> motor/EP NAO provado.
- CN3 b6-turbo-npu-c4: NPU pedido/CPU efetivo, chunks 0/0/0/0 -> DIVERGENCIA explicita FORA (causa aberta).
- Replay: 14 com replay>0 sem trecho/job correlacionado -> INCONCLUSIVOS (motivo 'limite:199:' generico).
- TEXTO/SILENCIO: 3 S02 + 28 silencio lidos; A/A mesma fixture nao prova frescor; balanced/EOF nao prova meio-fala.
- htp-cpu: aceito so comprovado (HYBRID+turbo+chunk htp>0+recibo); T09 9x, T09b 0.
- Silencio: texto observado preservado; EPs inferidos dos 12 sem credito.

## VAD efetivo

Por `strategy_desc` (max/corte): B0=15000/3000, C1=8000/1000, C2=9000/1000, c2_700=corte 700.
WCPP usa perfil T04 (nunca `N/A`); 90 vazios legados resolvidos para assinatura efetiva ou NAO_MEDIDO.

## Regra de delta pareado

DWER so comparavel com mesma fixture + mesmo audio_ms + mesmo n_ref + mesma B0 de campanha.
C1/C5 com bytes diferentes: descritivo, `dwer_provado=False`.

