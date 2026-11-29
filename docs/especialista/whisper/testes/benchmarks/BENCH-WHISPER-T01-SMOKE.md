# BENCH WHISPER T01 — matriz smoke (Whisper.cpp, rota arquivo)

> Gerado por `scripts/t01_harness.py analisar` a partir das células coletadas.
> Fixture: **F-CURTO** (12,090 s, 16 kHz mono PCM16, PT-BR, marcador `codigo ALFA-SETE`).
> Padrões do produto: `beam_size=5`, `best_of=5`, `flash_attention=off`, `word_timestamps=off`,
> `vad=none`, threads = `whisper_threads` (default 4). Backend/hardware medido, nunca inferido
> (`WhisperNative.effectiveBackendKind()`; no modo `lab` uma divergência pedido≠efetivo invalida a célula).

Status: `PASS` (executou e o oráculo de 5 fontes ficou coerente) · `FAIL` (executou com divergência)
· `RECUSADO` (o motor recusou a combinação por desenho) · `TIMEOUT` · `BLOQUEADO` (não executou).

## 1. Matriz 4 modelos × 3 hardwares

| célula | modelo | backend | status | reps | t_load (ms) | t_transc (ms) | RTF | WER | CER | veredito | motivo |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---|---|
| `l-base-cpu` | base | cpu | PASS | 1/1 | 385 | 114974 | 0.391 | 0.094 | 0.021 | MARCADOR_AUSENTE |  |
| `l-tiny-cpu` | tiny | cpu | PASS | 1/1 | 203 | 53353 | 0.181 | 0.119 | 0.029 | OK |  |
| `m-base-cpu` | base | cpu | PASS | 3/3 | 307 | 5558 | 0.460 | 0.526 | 0.192 | MARCADOR_AUSENTE |  |
| `m-base-opencl` | base | opencl | PASS | 3/3 | 271 | 83465 | 6.904 | 0.526 | 0.192 | MARCADOR_AUSENTE |  |
| `m-base-vulkan` | base | vulkan | PASS | 3/3 | 328 | 4550 | 0.376 | 0.526 | 0.172 | MARCADOR_AUSENTE |  |
| `m-small-cpu` | small | cpu | PASS | 3/3 | 948 | 20966 | 1.734 | 0.368 | 0.162 | OK |  |
| `m-small-opencl` | small | opencl | PASS | 3/3 | 973 | 221506 | 18.321 | 0.368 | 0.162 | OK |  |
| `m-small-vulkan` | small | vulkan | PASS | 3/3 | 1139 | 12386 | 1.024 | 0.368 | 0.162 | OK |  |
| `m-tiny-cpu` | tiny | cpu | PASS | 3/3 | 156 | 2951 | 0.244 | 0.263 | 0.162 | OK |  |
| `m-tiny-opencl` | tiny | opencl | PASS | 3/3 | 180 | 35954 | 2.974 | 0.263 | 0.162 | OK |  |
| `m-tiny-vulkan` | tiny | vulkan | PASS | 3/3 | 218 | 2579 | 0.213 | 0.263 | 0.162 | OK |  |
| `m-v3Turbo-cpu` | v3Turbo | cpu | PASS | 3/3 | 3746 | 117942 | 9.755 | 0.263 | 0.151 | OK |  |
| `m-v3Turbo-opencl` | v3Turbo | opencl | RECUSADO | 0/3 | — | — | — | — | — | VAZIO | perfil OpenCL recusado pelo motor (large/turbo em Adreno A7X) |
| `m-v3Turbo-opencl-prod` | v3Turbo | opencl | PASS | 1/1 | 12474 | 135832 | 11.235 | 0.263 | 0.151 | OK |  |
| `m-v3Turbo-vulkan` | v3Turbo | vulkan | PASS | 3/3 | 3556 | 81012 | 6.701 | 0.263 | 0.151 | OK |  |

## 2. Todas as repetições (dado bruto)

| célula | rep | status | efetivo | t_total (ms) | áudio (s) | RTF | tela (ch) | marcador | WER | veredito | flags |
|---|---:|---|---|---:|---:|---:|---:|---|---:|---|---|
| `l-base-cpu` | 1 | PASS | CPU | 115359 | 294.410 | 0.391 | 3269 | não | 0.094 | MARCADOR_AUSENTE | MARCADOR_AUSENTE_NA_TELA |
| `l-tiny-cpu` | 1 | PASS | CPU | 53556 | 294.410 | 0.181 | 3240 | sim | 0.119 | OK |  |
| `m-base-cpu` | 1 | PASS | CPU | 5865 | 12.090 | 0.460 | 152 | não | 0.526 | MARCADOR_AUSENTE | MARCADOR_AUSENTE_NA_TELA |
| `m-base-cpu` | 2 | PASS | CPU | 6232 | 12.090 | 0.494 | 152 | não | 0.526 | MARCADOR_AUSENTE | MARCADOR_AUSENTE_NA_TELA |
| `m-base-cpu` | 3 | PASS | CPU | 6230 | 12.090 | 0.495 | 152 | não | 0.526 | MARCADOR_AUSENTE | MARCADOR_AUSENTE_NA_TELA |
| `m-base-opencl` | 1 | PASS | GPU (OpenCL) | 90173 | 12.090 | 6.928 | 152 | não | 0.526 | MARCADOR_AUSENTE | MARCADOR_AUSENTE_NA_TELA |
| `m-base-opencl` | 2 | PASS | GPU (OpenCL) | 83736 | 12.090 | 6.904 | 152 | não | 0.526 | MARCADOR_AUSENTE | MARCADOR_AUSENTE_NA_TELA |
| `m-base-opencl` | 3 | PASS | GPU (OpenCL) | 83933 | 12.090 | 6.917 | 152 | não | 0.526 | MARCADOR_AUSENTE | MARCADOR_AUSENTE_NA_TELA |
| `m-base-vulkan` | 1 | PASS | GPU (Vulkan) | 6606 | 12.090 | 0.508 | 152 | não | 0.526 | MARCADOR_AUSENTE | MARCADOR_AUSENTE_NA_TELA |
| `m-base-vulkan` | 2 | PASS | GPU (Vulkan) | 4998 | 12.090 | 0.389 | 152 | não | 0.526 | MARCADOR_AUSENTE | MARCADOR_AUSENTE_NA_TELA |
| `m-base-vulkan` | 3 | PASS | GPU (Vulkan) | 4878 | 12.090 | 0.376 | 151 | não | 0.526 | MARCADOR_AUSENTE | MARCADOR_AUSENTE_NA_TELA |
| `m-small-cpu` | 1 | PASS | CPU | 22287 | 12.090 | 1.750 | 149 | sim | 0.368 | OK |  |
| `m-small-cpu` | 2 | PASS | CPU | 21914 | 12.090 | 1.734 | 149 | sim | 0.368 | OK |  |
| `m-small-cpu` | 3 | PASS | CPU | 22178 | 12.090 | 1.757 | 149 | sim | 0.368 | OK |  |
| `m-small-opencl` | 1 | PASS | GPU (OpenCL) | 235948 | 12.090 | 18.824 | 149 | sim | 0.368 | OK |  |
| `m-small-opencl` | 2 | PASS | GPU (OpenCL) | 228286 | 12.090 | 18.816 | 149 | sim | 0.368 | OK |  |
| `m-small-opencl` | 3 | PASS | GPU (OpenCL) | 222479 | 12.090 | 18.321 | 149 | sim | 0.368 | OK |  |
| `m-small-vulkan` | 1 | PASS | GPU (Vulkan) | 15575 | 12.090 | 1.170 | 148 | sim | 0.316 | OK |  |
| `m-small-vulkan` | 2 | PASS | GPU (Vulkan) | 13525 | 12.090 | 1.024 | 149 | sim | 0.368 | OK |  |
| `m-small-vulkan` | 3 | PASS | GPU (Vulkan) | 13765 | 12.090 | 1.056 | 149 | sim | 0.368 | OK |  |
| `m-tiny-cpu` | 1 | PASS | CPU | 3171 | 12.090 | 0.243 | 151 | sim | 0.263 | OK |  |
| `m-tiny-cpu` | 2 | PASS | CPU | 3107 | 12.090 | 0.244 | 151 | sim | 0.263 | OK |  |
| `m-tiny-cpu` | 3 | PASS | CPU | 3107 | 12.090 | 0.244 | 151 | sim | 0.263 | OK |  |
| `m-tiny-opencl` | 1 | PASS | GPU (OpenCL) | 42824 | 12.090 | 3.009 | 151 | sim | 0.263 | OK |  |
| `m-tiny-opencl` | 2 | PASS | GPU (OpenCL) | 36439 | 12.090 | 2.999 | 151 | sim | 0.263 | OK |  |
| `m-tiny-opencl` | 3 | PASS | GPU (OpenCL) | 36134 | 12.090 | 2.974 | 151 | sim | 0.263 | OK |  |
| `m-tiny-vulkan` | 1 | PASS | GPU (Vulkan) | 5106 | 12.090 | 0.396 | 151 | sim | 0.263 | OK |  |
| `m-tiny-vulkan` | 2 | PASS | GPU (Vulkan) | 2865 | 12.090 | 0.221 | 151 | sim | 0.263 | OK |  |
| `m-tiny-vulkan` | 3 | PASS | GPU (Vulkan) | 2797 | 12.090 | 0.213 | 151 | sim | 0.263 | OK |  |
| `m-v3Turbo-cpu` | 1 | PASS | CPU | 121688 | 12.090 | 9.755 | 146 | sim | 0.263 | OK |  |
| `m-v3Turbo-cpu` | 2 | PASS | CPU | 128210 | 12.090 | 10.323 | 146 | sim | 0.263 | OK |  |
| `m-v3Turbo-cpu` | 3 | PASS | CPU | 128334 | 12.090 | 10.336 | 146 | sim | 0.263 | OK |  |
| `m-v3Turbo-opencl` | 1 | RECUSADO | CPU | 15637 | 12.090 | 1.290 | 0 | não | 1.000 | VAZIO | VAZIO |
| `m-v3Turbo-opencl` | 2 | RECUSADO | CPU | 5031 | 12.090 | — | 0 | não | 1.000 | VAZIO | VAZIO |
| `m-v3Turbo-opencl` | 3 | RECUSADO | CPU | 4872 | 12.090 | — | 0 | não | 1.000 | VAZIO | VAZIO |
| `m-v3Turbo-opencl-prod` | 1 | PASS | CPU | 148306 | 12.090 | 11.235 | 146 | sim | 0.263 | OK |  |
| `m-v3Turbo-vulkan` | 1 | PASS | GPU (Vulkan) | 88427 | 12.090 | 6.926 | 146 | sim | 0.263 | OK |  |
| `m-v3Turbo-vulkan` | 2 | PASS | GPU (Vulkan) | 84568 | 12.090 | 6.701 | 146 | sim | 0.263 | OK |  |
| `m-v3Turbo-vulkan` | 3 | PASS | GPU (Vulkan) | 84713 | 12.090 | 6.715 | 146 | sim | 0.263 | OK |  |

## 3. Qualidade por modelo (WER/CER contra `ref-F-CURTO.txt`)

| modelo | reps com texto | WER médio | WER mín | CER médio | marcador reconhecido |
|---|---:|---:|---:|---:|---|
| base | 9 | 0.526 | 0.526 | 0.190 | 0/9 |
| small | 9 | 0.363 | 0.316 | 0.163 | 9/9 |
| tiny | 9 | 0.263 | 0.263 | 0.162 | 9/9 |
| v3Turbo | 7 | 0.263 | 0.263 | 0.151 | 7/7 |

## 4. Recusas por desenho

| célula | motivo | mensagem exibida (terminal) |
|---|---|---|
| `m-v3Turbo-opencl` | perfil OpenCL recusado pelo motor (large/turbo em Adreno A7X) | — |

## 5. Células sem dado (motivo explícito)

Nenhuma: todas as células da matriz produziram registro.

## 6. Ambiente por célula

| célula | temp pré (°C) | temp pós (°C) | PSS pico (KiB) | idade do processo (ms) | SHA16 da .so |
|---|---:|---:|---:|---:|---|
| `l-base-cpu` | 35.5 | 35.8 | 660344 | -1 | e937ed6b0737cd5c |
| `l-tiny-cpu` | 35.5 | 35.5 | 522085 | -1 | e937ed6b0737cd5c |
| `m-base-cpu` | 29.6 | 29.7 | 541491 | -1 | e937ed6b0737cd5c |
| `m-base-opencl` | 29.8 | 31.3 | 381749 | -1 | e937ed6b0737cd5c |
| `m-base-vulkan` | 35.6 | 35.5 | 446693 | -1 | e937ed6b0737cd5c |
| `m-small-cpu` | 35.5 | 35.5 | 1063530 | -1 | e937ed6b0737cd5c |
| `m-small-opencl` | 31.4 | 34.6 | 780161 | -1 | e937ed6b0737cd5c |
| `m-small-vulkan` | 35.8 | 35.9 | 896584 | -1 | e937ed6b0737cd5c |
| `m-tiny-cpu` | 29.1 | 29.2 | 416247 | -1 | e937ed6b0737cd5c |
| `m-tiny-opencl` | 29.2 | 29.6 | 309503 | -1 | e937ed6b0737cd5c |
| `m-tiny-vulkan` | 35.6 | 35.6 | 348099 | -1 | e937ed6b0737cd5c |
| `m-v3Turbo-cpu` | 34.6 | 35.5 | 2226762 | -1 | e937ed6b0737cd5c |
| `m-v3Turbo-opencl` | 35.6 | 35.6 | 1943002 | -1 | e937ed6b0737cd5c |
| `m-v3Turbo-opencl-prod` | 35.5 | 35.5 | 2277144 | -1 | e937ed6b0737cd5c |
| `m-v3Turbo-vulkan` | 35.5 | 35.6 | 2329939 | -1 | e937ed6b0737cd5c |

## 7. Arquivos

- CSV: `BENCH-WHISPER-T01-SMOKE.csv`
- Células brutas: `evidencias/T01/celulas/<runId>/` (JSON por repetição + JSONL do lab + terminal + logcat)
