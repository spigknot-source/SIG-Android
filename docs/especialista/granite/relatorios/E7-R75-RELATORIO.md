# Granite Lab — E7 R75: diligência PC de P3 (prepack externo `acc4`/`acc0`) + preparo da bateria `dev` 82 clipes (zero ADB)

**26/11/2026 · F10 · tentativa `E7-R75-20261126` · status: concluída para revisão.**
Ordem: [PROMPT-GRANITE-E7-R75-20261126.md](../prompts/PROMPT-GRANITE-E7-R75-20261126.md) ·
Base: [parecer R74](../pareceres/PARECER-E7-R74-20261126.md) · [plano E7 §3 e §4.1](../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L49-L63).
**Só PC, zero ADB, sem build Android, sem instalação.** Preserve R43–R74, controle `e6r23/12`, F01, Whisper e SIG de produção. Todos os `.md`/`.json`/`.csv` em UTF-8. Brutos: `D:/Projetos/granite-lab/build/E7-R75-resultados-20261126/`.

## 1. Decisão

| Pergunta da rodada | Resposta | Base |
|---|---|---|
| `session.save_external_prepacked_constant_initializers` gera prepack no host? | **não** — flag aceita mas ignorada (`Warning: SavePrePacked... not being saved`), 0 arquivo em micros e full, paridade total com default | §2 + logs |
| `session.disable_prepacking=1` acelera `open` sem perder kernel? | **não** — open sem ganho; `run` acc4 volta ao nível acc0 (perde kernel rápido) | §2 |
| Chaves P3 existem no ARM64 pinado 1.29.0? | **sim** — headers + strings da `.so` confirmam; tempos x86 **não** transferíveis | §3 |
| Corpus `dev` 82 pronto para R76? | **sim** — 82/82 SHA, 1139,54 s, refs presentes, sem baseline (rodar 2 braços) | §4 |
| Runner P1 suporta lote 82 sem rebuild? | **sim** — plano com 82 tasks, troca custodiada, roteiro e janela selados | §5 |
| Classificação P3 | **NO-GO para campo** — não resolve os ~7 s de `llm.open`; manter P1+acc4 e levar `dev82`→F01 | §6 |

**Veredito: P3 (abertura sem prepack repetido) recebe NO-GO técnico para campo.**
`save_external` não produz nenhum byte reutilizável no fluxo atual do Lab (só faria sentido com `model-saving`, fora do contrato do bench); `disable_prepacking` corta ~2,3 s no `open` full (14,37→12,04 s) ao custo de destruir o ganho de −49,7% do `acc4` no `run`. Nada promovido; E8/E9 fora.

## 2. Frente A — P3 no host (ORT 1.25.1 x86, `CPUExecutionProvider`, `BASIC_OPT`, `VERBOSE`)

Método inexistente no binding Python (`AttributeError: InferenceSession has no attribute save_external_prepacked_constant_initializers`, prova em log); como config, `session.save_external...=1` é aceita (`get_session_config_entry=1`) mas o ORT avisa e ignora:

> `[W:onnxruntime:...session_state.cc:1395 ...GetSaveModeForPrepacks] SavePrePackedConstantInitializers is set to true but the model is not being saved. Ignoring the flag.`

MLAS no host cai em unpacked para `MatMulNBits/MLFloat16` (`matmul_nbits.cc:1146 Falling back to using unpacked compute mode ... MLAS doesn't have an optimized quantized kernel`), mas `acc4` ainda é mais rápido que `acc0` no default — e `disable` apaga exatamente essa diferença (SHA vira `acc0`).

### 2.1 Micros R70 (`q_proj`/`down_proj`, `acc0`/`acc4`, M89 foco + M130 confirmação)

Medidas: `open` + `1º run` + `run` estável (mediana de 5) + paridade SHA-256 bit a bit. Fonte: [E7-R75-P3-HOST.csv](../evidencias/E7-R75/E7-R75-P3-HOST.csv).

| Micro | Acc | M | default `open` / `1º run` / `med5` / sha12 | `save_external` (Δ vs default) | `disable_prepacking` (Δ vs default) |
|---|---|---|---|---|---|
| q_proj | acc0 | M89 | 91,1 / 21,44 / 21,44 / `ad9b3b301405` | 42,7 / 18,68 / 16,65 / igual (flag ignorada, 0 arquivo) | 52,5 / 16,52 / 16,52 / igual |
| q_proj | acc4 | M89 | 46,5 / 6,70 / 6,31 / `b787d6a44d4a` | 41,1 / 5,64 / 6,11 / **igual** (0 arquivo) | 38,9 / 17,65 / 16,75 / **vira acc0** (`ad9b…`, +11,0 ms no run) |
| down_proj | acc0 | M89 | 41,7 / 29,63 / 32,09 / `532430200a1b` | 44,4 / 29,05 / 29,05 / igual (0 arquivo) | 50,3 / 32,90 / 31,15 / igual |
| down_proj | acc4 | M89 | 60,8 / 12,18 / 12,32 / `8d9561678df5` | 50,3 / 11,69 / 12,41 / **igual** (0 arquivo) | 46,6 / 25,68 / 28,85 / **vira acc0** (`5324…`, +16,5 ms) |
| q_proj | acc0 | M130 | 38,3 / 17,76 / 17,76 / `07e9370d1f83` | 41,9 / 18,98 / 18,98 / igual | 48,4 / 76,62¹ / 20,43 / igual |
| q_proj | acc4 | M130 | 45,9 / 9,74 / 10,19 / `615fcc765db4` | 49,2 / 8,54 / 8,96 / **igual** | 44,5 / 19,49 / 18,10 / **vira acc0** (`07e9…`, +7,9 ms) |
| down_proj | acc0 | M130 | 40,4 / 23,93 / 25,23 / `f820dcbf56a5` | 48,0 / 32,36 / 31,70 / igual | 45,3 / 31,40 / 30,14 / igual |
| down_proj | acc4 | M130 | 56,1 / 19,31 / 19,34 / `d451e7acdafb` | 52,2 / 16,19 / 16,31 / **igual** | 53,1 / 30,40 / 36,88 / **vira acc0** (`f820…`, +17,5 ms) |

¹ `first` isolado 76,6 ms (ruído de 1ª execução; mediana 20,4 ms confirma paridade).

Leitura: `open` de micros (40–90 ms) é ruído de processo — nenhum modo acelera `open` de forma sistemática. `save_external` nunca gera arquivo e nunca muda SHA/tempo além do ruído. `disable` preserva `open` mas cobra o `run`: todo `acc4` passa a responder com o SHA exato do `acc0` correspondente (prova de perda do kernel rápido, não de “mesmo kernel sem prepack”).

### 2.2 Grafo completo `editor-int8b-blk128-acc4.onnx` (`68669a57…` + cópia local do `.data` `9e7102e3…`, original intacto)

| Modo | `open` (ms) | Arquivos novos | Leitura |
|---|---|---|---|
| default | 14.365,7 | 0 | referência host 1.25.1 (R73: 14,19 s, consistente) |
| `save_external=1` | 13.135,2 | **0** | mesmo Warning de modelo-não-salvo; sem ganho real; tamanho em disco do prepack = **0 B** vs `.data` 1,66 GB |
| `disable_prepacking=1` | 12.035,2 | 0 | −2,3 s no `open`, mas micros provam que o `run` perde o kernel `acc4` (vira `acc0`) |

Sem inferência pesada no full (só `open` + contrato de I/O, como na R73). Conclusão direta do prompt: o ORT host **aceita** a chave mas **não gera** peso pré-empacotado para `MatMulNBits` neste fluxo; o efeito em `open`+`1º run` é nulo (`save_external`) ou trocado por regressão no `run` (`disable`).

## 3. Verificação estática ARM64 pinado (transferibilidade, sem extrapolar tempos)

| Artefato | Valor |
|---|---|
| AAR `onnxruntime-android-qnn-1.29.0` | `cc4cfd72a47703aee65d8e6ce7448fa7488e3fff6556f9d6d354ec1687347cfd` (9.419.194 B) |
| `libonnxruntime.so` ARM64 | `f1caf5448b86fb5ab6584f26c219786dc3c807d20b2bc02667782c2dd3c7a32c` (23.990.744 B) |
| Headers (`onnxruntime_session_options_config_keys.h`, 718 linhas) | `kOrtSessionOptionsConfigDisablePrepacking = "session.disable_prepacking"` (l.21) e `kOrtSessionOptionsSavePrePackedConstantInitializers = "session.save_external_prepacked_constant_initializers"` (ll.375–376, uso `add_session_config_entry(..., "1")`) |
| Strings na `.so` ARM64 | `session.disable_prepacking` 1×, `session.save_external_prepacked_constant_initializers` 1×, `CreateSessionWithPrepackedWeightsContainer` 0× (**vedado**, segue proibido) |
| Host DLL 1.25.1 | mesmas chaves 1/1 (prova de que o teste do host exercita chaves reais, não typos) |

**Julgamento:** o teste do host é transferível **só** quanto à existência das chaves no 1.29.0 ARM64. Tempos x86 (micros em ms, full em ~12–14 s) **não** preveem ARM64; o veredito de campo sobre `open`/`run` continua exigindo medição no OnePlus 15 — que, diante do NO-GO, não se justifica para P3.

## 4. Frente B — bateria `dev` 82 clipes (pronta para R76, sem ADB nesta rodada)

### 4.1 Inventário congelado (fonte: [E7-R75-DEV82-INVENTARIO.csv](../evidencias/E7-R75/E7-R75-DEV82-INVENTARIO.csv))

- Manifesto: `corpus/fleurs/corpus-manifest.jsonl` 82/82 `desenvolvimento_calibracao`; `F01-corpus-manifest.json` `entries` 284 (82 dev + 202 confirmação).
- WAVs no PC: 82/82 presentes em `D:/Projetos/granite-lab/corpus/fleurs/` (dir tem 285 WAVs = 82 dev + 202 confirmação + 1 extra).
- Duração: **1139,54 s / 18,99 min** (idêntica no manifesto e no header WAV); formato PCM16 16 kHz mono.
- Integridade: **SHA-256 82/82 OK** (recompute integral, não amostral).
- Referências: 82/82 não-vazias no jsonl + JSON. `F01-REFERENCIA-v2.csv` e `F01-REFERENCIA-ADJUDICADA-v1.csv` têm 203 linhas (header + 202) e cobrem **só a confirmação** (`F01-xxx_ptbr-test`) — **não** servem ao dev; referência dev = jsonl + `F01-corpus-manifest.json`.
- Baseline congelado H1/`P1+acc0` no dev? **Não existe.** Varredura de `evidencias/E7-*` + `build/E7-*`: só piloto 1×WAV 40 s (`2da798ea…`); nenhum `.jsonl` com ≥50 linhas de transcrições dev. **R76 roda os dois braços.**

### 4.2 Comando exato de avaliação (`ferramentas/F01-evaltool-20261109.py`, `norm-v1`, bootstrap pareado 10.000, semente `20261107`)

```bash
python .../F01-evaltool-20261109.py score-set --set dev82_control.json --out dev82_control_scored.json
python .../F01-evaltool-20261109.py score-set --set dev82_candidate.json --out dev82_candidate_scored.json
python .../F01-evaltool-20261109.py bootstrap --set dev82_paired.json --metric wer --reps 10000 --seed 20261107 --out dev82_bootstrap_wer.json
python .../F01-evaltool-20261109.py bootstrap --set dev82_paired.json --metric cer --reps 10000 --seed 20261107 --out dev82_bootstrap_cer.json
```

`dev82_paired.json = {"clips":[...82 controle...],"candidate_clips":[...82...]}` com `clip_id` idênticos e ordem pareada; `clip = {clip_id, ref, hyp[, speaker_id, family, stratum]}`; `norm-v1` é o default (`--n2` desligado).

## 5. Runner P1 e janela R76 (auditoria sem build/adb/instalação)

Arquivo: `lab-isolado/app/.../GraniteE6R1Bench.kt` (1105 linhas), sem divergência material vs `D:/Projetos/granite-lab/app/...` (`aplicarRota`, `registrar`, `memoria`, `tasks` idênticos).

- Lote 82: `run()` lê `e6r1-bench-plan.json` e itera `tasks`; cada `type:"job"` = 1 WAV (`executarCelula`: `load` 1× + `runs` transcrições + `release`). Suporta 82 em sequência, mas **exige plano com 82 tasks** `job` rota P1; sem splitter interno.
- Rota P1: `GraniteNarLlmSettings.select(activity, route.optString("llm_variant","int8b-blk128"))` + `CHAVE_CAuda_T200_PRIMEIRO="tail_first_acoustic"` (leitura estrita, default `false`=H1). P1 = `llm_variant:int8b-blk128` + `tail_first_acoustic:true` (+ `editor_cpu_arena`/`intraOp=6`, `PRESERVE`, QNN/HTP por plano R74).
- Troca sem rebuild: `Variante.onnx/data = granite-4.1-nar-llm-<id>.onnx[.data]`; `criarSessao` abre `File(dir,variante.onnx)`; `llmPara` fecha anterior (“troca de variante”). R74 prova: `force-stop` + `push` só do `.onnx` + `sha256sum`/`stat`; `acc4 68669a57…` 2.227.877 B vs `acc0 6bbefb7b…` 2.221.414 B; `.data 9e7102e3…` nunca tocado; APK `f6f3d4b8…` reconferido.
- Gravação por clipe: `registrar()` append em `e6r1-bench-receipts.jsonl` + `e6r1-bench-log.txt`; recibo com `cold/warm:{total_ms,first_text_ms,stages_ms(text.raw/normalized/sha256/chars,chunks[]),sessions/session_config,mem_after_c,thermal_after_c}`; SHA do WAV verificado; `progresso` + `env`.
- Fatiamento + gates: sem loteador automático; prática R74 = lotes 15–20 clipes/plano-nonce, checar `memoria()` (`VmHWM` de `/proc/self/status`) e `temperaturaMaxima()` por recibo; triagem `VmHWM ≤ 2.935.808 KiB` (R74 máx 2.750.340, folga ~180 MiB; teto 3.145.728); térmica: R74 bloqueou a 36,5 °C (`bloqueado_termico`), cooldown tela apagada ~10 min → 32,8 °C; operar ≤36 °C com pausa entre lotes.

Estimativa R76 (a partir de 1139,5 s de áudio e taxas R74 40 s quente: `llm.run` acc0 ~13,94 s vs acc4 ~7,00 s; total ~33,16 s vs ~28,04 s):

- Piso linear por áudio: acc0 ~945 s (15,7 min) vs acc4 ~799 s (13,3 min), 1 passe, Δ≈146 s. Com `open` fixo dominante em clipe médio 13,9 s: ~15,2 s/clipe acc0 → ~1249 s (20,8 min) vs ~14,4 s/clipe acc4 → ~1181 s (19,7 min).
- Faixa R76 realista (+30–50% load/release/verify, troca ~min, checks, 1–2 cooldowns 10 min): acc0 ~27–31 min, acc4 ~25–29 min. **Ida+volta `P1+acc0 × P1+acc4` = 60–80 min** (`runs=1`); com `runs=2` (cold+warm) dobra: **100–120 min + cooldowns**.
- Lotes: **5×16–17 (ou 4×20–21) clipes/plano**, 1 WAV/task `runs=1`, gate após cada lote; sem baseline reutilizável — rodar os dois braços.

## 6. Artefatos e selo

- [E7-R75-P3-HOST.csv](../evidencias/E7-R75/E7-R75-P3-HOST.csv) (24 micros×3 modos + full 3 modos) · [E7-R75-DEV82-INVENTARIO.csv](../evidencias/E7-R75/E7-R75-DEV82-INVENTARIO.csv) (82 clipes SHA OK) · [logs](../evidencias/E7-R75/logs/E7-R75-LOGS.md) (VERBOSE + saídas reais, UTF-8) · [report.json](../evidencias/E7-R75/E7-R75-report.json) (schema v3 + validação positivo/negativo) · [manifesto](../evidencias/E7-R75/E7-R75-SHA256.txt) (report na 1ª linha, Markdown coberto).
- Brutos e scripts: `D:/Projetos/granite-lab/build/E7-R75-resultados-20261126/` (`run_p3_micros.py`, `run_p3_full.py`, `run_p3_static.py`, `gen_evid.py`, `full/` com cópia local do `.data`, `logs/`).
- Não chamado `adb`, sem compilação/instalação de APK, sem abrir E8/E9.

## 7. Próximo passo

**R76 (campo, com aprovação + janela exclusiva no OnePlus 15):** bateria `dev` 82 `P1+acc0 × P1+acc4` no APK `f6f3d4b8…` com troca custodiada do `.onnx` (`68669a57…` vs `6bbefb7b…`), `.data` `9e7102e3…` intacto, 5 lotes 16–17 `runs=1`, gates `VmHWM` e térmica, janela 60–80 min; depois F01 202 pares (IC95 ≤+0,5 pp) antes de qualquer promoção. **P3 encerrada NO-GO; P5 segue dispensada enquanto P2 viver; E8/E9 fora.**
