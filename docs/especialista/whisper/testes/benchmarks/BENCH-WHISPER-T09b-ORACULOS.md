# BENCH WHISPER T09b — oraculos criticos do ao vivo (Bloco 6 enxuto)

> Gerado por `scripts/t09b_analisar.py`. Cauda C5: marcador ZULU-OITO / frase
> final (`CAUDA_TROCA` = erro fonetico, nao perda). Cauda C4: committer
> (`balanced`/`perdidas`); `Cancelar` -> `CAUDA_DESCARTADA`.

## Tabela 1 — cauda por celula (parar/cancelar)

| run_id | modelo | hw | fixture | stop | cauda_oc/veredito | balanced | perdidas | stop_fin (ms) | classe |
|---|---|---|---|---|---|---|---|---|---|
| b6-base-cpu-c4 | base | CPU | F-LIVE-C4.pcm | parar | -1/CAUDA_OK | True | 0 | 29 | NAO_MEDIDO:DWER |
| b6-base-npu-c4 | base | NPU | F-LIVE-C4.pcm | parar | -1/CAUDA_OK | True | 0 | 45 | FORA:CHURN |
| b6-retry-tiny-cpu-c4 | tiny | CPU | F-LIVE-C4.pcm | parar | -1/CAUDA_OK | True | 0 | 57 | FORA:CHURN |
| b6-small-cpu-c4 | small | CPU | F-LIVE-C4.pcm | parar | -1/CAUDA_OK | True | 0 | 39 | NAO_MEDIDO:DWER |
| b6-small-npu-c4 | small | NPU | F-LIVE-C4.pcm | parar | -1/CAUDA_OK | True | 0 | 49 | FORA:LAG |
| b6-tiny-cpu-c4-cancel | tiny | CPU | F-LIVE-C4.pcm | cancelar | -1/CAUDA_DESCARTADA | True | 0 | 84 | FORA:CHURN |
| b6-tiny-cpu-c5 | tiny | CPU | F-LIVE-C5.pcm | parar | 0/CAUDA_TROCA | True | 0 | 24 | FORA:D_UI,LAG |
| b6-tiny-npu-c4 | tiny | NPU | F-LIVE-C4.pcm | parar | -1/CAUDA_OK | True | 0 | 42 | NAO_MEDIDO:DWER |
| b6-turbo-npu-c4 | v3Turbo | NPU | F-LIVE-C4.pcm | parar | -1/CAUDA_OK | True | 0 | 20816 | FORA:D_UI,LAG,STOP |
| b7-base-c1-c1-r1 | base | NPU | c1_75s.pcm | parar | -1/NA | True | 0 | 39 | FORA:D_UI,LAG |
| b7-base-c1-c1-r2 | base | NPU | c1_75s.pcm | parar | -1/NA | True | 0 | 32 | FORA:D_UI,LAG |
| b7-base-c1-c2_700-r1 | base | NPU | c1_75s.pcm | parar | -1/NA | True | 0 | 65 | NAO_MEDIDO:DWER |
| b7-base-c1-c2_700-r2 | base | NPU | c1_75s.pcm | parar | -1/NA | True | 0 | 30 | NAO_MEDIDO:DWER |
| b7-base-c5-c1-r1 | base | NPU | F-LIVE-C5.pcm | parar | 0/CAUDA_TROCA | True | 0 | 27 | FORA:D_UI,LAG |
| b7-base-c5-c1-r2 | base | NPU | F-LIVE-C5.pcm | parar | 0/CAUDA_TROCA | True | 0 | 38 | FORA:D_UI,LAG |
| b7-base-c5-c2_700-r1 | base | NPU | F-LIVE-C5.pcm | parar | 0/CAUDA_TROCA | True | 0 | 24 | FORA:LAG |
| b7-base-c5-c2_700-r2 | base | NPU | F-LIVE-C5.pcm | parar | 0/CAUDA_TROCA | True | 0 | 27 | FORA:LAG |

## Tabela 2 — scroll / visual / sessao longa

| item | celula | medicao | veredito |
|---|---|---|---|
| scroll overflow (C5 base NPU, contentHeight>viewHeight + scrollY x10) | ver celulas C5 | NAO_MEDIDO (instrumento: runner live sem captura de scrollY) | NAO_MEDIDO |
| distincao visual (screenshot+dum de spans #FFB8F7FF x #88B8F7FF) | - | NAO_MEDIDO (sem captura no runner) | NAO_MEDIDO |
| sessao longa 5min (base NPU: PSS, termico, idx_peak, relogios) | - | NAO_MEDIDO (orcamento; spec pronta) | NAO_MEDIDO |

