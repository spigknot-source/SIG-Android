# BENCH-WHISPER-T10-R1-VELOCIDADE (gerado por `scripts/t10_r1_consolidar.py`)

> R1 host-only. Correcoes A4: alias LONGO/F-LONGO unificado (canon LONGO + label_original, sem fantasma N=0);
> T09-branco fora da matriz de arquivo (ver BRANCO-SUPLEMENTO, timer Parar->resumo);
> estratos E1 frio / E2 recarga / E3 sessao reutilizada; speedup so no mesmo estrato/cronometro/fixture.

Grupos: 101 (arquivo pronto: T01 E1 + T02 E2 + T08 E1/E3). Suplemento branco: 78 medicoes.

## Estratos

| Estrato | Definicao | Fontes |
|---|---|---|
| E1-frio | processo frio: cache_hit=False / model_cache_hit=false | T01 smoke; T08 fria |
| E2-recarga | recarga no mesmo processo (reuso_contexto=False; releaseLoadedModel) | T02 |
| E3-sessao-reutilizada | sessao reutilizada provada (cache_hit=True) | T08 quente |

## Turbos HYBRID LONGO (prova T08)

| rep | t_total_ms | rtf | fase |
|---|---|---|---|
| l-turbo-hybrid-longo-fria | 22997 | 0.078 | fria (E1) |
| quente rep1 | 20144 | 0.068 | quente (E3) |
| quente rep2 | 20498 | 0.070 | quente (E3) |
| quente rep3 | 20290 | 0.069 | quente (E3) |

Mediana quentes: **0.069**. Sem linha F-LONGO N=0.

## Exclusoes (fora das medianas, preservadas)

- T01 status!=PASS (RECUSADO OpenCL turbo / guarda): 3
- T02 status=BLOQUEADO (invalido/recusado/bloqueado): 2
- T02 status=RECUSADO (invalido/recusado/bloqueado): 14
- T02 warmup (aquecimento=True) fora da mediana: 29
- T08 fora do resumo (fase=controle) warmup/controle: 1
- T08 fora do resumo (fase=warmup) warmup/controle: 24

## Nota T09-branco

As 78 medicoes do mic branco (T09OrtLiveTest L212-231, timer `Parar->resumo`) estao em
`BENCH-WHISPER-T10-R1-BRANCO-SUPLEMENTO.csv`, nunca como `arquivo-headless`/inferencia pura.
Comparar ORT quente (E3) x WCPP fria (E1/E2) nao e speedup controlado.

