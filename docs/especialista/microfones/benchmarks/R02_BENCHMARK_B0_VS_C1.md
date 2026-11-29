# R02 — Benchmark `B0` vs `C1` (microfone vermelho, PJA110)

**Status: BLOQUEADO POR AMBIENTE — matriz on-device NÃO executada.**
Motivo: o PJA110 (`100.114.88.45:5555`) continua sem modelos/nativos após o
wipe da R01 (`connectedDebugAndroidInstrumentTest` contra o pacote de produto;
ver `R01_PARECER_ESPECIALISTA.md` §1.1). Nada foi baixado sem autorização
(regra R02 §1.3). Todo o restante da R02 (JVM, gates, fixtures, script) foi
executado localmente.

## 1. Estado exato do aparelho (2026-11-23)

- `adb devices`: `100.114.88.45:5555 device` (online), `1164a04 device`, `oneplus15:5555 device`.
- Pacote de produto instalado: `br.gov.sp.pcsp.launcher`, `versionCode=82`, `versionName=1.519`.
- `run-as br.gov.sp.pcsp.launcher ls` → só `cache`, `code_cache`; **sem**
  `files/` e **sem** `no_backup/` (modelos ggml + pacotes ORT + `.so` ausentes).
- `/sdcard/SIG/Whisper` = 523 K (só transcrições antigas, nenhum `.bin`).
- Flavor `whisperlab` (`br.gov.sp.pcsp.whisperlab`) **não instalado** — a matriz
  usa `-PwhisperLab=true` e nunca toca no pacote de produto (regra anti-wipe).

## 2. O que falta para desbloquear (ação do usuário)

1. Re-provisionar nativos + modelos no PJA110 (fluxo normal do app ou `adb`
   push autorizado pelo usuário), incluindo pacotes ORT (`base`, `small`,
   `v3Turbo`) e — se houver — pacotes NPU;
2. Confirmar com o comando de verificação abaixo que `no_backup/` voltou a ter
   conteúdo antes de qualquer matriz.

Verificação (somente leitura, nada instala/desinstala):

```powershell
adb -s 100.114.88.45:5555 shell "run-as br.gov.sp.pcsp.launcher ls; echo ---; run-as br.gov.sp.pcsp.launcher du -sh *"
```

## 3. Matriz pronta para disparo (assim que provisionado)

Flavor isolado em todos os comandos (`-PwhisperLab=true`,
`applicationId=br.gov.sp.pcsp.whisperlab`) — **nunca** `connectedDebugAndroidTest`
contra `br.gov.sp.pcsp.launcher`.

```powershell
# Build do laboratório (uma vez)
.\gradlew.bat -PwhisperLab=true :app:assembleDebug --console=plain

# Por célula: Motor × Hardware × Modelo × Perfil (strategy=b0|c1) × Fixture
# Whisper.cpp × CPU (base, small) — exemplo célula B0:
adb -s 100.114.88.45:5555 push C:\Temp\sig-live-fixtures\c1_fala_continua_75s.wav /sdcard/sig-live-fixtures/
# (disparar via WhisperLabActivity com extras: pcm=<fixture>, speed=1.0,
#  strategy=b0, modelo=base, backend=cpu; repetir com strategy=c1; idem small,
#  Vulkan small/v3Turbo, ORT CPU base/small/v3Turbo, ORT NPU se provisionado)

# Coleta: cada job gera 1 JSONL do lab; processar com:
python docs\especialista\microfones\evidencias\R02\analyze_live_metrics.py <job.jsonl> --ref C:\Temp\sig-live-fixtures\refs_c1.txt --hip <fulltext_do_job.txt> --out <celula.json>
```

SLOs a avaliar por célula (plano mestre §2): TTFT ≤ 3,0 s (motores rápidos) /
≤ 5,0 s (pesados); Δ_ui p50 ≤ 2,5 s / p95 ≤ 4,0 s (rápidos); lag p95 ≤ 4,0 s,
`indexHighWatermark` ≤ 2 (rápidos); ΔWER ≤ +1,0 pp vs B0; 0% perda da última
frase; `stop_finalize_ms` ≤ 3,0 s (rápidos).

## 4. Resultado sintético de validação (JSONL sintético, script real)

Execução de `analyze_live_metrics.py` sobre `syn_b0/syn_c1.jsonl`
(arquivados em `evidencias/R02/syn_*_metrics.json`):

| Métrica | syn B0 (lento/esparso) | syn C1 (denso+parcial) |
|---|---|---|
| `first_visible_ms` | 2.500 | 1.200 |
| Δ_ui p50 / p95 / max | 7.500 / 7.500 / 7.500 | 2.400 / 2.600 / 2.600 |
| lag p50 / p95 / final | 1.750 / 2.255 / 2.000 | 300 / 300 / 300 |
| queue p95 / max | 2 / 2 | 1 / 1 |
| `stop_finalize_ms` | 2.400 | 812 |
| frase final | presente | presente |

Números sintéticos — provam o cálculo, não o aparelho. A tabela real por
Motor × Hardware × Modelo entra aqui após o re-provisionamento.

## 5. Coluna ORT × NPU

Pendente de provisionamento NPU (sem fallback silencioso para CPU —
`WhisperOrtRoute.rotaParaModelo` recusa e documenta). Registrar como "não
provisionado" até haver pacote NPU verificado no aparelho.
