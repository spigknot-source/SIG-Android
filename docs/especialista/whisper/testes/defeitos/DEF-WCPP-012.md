# DEF-WCPP-012 — `v3Turbo` ao vivo trava a main por dezenas de segundos (main_stall) e não termina C1

| Campo | Valor |
|---|---|
| **Severidade** | **S2** (ao vivo inutilizável no turbo; risco de ANR em uso real) |
| **Motor** | Whisper.cpp (`v3Turbo`, 1,6 GB) |
| **Modelo / hardware** | `v3Turbo` CPU e Vulkan |
| **Rota** | microfone vermelho (PCM injetado) |
| **Rodada em que foi visto** | **T04** (C4 completa nos dois backends; C1 censurada no Vulkan após teto) |
| **Estado** | **aberto** — medido (C4) + censura documentada com parcial (C1) |

## 1. O que foi medido

| Célula | Resultado |
|---|---|
| `v-turbo-vk-c4` (C4 28 s, Vulkan, 1 rep) | COMPLETA em 418 s (RTF ≈ 15×): TTFT 67,9 s, `stop_finalize` 379 s, `idx_peak` 3, `balanced=true`, churn 0,8 %, 0 reescritas COMMITTED, PSS pico **2,3 GB**, cauda OK |
| `v-turbo-vk-c1` (C1 75 s, Vulkan) | **CENSURADA (BLOQUEADO)**: 6 janelas em >15 min de parede (RTF ≈ 10–15×), **33 eventos `main_stall`** no JSONL, processo de teste morto mid-run; teto excedido (limite do prompt §C) |
| `v-turbo-cpu-c4` (C4 28 s, CPU, 1 rep) | **CENSURADA (BLOQUEADO)**: job não atingiu terminal em 300 s (status `Encerrando... (worker ainda ativo)`, resumo vazio); teto de 5 min do prompt §C excedido |

Parcial da censurada preservada: `evidencias/T04/celulas/v-turbo-vk-c1/`
(`v-turbo-vk-c1__LIVE__r1.jsonl` com 882 eventos + `__amostras.jsonl`; sem `.json`
— a rep nunca terminou).

## 2. Leitura

O decode de cada janela do turbo leva ~75 s de parede (`live_window.wall_ms`),
durante os quais a main thread fica presa o suficiente para disparar o watchdog
`main_stall` 33× na mesma sessão. Em uso real, toques na tela durante esses
bloqueios resultariam em ANR (`Input dispatching timed out`). O teste morreu
mid-run (processo `.test` ausente, app vivo) — a instrumentação não concluiu e
o driver registrou `TIMEOUT_HOST` honesto (sem número inventado).

## 3. Decisão de censura (conforme o prompt T04 §C)

`v3Turbo` no ao vivo: C4 em Vulkan completa (única representante do motor pesado
na matriz). C1 em Vulkan **censurada** e C4 em CPU **censurada** (ambas BLOQUEADO;
parciais preservadas em `evidencias/T04/celulas/v-turbo-*/`).

## 4. Reprodução (C4, dentro do teto)

```powershell
adb -s 100.114.88.45:5555 shell "am instrument -w -r -e class br.gov.sp.pcsp.launcher.T04LiveTest -e runId rep -e cena LIVE -e pcm F-LIVE-C4.pcm -e model v3Turbo -e backend 1 -e stopMs 30000 -e reps 1 -e churnMs 1000 -e caudaFim somalto -e timeoutMs 900000 -e outdir art-lab/t04 br.gov.sp.pcsp.whisperlab.test/androidx.test.runner.AndroidJUnitRunner"
```

**Sem correção nesta campanha.**
