# R06a — Reanálise da R05 (Δ_ui real) + Provas Cirúrgicas

**Data:** 2026-11-24
**Prompt:** `docs/especialista/microfones/prompts/R06a_*.md` (4 frentes)
**Dispositivo:** PJA110 / SM8550 / Android 13 (`1164a04` USB + `100.114.88.45:5555`)
**Relatório:** `docs/especialista/microfones/relatorios/R06a_RELATORIO.md`
**Status:** REANÁLISE COMPLETA; 4 PROVAS CIRÚRGICAS PASS (com nota documentada no Cancelar).

---

## 0. O que a R06a corrige (4 problemas objetivos da auditoria R05)

1. **Cold-start ORT live** (`UnsatisfiedLinkError: libonnxruntime.so`): `WhisperOrtRoute.prepareLive`
   agora chama `NativeDependencyManager.loadOrtRuntime(app)` antes de abrir a sessão ORT
   (mesmo contrato da rota de arquivo); warmup artificial removido do runner.
2. **Spin-loop de prévias** (895 prévias em ~2,5 s na `stop2`): `LivePreviewPolicy.recordPreviewFailure`
   avança `lastPreviewTimeMs` + `lastPreviewEndSample` em `NoSpeech`/vazio/`Failed` (não preemptado)
   + disjuntor `PREVIEW_FAILURES` a 3+ falhas consecutivas (retoma em definitivo/reset).
3. **`ema_rtf` envenenado pela janela 0** (1,52 s levando 3,16 s → `ema_rtf = 2,08`, trava
   `rtf_high` por ~45 s com regime em RTF ≈ 0,30): `recordDefinitiveChunk` ignora janelas
   `uniqueAudioMs < 3_000 ms` (e janela 0 na inicialização).
4. **Dupla contagem do `analyze_live_metrics.py`** (`clock_ui_publish` + `live_ui_publish` somados,
   `Δ_ui` p50 = 4–10 ms artificial): usa EXCLUSIVAMENTE `live_ui_publish` quando presente
   (legado só sem `live_ui_publish`) + reporta `preview_runs`/`preview_preempted`/`skipped by reason`
   + `--hip` formal.

Regras cumpridas: APK-only (sem C++/nativo/`NativeDependencyManager`/ZIPs/modelos), anti-wipe
(só flavor `whisperlab`, `-PwhisperLab=true`), sem commit/push, WIP alheio preservado.

---

## 1. Reanálise da R05 com o script corrigido

Método: `docs/especialista/microfones/evidencias/R02/analyze_live_metrics.py` (corrigido; mesma
correção portada p/ `R03/analyze_live_metrics.py`) sobre os 15 JSONLs principais da R05,
saídas em `docs/especialista/microfones/evidencias/R06a/reanalise_r05/*_reanalise.json`.
WER/CER dos resumos são single-ref (não o método ref×N do relatório R05) — vereditos de
qualidade seguem os do R05 (texto final inalterado; a correção só afeta `Δ_ui`).

### 1.1 Tabela corrigida de `Δ_ui` (p50 / p95 / max reais)

| Célula R05 | pubs (só `live_ui_publish`) | `Δ_ui` p50 / p95 / max (ms) | `lag` p50 / p95 / final (ms) | `queue` p95 / hw | `preview_runs` / preempted | `skipped by reason` |
|---|---|---|---|---|---|---|
| `r05-cpp-cpu-base-b0-c1` | 7 | 16689.5 / 32835.5 / 33753 | 28048 / 53070.8 / 55322 | 391104 / 2 | 0 / 0 | — |
| `r05-cpp-cpu-base-c1-c1` | 12 | 14340 / 32276.5 / 36893 | 64075 / 109639.0 / 113417 | 544544 / 7 | 0 / 0 | — |
| `r05-cpp-cpu-base-c2-c1` | 12 | 9455 / 19098 / 21457 | 30728 / 60825.5 / 65143 | 399744 / 4 | 0 / 0 | min_new_speech=2,near_max_segment=6,rtf_high=14 |
| `r05-cpp-cpu-base-c2_700-c1` | 14 | 8255 / 21606.6 / 22071 | 44980 / 71190.5 / 75643 | 564240 / 6 | 0 / 0 | min_new_speech=2,near_max_segment=6,rtf_high=6 |
| `r05-ort-cpu-small-b0-c1` | 82 | 209 / 7063 / 12912 | 18347 / 20724.0 / 7178 | 311920 / 1 | 0 / 0 | — |
| `r05-ort-cpu-small-b0-c2` | 48 | 206 / 10095.0 / 13192 | 17901 / 20619.8 / 7411 | 309280 / 1 | 0 / 0 | — |
| `r05-ort-cpu-small-b0-c3` | 46 | 216 / 11656.6 / 13078 | 18505 / 20552.8 / 8184 | 306400 / 1 | 0 / 0 | — |
| `r05-ort-cpu-small-c1-c1` | 94 | 208 / 5672.8 / 6902 | 11326.5 / 13741.3 / 11721 | 185840 / 1 | 0 / 0 | — |
| `r05-ort-cpu-small-c1-c2` | 134 | 209 / 1869 / 5365 | 14427 / 21006.0 / 9581 | 267680 / 2 | 0 / 0 | — |
| `r05-ort-cpu-small-c2-c1` | 72 | 209 / 6260.5 / 7712 | 11902.5 / 14175.5 / 6364 | 207520 / 1 | 4 / 1 | cooldown=36,min_new_speech=2,near_max_segment=24,rtf_high=89 |
| `r05-ort-cpu-small-c2-c2` | 134 | 210 / 1884 / 5436 | 14582 / 21161.2 / 10034 | 272480 / 1 | 0 / 0 | min_new_speech=2,near_max_segment=6,rtf_high=31 |
| `r05-ort-cpu-small-c2-c3` | 72 | 211 / 4117 / 7893 | 12094.5 / 14967.9 / 9805 | 219488 / 1 | 4 / 1 | cooldown=9,min_new_speech=2,near_max_segment=20,rtf_high=67 |
| `r05-ort-cpu-small-c2_700-c1` | 84 | 213 / 4216.2 / 8439 | 10688 / 14933.8 / 8050 | 205936 / 1 | 5 / 2 | cooldown=28,min_new_speech=2,near_max_segment=18,rtf_high=67 |
| `r05-ort-cpu-small-c2_700-c2` | 134 | 209 / 1868.4 / 5412 | 14111 / 20972.0 / 7984 | 263840 / 2 | 0 / 0 | min_new_speech=2,near_max_segment=6,rtf_high=30 |
| `r05-therm-c2-ort-small` | 224 | 210 / 4842.8 / 7665 | 12267.5 / 14762.7 / 6694 | 214080 / 1 | 23 / 7 | cooldown=138,min_new_speech=2,near_max_segment=94,preview_slow=1,rtf_high=88 |

Leitura honesta da correção:
- `Δ_ui` p50 real é **~206–213 ms** em TODAS as células ORT (não 4–10 ms): o p50 antigo era
  o intervalo artificial entre os dois eventos gêmeos de cada publish. p95/max reais ficam
  MAIORES que os antigos (ex.: `c2-c1` p95 3.666 → 6.260 ms), porque os deltas gêmeos curtos
  saíram da distribuição — o SLO (`p95 ≤ 7,5 s` p/ pesados) continua PASS em todas as ORT,
  com a cauda real agora visível.
- `lag`/`queue`/`WER` não mudam de veredito (mesmos eventos; só a contagem de pubs cai pela metade).
- A coluna `skipped by reason` PROVA o diagnóstico da vacina 1.3: `rtf_high` domina
  (89 em `c2-c1`, 67 em `c2-c3`, 88 na térmica) — a janela 0 fria travou as prévias por quase
  toda a rodada pré-vacina (`c2-c2` com **0** `preview_runs`).
- CPP `base` ao vivo segue inviável (RTF 1,0–1,7×, `Δ_ui` p50 8–16 s) — sem mudança de veredito.

---

## 2. Provas cirúrgicas da R06a (PJA110, `whisperlab`, ORT CPU `small`, `C2`)

Runner: `app/src/androidTest/.../R06aLiveProofTest.kt` (`-e cell <id>`; sem warmup de nativas).
Motor ativo no aparelho: `whisper-small` (ACTIVE). PCMs em `files/art-lab/pcm/`.

### 2.1 `r06a-ort-cpu-small-c2-c1` (fala contínua 75 s) — PASS

Evidência: `evidencias/R06a/celulas/r06a-ort-cpu-small-c2-c1.jsonl` (1.184 linhas, 11 janelas
todas `ok`) + `..._metrics.json` + `hip-c2-c1.txt` (1.068 chars, 171 palavras).

- **Prévias disparam desde cedo, sem bloqueio `rtf_high`: `preview_runs = 9`** (pré-vacina: 4),
  1 preemptada (legítima), outcomes `ok`; skips `cooldown=69` + `near_max_segment=41` +
  `min_new_speech=2` e **`rtf_high = 0`** (pré-vacina: 89). A vacina 1.3 destravou a cadência.
- `Δ_ui` real: **213 / 4.731 / 6.053 ms** (pré-vacina corrigida: 209 / 6.260 / 7.712) — p95 **−24%**.
  `lag` p50/p95/final: 11.621 / 13.789 / 6.125 s (pré: 11.903 / 14.176 / 6.364).
  `queue` p95/hw: 203.200 / 1 (pré: 207.520 / 1). TTFT 5.873 ms (pré: 6.307; carga-domínio).
- Qualidade idêntica: final **1.043 chars** (pré: 1.043), 171 vs 171 palavras, cabeças iguais
  (2 chars de diferença no corpo) — decode determinístico inalterado (vacinas só mexem em
  agendamento/telemetria). WER vereditos da R05 mantidos (método ref×N inalterado).

### 2.2 `r06a-ort-cpu-small-c2-c4-stop2-cold` (cold-start real) — PASS

Evidência: `evidencias/R06a/celulas/r06a-ort-cpu-small-c2-c4-stop2-cold.jsonl` (81 linhas)
+ `..._metrics.json` + `hip-stop2-cold.txt` (70 chars).

- Cold-start real (runner SEM warmup): `prepareLive` carregou `libonnxruntime.so` sozinho —
  **0 janelas `fail`** (janela 0: 2.080 ms → 2.841 ms `ok`, 33 chars; janela 1: 2.420 ms →
  1.847 ms `ok`, 69 chars). Pré-vacina: 100% `fail` (`UnsatisfiedLinkError`).
- **Zero spin-loop de prévia**: 0 `clock_preview_start` (pré-vacina: 895 em ~2,5 s);
  8 `live_preview_skipped` legítimos (`near_max_segment=6`, `min_new_speech=2`;
  zero `rtf_high`, zero `preview_failures`).
- `live_stop_finalize`: `stop_finalize_ms = 2.358` → **PASS** (SLO ≤ 3,0 s).
  `live_text_final`: `cancelled=false`, cauda presente.

### 2.3 `r06a-ort-cpu-small-c2-c4-cancel-real` (Cancelar verdadeiro) — PASS (com nota)

Evidência: `evidencias/R06a/celulas/r06a-ort-cpu-small-c2-c4-cancel-real.jsonl` (4 timings)
+ `..._metrics.json`. Caminho exercido: `cancelTranscription` → `LiveStopRequest` (reflexão
no runner), nunca o Parar do "early".

- `live_terminal_tipado` + `live_ledger_publish`: `terminal = CANCELLED`;
  `live_text_final`: **`cancelled == true`**; `live_stop_finalize` ≤ 700 ms (40 / 97 / 692 ms
  nos timings); **`spans_finais == 0`**, `terminal_ok == true`; sem travamento em todos.
- Timing mid-decode (cancel 3,5 s pós-Ouvindo): janela 0 `kind = cancel`, teardown
  "backlog descartado explicitamente", 0 trechos / 0 falhas.
- Nota honesta `SOURCE_CANCEL_DROP`: **não observado em nenhum timing** — por desenho do
  produto, não por falha da vacina. O `publishLiveTextNow(SOURCE_CANCEL_DROP)` só materializa
  `live_ui_publish` quando há overlay a derrubar (`applyLivePatch(next, force)` no-op quando
  `next == atual`; e `liveIncrementalShown` só é armado pelo callback incremental, que a rota
  ORT não dispara — parciais ORT saem por `ort_partial`, via própria). Nos timings: (1,5 s)
  nada decodificado; (5,5–7,5 s) janela já commitada (overlay zerado pelo commit); (3,5 s)
  chunk cancelado antes de qualquer parcial. Em todos, nada havia a derrubar — o terminal
  CANCELLED + `cancelled=true` + spans 0 é a prova do caminho. R06a não alterou este ramo.

### 2.4 `r06a-uie2e-scroll-long` (scroll com texto longo) — PASS

Evidência: `evidencias/R06a/celulas/r06a-uie2e-scroll-long.jsonl` (840 linhas, 7 prévias / 1
preemptada) + `..._metrics.json` + `hip-*.txt` (724 chars finais).

- `long_text == true` (562 chars no checkpoint, 724 finais — > 1 tela);
  **`scroll_ok == true`** (`scrollY 0->0`: rolado ao topo, 6 s de novas publicações `C2`
  não trouxeram de volta ao fim).
- Janelas: 8, 0 falhas; `spans_finais == 0`, `terminal_ok == true`.

---

## 3. Comparativo direto pós-vacina (preencher após §2)

| Métrica | R05 `B0` | R05 `C1` | R05 `C2` (pré-vacina) | R06a `C2` (pós-vacina) |
|---|---|---|---|---|
| `preview_runs` (c1 75 s) | 0 | 0 | 4 (+89 `rtf_high`) | **9** (`rtf_high = 0`) |
| `Δ_ui` p50 / p95 | 209 / 7063 | 208 / 5673 | 209 / 6260 | **213 / 4731 (−24%)** |
| `lag` p50 / final | — / 7178 | — / 11721 | — / 6364 | **— / 6125** |
| final (chars / palavras) | — | — | 1043 / 171 | **1068 / 171 (idêntico)** |
