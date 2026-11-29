# BENCH-WHISPER-T10-CONFORMIDADE (gerado por `scripts/t10_consolidar.py`)

> Uma linha por rep com perfil VAD provado (`strategy_desc`); classe §6.4.1 por rep.
> Regra de agregacao: violacao comprovada -> FORA; sem violacao mas sem evidencia -> NAO_MEDIDO;
> DENTRO so com todos os gates demonstrados. `balanced` nao prova texto/cauda/descarte;
> WER sem B0 equivalente nao da delta; C1/C5 com bytes diferentes = descritivo.

## Resumo por motor x hw_pedido x modelo (N e contagens)
| motor | hw_pedido | modelo | N | DENTRO | FORA | NAO_MEDIDO |
|---|---|---|---:|---|---|---|
| ORT | CPU | base | 19 | 0 | 14 | 5 |
| ORT | CPU | small | 11 | 2 | 3 | 6 |
| ORT | CPU | tiny | 21 | 0 | 13 | 8 |
| ORT | CPU | v3Turbo | 6 | 0 | 6 | 0 |
| ORT | HYBRID | v3Turbo | 9 | 0 | 9 | 0 |
| ORT | NPU | base | 35 | 0 | 16 | 19 |
| ORT | NPU | small | 19 | 0 | 15 | 4 |
| ORT | NPU | tiny | 19 | 0 | 11 | 8 |
| ORT | NPU | v3Turbo | 23 | 0 | 13 | 10 |
| WCPP | 0 | base | 17 | 0 | 15 | 2 |
| WCPP | 0 | small | 7 | 0 | 5 | 2 |
| WCPP | 0 | tiny | 15 | 0 | 13 | 2 |
| WCPP | 0 | v3Turbo | 1 | 0 | 0 | 1 |
| WCPP | 1 | base | 25 | 0 | 23 | 2 |
| WCPP | 1 | small | 20 | 0 | 18 | 2 |
| WCPP | 1 | tiny | 21 | 0 | 19 | 2 |
| WCPP | 1 | v3Turbo | 1 | 0 | 1 | 0 |

Totais: N=269 DENTRO=2 FORA=194 NAO_MEDIDO=73

## Notas de metodo
- B0 (T04 agregada + T09 por rep): referencia de delta, sem classe; dwer_provado=False sem B0 equivalente.
- C1/C5 entre perfis com bytes efetivamente alimentados diferentes: descritivo, nao delta comparavel.
- Turbo HYBRID com htp-cpu comprovado: ADMITIDO (DEF-ORT-003/007); replay so com motivo+escopo+roota.
- Recusa por desenho e BLOQUEADO anti-wipe na coluna motivo (ex.: Bloco 7 turbo, S07 kill-9).

## Controles negativos (esperado: REJEITADO como prova)
- CN1-cpp-com-recibo-ort: REJEITADO (OK) — rotulo CPP com recibo ort-route-*: prova de troca INVALIDA
- CN2-ui-inf-sem-recibo: REJEITADO (OK) — sem recibo ort-route (S02-T09b): motor NAO provado
- CN3-npu-pedido-cpu-efetivo: REJEITADO (OK) — NPU pedido com cpu efetivo: DIVERGENCIA provada (fallback)
- CN4-saida-vazia-job-nao-exec: REJEITADO (OK) — job nao executado: NAO_MEDIDO (nao e evidencia de ausencia)
- CN5-aa-nao-detecta-stale: REJEITADO (OK) — A/A texto igual: incapaz de detectar STALE (frescor NAO provado)
- CN6-balanced-sem-meio-fala: REJEITADO (OK) — balanced=true + parada so em EOF: NAO prova cauda meio-fala

