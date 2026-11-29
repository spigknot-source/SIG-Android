# BENCH WHISPER T08 — velocidade ORT (arquivo pronto, rota ORT)

> Gerado por `scripts/t08_analisar.py` a partir dos JSONLs brutos; zero numero digitado.
> Fixtures: **F-CURTO** (12,090 s) e **F-LONGO** (294,410 s). Frio = processo novo
> (`am force-stop` so do whisperlab); quente = mesmo processo/modelo/HW.
> Warmup (rep 0 da invocacao quente) excluida dos resumos; presente no CSV com `usada_no_resumo=false`.
> Regra 11: dado nao medido = NAO_MEDIDO.
> WER/CER: minusculas, sem pontuacao, digitos->extenso pt-BR (mapa 0–99 + centenas ate 999).

## Tabela 1 — matriz ORT (frio/quente separados)

| modelo | hw | fixture | origem | N | t_total med [min–max] (ms) | RTF med [min–max] | cache_hit | rota_efetiva | WER med (erros/Nref) | PSS depois med (MB) | temp max (C) |
|---|---|---|---|---:|---:|---|---|---|---|---|---|---|
| tiny | CPU | CURTO | fria | 1 | 2300 [2300–2300] | 0.190 [0.190–0.190] | 0/1 | CPU | 0.368 (7/19) | 656.4 | 25.4 |
| tiny | CPU | CURTO | quente | 5 | 900 [782–933] | 0.074 [0.065–0.077] | 5/5 | CPU | 0.368 (7/19) | 689.8 | 25.5 |
| tiny | NPU | CURTO | fria | 1 | 2308 [2308–2308] | 0.191 [0.191–0.191] | 0/1 | NPU FP16 | 0.316 (6/19) | 358.9 | 25.5 |
| tiny | NPU | CURTO | quente | 5 | 865 [812–881] | 0.072 [0.067–0.073] | 0/5 | NPU FP16 | 0.316 (6/19) | 381.2 | 25.5 |
| base | CPU | CURTO | fria | 1 | 2914 [2914–2914] | 0.241 [0.241–0.241] | 0/1 | CPU | 0.263 (5/19) | 853.8 | 25.7 |
| base | CPU | CURTO | quente | 5 | 1143 [1131–1214] | 0.095 [0.094–0.100] | 5/5 | CPU | 0.263 (5/19) | 863.3 | 25.7 |
| base | NPU | CURTO | fria | 1 | 2712 [2712–2712] | 0.224 [0.224–0.224] | 0/1 | NPU FP16 | 0.263 (5/19) | 329.9 | 25.8 |
| base | NPU | CURTO | quente | 5 | 1047 [970–1112] | 0.087 [0.080–0.092] | 0/5 | NPU FP16 | 0.263 (5/19) | 447.0 | 25.8 |
| small | CPU | CURTO | fria | 1 | 4876 [4876–4876] | 0.403 [0.403–0.403] | 0/1 | CPU | 0.316 (6/19) | 1452.0 | 25.9 |
| small | CPU | CURTO | quente | 5 | 2693 [2667–2723] | 0.223 [0.221–0.225] | 5/5 | CPU | 0.316 (6/19) | 1447.9 | 25.9 |
| small | NPU | CURTO | fria | 1 | 3991 [3991–3991] | 0.330 [0.330–0.330] | 0/1 | NPU W8A16 | 0.368 (7/19) | 389.8 | 26.0 |
| small | NPU | CURTO | quente | 5 | 2203 [2102–2223] | 0.182 [0.174–0.184] | 0/5 | NPU W8A16 | 0.368 (7/19) | 455.2 | 26.1 |
| turbo | CPU | CURTO | fria | 1 | 11181 [11181–11181] | 0.925 [0.925–0.925] | 0/1 | CPU | 0.263 (5/19) | 2215.6 | 26.2 |
| turbo | CPU | CURTO | quente | 5 | 8301 [8109–8446] | 0.687 [0.671–0.699] | 5/5 | CPU | 0.263 (5/19) | 2554.7 | 26.6 |
| turbo | NPU | CURTO | fria | 1 | 3508 [3508–3508] | 0.290 [0.290–0.290] | 0/1 | NPU W8A16 | 0.211 (4/19) | 302.3 | 27.1 |
| turbo | NPU | CURTO | quente | 5 | 910 [892–978] | 0.075 [0.074–0.081] | 5/5 | NPU W8A16 | 0.211 (4/19) | 336.7 | 27.3 |
| turbo | HYBRID | CURTO | fria | 1 | 4728 [4728–4728] | 0.391 [0.391–0.391] | 0/1 | NPU→CPU | 0.263 (5/19) | 1231.0 | 27.4 |
| turbo | HYBRID | CURTO | quente | 5 | 1249 [1191–1305] | 0.103 [0.099–0.108] | 5/5 | NPU→CPU | 0.263 (5/19) | 1237.2 | 27.5 |
| tiny | CPU | LONGO | fria | 1 | 15874 [15874–15874] | 0.054 [0.054–0.054] | 0/1 | CPU | 0.283 (154/545) | 654.6 | 27.7 |
| tiny | CPU | LONGO | quente | 3 | 15385 [14856–15588] | 0.052 [0.050–0.053] | 3/3 | CPU | 0.283 (154/545) | 688.2 | 28.4 |
| tiny | NPU | LONGO | fria | 1 | 8019 [8019–8019] | 0.027 [0.027–0.027] | 0/1 | NPU FP16 | 0.187 (102/545) | 347.3 | 27.8 |
| tiny | NPU | LONGO | quente | 3 | 6838 [6790–6980] | 0.023 [0.023–0.024] | 0/3 | NPU FP16 | 0.187 (102/545) | 361.2 | 27.7 |
| base | CPU | LONGO | fria | 1 | 22031 [22031–22031] | 0.075 [0.075–0.075] | 0/1 | CPU | 0.182 (99/545) | 900.5 | 27.8 |
| base | CPU | LONGO | quente | 3 | 21859 [20578–22448] | 0.074 [0.070–0.076] | 3/3 | CPU | 0.182 (99/545) | 917.3 | 27.6 |
| base | NPU | LONGO | fria | 1 | 11009 [11009–11009] | 0.037 [0.037–0.037] | 0/1 | NPU FP16 | 0.171 (93/545) | 412.6 | 27.5 |
| base | NPU | LONGO | quente | 3 | 9192 [9101–9215] | 0.031 [0.031–0.031] | 0/3 | NPU FP16 | 0.171 (93/545) | 414.2 | 27.5 |
| small | CPU | LONGO | fria | 1 | 46969 [46969–46969] | 0.160 [0.160–0.160] | 0/1 | CPU | 0.187 (102/545) | 1495.3 | 27.8 |
| small | CPU | LONGO | quente | 3 | 47370 [45782–48343] | 0.161 [0.156–0.164] | 3/3 | CPU | 0.187 (102/545) | 1529.2 | 28.8 |
| small | NPU | LONGO | fria | 1 | 26878 [26878–26878] | 0.091 [0.091–0.091] | 0/1 | NPU W8A16 | 0.198 (108/545) | 368.6 | 28.5 |
| small | NPU | LONGO | quente | 3 | 24660 [24563–24741] | 0.084 [0.083–0.084] | 0/3 | NPU W8A16 | 0.198 (108/545) | 368.7 | 28.7 |
| turbo | CPU | LONGO | fria | 1 | 106639 [106639–106639] | 0.362 [0.362–0.362] | 0/1 | CPU | 0.171 (93/545) | 2548.1 | 28.3 |
| turbo | CPU | LONGO | quente | 3 | 110722 [109439–113458] | 0.376 [0.372–0.385] | 3/3 | CPU | 0.171 (93/545) | 2540.3 | 32.5 |
| turbo | NPU | LONGO | fria | 1 | 15360 [15360–15360] | 0.052 [0.052–0.052] | 0/1 | NPU W8A16 | 0.176 (96/545) | 353.5 | 27.7 |
| turbo | NPU | LONGO | quente | 3 | 12888 [12814–12896] | 0.044 [0.044–0.044] | 3/3 | NPU W8A16 | 0.176 (96/545) | 341.3 | 27.9 |
| turbo | HYBRID | LONGO | fria | 1 | 22997 [22997–22997] | 0.078 [0.078–0.078] | 0/1 | NPU→CPU | 0.183 (100/545) | 1309.4 | 27.5 |
| turbo | HYBRID | LONGO | quente | 3 | 20290 [20144–20498] | 0.069 [0.068–0.070] | 3/3 | NPU→CPU | 0.183 (100/545) | 1296.1 | 28.1 |

## Tabela 2 — varredura de threads (ORT CPU, F-CURTO)

> threads=4 reutiliza a celula CPU do Bloco B (mesmas condicoes); driver pula, analisador reutiliza.

| modelo | threads_sol | origem | N | threads_ef | clamp | RTF med [min–max] | WER med | fonte |
|---|---|---|---:|---|---|---|---|---|
| tiny | 2 | fria | 1 | 2 | nao | 0.217 [0.217–0.217] | 0.368 | BlocoC |
| tiny | 2 | quente | 3 | 2 | nao | 0.077 [0.072–0.079] | 0.368 | BlocoC |
| tiny | 4 | fria | 1 | 4 | nao | 0.190 [0.190–0.190] | 0.368 | BlocoB |
| tiny | 4 | quente | 5 | 4 | nao | 0.074 [0.065–0.077] | 0.368 | BlocoB |
| tiny | 6 | fria | 1 | 6 | nao | 0.210 [0.210–0.210] | 0.368 | BlocoC |
| tiny | 6 | quente | 3 | 6 | nao | 0.085 [0.071–0.086] | 0.368 | BlocoC |
| tiny | 8 | fria | 1 | 8 | nao | 0.220 [0.220–0.220] | 0.368 | BlocoC |
| tiny | 8 | quente | 3 | 8 | nao | 0.109 [0.107–0.109] | 0.368 | BlocoC |
| small | 2 | fria | 1 | 2 | nao | 0.487 [0.487–0.487] | 0.316 | BlocoC |
| small | 2 | quente | 3 | 2 | nao | 0.293 [0.291–0.296] | 0.316 | BlocoC |
| small | 4 | fria | 1 | 4 | nao | 0.403 [0.403–0.403] | 0.316 | BlocoB |
| small | 4 | quente | 5 | 4 | nao | 0.223 [0.221–0.225] | 0.316 | BlocoB |
| small | 6 | fria | 1 | 6 | nao | 0.419 [0.419–0.419] | 0.316 | BlocoC |
| small | 6 | quente | 3 | 6 | nao | 0.243 [0.237–0.251] | 0.316 | BlocoC |
| small | 8 | fria | 1 | 8 | nao | 0.499 [0.499–0.499] | 0.316 | BlocoC |
| small | 8 | quente | 3 | 8 | nao | 0.320 [0.319–0.321] | 0.316 | BlocoC |

## Tabela 3 — ranking ORT por modelo + comparativo ORT (T08 quente) x Whisper.cpp (T02)

> Baseline T02 = perfil `padrao`, backend `cpu` (`c-<m>-cpu-padrao` / `l-<m>-cpu-padrao`), sem aquecimento.
> speedup = RTF_T02 / RTF_T08; delta_WER = WER_T08 − WER_T02.

| modelo | fixture | hw_T08 | N_T08 | RTF_T08 med | RTF_T02 med (N) | speedup | WER_T08 | WER_T02 | delta_WER |
|---|---|---|---|---:|---|---|---|---|---|
| tiny | CURTO | CPU | 5 | 0.074 | 0.231 (6) | 3.10 | 0.368 | 0.263 | +0.105 |
| tiny | CURTO | NPU | 5 | 0.072 | 0.231 (6) | 3.22 | 0.316 | 0.263 | +0.053 |
| tiny | CURTO | HYBRID | 0 | NAO_MEDIDO | 0.231 (6) | NAO_MEDIDO | NAO_MEDIDO | 0.263 | NAO_MEDIDO |
| base | CURTO | CPU | 5 | 0.095 | 0.496 (6) | 5.25 | 0.263 | 0.526 | -0.263 |
| base | CURTO | NPU | 5 | 0.087 | 0.496 (6) | 5.73 | 0.263 | 0.526 | -0.263 |
| base | CURTO | HYBRID | 0 | NAO_MEDIDO | 0.496 (6) | NAO_MEDIDO | NAO_MEDIDO | 0.526 | NAO_MEDIDO |
| small | CURTO | CPU | 5 | 0.223 | 1.728 (6) | 7.76 | 0.316 | 0.368 | -0.053 |
| small | CURTO | NPU | 5 | 0.182 | 1.728 (6) | 9.48 | 0.368 | 0.368 | +0.000 |
| small | CURTO | HYBRID | 0 | NAO_MEDIDO | 1.728 (6) | NAO_MEDIDO | NAO_MEDIDO | 0.368 | NAO_MEDIDO |
| turbo | CURTO | CPU | 5 | 0.687 | 8.985 (6) | 13.09 | 0.263 | 0.263 | -0.000 |
| turbo | CURTO | NPU | 5 | 0.075 | 8.985 (6) | 119.37 | 0.211 | 0.263 | -0.053 |
| turbo | CURTO | HYBRID | 5 | 0.103 | 8.985 (6) | 86.97 | 0.263 | 0.263 | -0.000 |
| tiny | LONGO | CPU | 3 | 0.052 | 0.167 (1) | 3.20 | 0.283 | 0.119 | +0.163 |
| tiny | LONGO | NPU | 3 | 0.023 | 0.167 (1) | 7.19 | 0.187 | 0.119 | +0.068 |
| tiny | LONGO | HYBRID | 0 | NAO_MEDIDO | 0.167 (1) | NAO_MEDIDO | NAO_MEDIDO | 0.119 | NAO_MEDIDO |
| base | LONGO | CPU | 3 | 0.074 | 0.344 (1) | 4.64 | 0.182 | 0.094 | +0.088 |
| base | LONGO | NPU | 3 | 0.031 | 0.344 (1) | 11.03 | 0.171 | 0.094 | +0.077 |
| base | LONGO | HYBRID | 0 | NAO_MEDIDO | 0.344 (1) | NAO_MEDIDO | NAO_MEDIDO | 0.094 | NAO_MEDIDO |
| small | LONGO | CPU | 3 | 0.161 | 1.139 (1) | 7.08 | 0.187 | 0.138 | +0.050 |
| small | LONGO | NPU | 3 | 0.084 | 1.139 (1) | 13.60 | 0.198 | 0.138 | +0.061 |
| small | LONGO | HYBRID | 0 | NAO_MEDIDO | 1.139 (1) | NAO_MEDIDO | NAO_MEDIDO | 0.138 | NAO_MEDIDO |
| turbo | LONGO | CPU | 3 | 0.376 | 5.572 (1) | 14.82 | 0.171 | 0.123 | +0.048 |
| turbo | LONGO | NPU | 3 | 0.044 | 5.572 (1) | 127.29 | 0.176 | 0.123 | +0.053 |
| turbo | LONGO | HYBRID | 3 | 0.069 | 5.572 (1) | 80.85 | 0.183 | 0.123 | +0.061 |

## Nota de qualidade — CPU x NPU (F-CURTO quente, 1 exemplo por modelo)

- `tiny` CPU: `registro do Plantau de hoje. O correncia na rua das Aquarius, 240. Contigo ao facete confirmado no despacho.`
  NPU: `registro do plantal de hoje. O correncia na rua das Aquégeos, 240. Código Alpha 7 confirmado no despacho.`
- `base` CPU: `registro do plantau de hoje. O correncia na rua das aquégeos, 240. Codigo Alpha 7 confirmado no despacho.`
  NPU: `Registro do Plantau de hoje. O correncia na rua das Aquídeos, 240. Codigo Alpha 7 confirmado no despacho.`
- `small` CPU: `Registro do planta odioji. Ocorrencia na Rua das Aquécius, 240. Código Alpha-7 confirmado no despacho.`
  NPU: `Registro do planta-audioji. Ocurrencia na Rua das Aquéreos, 240. Código Alpha-7 confirmado no despacho.`
- `turbo` CPU: `Registro do plantal de hoje. Ocorrência na rua das Aquégeos, 240. Código Alpha 7 confirmado no despacho.`
  NPU: `Registro do plantal de hoje. Ocorrência na Rua das Aquégeos, 240. Código Alfa 7 confirmado no despacho.`

