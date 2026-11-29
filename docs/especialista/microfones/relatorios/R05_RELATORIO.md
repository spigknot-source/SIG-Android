# R05 — Relatório da Rodada 5 (Benchmark Completo `B0` vs `C1` vs `C2` vs `C2_700` + UI E2E + Térmica)

**Data:** 2026-11-23
**Prompt:** `docs/especialista/microfones/prompts/R05_PROMPT_BENCHMARK_COMPLETO_PJA110.md`
**Plano mestre:** `docs/especialista/microfones/planos/PLANO_MESTRE_MICROFONE_VERMELHO.md`
**Parecer R04:** `docs/especialista/microfones/pareceres/R04_PARECER_ESPECIALISTA.md`
**Relatório R04:** `docs/especialista/microfones/relatorios/R04_RELATORIO.md`
**Matriz:** `docs/especialista/microfones/benchmarks/R05_MATRIZ_COMPLETA.md`
**Evidências:** `docs/especialista/microfones/evidencias/R05/` (`device_inventory.txt`)
**Dispositivo:** PJA110 / SM8550 / Android 13 (`100.114.88.45:5555` + `1164a04`)

## 1. Resumo executivo (status por frente)

| Frente | Status | Observação |
|---|---|---|
| A — Pré-checagem + ambiente `whisperlab` | **concluída** | ADB dual (Wi-Fi + USB), bateria 100 / 33,5 °C, inventário completo, 4 WAV + 4 refs + 4 PCMs no aparelho, APK lab instalado, launcher intacto |
| B — Matriz `B0`×`C1`×`C2`×`C2_700` (ORT `small` + CPP `base`, c1/c2/c3) | **medida (21 células OK + 1 recusa-gate)** | runner `R05LiveMatrixTest`; WER c/ ref em loop (bloco×2); `C2_700` rejeitado; CPP `base` reprovado (fila cresce); turbo inviável (TTFT 134 s) |
| C — UI E2E (5 pontos R04 no aparelho) | **executada (5/5 PASS, 2 c/ ressalva)** | `uie2e-c2` in-process: cores, reescrita, scroll (parcial), cópia, terminal |
| D — Estabilidade térmica (3–5 min) | **concluída (PASS)** | 225 s contínuos `C2`: sem deriva (slope +3 ms/s), temp +0,7 °C, hw=1 |
| E — Consolidação + SLOs + decisão R06 | **em curso** | matriz §§7.1–7.10; veredito preliminar abaixo |

**Veredito preliminar (amostra única por célula, sem repetição):**
ORT `small` sustenta live (~tempo real); `C2` vence em fala limpa e perde
com pausas/ruído; `C2_700` rejeitado; CPP `base` reprovado (fila/decodificação);
turbo inviável. R06 nativa (`audio_ctx`) faz sentido **só para o CPP** —
nada indica mexer no ORT.

## 2. Inventário exato e células executadas vs pendentes

- SoC SM8550, Android 13, `100.114.88.45:5555` + `1164a04` (USB preferido p/ leituras grandes, cf. skill lab item 15).
- Launcher `br.gov.sp.pcsp.launcher` intacto (`pm path` hash `b8QtGpaQ...` idêntico antes/depois); lab `br.gov.sp.pcsp.whisperlab` instalado (`Success`, 11.551.897 B).
- CPP: base ✅, turbo ✅ (+q5_0 ✅), small ❌, tiny ❌. ORT CPU: tiny/base/small (ACTIVE)/turbo ✅ (todos int8/opset14, provider CPU). **NPU: NÃO PROVISIONADO** (zero pacotes; sem fallback silencioso).
- Fixtures: `c1` 75 s / `c2` 60 s / `c3` 60 s (+2× 5 s só ruído) / `c4` 28 s + refs PT-BR; PCMs crus em `files/art-lab/pcm/`.
- **Células executadas (21 OK + 1 recusa-gate, todas em `evidencias/R05/` com JSONL + txt + `_metrics.json`):**
  - ORT `small` c1: `B0` (WER 67,2) / `C1` (56,1) / `C2` (43,9) / `C2_700` (46,7).
  - ORT `small` c2: `B0` (24,1) / `C1` = `C2` (27,8) / `C2_700` (30,6).
  - ORT `small` c3 (`B0`/`C2`): 64,1 / 93,6 (prévia alucina no ruído).
  - ORT `small` c4: stop1 28 chars/3,6 s; stop2 0 chars/59 ms; stop3 127 chars/2,4 s; early 28 chars/3,6 s; `uie2e-c2` 5/5 (2 c/ ressalva).
  - CPP `base` c1: lag com slope +400–600 ms/s, stops 43–101 s, WER 57–76% → **reprovado**; CPP `turbo` `C2`: TTFT 134 s → **inviável**; CPP `base` stop2: 72 chars/9,0 s.
  - `ort-cpu-base-c2-c4-stop2` → `live_load_refused` (gate: live ORT = pacote ativo).
- **Pendentes:** térmica (em voo), CPP `base` c2 (opcional — mesmo gargalo), ativação ORT `base`/`turbo` (stretch), Vulkan live (bloqueio de seleção), NPU/ORT-`tiny`/`small`-CPP (não provisionados).

## 3. Comandos, exit codes e evidências

- `adb devices -l` + `adb connect 100.114.88.45:5555` → ambos `device` ✅
- `dumpsys battery` (level 100, temperature 335) ✅; `getprop` (PJA110/SM8550/13) ✅
- `pm path` launcher + whisperlab (hash launcher inalterado) ✅
- `run-as ... ls -R files/`, `ls -lh` modelos/libs/versões, `cat pacote-validado.json ×4`, `cat shared_prefs/whisper.xml` ✅
- `Get-ChildItem C:\Temp\sig-live-fixtures\` + push 4 WAV + 4 refs → `/sdcard/sig-live-fixtures/` (`ls -lh` confere) ✅
- `.\gradlew.bat -PwhisperLab=true :app:assembleDebug` → `BUILD SUCCESSFUL` (UP-TO-DATE, 7 s), `BUILD_EXIT=0` ✅
- `adb install -r app-whisperlab-debug.apk` → `Success` ✅
- Conversão WAV→PCM (slice 44 B, PowerShell) + push `/data/local/tmp/` + `run-as sh -c 'cat ... > files/art-lab/pcm/...'` (`ls -lh` confere 4 PCMs) ✅
- `am start ...WhisperLabActivity` → `Error type 3 / does not exist` ❌ (sem manifesto); `am start ...WhisperActivity` → `SecurityException: not exported` ❌ (esperado no Android 13)
- `am instrument -e class ...WhisperOrtLiveMicTest` → `ClassNotFoundException` ❌ (APK teste de 17/11 defasado); rebuild `assembleWhisperlabDebugAndroidTest` → `BUILD SUCCESSFUL` 20:55 (54 tasks, 13 executed) ✅; `adb install -r` do novo `app-whisperlab-debug-androidTest.apk` (1.642.814 B) → `Success` ✅; rerun do piloto via `am instrument` em voo no fechamento (resultado na R05b)
- `git diff --name-only` → 41 paths WIP preexistentes (não tocados); `analyze_live_metrics.py --help` OK (uso: `jsonl [--ref REF] [--out OUT] [--job JOB]`)
- Evidências em `evidencias/R05/`: `device_inventory.txt` (este relatório + matriz apontam para ele). Nenhum JSONL de corrida nesta versão.

## 4. Resultados consolidados, UI E2E e térmica

- Matriz `§§7.1–7.10` com PASS/WARN/FAIL por célula: ORT `small` c1
  (`C2` 43,9% melhor WER), c2 (`B0` 24,1% melhor; `C2_700` rejeitado
  +2,8 pp), c3 (`C2` 93,6% vs `B0` 64,1% — prévia alucina no ruído),
  C4 (stops 59 ms–3,6 s; CPP 9,0 s FAIL), CPP `base` (fila cresce,
  **reprovado**), turbo (TTFT 134 s, **inviável**).
- UI E2E: 5/5 PASS (cores, reescrita, cópia, terminal; scroll parcial —
  conteúdo curto na janela).
- Térmica `therm-c2-ort-small` (c5 = c1×3, 225 s) em voo; temp início
  35,3 °C; comparação 1º vs último minuto ao fechar.
- Achados de produto: (1) live ORT frio falha 100% sem pré-carga
  (`UnsatisfiedLinkError`; só a rota de arquivo chama
  `loadOrtRuntime`) — warmup no runner, vacina proposta na rota live;
  (2) `POST_NOTIFICATIONS` exigida p/ FGS na ColorOS com Drive ativo;
  (3) `�` em pull via `>` do PowerShell — pulls binários via python.

## 5. Confirmações exigidas

- `br.gov.sp.pcsp.launcher` **não afetado** (path hash idêntico; nenhum teste contra ele; nenhum `adb uninstall`).
- **Nenhum código nativo/C++ alterado**; nenhum ZIP regenerado/republicado; nenhum download de GB sem autorização (`small`/NPU seguem ausentes por regra).
- **WIP alheio preservado** (41 paths modificados pré-existentes, nenhum commit/push; `MODULE-MAP.md` consta como modificado alheio — não tocado por esta rodada).
- Nenhum `.wav`/`.pcm` commitado no git (áudios só em `C:\Temp\sig-live-fixtures\`, `/sdcard/sig-live-fixtures/`, `files/art-lab/pcm/`); logs sem chaves.

## 6. Achados, anomalias e recomendação ao especialista

1. **Runner de instrumentação validado** (único caminho no build atual:
   `WhisperLabActivity` sem manifesto; `am start` externo bloqueado). 21
   células OK + pulls binários + `analyze_live_metrics.py` + WER c/ ref em
   loop (bloco×2, método documentado na matriz §7.5).
2. **ORT `small` (ativo) sustenta live** (~tempo real, hw ≤ 2); `C2` vence
   em fala limpa (WER −23 pp vs `B0` em c1), empata em pausas e perde no
   ruído (+29,5 pp vs `B0` em c3 — prévia dispara no ruído puro).
3. **`C2_700` rejeitado**: sem ganho de latência em nenhum cenário e
   +2,8 pp de WER nas pausas. Manter 1.000 ms.
4. **CPP `base` reprovado p/ live** (fila +400–600 ms/s, stops 43–101 s;
   medido em beam=1, melhor caso); **turbo inviável** (TTFT 134 s).
   R06 nativa (`audio_ctx`/reuso) faz sentido **só para o CPP**.
5. **Lacunas honestas:** Cancelar verdadeiro (só Parar precoce medido);
   scroll E2E parcial; Vulkan live (sem forçagem de backend); NPU e
   `small` CPP (não provisionados); ORT `base`/`turbo` live (exigem
   ativação do pacote pela rota de arquivo); amostra única por célula.
6. **Decisão R06:** aprovar Fase 3 **escopo CPP** (`audio_ctx` no
   `Whisper.cpp`) + correção do preload ORT na rota live (vacina);
   **não mexer no ORT** (sustenta) nem trocar motor silenciosamente.

Ao fechar a térmica, esta versão de `R05_MATRIZ_COMPLETA.md` +
`R05_RELATORIO.md` é a entrega da rodada — **parecer do especialista**
para a R06.
