# BENCH WHISPER T02 — velocidade (Whisper.cpp, rota arquivo)

> Gerado por `scripts/t02_driver.py analisar` a partir das células coletadas.
> Fixtures: **F-CURTO** (12,090 s) e **F-LONGO** (294,410 s), 16 kHz mono PCM16, PT-BR.
> Perfis: `padrao` (`beam=5`, `best_of=5`, 4 threads, FA off, VAD nenhum) e
> `rapido` (`beam=1`, `best_of=1`, demais idênticos).
> Backend medido, nunca inferido (`WhisperNative.effectiveBackendKind()`).

Status: `PASS` · `FAIL` · `RECUSADO` (recusa por desenho) · `FALLBACK` (pedido≠efetivo)
· `TIMEOUT` · `BLOQUEADO` · `NÃO EXECUTADO`.

**Frio × quente.** `frio` = processo novo (`am force-stop` só do pacote do lab).
`quente` = repetição na MESMA Activity. A coluna `reuso` diz se o contexto nativo
foi realmente reaproveitado (`model_cache_hit` + mesmo `context_owner`); quando é
`não`, a repetição é **processo reaproveitado / contexto recarregado**, não quente.

## 1. Células — resumo por célula

| célula | modelo | backend | perfil | N | status | t_load med (ms) | t_transc med (ms) | RTF med | RTF faixa | WER med | reuso |
|---|---|---|---|---:|---|---:|---:|---:|---|---:|---|
| `a4-tiny-cpu-curto` | tiny | cpu | — | 5 | PASS | 145 | 2766 | 0.229 | 0.202–0.262 | 0.263 | não |
| `c-base-cpu-padrao` | base | cpu | padrao | 6 | PASS | 296 | 5998 | 0.496 | 0.469–0.544 | 0.526 | não |
| `c-base-cpu-rapido` | base | cpu | rapido | 6 | PASS | 286 | 5284 | 0.437 | 0.412–0.444 | 0.368 | não |
| `c-base-opencl-padrao` | base | opencl | padrao | 3 | PASS | 347 | 70182 | 5.805 | 5.799–5.810 | 0.526 | não |
| `c-base-opencl-rapido` | base | opencl | rapido | 6 | PASS | 340 | 19946 | 1.650 | 1.604–1.671 | 0.526 | não |
| `c-base-vulkan-padrao` | base | vulkan | padrao | 6 | PASS | 323 | 5001 | 0.414 | 0.391–0.488 | 0.526 | não |
| `c-base-vulkan-rapido` | base | vulkan | rapido | 6 | PASS | 323 | 4294 | 0.355 | 0.297–0.478 | 0.368 | não |
| `c-small-cpu-padrao` | small | cpu | padrao | 6 | PASS | 822 | 20892 | 1.728 | 1.665–1.798 | 0.368 | não |
| `c-small-cpu-rapido` | small | cpu | rapido | 6 | PASS | 918 | 18750 | 1.551 | 1.522–1.557 | 0.421 | não |
| `c-small-opencl-padrao` | small | opencl | padrao | 6 | PASS | 811 | 214142 | 17.712 | 17.648–17.780 | 0.368 | não |
| `c-small-opencl-rapido` | small | opencl | rapido | 6 | PASS | 822 | 90792 | 7.510 | 7.443–7.585 | 0.421 | não |
| `c-small-vulkan-padrao` | small | vulkan | padrao | 6 | PASS | 945 | 12486 | 1.033 | 0.990–1.150 | 0.368 | não |
| `c-small-vulkan-rapido` | small | vulkan | rapido | 6 | PASS | 949 | 10998 | 0.910 | 0.839–1.005 | 0.395 | não |
| `c-tiny-cpu-padrao` | tiny | cpu | padrao | 6 | PASS | 176 | 2789 | 0.231 | 0.212–0.268 | 0.263 | não |
| `c-tiny-cpu-rapido` | tiny | cpu | rapido | 6 | PASS | 174 | 2302 | 0.190 | 0.188–0.204 | 0.421 | não |
| `c-tiny-opencl-padrao` | tiny | opencl | padrao | 6 | PASS | 232 | 38558 | 3.189 | 3.174–3.282 | 0.263 | não |
| `c-tiny-opencl-rapido` | tiny | opencl | rapido | 6 | PASS | 194 | 9764 | 0.808 | 0.790–0.832 | 0.368 | não |
| `c-tiny-vulkan-padrao` | tiny | vulkan | padrao | 6 | PASS | 200 | 3039 | 0.251 | 0.240–0.417 | 0.263 | não |
| `c-tiny-vulkan-rapido` | tiny | vulkan | rapido | 6 | PASS | 196 | 2094 | 0.173 | 0.167–0.377 | 0.421 | não |
| `c-v3Turbo-cpu-padrao` | v3Turbo | cpu | padrao | 6 | PASS | 3015 | 108626 | 8.985 | 8.736–9.765 | 0.263 | não |
| `c-v3Turbo-cpu-rapido` | v3Turbo | cpu | rapido | 6 | PASS | 3022 | 105804 | 8.751 | 8.628–10.042 | 0.263 | não |
| `c-v3Turbo-opencl-padrao` | v3Turbo | opencl | padrao | 0 | RECUSADO | — | — | — | — | — | — |
| `c-v3Turbo-opencl-rapido` | v3Turbo | opencl | rapido | 0 | RECUSADO | — | — | — | — | — | — |
| `c-v3Turbo-vulkan-padrao` | v3Turbo | vulkan | padrao | 6 | PASS | 3095 | 75993 | 6.286 | 6.219–6.464 | 0.263 | não |
| `c-v3Turbo-vulkan-rapido` | v3Turbo | vulkan | rapido | 6 | PASS | 2633 | 73222 | 6.056 | 6.023–6.241 | 0.263 | não |
| `l-base-cpu-padrao` | base | cpu | padrao | 1 | PASS | 283 | 101368 | 0.344 | 0.344–0.344 | 0.094 | não |
| `l-base-vulkan-padrao` | base | vulkan | padrao | 1 | PASS | 337 | 91092 | 0.309 | 0.309–0.309 | 0.103 | não |
| `l-small-cpu-padrao` | small | cpu | padrao | 1 | PASS | 778 | 335474 | 1.139 | 1.139–1.139 | 0.138 | não |
| `l-small-vulkan-padrao` | small | vulkan | padrao | 1 | PASS | 865 | 222271 | 0.755 | 0.755–0.755 | 0.156 | não |
| `l-tiny-cpu-padrao` | tiny | cpu | padrao | 1 | PASS | 160 | 49153 | 0.167 | 0.167–0.167 | 0.119 | não |
| `l-tiny-opencl-padrao` | tiny | opencl | padrao | 1 | PASS | 6301 | 1658142 | 5.632 | 5.632–5.632 | 0.189 | não |
| `l-tiny-vulkan-padrao` | tiny | vulkan | padrao | 1 | PASS | 192 | 82620 | 0.281 | 0.281–0.281 | 0.156 | não |
| `l-v3Turbo-cpu-padrao` | v3Turbo | cpu | padrao | 1 | PASS | 3012 | 1640554 | 5.572 | 5.572–5.572 | 0.123 | não |
| `l-v3Turbo-vulkan-padrao` | v3Turbo | vulkan | padrao | 1 | PASS | 3405 | 1264337 | 4.295 | 4.295–4.295 | 0.145 | não |
| `neg-fixture` | tiny | cpu | — | 0 | BLOQUEADO | — | — | — | — | — | — |
| `neg-modelo` | naoExiste | cpu | — | 0 | BLOQUEADO | — | — | — | — | — | — |
| `t-small-cpu-2th` | small | cpu | — | 4 | PASS | 776 | 30758 | 2.544 | 2.532–2.561 | 0.368 | não |
| `t-small-cpu-6th` | small | cpu | — | 4 | PASS | 784 | 18926 | 1.566 | 1.519–1.587 | 0.368 | não |
| `t-small-cpu-8th` | small | cpu | — | 4 | PASS | 926 | 18066 | 1.494 | 1.471–1.522 | 0.368 | não |
| `t-tiny-cpu-2th` | tiny | cpu | — | 4 | PASS | 144 | 3834 | 0.317 | 0.313–0.335 | 0.263 | não |
| `t-tiny-cpu-6th` | tiny | cpu | — | 4 | PASS | 142 | 2864 | 0.237 | 0.219–0.241 | 0.263 | não |
| `t-tiny-cpu-8th` | tiny | cpu | — | 4 | PASS | 150 | 2932 | 0.243 | 0.204–0.280 | 0.263 | não |
| `val-8th` | tiny | cpu | — | 2 | PASS | 217 | 3234 | 0.268 | 0.243–0.292 | 0.263 | não |
| `val-padrao` | tiny | cpu | — | 2 | PASS | 230 | 3408 | 0.282 | 0.280–0.284 | 0.263 | não |
| `val-rapido` | tiny | cpu | — | 2 | PASS | 206 | 3036 | 0.251 | 0.248–0.254 | 0.421 | não |

## 2. Todas as repetições (amostras, não só agregados)

| célula | rep | aq. | status | t_load (ms) | t_transc (ms) | t_total (ms) | RTF | RTF nativo | WER | S/D/I | reuso | veredito |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---|---|---|
| `a4-tiny-cpu-curto` | 1 | sim | PASS | 143 | 2587 | 2730 | 0.214 | 0.198 | 0.263 | 2/3/0 | não | OK |
| `a4-tiny-cpu-curto` | 2 |  | PASS | 145 | 2766 | 2911 | 0.229 | 0.203 | 0.263 | 2/3/0 | não | OK |
| `a4-tiny-cpu-curto` | 3 |  | PASS | 142 | 3165 | 3307 | 0.262 | 0.235 | 0.263 | 2/3/0 | não | OK |
| `a4-tiny-cpu-curto` | 4 |  | PASS | 149 | 2635 | 2784 | 0.218 | — | 0.263 | 2/3/0 | não | OK |
| `a4-tiny-cpu-curto` | 5 |  | PASS | 171 | 3081 | 3252 | 0.255 | 0.230 | 0.263 | 2/3/0 | não | OK |
| `a4-tiny-cpu-curto` | 6 |  | PASS | 140 | 2443 | 2583 | 0.202 | 0.195 | 0.263 | 2/3/0 | não | OK |
| `c-base-cpu-padrao` | 1 |  | PASS | 350 | 5664 | 6014 | 0.469 | 0.451 | 0.526 | 5/4/1 | não | MARCADOR_AUSENTE |
| `c-base-cpu-padrao` | 2 | sim | PASS | 291 | 6394 | 6685 | 0.529 | 0.503 | 0.526 | 5/4/1 | não | MARCADOR_AUSENTE |
| `c-base-cpu-padrao` | 3 |  | PASS | 296 | 5926 | 6222 | 0.490 | 0.464 | 0.526 | 5/4/1 | não | MARCADOR_AUSENTE |
| `c-base-cpu-padrao` | 4 |  | PASS | 293 | 6576 | 6869 | 0.544 | 0.517 | 0.526 | 5/4/1 | não | MARCADOR_AUSENTE |
| `c-base-cpu-padrao` | 5 |  | PASS | 295 | 5986 | 6281 | 0.495 | 0.469 | 0.526 | 5/4/1 | não | MARCADOR_AUSENTE |
| `c-base-cpu-padrao` | 6 |  | PASS | 298 | 6389 | 6687 | 0.528 | — | 0.526 | 5/4/1 | não | MARCADOR_AUSENTE |
| `c-base-cpu-padrao` | 7 |  | PASS | 279 | 6009 | 6288 | 0.497 | 0.471 | 0.526 | 5/4/1 | não | MARCADOR_AUSENTE |
| `c-base-cpu-rapido` | 1 |  | PASS | 268 | 4985 | 5253 | 0.412 | 0.395 | 0.368 | 3/4/0 | não | OK |
| `c-base-cpu-rapido` | 2 | sim | PASS | 288 | 4990 | 5278 | 0.413 | — | 0.368 | 3/4/0 | não | OK |
| `c-base-cpu-rapido` | 3 |  | PASS | 283 | 5183 | 5466 | 0.429 | 0.403 | 0.368 | 3/4/0 | não | OK |
| `c-base-cpu-rapido` | 4 |  | PASS | 287 | 5253 | 5540 | 0.434 | 0.409 | 0.368 | 3/4/0 | não | OK |
| `c-base-cpu-rapido` | 5 |  | PASS | 295 | 5335 | 5630 | 0.441 | 0.416 | 0.368 | 3/4/0 | não | OK |
| `c-base-cpu-rapido` | 6 |  | PASS | 285 | 5315 | 5600 | 0.440 | 0.416 | 0.368 | 3/4/0 | não | OK |
| `c-base-cpu-rapido` | 7 |  | PASS | 294 | 5364 | 5658 | 0.444 | 0.417 | 0.368 | 3/4/0 | não | OK |
| `c-base-opencl-padrao` | 1 |  | PASS | 8286 | 70182 | 78468 | 5.805 | 5.790 | 0.526 | 5/4/1 | não | MARCADOR_AUSENTE |
| `c-base-opencl-padrao` | 2 | sim | PASS | 340 | 70532 | 70872 | 5.834 | — | 0.526 | 5/4/1 | não | MARCADOR_AUSENTE |
| `c-base-opencl-padrao` | 3 |  | PASS | 342 | 70107 | 70449 | 5.799 | 5.775 | 0.526 | 5/4/1 | não | MARCADOR_AUSENTE |
| `c-base-opencl-padrao` | 4 |  | PASS | 347 | 70240 | 70587 | 5.810 | 5.803 | 0.526 | 5/4/1 | não | MARCADOR_AUSENTE |
| `c-base-opencl-rapido` | 1 |  | PASS | 7197 | 20207 | 27404 | 1.671 | 1.639 | 0.526 | 5/4/1 | não | MARCADOR_AUSENTE |
| `c-base-opencl-rapido` | 2 | sim | PASS | 329 | 19438 | 19767 | 1.608 | — | 0.526 | 5/4/1 | não | MARCADOR_AUSENTE |
| `c-base-opencl-rapido` | 3 |  | PASS | 329 | 20058 | 20387 | 1.659 | 1.635 | 0.526 | 5/4/1 | não | MARCADOR_AUSENTE |
| `c-base-opencl-rapido` | 4 |  | PASS | 334 | 20161 | 20495 | 1.668 | 1.661 | 0.526 | 5/4/1 | não | MARCADOR_AUSENTE |
| `c-base-opencl-rapido` | 5 |  | PASS | 323 | 19750 | 20073 | 1.634 | 1.610 | 0.526 | 5/4/1 | não | MARCADOR_AUSENTE |
| `c-base-opencl-rapido` | 6 |  | PASS | 345 | 19390 | 19735 | 1.604 | 1.581 | 0.526 | 5/4/1 | não | MARCADOR_AUSENTE |
| `c-base-opencl-rapido` | 7 |  | PASS | 357 | 19835 | 20192 | 1.641 | 1.617 | 0.526 | 5/4/1 | não | MARCADOR_AUSENTE |
| `c-base-vulkan-padrao` | 1 |  | PASS | 338 | 5906 | 6244 | 0.488 | 0.472 | 0.263 | 2/3/0 | não | OK |
| `c-base-vulkan-padrao` | 2 | sim | PASS | 292 | 5092 | 5384 | 0.421 | 0.395 | 0.526 | 5/4/1 | não | MARCADOR_AUSENTE |
| `c-base-vulkan-padrao` | 3 |  | PASS | 324 | 5179 | 5503 | 0.428 | 0.404 | 0.526 | 5/4/1 | não | MARCADOR_AUSENTE |
| `c-base-vulkan-padrao` | 4 |  | PASS | 331 | 4726 | 5057 | 0.391 | 0.382 | 0.526 | 5/4/1 | não | MARCADOR_AUSENTE |
| `c-base-vulkan-padrao` | 5 |  | PASS | 319 | 5271 | 5590 | 0.436 | 0.411 | 0.368 | 3/4/0 | não | OK |
| `c-base-vulkan-padrao` | 6 |  | PASS | 317 | 4823 | 5140 | 0.399 | 0.376 | 0.526 | 5/4/1 | não | MARCADOR_AUSENTE |
| `c-base-vulkan-padrao` | 7 |  | PASS | 322 | 4818 | 5140 | 0.399 | 0.376 | 0.526 | 5/4/1 | não | MARCADOR_AUSENTE |
| `c-base-vulkan-rapido` | 1 |  | PASS | 340 | 5778 | 6118 | 0.478 | 0.444 | 0.368 | 3/4/0 | não | OK |
| `c-base-vulkan-rapido` | 2 | sim | PASS | 312 | 3868 | 4180 | 0.320 | — | 0.368 | 3/4/0 | não | OK |
| `c-base-vulkan-rapido` | 3 |  | PASS | 345 | 4777 | 5122 | 0.395 | 0.370 | 0.368 | 3/4/0 | não | OK |
| `c-base-vulkan-rapido` | 4 |  | PASS | 321 | 3912 | 4233 | 0.324 | — | 0.368 | 3/4/0 | não | OK |
| `c-base-vulkan-rapido` | 5 |  | PASS | 314 | 4204 | 4518 | 0.348 | 0.325 | 0.368 | 3/4/0 | não | OK |
| `c-base-vulkan-rapido` | 6 |  | PASS | 325 | 3588 | 3913 | 0.297 | — | 0.368 | 3/4/0 | não | OK |
| `c-base-vulkan-rapido` | 7 |  | PASS | 320 | 4385 | 4705 | 0.363 | 0.336 | 0.368 | 3/4/0 | não | OK |
| `c-small-cpu-padrao` | 1 |  | PASS | 835 | 20124 | 20959 | 1.665 | 1.643 | 0.368 | 4/3/0 | não | OK |
| `c-small-cpu-padrao` | 2 | sim | PASS | 785 | 21277 | 22062 | 1.760 | 1.733 | 0.368 | 4/3/0 | não | OK |
| `c-small-cpu-padrao` | 3 |  | PASS | 772 | 20513 | 21285 | 1.697 | — | 0.368 | 4/3/0 | não | OK |
| `c-small-cpu-padrao` | 4 |  | PASS | 808 | 20859 | 21667 | 1.725 | 1.718 | 0.368 | 4/3/0 | não | OK |
| `c-small-cpu-padrao` | 5 |  | PASS | 798 | 21635 | 22433 | 1.790 | 1.765 | 0.368 | 4/3/0 | não | OK |
| `c-small-cpu-padrao` | 6 |  | PASS | 941 | 21738 | 22679 | 1.798 | 1.772 | 0.368 | 4/3/0 | não | OK |
| `c-small-cpu-padrao` | 7 |  | PASS | 929 | 20924 | 21853 | 1.731 | 1.705 | 0.368 | 4/3/0 | não | OK |
| `c-small-cpu-rapido` | 1 |  | PASS | 856 | 18823 | 19679 | 1.557 | 1.511 | 0.421 | 4/3/1 | não | OK |
| `c-small-cpu-rapido` | 2 | sim | PASS | 920 | 18656 | 19576 | 1.543 | 1.516 | 0.421 | 4/3/1 | não | OK |
| `c-small-cpu-rapido` | 3 |  | PASS | 913 | 18725 | 19638 | 1.549 | 1.521 | 0.421 | 4/3/1 | não | OK |
| `c-small-cpu-rapido` | 4 |  | PASS | 817 | 18799 | 19616 | 1.555 | — | 0.421 | 4/3/1 | não | OK |
| `c-small-cpu-rapido` | 5 |  | PASS | 937 | 18403 | 19340 | 1.522 | — | 0.421 | 4/3/1 | não | OK |
| `c-small-cpu-rapido` | 6 |  | PASS | 922 | 18775 | 19697 | 1.553 | 1.529 | 0.421 | 4/3/1 | não | OK |
| `c-small-cpu-rapido` | 7 |  | PASS | 943 | 18724 | 19667 | 1.549 | 1.525 | 0.421 | 4/3/1 | não | OK |
| `c-small-opencl-padrao` | 1 |  | PASS | 7952 | 213910 | 221862 | 17.693 | 17.679 | 0.368 | 4/3/0 | não | OK |
| `c-small-opencl-padrao` | 2 | sim | PASS | 765 | 213698 | 214463 | 17.676 | 17.652 | 0.368 | 4/3/0 | não | OK |
| `c-small-opencl-padrao` | 3 |  | PASS | 811 | 213877 | 214688 | 17.690 | 17.665 | 0.368 | 4/3/0 | não | OK |
| `c-small-opencl-padrao` | 4 |  | PASS | 811 | 214567 | 215378 | 17.747 | — | 0.368 | 4/3/0 | não | OK |
| `c-small-opencl-padrao` | 5 |  | PASS | 809 | 214955 | 215764 | 17.780 | 17.756 | 0.368 | 4/3/0 | não | OK |
| `c-small-opencl-padrao` | 6 |  | PASS | 779 | 213366 | 214145 | 17.648 | 17.625 | 0.368 | 4/3/0 | não | OK |
| `c-small-opencl-padrao` | 7 |  | PASS | 819 | 214375 | 215194 | 17.732 | 17.711 | 0.368 | 4/3/0 | não | OK |
| `c-small-opencl-rapido` | 1 |  | PASS | 7718 | 90911 | 98629 | 7.519 | 7.501 | 0.421 | 5/3/0 | não | OK |
| `c-small-opencl-rapido` | 2 | sim | PASS | 805 | 90006 | 90811 | 7.445 | 7.439 | 0.421 | 5/3/0 | não | OK |
| `c-small-opencl-rapido` | 3 |  | PASS | 822 | 90674 | 91496 | 7.500 | 7.477 | 0.421 | 5/3/0 | não | OK |
| `c-small-opencl-rapido` | 4 |  | PASS | 818 | 89981 | 90799 | 7.443 | 7.420 | 0.421 | 5/3/0 | não | OK |
| `c-small-opencl-rapido` | 5 |  | PASS | 820 | 91091 | 91911 | 7.534 | 7.512 | 0.421 | 5/3/0 | não | OK |
| `c-small-opencl-rapido` | 6 |  | PASS | 822 | 90390 | 91212 | 7.476 | 7.453 | 0.421 | 5/3/0 | não | OK |
| `c-small-opencl-rapido` | 7 |  | PASS | 822 | 91706 | 92528 | 7.585 | 7.560 | 0.421 | 5/3/0 | não | OK |
| `c-small-vulkan-padrao` | 1 |  | PASS | 951 | 13905 | 14856 | 1.150 | 1.133 | 0.368 | 4/3/0 | não | OK |
| `c-small-vulkan-padrao` | 2 | sim | PASS | 945 | 12475 | 13420 | 1.032 | — | 0.263 | 2/3/0 | não | OK |
| `c-small-vulkan-padrao` | 3 |  | PASS | 932 | 12520 | 13452 | 1.036 | 1.013 | 0.368 | 4/3/0 | não | OK |
| `c-small-vulkan-padrao` | 4 |  | PASS | 946 | 12329 | 13275 | 1.020 | — | 0.368 | 4/3/0 | não | OK |
| `c-small-vulkan-padrao` | 5 |  | PASS | 930 | 12535 | 13465 | 1.037 | 1.012 | 0.368 | 4/3/0 | não | OK |
| `c-small-vulkan-padrao` | 6 |  | PASS | 944 | 11966 | 12910 | 0.990 | — | 0.316 | 3/3/0 | não | OK |
| `c-small-vulkan-padrao` | 7 |  | PASS | 963 | 12452 | 13415 | 1.030 | 1.007 | 0.368 | 4/3/0 | não | OK |
| `c-small-vulkan-rapido` | 1 |  | PASS | 934 | 12154 | 13088 | 1.005 | 0.988 | 0.421 | 5/3/0 | não | OK |
| `c-small-vulkan-rapido` | 2 | sim | PASS | 930 | 10092 | 11022 | 0.835 | 0.829 | 0.421 | 5/3/0 | não | OK |
| `c-small-vulkan-rapido` | 3 |  | PASS | 950 | 11325 | 12275 | 0.937 | 0.930 | 0.368 | 3/4/0 | não | OK |
| `c-small-vulkan-rapido` | 4 |  | PASS | 944 | 11162 | 12106 | 0.923 | 0.899 | 0.368 | 3/4/0 | não | OK |
| `c-small-vulkan-rapido` | 5 |  | PASS | 948 | 10148 | 11096 | 0.839 | 0.833 | 0.421 | 5/3/0 | não | OK |
| `c-small-vulkan-rapido` | 6 |  | PASS | 964 | 10835 | 11799 | 0.896 | 0.872 | 0.316 | 3/3/0 | não | OK |
| `c-small-vulkan-rapido` | 7 |  | PASS | 968 | 10410 | 11378 | 0.861 | 0.854 | 0.421 | 5/3/0 | não | OK |
| `c-tiny-cpu-padrao` | 1 |  | PASS | 169 | 2695 | 2864 | 0.223 | 0.207 | 0.263 | 2/3/0 | não | OK |
| `c-tiny-cpu-padrao` | 2 | sim | PASS | 177 | 2583 | 2760 | 0.214 | — | 0.263 | 2/3/0 | não | OK |
| `c-tiny-cpu-padrao` | 3 |  | PASS | 171 | 2567 | 2738 | 0.212 | — | 0.263 | 2/3/0 | não | OK |
| `c-tiny-cpu-padrao` | 4 |  | PASS | 177 | 3239 | 3416 | 0.268 | 0.242 | 0.263 | 2/3/0 | não | OK |
| `c-tiny-cpu-padrao` | 5 |  | PASS | 177 | 2777 | 2954 | 0.230 | 0.206 | 0.263 | 2/3/0 | não | OK |
| `c-tiny-cpu-padrao` | 6 |  | PASS | 178 | 2827 | 3005 | 0.234 | 0.207 | 0.263 | 2/3/0 | não | OK |
| `c-tiny-cpu-padrao` | 7 |  | PASS | 174 | 2801 | 2975 | 0.232 | 0.208 | 0.263 | 2/3/0 | não | OK |
| `c-tiny-cpu-rapido` | 1 |  | PASS | 174 | 2290 | 2464 | 0.189 | 0.177 | 0.421 | 4/4/0 | não | OK |
| `c-tiny-cpu-rapido` | 2 | sim | PASS | 174 | 2502 | 2676 | 0.207 | 0.178 | 0.421 | 4/4/0 | não | OK |
| `c-tiny-cpu-rapido` | 3 |  | PASS | 173 | 2465 | 2638 | 0.204 | 0.177 | 0.421 | 4/4/0 | não | OK |
| `c-tiny-cpu-rapido` | 4 |  | PASS | 175 | 2271 | 2446 | 0.188 | — | 0.421 | 4/4/0 | não | OK |
| `c-tiny-cpu-rapido` | 5 |  | PASS | 171 | 2473 | 2644 | 0.204 | 0.179 | 0.421 | 4/4/0 | não | OK |
| `c-tiny-cpu-rapido` | 6 |  | PASS | 174 | 2305 | 2479 | 0.191 | 0.181 | 0.421 | 4/4/0 | não | OK |
| `c-tiny-cpu-rapido` | 7 |  | PASS | 174 | 2298 | 2472 | 0.190 | 0.181 | 0.421 | 4/4/0 | não | OK |
| `c-tiny-opencl-padrao` | 1 |  | PASS | 7143 | 39675 | 46818 | 3.282 | 3.249 | 0.263 | 2/3/0 | não | OK |
| `c-tiny-opencl-padrao` | 2 | sim | PASS | 224 | 38446 | 38670 | 3.180 | 3.173 | 0.263 | 2/3/0 | não | OK |
| `c-tiny-opencl-padrao` | 3 |  | PASS | 199 | 38370 | 38569 | 3.174 | — | 0.263 | 2/3/0 | não | OK |
| `c-tiny-opencl-padrao` | 4 |  | PASS | 234 | 39325 | 39559 | 3.253 | 3.230 | 0.263 | 2/3/0 | não | OK |
| `c-tiny-opencl-padrao` | 5 |  | PASS | 230 | 38564 | 38794 | 3.190 | — | 0.263 | 2/3/0 | não | OK |
| `c-tiny-opencl-padrao` | 6 |  | PASS | 233 | 38410 | 38643 | 3.177 | 3.154 | 0.263 | 2/3/0 | não | OK |
| `c-tiny-opencl-padrao` | 7 |  | PASS | 199 | 38553 | 38752 | 3.189 | 3.166 | 0.263 | 2/3/0 | não | OK |
| `c-tiny-opencl-rapido` | 1 |  | PASS | 7171 | 9752 | 16923 | 0.807 | 0.792 | 0.368 | 3/4/0 | não | OK |
| `c-tiny-opencl-rapido` | 2 | sim | PASS | 191 | 9749 | 9940 | 0.806 | 0.783 | 0.368 | 3/4/0 | não | OK |
| `c-tiny-opencl-rapido` | 3 |  | PASS | 187 | 9844 | 10031 | 0.814 | 0.791 | 0.368 | 3/4/0 | não | OK |
| `c-tiny-opencl-rapido` | 4 |  | PASS | 195 | 9665 | 9860 | 0.799 | 0.776 | 0.368 | 3/4/0 | não | OK |
| `c-tiny-opencl-rapido` | 5 |  | PASS | 194 | 9776 | 9970 | 0.809 | 0.786 | 0.368 | 3/4/0 | não | OK |
| `c-tiny-opencl-rapido` | 6 |  | PASS | 219 | 10054 | 10273 | 0.832 | 0.808 | 0.368 | 3/4/0 | não | OK |
| `c-tiny-opencl-rapido` | 7 |  | PASS | 191 | 9546 | 9737 | 0.790 | 0.766 | 0.368 | 3/4/0 | não | OK |
| `c-tiny-vulkan-padrao` | 1 |  | PASS | 216 | 5045 | 5261 | 0.417 | 0.386 | 0.263 | 2/3/0 | não | OK |
| `c-tiny-vulkan-padrao` | 2 | sim | PASS | 195 | 2845 | 3040 | 0.235 | 0.210 | 0.263 | 2/3/0 | não | OK |
| `c-tiny-vulkan-padrao` | 3 |  | PASS | 201 | 2926 | 3127 | 0.242 | 0.214 | 0.263 | 2/3/0 | não | OK |
| `c-tiny-vulkan-padrao` | 4 |  | PASS | 201 | 3315 | 3516 | 0.274 | 0.251 | 0.421 | 3/5/0 | não | OK |
| `c-tiny-vulkan-padrao` | 5 |  | PASS | 199 | 2905 | 3104 | 0.240 | 0.214 | 0.263 | 2/3/0 | não | OK |
| `c-tiny-vulkan-padrao` | 6 |  | PASS | 196 | 3152 | 3348 | 0.261 | 0.236 | 0.368 | 3/4/0 | não | OK |
| `c-tiny-vulkan-padrao` | 7 |  | PASS | 198 | 2904 | 3102 | 0.240 | 0.214 | 0.263 | 2/3/0 | não | OK |
| `c-tiny-vulkan-rapido` | 1 |  | PASS | 233 | 4557 | 4790 | 0.377 | 0.344 | 0.368 | 6/0/1 | não | OK |
| `c-tiny-vulkan-rapido` | 2 | sim | PASS | 193 | 1479 | 1672 | 0.122 | — | 0.368 | 6/0/1 | não | OK |
| `c-tiny-vulkan-rapido` | 3 |  | PASS | 189 | 2055 | 2244 | 0.170 | 0.160 | 0.421 | 4/4/0 | não | OK |
| `c-tiny-vulkan-rapido` | 4 |  | PASS | 195 | 2215 | 2410 | 0.183 | 0.160 | 0.421 | 4/4/0 | não | OK |
| `c-tiny-vulkan-rapido` | 5 |  | PASS | 198 | 2014 | 2212 | 0.167 | 0.161 | 0.421 | 4/4/0 | não | OK |
| `c-tiny-vulkan-rapido` | 6 |  | PASS | 197 | 2126 | 2323 | 0.176 | 0.153 | 0.421 | 4/4/0 | não | OK |
| `c-tiny-vulkan-rapido` | 7 |  | PASS | 196 | 2061 | 2257 | 0.171 | — | 0.421 | 4/4/0 | não | OK |
| `c-v3Turbo-cpu-padrao` | 1 |  | PASS | 2509 | 105614 | 108123 | 8.736 | 8.701 | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-cpu-padrao` | 2 | sim | PASS | 2908 | 107104 | 110012 | 8.859 | 8.832 | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-cpu-padrao` | 3 |  | PASS | 3000 | 108003 | 111003 | 8.933 | 8.907 | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-cpu-padrao` | 4 |  | PASS | 2936 | 109092 | 112028 | 9.023 | — | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-cpu-padrao` | 5 |  | PASS | 3036 | 108160 | 111196 | 8.946 | 8.939 | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-cpu-padrao` | 6 |  | PASS | 3030 | 118060 | 121090 | 9.765 | 9.757 | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-cpu-padrao` | 7 |  | PASS | 3248 | 112878 | 116126 | 9.336 | 9.327 | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-cpu-rapido` | 1 |  | PASS | 2905 | 105176 | 108081 | 8.699 | 8.669 | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-cpu-rapido` | 2 | sim | PASS | 3042 | 107844 | 110886 | 8.920 | 8.890 | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-cpu-rapido` | 3 |  | PASS | 3495 | 119559 | 123054 | 9.889 | 9.866 | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-cpu-rapido` | 4 |  | PASS | 3036 | 105236 | 108272 | 8.704 | 8.680 | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-cpu-rapido` | 5 |  | PASS | 3009 | 106372 | 109381 | 8.798 | 8.775 | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-cpu-rapido` | 6 |  | PASS | 3202 | 121413 | 124615 | 10.042 | 10.019 | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-cpu-rapido` | 7 |  | PASS | 2994 | 104314 | 107308 | 8.628 | — | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-opencl-padrao` | 1 |  | RECUSADO | — | — | 10943 | — | — | 1.000 | — | não | VAZIO |
| `c-v3Turbo-opencl-padrao` | 2 | sim | RECUSADO | — | — | 3916 | — | — | 1.000 | — | não | VAZIO |
| `c-v3Turbo-opencl-padrao` | 3 |  | RECUSADO | — | — | 4036 | — | — | 1.000 | — | não | VAZIO |
| `c-v3Turbo-opencl-padrao` | 4 |  | RECUSADO | — | — | 3727 | — | — | 1.000 | — | não | VAZIO |
| `c-v3Turbo-opencl-padrao` | 5 |  | RECUSADO | — | — | 4025 | — | — | 1.000 | — | não | VAZIO |
| `c-v3Turbo-opencl-padrao` | 6 |  | RECUSADO | — | — | 3779 | — | — | 1.000 | — | não | VAZIO |
| `c-v3Turbo-opencl-padrao` | 7 |  | RECUSADO | — | — | 3754 | — | — | 1.000 | — | não | VAZIO |
| `c-v3Turbo-opencl-rapido` | 1 |  | RECUSADO | — | — | 11054 | — | — | 1.000 | — | não | VAZIO |
| `c-v3Turbo-opencl-rapido` | 2 | sim | RECUSADO | — | — | 3847 | — | — | 1.000 | — | não | VAZIO |
| `c-v3Turbo-opencl-rapido` | 3 |  | RECUSADO | — | — | 3809 | — | — | 1.000 | — | não | VAZIO |
| `c-v3Turbo-opencl-rapido` | 4 |  | RECUSADO | — | — | 3984 | — | — | 1.000 | — | não | VAZIO |
| `c-v3Turbo-opencl-rapido` | 5 |  | RECUSADO | — | — | 3856 | — | — | 1.000 | — | não | VAZIO |
| `c-v3Turbo-opencl-rapido` | 6 |  | RECUSADO | — | — | 3914 | — | — | 1.000 | — | não | VAZIO |
| `c-v3Turbo-opencl-rapido` | 7 |  | RECUSADO | — | — | 3710 | — | — | 1.000 | — | não | VAZIO |
| `c-v3Turbo-vulkan-padrao` | 1 |  | PASS | 3177 | 78151 | 81328 | 6.464 | 6.428 | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-vulkan-padrao` | 2 | sim | PASS | 3086 | 75645 | 78731 | 6.257 | 6.231 | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-vulkan-padrao` | 3 |  | PASS | 3103 | 76047 | 79150 | 6.290 | 6.265 | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-vulkan-padrao` | 4 |  | PASS | 3011 | 75698 | 78709 | 6.261 | 6.237 | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-vulkan-padrao` | 5 |  | PASS | 3095 | 76282 | 79377 | 6.309 | 6.283 | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-vulkan-padrao` | 6 |  | PASS | 3095 | 75939 | 79034 | 6.281 | 6.258 | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-vulkan-padrao` | 7 |  | PASS | 2970 | 75184 | 78154 | 6.219 | 6.213 | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-vulkan-rapido` | 1 |  | PASS | 2729 | 75450 | 78179 | 6.241 | 6.226 | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-vulkan-rapido` | 2 | sim | PASS | 2589 | 72938 | 75527 | 6.033 | — | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-vulkan-rapido` | 3 |  | PASS | 2610 | 73137 | 75747 | 6.049 | 6.025 | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-vulkan-rapido` | 4 |  | PASS | 2508 | 73073 | 75581 | 6.044 | 6.019 | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-vulkan-rapido` | 5 |  | PASS | 2638 | 73308 | 75946 | 6.064 | 6.041 | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-vulkan-rapido` | 6 |  | PASS | 2629 | 73353 | 75982 | 6.067 | — | 0.263 | 2/3/0 | não | OK |
| `c-v3Turbo-vulkan-rapido` | 7 |  | PASS | 2637 | 72821 | 75458 | 6.023 | 6.016 | 0.263 | 2/3/0 | não | OK |
| `l-base-cpu-padrao` | 1 |  | PASS | 283 | 101368 | 101651 | 0.344 | 0.343 | 0.094 | 39/9/3 | não | MARCADOR_AUSENTE |
| `l-base-vulkan-padrao` | 1 |  | PASS | 337 | 91092 | 91429 | 0.309 | 0.308 | 0.103 | 46/8/2 | não | MARCADOR_AUSENTE |
| `l-small-cpu-padrao` | 1 |  | PASS | 778 | 335474 | 336252 | 1.139 | 1.138 | 0.138 | 31/8/36 | não | OK |
| `l-small-vulkan-padrao` | 1 |  | PASS | 865 | 222271 | 223136 | 0.755 | 0.754 | 0.156 | 31/8/46 | não | OK |
| `l-tiny-cpu-padrao` | 1 |  | PASS | 160 | 49153 | 49313 | 0.167 | 0.166 | 0.119 | 51/12/2 | não | OK |
| `l-tiny-opencl-padrao` | 1 |  | PASS | 6301 | 1658142 | 1664443 | 5.632 | 5.632 | 0.189 | 58/16/29 | não | OK |
| `l-tiny-vulkan-padrao` | 1 |  | PASS | 192 | 82620 | 82812 | 0.281 | 0.279 | 0.156 | 68/15/2 | não | MARCADOR_AUSENTE |
| `l-v3Turbo-cpu-padrao` | 1 |  | PASS | 3012 | 1640554 | 1643566 | 5.572 | 5.571 | 0.123 | 26/6/35 | não | OK |
| `l-v3Turbo-vulkan-padrao` | 1 |  | PASS | 3405 | 1264337 | 1267742 | 4.295 | 4.293 | 0.145 | 32/6/41 | não | OK |
| `neg-fixture` | 1 |  | BLOQUEADO | — | — | — | — | — | — | — | não | VAZIO |
| `neg-modelo` | 1 |  | BLOQUEADO | — | — | — | — | — | 1.000 | — | não | VAZIO |
| `t-small-cpu-2th` | 1 |  | PASS | 770 | 30967 | 31737 | 2.561 | 2.530 | 0.368 | 4/3/0 | não | OK |
| `t-small-cpu-2th` | 2 | sim | PASS | 719 | 30986 | 31705 | 2.563 | 2.535 | 0.368 | 4/3/0 | não | OK |
| `t-small-cpu-2th` | 3 |  | PASS | 796 | 30611 | 31407 | 2.532 | — | 0.368 | 4/3/0 | não | OK |
| `t-small-cpu-2th` | 4 |  | PASS | 762 | 30693 | 31455 | 2.539 | 2.531 | 0.368 | 4/3/0 | não | OK |
| `t-small-cpu-2th` | 5 |  | PASS | 783 | 30823 | 31606 | 2.550 | 2.525 | 0.368 | 4/3/0 | não | OK |
| `t-small-cpu-6th` | 1 |  | PASS | 785 | 18364 | 19149 | 1.519 | 1.499 | 0.368 | 4/3/0 | não | OK |
| `t-small-cpu-6th` | 2 | sim | PASS | 785 | 18787 | 19572 | 1.554 | 1.529 | 0.368 | 4/3/0 | não | OK |
| `t-small-cpu-6th` | 3 |  | PASS | 776 | 18820 | 19596 | 1.557 | 1.543 | 0.368 | 4/3/0 | não | OK |
| `t-small-cpu-6th` | 4 |  | PASS | 782 | 19033 | 19815 | 1.574 | 1.543 | 0.368 | 4/3/0 | não | OK |
| `t-small-cpu-6th` | 5 |  | PASS | 903 | 19183 | 20086 | 1.587 | 1.562 | 0.368 | 4/3/0 | não | OK |
| `t-small-cpu-8th` | 1 |  | PASS | 850 | 17981 | 18831 | 1.487 | 1.443 | 0.368 | 4/3/0 | não | OK |
| `t-small-cpu-8th` | 2 | sim | PASS | 879 | 17978 | 18857 | 1.487 | — | 0.368 | 4/3/0 | não | OK |
| `t-small-cpu-8th` | 3 |  | PASS | 927 | 18150 | 19077 | 1.501 | 1.476 | 0.368 | 4/3/0 | não | OK |
| `t-small-cpu-8th` | 4 |  | PASS | 925 | 18401 | 19326 | 1.522 | 1.511 | 0.368 | 4/3/0 | não | OK |
| `t-small-cpu-8th` | 5 |  | PASS | 935 | 17779 | 18714 | 1.471 | 1.448 | 0.368 | 4/3/0 | não | OK |
| `t-tiny-cpu-2th` | 1 |  | PASS | 205 | 3862 | 4067 | 0.319 | 0.307 | 0.263 | 2/3/0 | não | OK |
| `t-tiny-cpu-2th` | 2 | sim | PASS | 139 | 3791 | 3930 | 0.314 | — | 0.263 | 2/3/0 | não | OK |
| `t-tiny-cpu-2th` | 3 |  | PASS | 139 | 4049 | 4188 | 0.335 | 0.307 | 0.263 | 2/3/0 | não | OK |
| `t-tiny-cpu-2th` | 4 |  | PASS | 142 | 3784 | 3926 | 0.313 | — | 0.263 | 2/3/0 | não | OK |
| `t-tiny-cpu-2th` | 5 |  | PASS | 147 | 3807 | 3954 | 0.315 | 0.308 | 0.263 | 2/3/0 | não | OK |
| `t-tiny-cpu-6th` | 1 |  | PASS | 159 | 2910 | 3069 | 0.241 | 0.211 | 0.263 | 2/3/0 | não | OK |
| `t-tiny-cpu-6th` | 2 | sim | PASS | 143 | 2914 | 3057 | 0.241 | 0.216 | 0.263 | 2/3/0 | não | OK |
| `t-tiny-cpu-6th` | 3 |  | PASS | 138 | 2643 | 2781 | 0.219 | 0.212 | 0.263 | 2/3/0 | não | OK |
| `t-tiny-cpu-6th` | 4 |  | PASS | 139 | 2917 | 3056 | 0.241 | 0.219 | 0.263 | 2/3/0 | não | OK |
| `t-tiny-cpu-6th` | 5 |  | PASS | 145 | 2817 | 2962 | 0.233 | 0.211 | 0.263 | 2/3/0 | não | OK |
| `t-tiny-cpu-8th` | 1 |  | PASS | 158 | 2468 | 2626 | 0.204 | 0.168 | 0.263 | 2/3/0 | não | OK |
| `t-tiny-cpu-8th` | 2 | sim | PASS | 139 | 2932 | 3071 | 0.242 | 0.218 | 0.263 | 2/3/0 | não | OK |
| `t-tiny-cpu-8th` | 3 |  | PASS | 153 | 2811 | 2964 | 0.233 | 0.210 | 0.263 | 2/3/0 | não | OK |
| `t-tiny-cpu-8th` | 4 |  | PASS | 147 | 3054 | 3201 | 0.253 | 0.231 | 0.263 | 2/3/0 | não | OK |
| `t-tiny-cpu-8th` | 5 |  | PASS | 145 | 3386 | 3531 | 0.280 | 0.258 | 0.263 | 2/3/0 | não | OK |
| `val-8th` | 1 |  | PASS | 199 | 2943 | 3142 | 0.243 | 0.221 | 0.263 | 2/3/0 | não | OK |
| `val-8th` | 2 |  | PASS | 235 | 3526 | 3761 | 0.292 | 0.265 | 0.263 | 2/3/0 | não | OK |
| `val-padrao` | 1 |  | PASS | 231 | 3386 | 3617 | 0.280 | 0.264 | 0.263 | 2/3/0 | não | OK |
| `val-padrao` | 2 |  | PASS | 229 | 3429 | 3658 | 0.284 | 0.258 | 0.263 | 2/3/0 | não | OK |
| `val-rapido` | 1 |  | PASS | 196 | 2996 | 3192 | 0.248 | 0.226 | 0.421 | 4/4/0 | não | OK |
| `val-rapido` | 2 |  | PASS | 216 | 3075 | 3291 | 0.254 | 0.224 | 0.421 | 4/4/0 | não | OK |

## 3. Ranking por fixture e perfil (só células comparáveis que completaram)

Critério de comparabilidade: mesma fixture, mesmo perfil, mesmo modelo, backend
efetivo == backend pedido, e pelo menos uma repetição válida. Células `RECUSADO`,
`FALLBACK`, `TIMEOUT` e `BLOQUEADO` ficam fora do ranking.

### F-CURTO · perfil `padrao`

| modelo | backend | N | RTF mediana | RTF faixa | t_load med (ms) | WER mediana |
|---|---|---:|---:|---|---:|---:|
| tiny | cpu | 6 | 0.231 | 0.212–0.268 | 176 | 0.263 |
| tiny | vulkan | 6 | 0.251 | 0.240–0.417 | 200 | 0.263 |
| base | vulkan | 6 | 0.414 | 0.391–0.488 | 323 | 0.526 |
| base | cpu | 6 | 0.496 | 0.469–0.544 | 296 | 0.526 |
| small | vulkan | 6 | 1.033 | 0.990–1.150 | 945 | 0.368 |
| small | cpu | 6 | 1.728 | 1.665–1.798 | 822 | 0.368 |
| tiny | opencl | 6 | 3.189 | 3.174–3.282 | 232 | 0.263 |
| base | opencl | 3 | 5.805 | 5.799–5.810 | 347 | 0.526 |
| v3Turbo | vulkan | 6 | 6.286 | 6.219–6.464 | 3095 | 0.263 |
| v3Turbo | cpu | 6 | 8.985 | 8.736–9.765 | 3015 | 0.263 |
| small | opencl | 6 | 17.712 | 17.648–17.780 | 811 | 0.368 |

### F-CURTO · perfil `rapido`

| modelo | backend | N | RTF mediana | RTF faixa | t_load med (ms) | WER mediana |
|---|---|---:|---:|---|---:|---:|
| tiny | vulkan | 6 | 0.173 | 0.167–0.377 | 196 | 0.421 |
| tiny | cpu | 6 | 0.190 | 0.188–0.204 | 174 | 0.421 |
| base | vulkan | 6 | 0.355 | 0.297–0.478 | 323 | 0.368 |
| base | cpu | 6 | 0.437 | 0.412–0.444 | 286 | 0.368 |
| tiny | opencl | 6 | 0.808 | 0.790–0.832 | 194 | 0.368 |
| small | vulkan | 6 | 0.910 | 0.839–1.005 | 949 | 0.395 |
| small | cpu | 6 | 1.551 | 1.522–1.557 | 918 | 0.421 |
| base | opencl | 6 | 1.650 | 1.604–1.671 | 340 | 0.526 |
| v3Turbo | vulkan | 6 | 6.056 | 6.023–6.241 | 2633 | 0.263 |
| small | opencl | 6 | 7.510 | 7.443–7.585 | 822 | 0.421 |
| v3Turbo | cpu | 6 | 8.751 | 8.628–10.042 | 3022 | 0.263 |

### F-LONGO · perfil `padrao`

| modelo | backend | N | RTF mediana | RTF faixa | t_load med (ms) | WER mediana |
|---|---|---:|---:|---|---:|---:|
| tiny | cpu | 1 | 0.167 | 0.167–0.167 | 160 | 0.119 |
| tiny | vulkan | 1 | 0.281 | 0.281–0.281 | 192 | 0.156 |
| base | vulkan | 1 | 0.309 | 0.309–0.309 | 337 | 0.103 |
| base | cpu | 1 | 0.344 | 0.344–0.344 | 283 | 0.094 |
| small | vulkan | 1 | 0.755 | 0.755–0.755 | 865 | 0.156 |
| small | cpu | 1 | 1.139 | 1.139–1.139 | 778 | 0.138 |
| v3Turbo | vulkan | 1 | 4.295 | 4.295–4.295 | 3405 | 0.145 |
| v3Turbo | cpu | 1 | 5.572 | 5.572–5.572 | 3012 | 0.123 |
| tiny | opencl | 1 | 5.632 | 5.632–5.632 | 6301 | 0.189 |

## 4. Qualidade por modelo (WER/CER com S/D/I)

| modelo | fixture | N | WER mediana | CER mediana | S | D | I | marcador na tela |
|---|---|---:|---:|---:|---:|---:|---:|---|
| base | F-CURTO | 33 | 0.526 | 0.172 | 5 | 4 | 1 | 14/33 |
| base | F-LONGO | 2 | 0.098 | 0.022 | 42 | 8 | 2 | 0/2 |
| small | F-CURTO | 48 | 0.368 | 0.162 | 4 | 3 | 0 | 48/48 |
| small | F-LONGO | 2 | 0.147 | 0.089 | 31 | 8 | 41 | 2/2 |
| tiny | F-CURTO | 59 | 0.263 | 0.162 | 2 | 3 | 0 | 59/59 |
| tiny | F-LONGO | 3 | 0.156 | 0.042 | 58 | 15 | 2 | 2/3 |
| v3Turbo | F-CURTO | 24 | 0.263 | 0.151 | 2 | 3 | 0 | 24/24 |
| v3Turbo | F-LONGO | 2 | 0.134 | 0.083 | 29 | 6 | 38 | 2/2 |

## 5. Ambiente por célula (térmica e memória)

| célula | temp pré (°C) | temp pós (°C) | PSS pico (KiB) |
|---|---:|---:|---:|
| `a4-tiny-cpu-curto` | 29.4 | — | 413361 |
| `c-base-cpu-padrao` | 32.1 | — | 540639 |
| `c-base-cpu-rapido` | 32.1 | — | 488452 |
| `c-base-opencl-padrao` | 32.1 | — | 393486 |
| `c-base-opencl-rapido` | 31.9 | — | 404559 |
| `c-base-vulkan-padrao` | 32.1 | — | 446480 |
| `c-base-vulkan-rapido` | 32.1 | — | 420558 |
| `c-small-cpu-padrao` | 31.9 | — | 1070129 |
| `c-small-cpu-rapido` | 32.1 | — | 932861 |
| `c-small-opencl-padrao` | 32.7 | — | 772996 |
| `c-small-opencl-rapido` | 32 | — | 770645 |
| `c-small-vulkan-padrao` | 32.5 | — | 956498 |
| `c-small-vulkan-rapido` | 32.7 | — | 838288 |
| `c-tiny-cpu-padrao` | 33.2 | — | 403578 |
| `c-tiny-cpu-rapido` | 33.2 | — | 381561 |
| `c-tiny-opencl-padrao` | 33.1 | — | 329377 |
| `c-tiny-opencl-rapido` | 32.3 | — | 308107 |
| `c-tiny-vulkan-padrao` | 33.2 | — | 346742 |
| `c-tiny-vulkan-rapido` | 33.2 | — | 333796 |
| `c-v3Turbo-cpu-padrao` | 31.9 | — | 2229681 |
| `c-v3Turbo-cpu-rapido` | 33.1 | — | 2148115 |
| `c-v3Turbo-opencl-padrao` | 32.1 | — | 1939669 |
| `c-v3Turbo-opencl-rapido` | 32.1 | — | 1946596 |
| `c-v3Turbo-vulkan-padrao` | 33.2 | — | 2322150 |
| `c-v3Turbo-vulkan-rapido` | 32.5 | — | 2269490 |
| `l-base-cpu-padrao` | 30.9 | — | 657282 |
| `l-base-vulkan-padrao` | 31.1 | — | 517542 |
| `l-small-cpu-padrao` | 31.2 | — | 1184864 |
| `l-small-vulkan-padrao` | 32.4 | — | 984726 |
| `l-tiny-cpu-padrao` | 30.7 | — | 521762 |
| `l-tiny-opencl-padrao` | 30 | — | 400026 |
| `l-tiny-vulkan-padrao` | 30.3 | — | 429963 |
| `l-v3Turbo-cpu-padrao` | 33.2 | — | 2389196 |
| `l-v3Turbo-vulkan-padrao` | 33.9 | — | 2380586 |
| `neg-fixture` | — | — | 0 |
| `neg-modelo` | — | — | 0 |
| `t-small-cpu-2th` | 30.9 | — | 1081565 |
| `t-small-cpu-6th` | 30.7 | — | 1070269 |
| `t-small-cpu-8th` | 31.1 | — | 1067120 |
| `t-tiny-cpu-2th` | 31.4 | — | 403790 |
| `t-tiny-cpu-6th` | 31.2 | — | 407981 |
| `t-tiny-cpu-8th` | 31 | — | 402701 |
| `val-8th` | 33 | — | 411723 |
| `val-padrao` | 32.9 | — | 401800 |
| `val-rapido` | 32.9 | — | 379947 |

## 6. Recusas, fallbacks e células sem dado

| célula | status | motivo |
|---|---|---|
| `c-v3Turbo-opencl-padrao` | RECUSADO | Erro: backend divergente: pedido=GPU+OpenCL efetivo=0 — célula inválida
Tempo decorrido: 10.742s
Progresso: 0%
Tempo de carregamento do modelo: 10.717s
SEM resultado do job atual ( |
| `c-v3Turbo-opencl-rapido` | RECUSADO | Erro: backend divergente: pedido=GPU+OpenCL efetivo=0 — célula inválida
Tempo decorrido: 10.840s
Progresso: 0%
Tempo de carregamento do modelo: 10.814s
SEM resultado do job atual ( |
| `neg-fixture` | BLOQUEADO | — |
| `neg-modelo` | BLOQUEADO | — |

