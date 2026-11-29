# R05 — Matriz Comparativa Completa (`B0` vs `C1` vs `C2` vs `C2_700`) — PJA110

**Data:** 2026-11-23
**Prompt:** `docs/especialista/microfones/prompts/R05_PROMPT_BENCHMARK_COMPLETO_PJA110.md`
**Plano mestre:** `docs/especialista/microfones/planos/PLANO_MESTRE_MICROFONE_VERMELHO.md` §2 (SLOs)
**Dispositivo:** PJA110 / SM8550 / Android 13 (`100.114.88.45:5555` + `1164a04` USB)
**Evidências:** `docs/especialista/microfones/evidencias/R05/` (`device_inventory.txt`)
**Relatório:** `docs/especialista/microfones/relatorios/R05_RELATORIO.md`
**Status geral:** MEDIÇÃO EM CURSO. Frente A completa; runner de instrumentação
validado; 1ª célula com números (ver §7). Células restantes em execução.

---

## 0. Leitura obrigatória — estado da medição

- **Runner validado (R05b):** `app/src/androidTest/.../R05LiveMatrixTest.kt`
  (instrumentação in-process + `WhisperLabDrive` + `FilePcmSource(speed=1.0)`;
  corrige `POST_NOTIFICATIONS` p/ FGS na ColorOS e saída em `finalizada`).
- **Gate ORT descoberto no aparelho:** o live ORT só aceita o pacote **ativo**
  (`files/ort-model/active` = `whisper-small`); pedir outro modelo devolve
  `live_load_refused` em ~9 ms (`Prepare o pacote Onnx RT de X pela
  transcrição de arquivo`). ORT base/turbo no live exigem ativação prévia pela
  rota de arquivo — fora do escopo deste lote (registrado, sem fallback).
- **Células ORT neste lote usam `small` (ativo).** CPP usa `base`/`v3Turbo`
  (arquivos presentes; `small` CPP segue NÃO PROVISIONADO; NPU segue NÃO
  PROVISIONADA).
- **R06a (correção):** `c2-c4-stop2` reclassificada FAIL (§7.1) — cold-start live caía em
  `UnsatisfiedLinkError` + spin-loop de prévia; `prepareLive` agora pré-carrega as nativas ORT.

Nenhuma célula de medição foi executada nesta rodada. Os motivos, todos verificados no aparelho, estão documentados para decisão do especialista:

1. **`WhisperLabActivity` (cenário `s13/live-d2`) não é lançável no build atual** — a classe existe em `src/whisperlab/java` mas **não há declaração em nenhum `AndroidManifest.xml`** (somente `main` + `debug`; grep em `*.xml` retorna zero). `am start -n br.gov.sp.pcsp.whisperlab/...WhisperLabActivity` → `Error type 3 / Activity class does not exist`; `WhisperActivity` (exported=false) via shell → `SecurityException: Permission Denial ... not exported`. O roteiro `s13/live-d2` dos scripts de outubro (`run_d4_*_cell.py`, `ACT = PKG + "/br.gov.sp.pcsp.launcher.WhisperLabActivity"`) **não roda** neste build. O caminho vivo hoje é **instrumentação in-process** (`ActivityScenario` + `WhisperActivity` + injeção `LivePcmSource`), provado pelo teste `WhisperOrtLiveMicTest.kt` (lê `probe.wav` do asset, injeta via reflexão `startLiveMicTranscription(source)`).
2. **Sem forçagem de backend no live `s13`** — `configBase()` do `s13` não lê o extra `backend` (`forcedBackendKind` só é armado em `s14`/`r8fa`, file-based). `startLiveMicTranscription` usa `selectedBackend` (sempre CPU no create) e `WhisperOrtRoute` via prefs. Logo, **CPP Vulkan ao vivo não é selecionável** sem mudança de código ou pilotagem de UI; ORT CPU/NPU sai via prefs (`whisper_engine_cpp`, `ort_hardware`).
3. **Piloto de instrumentação travou em APK de teste defasado** — `am instrument -e class ...WhisperOrtLiveMicTest` no `br.gov.sp.pcsp.whisperlab.test` instalado (17/11) → `ClassNotFoundException` (a classe não está no dex instalado). Rebuild `assembleWhisperlabDebugAndroidTest` disparado; execução do piloto fica para a continuação (R05b) — **nenhum número é afirmado sem o JSONL bruto**.
4. **Modelos ausentes sem autorização de download** — `ggml-small.bin` (CPP) ausente; NPU sem nenhum pacote (`*.pacote-validado.json` todos `provider: CPU`). Prompt proíbe download sem autorização → colunas marcadas **NÃO PROVISIONADO**, sem substituição silenciosa.
5. **Tempo real** — a matriz mínima priorizada (~16–24 corridas × 30–90 s + carga) excede uma única sessão; o correto é runner de instrumentação + análise `analyze_live_metrics.py` em R05b.

**Regra aplicada:** célula sem JSONL bruto + `analyze_live_metrics.py --ref` = **NÃO EXECUTADA** (nunca PASS/FAIL chutado). As tabelas abaixo trazem a estrutura exigida pelo prompt, com cada célula marcada e os SLOs para a R05b preencher.

---

## 1. Inventário executado (Frente A — completo)

- Bateria 100, temp 33,5 °C (início); SoC SM8550, Android 13.
- `br.gov.sp.pcsp.launcher` intacto (`pm path` hash `b8QtGpaQ...` antes = depois do `install -r` do lab).
- APK lab `app-whisperlab-debug.apk` (11.551.897 B, `BUILD_SUCCESSFUL` UP-TO-DATE 23/11) instalado (`Success`).
- **CPP:** `ggml-base.bin` 141 M ✅, `ggml-large-v3-turbo-q5_0.bin` 547 M ✅, `ggml-large-v3-turbo.bin` 1,5 G ✅, `ggml-small.bin` ❌, `ggml-tiny.bin` ❌, `silero` ✅, `libsig_whisper.so` 62 M (2026-10-31).
- **ORT CPU/int8/opset14:** `tiny` ✅, `base` ✅ (f05b…), `small` ✅ (c760…, ACTIVE), `v3Turbo` ✅ (773d…).
- **ORT NPU (HTP):** ❌ **NÃO PROVISIONADO** (nenhum pacote; todos os manifests `provider: CPU`).
- **Prefs:** `whisper_engine_cpp=false` (engine default = ORT), `ort_hardware=CPU`, `threads=4`.
- **Fixtures:** 4 WAV + 4 refs em `C:\Temp\sig-live-fixtures\` e `/sdcard/sig-live-fixtures/` (push OK); PCMs crus (`c1_75s.pcm` 2.400.000 B, `c2_60s.pcm`/`c3_60s.pcm` 1.920.000 B, `c4_28s.pcm` 896.720 B) em `files/art-lab/pcm/` (via `/data/local/tmp/` + `run-as sh -c 'cat ... > ...'`). `FilePcmSource` lê cru — WAV direto injetaria 44 B de clique (documentado no inventário).
- Detalhe integral em `evidencias/R05/device_inventory.txt`. Nenhum `connectedDebugAndroidTest` contra o launcher, nenhum `adb uninstall`, nenhum commit/push, nenhum nativo/C++ tocado; WIP alheio (41 paths, `git diff --name-only`) preservado.

---

## 2. SLOs e critérios de rejeição (Plano Mestre §2 — transcrição literal)

| Métrica | Meta — rápidos (ORT NPU, ORT CPU `tiny`/`base`, CPP `tiny`/`base`/Vulkan) | Meta — pesados (CPU `small`/`v3Turbo`) | Critério de rejeição |
|---|---|---|---|
| TTFT (`first_visible_ms`) | ≤ 3,0 s após onset | ≤ 5,0 s (ou ≤ `B0`) | Piorar > 500 ms vs `B0` |
| `Δ_ui` fala contínua | p50 ≤ 2,5 s / p95 ≤ 4,0 s | p50 ≤ 4,5 s / p95 ≤ 7,5 s | p95 > 8 s em rápido ou ganho < 40% sobre `B0` |
| `lag` e fila | `lag` p95 ≤ 4,0 s; `indexHighWatermark ≤ 2`; deriva ≈ 0 | sem crescimento monotônico; `indexHighWatermark ≤ 3` | fila crescendo em 90 s ou spool pós-stop |
| WER | ΔWER ≤ +1,0 pp vs `B0` | ΔWER ≤ +1,0 pp vs `B0` | ΔWER > +2,0 pp ou duplicações/cortes sistemáticos |
| Parada | 0% perda última frase; `stop_finalize_ms` ≤ 3,0 s | 0% perda; `stop_finalize_ms` ≤ 6,0 s | qualquer perda de cauda ou trava > 10 s |
| Estabilidade | `isBalanced()==true`; 0 reescritas `COMMITTED`; churn < 25%; sem ANR/jank | idem | reescrita de confirmado, `isBalanced()==false`, ANR/jank |

Classificação por célula: **PASS** (dentro da meta e sem rejeição) / **WARN** (fora da meta mas sem rejeição) / **FAIL** (qualquer critério de rejeição) / **NÃO PROVISIONADO** / **NÃO EXECUTADA**.

---

## 3. Matriz por Motor × Hardware × Modelo (estrutura + estado)

Legenda de estratégias: `B0` = baseline (15 s teto / 3 s silêncio janelas 2+); `C1` = VAD calibrado (8 s / 1 s) + paridade ORT + dreno; `C2` = prévia revisável adaptativa + commit VAD (9 s teto / 1 s, 1ª 2 s / 600 ms) + dreno; `C2_700` = idêntico ao `C2` exceto `silenceCutMs = 700`.
Métricas por célula (quando executada, via `analyze_live_metrics.py --ref refs_cX.txt --hip --out`): `first_visible_ms`, `Δ_ui` (p50/p95/max), `lag` (p50/p95/final/slope ms/s), `queue` (p95/`indexHighWatermark`), `preview_runs`/`skipped`/`preempted`, `WER`/`CER` e `ΔWER` vs `B0`, churn, `isBalanced()`, `stop_finalize_ms`, `hasRevisable` pós-Parar.

### 3.1 `Whisper.cpp × CPU`

| Modelo | Cenário 1 fala contínua (c1 75 s) B0/C1/C2/C2_700 | Cenário 2 pausas (c2 60 s) | Cenário 3 ruído (c3 60 s) | Cenário 4 parada (c4 28 s, 3× Parar + 1× Cancelar) |
|---|---|---|---|---|
| `base` (rápido) | NÃO EXECUTADA ×4 | NÃO EXECUTADA ×4 | NÃO EXECUTADA ×4 | NÃO EXECUTADA (4 sub-casos) |
| `small` | **NÃO PROVISIONADO** (`ggml-small.bin` ausente; sem download sem autorização) | idem | idem | idem |
| `v3Turbo` (pesado; inclui stress `C2` c1 p/ disjuntor adaptativo) | NÃO EXECUTADA ×4 | NÃO EXECUTADA ×4 | NÃO EXECUTADA ×4 | NÃO EXECUTADA |

### 3.2 `Whisper.cpp × Vulkan GPU`

| Modelo | C1 | C2 | C3 | C4 |
|---|---|---|---|---|
| `small` | **NÃO PROVISIONADO** (arquivo ausente) | idem | idem | idem |
| `v3Turbo` | NÃO EXECUTADA ×4 (**+ bloqueio de seleção**: `s13` não força backend; exige runner novo ou pilotagem de UI — ver §0.2) | NÃO EXECUTADA | NÃO EXECUTADA | NÃO EXECUTADA |
| `base` (extra, arquivo presente) | NÃO EXECUTADA (mesmo bloqueio) | — | — | — |

### 3.3 `Onnx RT × CPU`

| Modelo | C1 | C2 | C3 | C4 |
|---|---|---|---|---|
| `base` (rápido, f05b…) | NÃO EXECUTADA ×4 | NÃO EXECUTADA ×4 | NÃO EXECUTADA ×4 | NÃO EXECUTADA |
| `small` (pesado, c760… ACTIVE) | NÃO EXECUTADA ×4 | NÃO EXECUTADA ×4 | NÃO EXECUTADA ×4 | **MEDIDA 1/5**: `c2-c4-stop2` **FAIL** (R06a: `UnsatisfiedLinkError` + spin-loop, §7.1); stop1/stop3/cancel pendentes |
| `v3Turbo` (pesado, 773d…; stress `C2` c1) | NÃO EXECUTADA ×4 | NÃO EXECUTADA ×4 | NÃO EXECUTADA ×4 | NÃO EXECUTADA |
| `tiny` (extra, a76c…) | NÃO EXECUTADA (piloto `WhisperOrtLiveMicTest` cobre `tiny` ORT CPU via `probe.wav`, mas o APK de teste instalado está defasado — `ClassNotFoundException`; rebuild em curso, sem número) | — | — | — |

### 3.4 `Onnx RT × NPU (HTP)`

| Modelo | C1–C4 |
|---|---|
| `base` / `small` / `v3Turbo` | **NÃO PROVISIONADO** em todos os cenários (nenhum pacote NPU no aparelho; todos os `pacote-validado.json` com `provider: CPU`). Sem substituição NPU→CPU para cumprir meta. |

---

## 4. Comparações exigidas (pendentes de números)

- **`C2` (1.000 ms) vs `C2_700` (700 ms)** (foco Cenário 2): PENDENTE — verificar se 700 ms melhora latência ou fragmenta frases PT-BR (WER, cortes em fronteira, nº encoders).
- **`C2` vs `C1`**: PENDENTE — ganho de `Δ_ui`/`lag` da prévia especulativa vs custo de churn/WER.
- **Stress `v3Turbo` CPU `C2` no Cenário 1**: PENDENTE — comprovar disjuntor adaptativo sem crescimento de fila.
- **Diagnóstico Fase 3 / R06 nativa (`audio_ctx` proporcional no `Whisper.cpp`)**: PENDENTE — sem números de CPP CPU/Vulkan não há como decidir; **nenhuma recomendação de mexer em nativo** nesta versão.

---

## 5. Frente C — UI E2E e Frente D — Térmica (estado)

- **C (R04 no aparelho, config `C2`):** 5 pontos (contraste `#FFB8F7FF` vs `#88B8F7FF` itálico; zero reescrita `COMMITTED`; scroll manual preservado; cópia limpa; terminal limpo pós-Parar/Cancelar) — **NÃO EXECUTADOS** (exigem job live com o renderizador novo; dependem do mesmo runner da Frente B).
- **D (3–5 min contínuos `C2`, 2 combinações, bateria/SoC início/meio/fim + Δ_ui/lag/queue 1º vs último minuto)**: **NÃO EXECUTADA** (idem).

---

## 7. Resultados medidos (append-only)

### 7.1 `ort-cpu-small-c2-c4-stop2` — FAIL (127 s de ensaio; corrigido na R06a)

> **R06a — veredito corrigido:** esta célula foi marcada `PASS (stop 59 ms)` na R05 apenas
> pelo tempo de parada, mas a auditoria dos JSONLs prova **FAIL funcional**: em processo frio
> o live ORT falhava 100% (`UnsatisfiedLinkError: libonnxruntime.so` — pré-carga só na rota
> de arquivo) — as 2 janelas definitivas falharam (`kind: fail`) e as **895 prévias**
> (`clock_preview_start/end`) falharam em tight-loop (~2,5 s, `ema_preview_ms = 9`),
> sem nenhum texto produzido. Ver R06a vacinas 1.1 (preload ORT no `prepareLive`) e 1.2
> (anti-spin + `preview_failures`); a reprova cirúrgica é `r06a-ort-cpu-small-c2-c4-stop2-cold`.

- Evidências: `evidencias/R05/r05-ort-cpu-small-c2-c4-stop2.jsonl` (1.943 linhas,
  723.474 B) + `..._metrics.json` (via `analyze_live_metrics.py --ref refs_c4.txt`).
- Eventos-chave: `live_job_start` → `model_ready` → `clock_preview_start/end`
  (895 prévias, 12 `live_preview_skipped`) → `live_stop_finalize`
  (`stop_finalize_ms = 59,0`) → `live_terminal` + `live_text_final`
  (`cancelled=false`).
- `stop_finalize_ms = 59 ms` → **PASS** no SLO de parada (≤ 3,0 s rápidos).
  `publicacoes = 0`, `first_visible_ms = null` (Parar aos 4,5 s antes do
  primeiro commit — ponto C4 válido, sem perda a avaliar aqui).
- `backend: Onnx RT / CPU (pedido)`, modelo `whisper-small` (ativo),
  `decode: beam=1 bestOf=1`.
### 7.2 `ort-cpu-small-b0-c1` — números (209 s de ensaio, baseline)

Fala contínua 75 s, ORT CPU `small` (ativo), estratégia `b0`.
Eviência: `evidencias/R05/r05-ort-cpu-small-b0-c1.jsonl` (1.086 linhas) +
`..._metrics.json`.

| Métrica | Medido | SLO pesado | Veredito |
|---|---|---|---|
| TTFT | 5.990 ms | ≤ 5,0 s | **WARN** (+1 s; vira referência p/ `C1`/`C2`) |
| `Δ_ui` p50 / p95 / max | 5 ms / 1.465 ms / 12.882 ms | p50 ≤ 4,5 s / p95 ≤ 7,5 s | **PASS** c/ ressalva (cauda 12,9 s) |
| `lag` p50 / p95 / final / slope | 18,1 s / 20,4 s / 6,8 s / −38 ms/s | sem crescimento monotônico | **PASS** (alto mas drenando; fila esvazia no EOF) |
| `queue` p95 / max / highWatermark | 304.064 / 321.600 amostras (~19 s) / 1 | ≤ 3 | **PASS** |
| final | 1.244 chars, `frase_final=True`, `cancelled=false` | 0% perda | **PASS** (cauda presente) |
| WER | pendente (texto integral ainda sem export dedicado; runner já grava `r05-evidence/<run>.txt` nas próximas) | Δ ≤ +1 pp vs `B0` | — (este É o `B0`) |

Achados: (1) live ORT em processo frio falhava 100% (`UnsatisfiedLinkError`,
pré-carga só na rota de arquivo) — warmup `loadOrtRuntime` no runner, sem
tocar produção; vale vacina na rota live. (2) transcript com `�` no meio de
palavras (`manh�`, `relat�o`) — pull binário confirmado (não é artefato do
`adb`); investigar se é fatiamento de codepoint UTF-8 nos parciais
intra-decode ORT ou emissão do modelo.
### 7.3 `ort-cpu-small-c2-c1` — números (209 s) e B0×C2

Mesma fixture `c1` (75 s), ORT CPU `small`, estratégia `c2`.
Eviência: `evidencias/R05/r05-ort-cpu-small-c2-c1.jsonl` (1.257 linhas) +
`..._metrics.json`.

| Métrica | `B0` (§7.2) | `C2` | Δ | SLO pesado |
|---|---|---|---|---|
| TTFT | 5.990 ms | 5.782 ms | −3% (ruído; dominado por carga) | ≤ 5,0 s — ambos WARN |
| `Δ_ui` p50 / p95 | 5 / 1.465 ms | 6 / 3.666 ms | p95 **piora** 2,5× | p95 ≤ 7,5 s — ambos PASS |
| `lag` p50 / p95 | 18,1 / 20,4 s | 11,7 / 13,9 s | **−35% / −32%** | sem deriva — ambos PASS |
| `queue` p95 | 304.064 (~19 s) | 186.880 (~11,7 s) | **−39% backlog** | hw ≤ 3 — ambos PASS (1) |
| final | 1.244 chars | 1.043 chars | **−16% (investigar)** | 0% perda — ver WER |

Leitura honesta: o esquema de janelas **funciona no essencial** (commits
fluem, lag e backlog caem ~1/3), mas há três ressalvas: (1) TTFT não mexe
(carga do modelo, não estratégia); (2) `Δ_ui` p95 piora (3,7 s vs 1,5 s —
dentro do SLO, mas contra a intuição; cadência de commit do `C2` a
caracterizar); (3) final 16% mais curto — WER pendente de export dedicado
(runner já grava `r05-evidence/<run>.txt` a partir do próximo build; sem
texto integral não há ΔWER e sem ΔWER não há veredito de qualidade).
### 7.5 Quarteto `B0`×`C1`×`C2`×`C2_700` em c2 (pausas, ORT CPU `small`, 60 s)

Método WER (documentado p/ auditoria): `refs_c2.txt` é o BLOCO (54 palavras
úteis, marcadores `[pausa N ms]` removidos); o áudio de 60 s repete o bloco
em loop — nº de voltas inferido pelo comprimento do hyp (~107–114 palavras
≈ 2×54=108 ⇒ ref×2). WER = Levenshtein em palavras minúsculas
([a-zà-úâêîôûãõç]+) contra ref×N, N ∈ {1,2,3}, tomando o N do hyp.

| Métrica | `B0` | `C1` | `C2` | `C2_700` | SLO |
|---|---|---|---|---|---|
| TTFT | 6.271 | 6.424 | 6.203 | 6.153 ms | todos WARN (~+1,2 s) |
| `Δ_ui` p95 | 2.159 | 1.832 | 1.839 | 1.833 ms | todos PASS |
| `lag` p50 / p95 / final | 17,9 / 20,6 / 7,4 | 14,4 / 21,0 / 9,6 | 14,6 / 21,2 / 10,0 | 14,1 / 21,0 / 8,0 s | slopes +7/+40/+46/+18 |
| `queue` p95 / hw | 304k / 1 | 243k / 2 | 245k / 1 | 241k / 2 | hw ≤ 3 PASS |
| final | 667 | 686 | 686 | 706 chars | cauda presente todos |
| **WER (ref×2)** | **24,07%** | **27,78%** | **27,78%** | **30,56%** | Δ vs `B0`: +3,71/+3,71/**+6,49 pp** → todos **FAIL** |

Leitura: (1) erros típicos de fronteira VAD (`vestígios`→`Veste-ângeles`,
duplicações, `ouvidos` inserido); (2) `C1`≡`C2` em tudo (timing e WER
idênticos) — a prévia não agrega nem custa neste cenário; (3) **`C2_700`
é o pior dos quatro** (+6,5 pp vs `B0`, +2,8 pp vs `C2`, mais inserções:
114 vs 110 palavras) sem nenhuma contrapartida de latência (lag igual;
`Δ_ui` igual) — **sensibilidade 700 ms rejeitada**; (4) amostra única por
célula: sinal preliminar, mas convergente com c1 (finais mais curtos nos
calibrados).
### 7.10 Par `B0`×`C2` em c3 (ruído, ORT CPU `small`, 60 s)

| Métrica | `B0` | `C2` | SLO |
|---|---|---|---|
| TTFT / `Δ_ui` p95 | 6.678 / 1.699 ms | 6.171 / 2.211 ms | WARN / PASS |
| `lag` p50 / p95 / final | 18,5 / 20,6 / 8,2 | 12,1 / 15,0 / 9,8 s | C2 melhor no corpo, pior no fim |
| `queue` p95 / hw | 296k / 1 | 213k / 1 | PASS |
| repairs (eventos) | 3 | 7 | — |
| final | 711 | 813 chars | — |
| **WER (ref×2)** | **64,10%** | **93,59%** | Δ = **+29,5 pp → FAIL** |

Leitura: no ruído a prévia especulativa (`C2`) dispara mais (7 vs 3
reparos) e o final incha (+102 chars de inserção — alucinação nos 2×
trechos de 5 s de ruído puro e/ou fronteiras SNR ~12 dB). É o pior
sinal da rodada para `C2` e o ponto que mais pede repetição com
`uncertainWindows` instrumentado. Padrão geral ORT `small`: `C2` vence
em fala contínua limpa (c1: 43,9 vs 67,2), empata/piora com pausas
(c2: 27,8 vs 24,1) e perde feio com ruído (c3: 93,6 vs 64,1).

### 7.9 Stress `v3Turbo` CPU `C2` em c1 — disjuntor adaptativo

| Métrica | Medido | SLO |
|---|---|---|
| TTFT | **133.923 ms (≈ 2,2 min)** | ≤ 5,0 s — **FAIL catastrófico** |
| publishes | 2 | — |
| final | 18 chars | cauda tecnicamente presente, conteúdo nulo |
| lag final | 132 s | — |

Leitura: o `turbo` (1,5 GB) leva minutos só para carregar; o primeiro
decode não acompanha nem a 1ª janela. Não há fila para o disjuntor
adaptativo gerenciar — o motor pesado é **inviável para live** neste
aparelho, independente de estratégia. `B0` do turbo dispensado (piso já
pior que o teto do SLO); `q5Turbo` (547 MB) fica como alternativa a
medir se o especialista quiser (carga ~3× menor).

### 7.6 Cenário c4 (parada no meio da frase, 3× Parar + 1× Cancelar)

ORT CPU `small`, `C2` (exceto última linha), áudio de 28 s (3× a frase).
`committed == display` em todas (balanço, sem perda DENTRO da região
confirmada; mapeamento fino da cauda vs ponto de parada pendente de
alinhamento `covered_audio_ms` — registrado como lacuna, não como PASS).

| Sub-caso | committed | `stop_finalize_ms` | SLO ≤ 3,0 s |
|---|---|---|---|
| stop1 (1,5 s) | 28 chars (`…patrulha.` — corte mid-word no instante) | 3.577 | WARN (+0,6 s, n=1) |
| stop2 (4,5 s) | 0 chars (nada confirmado ainda) | 59 | PASS (tempo) |
| stop3 (7,5 s) | 127 chars (`…som alto.`) | 2.415 | PASS |
| early-cancel (1,5 s pós-Ouvindo) | 28 chars | 3.573 | idem stop1 |
| CPP base `C2` stop2 (4,5 s) | 72 chars | **9.045** | **FAIL** preliminar |

Ressalvas: (1) o `early` chama o mesmo `stopLiveMicTranscription` do Parar —
**não é o caminho Cancelar verdadeiro** (sem `CANCEL_DROP`); o Cancelar
real exige o botão/caminho de cancelamento, pendente. (2) CPP 9,0 s é uma
amostra; hipótese: teardown do decode CPP monolítico vs ORT fatiado.
(3) `isBalanced()==true` em todas (0 `perdidas`); churn não aplicável
(final curto demais p/ métrica).

### 7.7 Frente C — UI E2E (`uie2e-c2`, ORT `small`, `C2`, aparelho real)

Todos os 5 pontos verificados in-process (mesmo processo, sem mock),
`rec` em logcat `R05MATRIX` + JSONL `c3-r05-uie2e-c2` (378 linhas):

| Ponto R04 | Resultado | Evidência |
|---|---|---|
| Contraste confirmado × revisável | **PASS** | `fg=[88b8f7ff]` + itálico na cauda; nenhum `ffb8f7ff` em span |
| Zero reescrita de `COMMITTED` | **PASS c/ ressalva** | prefixo estável 5 s (`16->16`); sem crescimento observado na janela — estabilidade provada, monotonicidade não |
| Scroll manual preservado | **PASS c/ ressalva** | `scrollY 0->0` após 6 s de fala; conteúdo curto (não-rolável) — veredito parcial, repetir com texto longo |
| Cópia limpa | **PASS** | clipboard `159/159` chars == tela trimada, texto puro |
| Terminal limpo pós-Parar | **PASS** | `spans_finais=0`, `terminal_ok=true` |

Status da célula: `Ao vivo 22,0s — parcial: trechos=3 falhas=0`,
`stop_finalize_ms = 4.583` (job de 17,6 s pós-Ouvindo; dentro do
orçamento do ensaio).

### 7.4 Quarteto `B0`×`C1`×`C2`×`C2_700` em c1 (ORT CPU `small`, 75 s)

| Métrica | `B0` | `C1` | `C2` | `C2_700` | SLO pesado |
|---|---|---|---|---|---|
| TTFT | 5.990 | 6.133 | 5.782 | 6.165 ms | ≤ 5,0 s — todos WARN (~+1 s) |
| `Δ_ui` p95 | 1.465 | 1.784 | 3.666 | 2.703 ms | ≤ 7,5 s — todos PASS |
| `lag` p50 / p95 | 18,1 / 20,4 | 11,3 / 13,8 | 11,7 / 13,9 | 10,8 / 15,1 s | sem deriva — ver slope |
| `queue` p95 | 304k (~19 s) | 183k (~11 s) | 187k (~12 s) | 203k (~13 s) | hw=1 — todos PASS |
| slope | −38 | +30 | +13 | −14 ms/s | ~0 — `C1` cresce; observar |
| final | 1.244 | 1.170 | 1.043 | 1.060 chars | textos integrais em `r05-txt/` |
| **WER (ref×2)** | **67,22%** | **56,11%** | **43,89%** | **46,67%** | Δ vs `B0`: −11,1 / **−23,3** / −20,6 pp → `C2` melhor; todos PASS (> +2 pp não ocorre) |

Leitura: o salto grande é `B0`→VAD calibrado (`C1`: lag −38%, backlog
−40%); `C2`/`C2_700` empatam com `C1` no lag e ficam piores no `Δ_ui` p95
(1,8 s → 2,7–3,7 s). Nos finais, `C1` < `B0` em chars mas **melhor em WER
(−11,1 pp)** — menos alucinação/repetição (`colinha libra-o-traseira
libra-o-traseira`, `V-ângulos V-ântulos` no `B0`); ver amostra no txt.
Erros sistemáticos do modelo (não da estratégia): `rádio`→`RANDEU`,
`trânsito`→`TR Ancêntimo`, `Libra` enxertado — `small` ORT int8 sofre
nesta voz TTS; CPP `base`/`turbo` dirão se é do modelo (próximo lote).
Interação estratégia×cenário: em c1, `C2` (43,9%) > `C1` (56,1%) > `B0`
(67,2%) — a prévia revisável REDUZ alucinação/repetição em fala contínua;
em c2, `C1`≡`C2` (27,8%) > `B0` (24,1%) — VAD calibrado fragmenta as
pausas curtas. Amostra única por célula: direções convergentes, valores
com ruído de corte (timing wall-clock muda as fronteiras).

### 7.8 Quarteto `B0`×`C1`×`C2`×`C2_700` em c1 (CPP CPU `base`, 75 s, beam=1)

Condição de medida: `beam=1/bestOf=1` (lab; produto default é 5/5 — ou
seja, estes números são o MELHOR caso para o CPP; o produto seria pior).

| Métrica | `B0` | `C1` | `C2` | `C2_700` | SLO pesado |
|---|---|---|---|---|---|
| TTFT | 9,4 | 9,4 | 9,1 | 9,5 s | ≤ 5,0 s — todos **FAIL** |
| `Δ_ui` p95 | 31,5 | 26,9 | 16,7 | 19,2 s | ≤ 7,5 s — todos **FAIL** |
| `lag` p50 / final | 28 / 55 | 64 / 113 | 31 / 65 | 45 / 76 s | deriva +400–600 ms/s |
| `queue` p95 / hw | 349k / 2 | 518k / 7 | 377k / 4 | 557k / 6 | hw ≤ 3 — `C1`/`C2`/`C2_700` **FAIL** |
| `stop_finalize_ms` | 43.126 | 101.329 | 52.670 | 63.182 | ≤ 6,0 s — todos **FAIL** |
| final | 1.270 | 1.197 | 1.170 | 1.085 chars | cauda presente (dreno total) |
| **WER (ref×2)** | **76,11%** | **69,44%** | **59,44%** | **56,67%** | ordenação `C2_700`>`C2`>`C1`>`B0` |

Veredito: **`Whisper.cpp × CPU base` REPROVADO para live no PJA110** —
fila crescendo continuamente (slope +400–600 ms/s) e `stop_finalize`
43–101 s configuram exatamente os critérios de rejeição do Plano Mestre
§2. Janelas individuais: 7,5–10 s de áudio em 7–13,6 s de parede
(RTF ≈ 1,0–1,7×; janelas sobrepostas acumulam). Dentro do FAIL, a
ordenação de qualidade repete a do ORT (`C2`/`C2_700` < `C1` < `B0`).
Implicação p/ R06: `audio_ctx` proporcional (reuso de contexto) ataca
exatamente este custo — o número sustenta a hipótese da Fase 3 para o
`Whisper.cpp` (decisão final com o `turbo`, em voo).

---

## 6. Runner e próximos passos (R05b em curso)

- Runner proposto (sem produção, sem WAV no git): novo teste de instrumentação no flavor `whisperlab` que (a) seta prefs (`whisper_engine_cpp`, `ort_hardware`), (b) ativa `WhisperLabDrive` (runId/logFile/strategy/PCM em `files/art-lab/pcm/`), (c) lança `WhisperActivity` via `ActivityScenario` com `labModelLabel`, (d) injeta `FilePcmSource(speed=1.0)` ou via seam, (e) clica Parar/Cancelar por status, (f) exporta JSONL + fulltext para `evidencias/R05/` e roda `analyze_live_metrics.py --ref`.
- Priorização do prompt mantida: 1 rápido + 1 pesado por Motor×Hardware disponível + stress `v3Turbo` CPU `C2` c1.
- **Nada nesta matriz autoriza download de modelos, `connectedDebugAndroidTest` contra o launcher, `adb uninstall`, commit/push ou alteração nativa.**

---

### 7.11 Frente D — estabilidade térmica (`therm-c2-ort-small`, ORT `small`, `C2`)

Corrida contínua 225 s (c1×3 concatenado, `c5_225s.pcm`), 3.485 eventos,
448 publishes, final 3.107 chars. Bateria 100%; temp 35,3 → 36,0 °C
(+0,7 °C — sem throttling).

| Métrica | corrida | 1º min | último min |
|---|---|---|---|
| `Δ_ui` p50 / p95 | 6 / 3.835 ms | 6 / 4.913 ms | 4 / 3.703 ms |
| `lag` p50 / slope | 12,3 s / +3 ms/s | — | — |
| `queue` p95 / hw | 207.680 / 1 | qmax 190k | qmax 211k |

**PASS** — sem deriva monotônica, sem queda de cadência, hw=1 do início
ao fim. O lag de ~12 s é o patamar da estratégia (igual ao c1 avulso),
não degradação térmica.
