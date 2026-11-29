# R06a — Relatório (vacinas de produção + correção Δ_ui + provas cirúrgicas)

**Data:** 2026-11-24 · **Dispositivo:** PJA110 (`1164a04` USB) · **Flavor:** `whisperlab` (`-PwhisperLab=true`)
**Benchmarks:** `docs/especialista/microfones/benchmarks/R06a_REANALISE_E_PROVAS.md`
**Evidências:** `docs/especialista/microfones/evidencias/R06a/`

---

## 1. Arquivos alterados (APK-only; sem commit/push)

Produção (3 vacinas):
- `app/src/main/java/br/gov/sp/pcsp/launcher/LivePreviewPolicy.kt` (novo, untracked) —
  `SkipReason.PREVIEW_FAILURES`, `recordPreviewFailure()`, `previewFailureCount()`,
  `recordDefinitiveChunk(..., windowIndex)` com `MIN_DEFINITIVE_MS_FOR_RTF = 3_000`,
  `MAX_PREVIEW_FAILURES = 3`, reset de falhas em definitivo/sucesso/reset.
- `app/src/main/java/br/gov/sp/pcsp/launcher/WhisperOrtRoute.kt` (M) — `prepareLive` chama
  `NativeDependencyManager.loadOrtRuntime(app)` antes de abrir a sessão ORT (erro claro se falhar).
- `app/src/main/java/br/gov/sp/pcsp/launcher/WhisperActivity.kt` (M) — `recordDefinitiveChunk`
  com `chunk.index` (2 sítios); `runLivePreviewOnce` registra cada desfecho
  (`cancelled` neutro / `failed`+`nospeech`+`empty` com `recordPreviewFailure` / `ok`);
  telemetria `outcome` + `preview_failures` no `clock_preview_end`.
- `MODULE-MAP.md` (M) — 1 linha: documenta R06a em `LivePreviewPolicy.kt`.

Testes:
- `app/src/test/.../R06aPreviewVacinaTest.kt` (novo, 7 testes — §3).
- `app/src/test/.../R03PreviewPolicyTest.kt` (U) — 2 ajustes R06a (janelas normais na EMA).
- `app/src/test/.../R03PipelinePreviewTest.kt` (U) — 1 ajuste R06a (janela normal p/ `RTF_HIGH`).
- `app/src/androidTest/.../R06aLiveProofTest.kt` (novo) — runner das 4 provas (sem warmup).
- `app/src/androidTest/.../R05LiveMatrixTest.kt` (U) — warmup artificial REMOVIDO (cold-start real).

Métrica + docs:
- `docs/especialista/microfones/evidencias/R02/analyze_live_metrics.py` — pubs exclusivos
  (`live_ui_publish` quando presente), `preview_runs/preempted/skipped by reason`,
  `--hip` formal. Mesma correção portada p/ `R03/analyze_live_metrics.py` (+`preview_runs` alias).
- `docs/especialista/microfones/benchmarks/R05_MATRIZ_COMPLETA.md` — §0 + §3.3 + §7.1:
  `c2-c4-stop2` reclassificada FAIL (motivo + ponte R06a).
- `docs/especialista/microfones/benchmarks/R06a_REANALISE_E_PROVAS.md` (novo).
- `docs/especialista/microfones/evidencias/R06a/` — `reanalise_r05/` (15 `*_reanalise.json`),
  `celulas/` (4 JSONLs + hips + `*_metrics.json`), 6 logs de gates.

## 2. Vacinas (o que mudou e por quê)

1. **Preload ORT no cold-start live** — causa raiz do `UnsatisfiedLinkError`: a rota live nunca
   chamava `loadOrtRuntime` (só a de arquivo). Prova: `stop2-cold` com 0 `fail` e transcript.
2. **Anti-spin-loop de prévias** — causa raiz: `recordPreviewWall` não movia a régua
   (cooldown/fala-nova), então `NoSpeech`/`Failed` re-disparava em ~ms (895 em ~2,5 s).
   Prova: 0 `clock_preview_start` na cold; c1 com cadência (9 runs, 69 cooldowns).
3. **`ema_rtf` vs janela 0** — causa raiz: janela 0 (1.520 ms / 3.160 ms → RTF 2,08) inicializava
   a EMA e travava `rtf_high` por ~45 s com regime a 0,30. Prova: `rtf_high` 89→0 na c1,
   prévias desde cedo; janela normal lenta (9 s / 9,5 s) ainda abre `rtf_high` (teste JVM).
4. **Dupla contagem `Δ_ui`** — causa raiz: somar `clock_ui_publish` + `live_ui_publish` (gêmeos por
   publish) gerava p50 4–10 ms. Real: p50 ~210 ms em todas as ORT; p95 maior que o antigo.

## 3. Testes JVM (7 novos + ajustes)

`R06aPreviewVacinaTest` (7): NoSpeech/vazio respeita cooldown+fala-nova; 3 falhas abrem
`PREVIEW_FAILURES` e retomam pós-definitivo; `resetPreviewHistory` destrava; janela 0 curta
não trava + janela normal lenta abre; janela curta sem índice ignorada; preemptada não conta;
sucesso zera falhas. Ajustes R03 (contrato novo ignora janelas curtas na EMA).

## 4. Exit codes dos 6 gates

| Gate | Comando | Exit |
|---|---|---|
| 1 | `:app:testDebugUnitTest` (1.800 testes, 0 falhas, 3 skipped) | 0 |
| 2 | `:app:lintDebug` (`-Dorg.gradle.jvmargs=-Xmx3g`) | 0 |
| 3 | `:app:assembleDebug` | 0 |
| 4 | `-PwhisperLab=true :app:assembleDebug :app:assembleWhisperlabDebugAndroidTest` | 0 (+rebuilds p/ cancel 7,5 s/3,5 s: 0) |
| 5 | `scripts/tests/validate-agent-harness.tests.ps1 -Quiet` | 0 |
| 6 | `scripts/check-module-map.ps1 -Quiet` | 0 |

## 5. Provas cirúrgicas (resumo; detalhe no benchmark)

1. `r06a-ort-cpu-small-c2-c1` — PASS (9 prévias, `rtf_high` 0, Δ_ui p95 −24%, final idêntico).
2. `r06a-ort-cpu-small-c2-c4-stop2-cold` — PASS (0 fail, 0 spin, stop 2.358 ms).
3. `r06a-ort-cpu-small-c2-c4-cancel-real` — PASS c/ nota (CANCELLED, `cancelled=true`, spans 0;
   `SOURCE_CANCEL_DROP` vacante por desenho — §2.3 do benchmark).
4. `r06a-uie2e-scroll-long` — PASS (texto longo, scroll `0->0`, spans 0).

## 6. Confirmações inegociáveis

- **Anti-wipe:** nenhum `connectedDebugAndroidTest` contra `br.gov.sp.pcsp.launcher`, nenhum
  `adb uninstall`; só `install -r` dos APKs `whisperlab` + `whisperlab.test` (`1164a04`).
- **Nativo:** nenhum `.cpp/.hpp/CMakeLists` tocado; `NativeDependencyManager.kt` NÃO alterado
  (só chamado); nenhum ZIP regenerado; nenhum modelo baixado (small já ativo `c760dea…`,
  PCMs pré-provisionados).
- **WIP alheio:** sem commit/push; `git status` inicial preservado (M/U intactos fora do escopo);
  edições em arquivos M/U restritas ao escopo R06a e aditivas (warmup removido = exigência do prompt).
- **R06b nativa:** nenhuma mudança; aguardo decisão explícita do usuário (e parecer do especialista).
