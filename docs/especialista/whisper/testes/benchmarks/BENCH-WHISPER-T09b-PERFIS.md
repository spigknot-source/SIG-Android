# BENCH WHISPER T09b — matriz de perfis C1 e C2_700 (Bloco 7 enxuto)

> Gerado por `scripts/t09b_analisar.py`. B0 e C2 vêm da T09 (baseline);
> C1 (`8000/1000`) e C2_700 (`9000/700`) medidos aqui em `base`/`v3Turbo` NPU.
> Deltas `vs B0 (T09)` e `vs C2 (T09)`: `+` = pior que a baseline.

## Tabela B0 x C1 x C2 x C2_700 (base/v3Turbo NPU x C1/C5)

| modelo | fixture | perfil | N | strategy_desc OK | WER (e/N) | dWER vs B0-T09 | dWER vs C2-T09 |
|---|---|---|---|---|---|---|---|
| base | c1_75s.pcm | B0-T09 | - | - | 1.218 | - | - |
| base | c1_75s.pcm | C2-T09 | - | - | 1.267 | - | - |
| base | c1_75s.pcm | C1 | 2 | 2/2 | 1.277 (129/101) | +5.9pp | +1.0pp |
| base | c1_75s.pcm | C2_700 | 2 | 2/2 | 1.168 (118/101) | -4.9pp | -9.9pp |
| base | F-LIVE-C5.pcm | B0-T09 | - | - | 0.199 | - | - |
| base | F-LIVE-C5.pcm | C2-T09 | - | - | 0.282 | - | - |
| base | F-LIVE-C5.pcm | C1 | 2 | 2/2 | 0.278 (74/266) | +7.9pp | -0.4pp |
| base | F-LIVE-C5.pcm | C2_700 | 2 | 2/2 | 0.282 (75/266) | +8.3pp | -0.0pp |
| v3Turbo | c1_75s.pcm | B0-T09 | - | - | 1.178 | - | - |
| v3Turbo | c1_75s.pcm | C2-T09 | - | - | 1.040 | - | - |
| v3Turbo | c1_75s.pcm | C1 | 0 | NAO_MEDIDO | NAO_MEDIDO | NAO_MEDIDO | NAO_MEDIDO |
| v3Turbo | c1_75s.pcm | C2_700 | 0 | NAO_MEDIDO | NAO_MEDIDO | NAO_MEDIDO | NAO_MEDIDO |
| v3Turbo | F-LIVE-C5.pcm | B0-T09 | - | - | 0.196 | - | - |
| v3Turbo | F-LIVE-C5.pcm | C2-T09 | - | - | 0.233 | - | - |
| v3Turbo | F-LIVE-C5.pcm | C1 | 0 | NAO_MEDIDO | NAO_MEDIDO | NAO_MEDIDO | NAO_MEDIDO |
| v3Turbo | F-LIVE-C5.pcm | C2_700 | 0 | NAO_MEDIDO | NAO_MEDIDO | NAO_MEDIDO | NAO_MEDIDO |

