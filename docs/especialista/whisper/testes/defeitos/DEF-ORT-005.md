# DEF-ORT-005 — `v3Turbo × CPU` ao vivo com crescimento monotônico de fila em 90–120 s (`idx_peak` 3–5, `lag` p95 até 100 s, `stop_finalize_ms` até 96 s)

| Campo | Valor |
|---|---|
| **Severidade** | **S2** (rota incapaz de tempo real de forma estrutural; medição, não regressão — a T08 já o classificava como pesado) |
| **Motor** | Onnx RT — `whisper-large-v3-turbo` em CPU, rota ao vivo (vermelho, perfil default `C2`) |
| **Modelo / hardware** | `v3Turbo` × `CPU` em `F-LIVE-C5.pcm` (fixture longa) |
| **Rota** | microfone vermelho ORT ao vivo (Bloco 4), 1 rep medida na T09 (`b4-turbo-cpu-c5-r1`; r2 ausente `failed to attach`) |
| **Rodada em que foi visto** | **T09** Bloco 4 (2026-11-26/27, PJA110) |
| **Estado** | **MEDIDO (1/1 na C5)**. Escopo: somente ao vivo. **Sem correção de código nesta campanha.** |

## 1. Resultado esperado × obtido

| | Esperado (§6.4.1) | Obtido (`b4-turbo-cpu-c5-r1`) |
|---|---|---|
| `lag` p95 | ≤ 4 000 ms (não-pesado; pesado sem limite, mas fila estável) | **100 310 ms** (p50 31 286 ms) — fila crescendo de forma monotônica em 90–120 s |
| `idx_peak` | ≤ 2 (não-pesado) / ≤ 3 (pesado) | **5** (`FORA:FILA_IDX`) |
| `stop_finalize_ms` | ≤ 6 000 ms (pesado) | **96 591 ms** (`FORA:STOP`) |
| `Δ_ui` p50/p95 | — | 207/8 234 ms (`FORA:D_UI`) |
| integridade | `balanced=true`, `perdidas=0`, 0 reescritas `COMMITTED` | **mantida** (`balanced=true`, `perdidas=0`, `commit_voltou=0`, cauda `1/CAUDA_OK`) |

Classe §6.4.1: `FORA:D_UI,FILA_IDX,STOP`. WER 0,192 (51/266) — o texto final está correto; o problema é tempo real, não fidelidade.

## 2. Causa raiz (hipótese, sem correção)

Modelo grande (1,6 GB) em CPU não acompanha o relógio do ao vivo: `decode_wall` 121 s vs `audio` 220 s? (ver `BENCH-WHISPER-T09-LIVE.md` linha 99: relógio `capt/audio/proc` = 220 200/121 005/150 143) — o processamento por janela excede o passo do áudio e a fila (`idx_peak`/`spool`) cresce sem drenar. É estrutural (RTF>1 efetivo no C5 longo), não incidente.

## 3. Reprodução

```
adb -s 100.114.88.45:5555 shell am instrument -w \
 -e class br.gov.sp.pcsp.launcher.T09OrtLiveTest#celulaT09 \
 -e t09_run_id b4-turbo-cpu-c5-r1 -e t09_cena LIVE \
 -e t09_model v3Turbo -e t09_hw CPU -e t09_pcm F-LIVE-C5.pcm \
 br.gov.sp.pcsp.whisperlab.test/androidx.test.runner.AndroidJUnitRunner
# => lag p95 ~100 s, idx_peak 5, stop_finalize_ms ~96 s (classe FORA)
```

## 4. Justificativa da severidade S2 (não S1/S3)

A rota não sustenta tempo real no caso longo (fila monotônica + finalize de 96 s), mas não perde áudio nem corrompe texto (integridade mantida, WER 0,192). Não é S1 (sem perda/crash) nem S3 (não é degradação leve: p95 de 100 s inviabiliza o uso ao vivo do `v3Turbo` em CPU).

## 5. Revalidação na T09b

Fora do escopo medido da T09b (sem célula `v3Turbo × CPU` ao vivo; Blocos 6/7 usam `v3Turbo` NPU). Fica como insumo da T10 (consolidação): repetir C5 em `v3Turbo` CPU × NPU para confirmar o contraste de rota.
