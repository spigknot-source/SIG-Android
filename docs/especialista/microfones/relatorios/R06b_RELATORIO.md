# R06b — Relatório (`audio_ctx` proporcional à janela no `Whisper.cpp` ao vivo)

**Data:** 2026-11-24 · **Dispositivo:** PJA110 (`1164a04` USB, SM8550, Android 13) · **Flavor:** `whisperlab` (`-PwhisperLab=true`)
**Benchmark:** `docs/especialista/microfones/benchmarks/R06b_AUDIO_CTX_WHISPER_CPP.md`
**Evidências:** `docs/especialista/microfones/evidencias/R06b/` (índice: `INDEX.md`, 119 arquivos)
**Autorização:** R06a APROVADA; R06b explicitamente autorizada (habilitar `sig_audio_ctx_de_janela` no
live do `Whisper.cpp` e validar o ganho real no PJA110).

---

## 0. Resumo executivo

| Frente | Estado | Resultado |
|---|---|---|
| 1 — Auditoria da capacidade nativa | **fechada** | **Caminho A**: a `libsig_whisper.so` instalada (lab **e** pacote nativo v15 do produto, ambas SHA-256 `e937ed6b…`) exporta `transcribeOwnedReq` e `attemptRequestApiVersion` (=2) e já aplica `sig_audio_ctx_de_janela` com log `lab_audio_ctx_janela=`. **Zero C++ alterado.** |
| 2 — Integração no live + testes | **fechada** | **9 arquivos** (2 novos) — ver §2.1; **17 testes JVM novos** (1.817 no total, 0 falhas); **6 gates com exit 0** (o 7º, `verify-native-dependencies`, é inaplicável no Caminho A). Fallback para lib sem a entrada aditiva sem perda funcional; caminho de arquivo/lote e passe de reparo intocados. |
| 3 — Validação comparativa no PJA110 | **fechada** | **10 corridas** (A/B no MESMO binário): decode por janela **7.753 → 2.347 ms** (3,3×), RTF p50 **0,81 → 0,24**, fila `hw` **4 → 1**, `lag` slope **+406 → +71 ms/s**, `stop_finalize` **48,7 s → 0,58 s**. Térmico PASS. **Veredito: WARN** — TTFT não melhora (cold-start) e a redução de contexto causa **loops de repetição em 2–4 janelas/11** (§5). |

**`Whisper.cpp × CPU base` em live: ainda NÃO aprovado** — a alavanca está provada e é grande,
mas faltam TTFT e um piso/cauda de contexto para não degenerar (§6 e §7).

---

## 1. Frente 1 — auditoria da capacidade nativa

### 1.1 Formato do pedido que ativa `WinMode::WINDOW`

`AttemptRequest.toWire()` (`AttemptRequest.kt:104-136`) emite, nesta ordem:
`v=1;token=…;owner=…;gen=…;job=…;attempt=…;ctx=default;win=window;win_samples=<n>;submit=…;serial=…;k=…;cap=off`.
O parser nativo (`sig_attempt_request.h:291-296`) aceita `win=window` e exige `win_samples > 0`
(`:158-161`). No compute (`whisper_jni.cpp:2455-2483`):

```cpp
const bool pede_janela = tem_req ? (req.win == sig_req::WinMode::WINDOW) : (tem_att && att.window > 0);
const long long win = pede_janela ? (long long) samples.size() : -1;
if (pede_janela && win > 0) {
    const int ac_janela = sig_audio_ctx_de_janela(win, modelo_ac);
    if (ac_janela > 0) { params.audio_ctx = ac_janela; ... "lab_audio_ctx_janela=%d amostras=%lld posicoes=%lld modelo=%d" }
    else { ... "lab_audio_ctx_recusado ..." }   // RECUSA: janela maior que o modelo
}
```

`sig_audio_ctx.h`: `posicoes = ceil(n/320)`; `ctx = posicoes + ceil(posicoes/8)` (margem 12,5 %);
`ctx > ctx_do_modelo ⇒ 0` (recusa explícita, default preservado).

### 1.2 Verificação na lib REALMENTE em uso (e na do produto)

| artefato | path | bytes | SHA-256 | símbolos |
|---|---|---:|---|---|
| lab | `files/whisperlab-libs/libsig_whisper.so` | 64.570.368 | `e937ed6b0737cd5c2ca123a19817e21b74846f43517c25f035de94af4f9e0723` | `transcribeOwnedReq` ✔, `attemptRequestApiVersion` ✔ |
| produto v15 | `no_backup/native_dependencies/15-arm64-v8a/lib/libsig_whisper.so` | 64.570.368 | **idêntico** | idem |

`llvm-nm -D` (NDK 27.2.12479018) devolveu
`T Java_br_gov_sp_pcsp_launcher_WhisperNative_transcribeOwnedReq` e
`T Java_br_gov_sp_pcsp_launcher_WhisperNative_attemptRequestApiVersion`.
O `cell_header` de **todas** as células R06b registrou `producer_id = e937ed6b0737cd5c…` —
ou seja, a lib que rodou é a auditada. Strings de diagnóstico presentes no binário:
`lab_audio_ctx_janela` (1), `lab_audio_ctx_recusado` (2), `win_samples` (4), `janela_pcm_real` (1).

### 1.3 Caminho escolhido

> **Caminho A — APK-only.** `transcribeOwnedReq` + `WinMode::WINDOW` presentes e funcionais na lib
> instalada e na de produção; nenhum bug observado. **Nenhum arquivo `.cpp`/`.hpp`/`CMakeLists`
> foi tocado**, nenhum build nativo, nenhum ZIP regenerado, `verify-native-dependencies` não
> aplicável, **nada publicado no R2 e nada assinado/promovido**.

---

## 2. Frente 2 — integração (APK-only)

### 2.1 Arquivos alterados

Produção (todos aditivos):

| arquivo | natureza | mudança |
|---|---|---|
| `app/src/main/java/br/gov/sp/pcsp/launcher/LiveAudioCtxWindow.kt` | **NOVO** | seam PURO da rodada: `amostrasDaJanela(bytes)` = bytes/2; `amostrasParaPedido(bytes, janelaLigada)`; `pedido(base, amostras)` (liga `WinMode.WINDOW` só quando o pedido base não decidiu contexto/janela); espelho de `sig_audio_ctx_de_janela` (`posicoes`, `ctxDeJanela`, com a RECUSA acima do modelo); `semJanela`/`somenteJanela` para o fallback. |
| `…/WhisperSessionController.kt` | M | `transcribeAndStatus(..., audioCtxWindowSamples: Long = 0L)`; pedido passa por `LiveAudioCtxWindow.pedido(...)`; no `UnsatisfiedLinkError` de `transcribeOwnedReq` o teste de equivalência é feito **no pedido sem a janela** ⇒ janela = otimização, cai em `transcribeOwned` **sem falhar**; contexto LITERAL do lab continua recusado (`UNSUPPORTED`). |
| `…/WhisperActivity.kt` | M | `transcribeLivePreviewCpp` (prévia 2–8 s) e `transcribeLiveChunk` (definitivo 2–11 s) passam `audioCtxWindowSamples = LiveAudioCtxWindow.amostrasParaPedido(pcm.size, !WhisperLabSeams.audioCtxWindowOff())`. **Arquivo/lote e o passe de reparo permanecem no default** (reparo `win=default`, `motivo=default` — visível no log). |
| `app/src/main/loader-prod/…/WhisperLabSeams.kt` | M | `audioCtxWindowOff() = false` (produção nunca desliga a janela). |
| `app/src/whisperlab/…/WhisperLabSeams.kt` | M | `audioCtxWindowOff()` = flag do Drive (braço de controle do lab). |
| `app/src/whisperlab/…/WhisperLabDrive.kt` | M | `audioCtxWindowOff` (zerada no `reset()` entre células). |
| `app/src/androidTest/…/R05LiveMatrixTest.kt` | M (já era untracked) | args `-e prefix` (runId próprio da rodada) e `-e audioctx window\|default`; células novas `cpp-cpu-base-c2-c3` e `therm-c2-cpp-base`; `audio_ctx_arm` no resultado. |
| `MODULE-MAP.md` | M | 1 linha para `LiveAudioCtxWindow.kt`. |

Testes e documentação:

| arquivo | natureza |
|---|---|
| `app/src/test/…/R06bAudioCtxLiveTest.kt` | **NOVO** — 17 testes (§3) |
| `docs/especialista/microfones/benchmarks/R06b_AUDIO_CTX_WHISPER_CPP.md` | **NOVO** |
| `docs/especialista/microfones/relatorios/R06b_RELATORIO.md` | **NOVO** (este) |
| `docs/especialista/microfones/evidencias/R06b/…` | **NOVO** — 119 arquivos (`INDEX.md`) |

**Nada foi commitado nem enviado ao remoto** (§8).

### 2.2 Decisões de escopo (explícitas)

1. **Prévia e definitivo** ganham a janela; **reparo** e **arquivo/lote** não. Motivo: o reparo
   altera texto já publicado e a R05 não o media com janela — mantê-lo no default preserva a
   comparabilidade e reduz a superfície da rodada.
2. **Pedido explícito do lab vence**: se o ensaio pedir contexto LITERAL ou uma janela específica,
   o seam não sobrescreve (`pedido()` devolve a MESMA instância).
3. **Recusa acima do modelo**: o nativo continua sendo a autoridade (`lab_audio_ctx_recusado`,
   default preservado); o espelho em Kotlin existe para teste e documentação, com o MESMO resultado
   (30 s ⇒ 1.688 > 1.500 ⇒ 0; 420.000 amostras ⇒ 1.478 ⇒ aceito). **Zero recusas** nas 10 corridas.
4. **Braço de controle** só existe no flavor `whisperlab`; no APK normal `audioCtxWindowOff()` é
   constante `false` (o caminho de desligar a otimização não existe em produção).

---

## 3. Testes JVM — `R06bAudioCtxLiveTest` (17 testes, 0 falhas)

Cobre exatamente o que o prompt pediu, mais o que a rodada descobriu:

| # | teste | prova |
|---|---|---|
| 1 | amostras da janela = bytes/2 (2 s, 8 s, 9 s, 11 s; inválidos ⇒ 0) | conversão PCM16 |
| 2 | prévia 2–8 s pede `WINDOW` com as amostras medidas | sítio da prévia |
| 3 | definitivo 2–11 s pede `WINDOW` com as amostras medidas | sítio do definitivo |
| 4 | pedido explícito do lab nunca é sobrescrito (mesma instância) | precedência |
| 5 | caminho de arquivo não pede janela (`win=default`, sem `win_samples`) | retrocompat. do lote |
| 6 | espelho do nativo (113 / 507 / 619 posições; `ceil`) | fórmula |
| 7 | recusa acima do modelo (30 s ⇒ 0; 420.000 ⇒ 1.478) | recusa explícita |
| 8 | `semJanela`/`somenteJanela` (janela = otimização; literal ≠ otimização) | classificação |
| 9 | fio da prévia/definitivo leva `;win=window;win_samples=<n>;` e `validate()==null` | formato do fio |
| 10 | controller envia `win_samples=48000` e `144000` nas DUAS chamadas ao vivo | integração real (fake gateway) |
| 11 | transcrição de arquivo continua `win=default`/`ctx=default` | não-regressão |
| 12 | **lib sem `transcribeOwnedReq` cai no default SEM falhar** (texto entregue, `transcribeOwned` 1×, sem `UNSUPPORTED`) | fallback obrigatório |
| 13 | lib sem a entrada aditiva **ainda RECUSA** contexto literal | contrato R27 preservado |
| 14 | janela do lab tem precedência sobre a medição | precedência (integração) |
| 15 | os dois sítios ao vivo do `WhisperActivity` passam a janela e o reparo NÃO | contrato de fonte |
| 16 | braço de controle desliga a janela; produção nunca desliga | seam A/B |
| 17 | sanidade do executor (sem travar) | higiene |

Contagem global da suíte: **1.817 testes, 0 falhas, 3 skipped** (`gates-test.log`).

---

## 4. Gates locais (exit codes)

| # | comando | exit | log |
|---|---|---:|---|
| 1 | `.\gradlew.bat :app:testDebugUnitTest` | **0** | `evidencias/R06b/gates-test.log` |
| 2 | `.\gradlew.bat "-Dorg.gradle.jvmargs=-Xmx3g -XX:MaxMetaspaceSize=768m" :app:lintDebug` | **0** | `gates-lint.log` |
| 3 | `.\gradlew.bat :app:assembleDebug` | **0** | `gates-assemble.log` |
| 4 | `.\gradlew.bat -PwhisperLab=true :app:assembleDebug :app:assembleWhisperlabDebugAndroidTest` | **0** | `gates-assemble-lab.log` |
| 5 | `& .\scripts\tests\validate-agent-harness.tests.ps1 -Quiet` | **0** (silencioso) | `gates-harness.log` (0 B) |
| 6 | `& .\scripts\check-module-map.ps1 -Quiet` | **0** (silencioso) | `gates-modmap.log` (0 B) |
| 7 | *(Caminho B)* `verify-native-dependencies.ps1` | **não aplicável** | Caminho A |

Notas de execução (para auditoria):

- **Gate 2 e o `-D` no PowerShell**: na primeira tentativa o argumento
  `-Dorg.gradle.jvmargs="-Xmx3g …"` foi partido pelo parser do PowerShell e o Gradle respondeu
  `Cannot locate tasks that match '.gradle.jvmargs=…'` (exit 1) — **falha de invocação, não de
  código**. Reexecutado com o argumento inteiro entre aspas (exit 0, `gates-lint.log`).
- **Gates 5/6 e o ambiente**: o gate falhou (`exit 128`, `missing config key GIT_CONFIG_KEY_0`)
  porque o processo herdou `GIT_CONFIG_COUNT=10`/`GIT_CONFIG_KEY_0` vazio do shell da sessão, o
  que quebra QUALQUER comando `git`. Com essas variáveis removidas do processo que invoca os
  scripts, ambos passaram com exit 0 e saída vazia (como o `-Quiet` exige). Registrado no
  `gates-harness.exit.txt`/`gates-modmap.exit.txt`.

---

## 5. Frente 3 — validação no PJA110 (10 corridas, A/B no mesmo binário)

### 5.1 Como a comparação foi montada (e por quê)

A R05 só tem `Whisper.cpp × CPU base` nos cenários `c1` (fala contínua) e `c4-stop2`; para `c2`
(pausas) e `c3` (ruído) **não existe célula CPP arquivada**. Em vez de deixar duas células sem par,
a R06b rodou o **braço de controle** (`audio_ctx = 0`, idêntico à R05) no MESMO binário e no mesmo
dia, via `-e audioctx default`:

| prova de que o controle é válido | valor |
|---|---|
| texto da célula `c1` controle × R05 arquivado | **idênticos** (1.170 chars, byte a byte) |
| TTFT | 9.144 ms (R06b) × 9.127 ms (R05) |
| fila `hw` / slope | 4 / +406 ms/s × 4 / +435 ms/s |
| WER (método R05, N=2) | 59,44 % × 59,44 % (publicado) |
| repetibilidade do braço novo | 2 amostras da `c1` com texto **idêntico** (1.419 chars) |

### 5.2 Números medidos (detalhe completo no benchmark)

| célula | TTFT | `Δ_ui` p95 | `lag` slope | `hw` | `stop` | RTF quente p50 | WER@N / simétrico |
|---|---:|---:|---:|---:|---:|---:|---|
| `r06b-cpp-cpu-base-c2-c1` (window) | 9.664 | 8.997 | +71 | **1** | **583** | **0,24** | 73,89 / 58,59 |
| `r06b-ctx0-…-c2-c1` (controle) | 9.144 | 18.414 | +406 | 4 | 48.659 | 0,81 | **59,44** / 57,22 |
| `r06b-cpp-cpu-base-c2-c2` (window) | **3.104** | 12.706 | +200 | **2** | 5.527 | **0,23** | 130,56 / 61,57 |
| `r06b-ctx0-…-c2-c2` | 8.943 | 45.111 | +506 | 5 | 58.650 | 0,96 | 34,26 / 34,26 |
| `r06b-cpp-cpu-base-c2-c3` (window) | 6.753 | 8.545 | +38 | **1** | **354** | **0,22** | **72,65** / 67,46 |
| `r06b-ctx0-…-c2-c3` | 8.728 | 40.219 | +439 | 3 | 45.641 | 0,65 | 81,20 / 71,43 |
| `r06b-cpp-cpu-base-c2-c4-stop2` (window) | 3.038 | 1.990 | — | **1** | 1.499 | 0,31 | 60,00 / 60,00 |
| `r06b-therm-c2-cpp-base` (225 s) | 13.335 | 14.851 | **+24** | **2** | 6.045 | 0,33 | (74,13 @N7) |
| `r06b-cpp-cpu-turbo-c2-c1` (sanidade) | 20.458 | — | +807 | 8 | — | 4,43 | — |

### 5.3 Prova nativa do `audio_ctx` (exigência do prompt)

`native-audio-ctx-r06b-*.txt` (logcat): **83 linhas `lab_audio_ctx_janela=`** nas células do braço
novo (faixa **86–636** posições, `modelo=1500`), **0 `lab_audio_ctx_recusado`**, e
`attempt_req … fonte=pedido aplicado_audio_ctx=<n> motivo=janela_pcm_real`. O braço de controle tem
**0** `lab_audio_ctx_janela` e `aplicado_audio_ctx=0 motivo=default` (18–20 ocorrências por célula).

### 5.4 Térmica (225 s contínuos = 3 min 45 s)

Bateria 100 %; **28,8 → 29,0 → 29,6 °C** (+0,8 °C, sem throttling); 31 janelas / 32 publicações;
RTF por terço **1,013 → 0,312 → 0,339** (sem degradação); `hw` 2; slope **+24 ms/s**; 0 ANR.
**PASS térmico.**

### 5.5 O achado que muda o veredito

Comparando **a MESMA janela** nos dois braços (`compare_paired_windows.py`): o texto é praticamente
idêntico (diferenças de 0,1–0,37 em WER entre braços) em **9/11** janelas da `c1` e **7/11** da `c2`;
nas demais o braço novo entra em **loop de repetição** (ex.: `c2`, `window_index=2`: 12 → **89**
palavras, a mesma frase 7×; `wall` 6.625 ms → 2.892 ms). Mecanismo (hipótese consistente com o
código, não instrumentada nesta rodada): com `audio_ctx` reduzido a fatia de mel é `2·n_ctx`
**sem a cauda de silêncio** que o decoder de 30 s espera — e ele "completa a duração" repetindo.

---

## 6. Classificação contra os SLOs do Plano Mestre §2

`Whisper.cpp × CPU base` pertence à classe **"rápidos"** (`CPP tiny/base`) — a R05 julgou pela
coluna "pesados"; as duas réguas estão no benchmark §5.

| SLO | R05 (`audio_ctx=0`) | R06b (`window`) | classificação |
|---|---|---|---|
| TTFT | 9,1 s | 9,7–11,2 s (c1) / 3,1 s (c2) | **FAIL** (não é afetado pela janela; cold-start) |
| `Δ_ui` p50/p95 | 9,5 / 19,1 s | **3,8 / 9,0 s** | **WARN** (piorou → melhorou 2×, ainda fora) |
| `lag` e fila | p95 60,8 s; `hw` 4; +435 ms/s | p95 16,2 s; **`hw` 1**; **+71 ms/s** | **WARN** (fila/deriva PASSAM; p95 acima da meta rápida) |
| RTF (critério da rodada) | 0,81 p50 / 1,18 médio | **0,24 / 0,25** | **PASS** |
| WER | 59,44 % (`C2`) | 73,89 % (**−2,2 pp vs `B0` 76,11**) | **WARN** (`c2`: duplicações em 4/11 janelas) |
| Parada | 52,7 s | **0,58 s** / 1,50 s (c4) | **PASS** |
| Estabilidade/térmica | fila crescente | `hw` 1–2, slope +24…+102, 0 ANR | **PASS** |

**Classificação final: WARN** (não PASS por TTFT e por duplicações; longe do FAIL da R05, que tinha
fila crescendo e `stop` de 43–101 s).

---

## 7. Incidentes de processo (declarados, sem impacto no resultado)

1. **Colisão de nome de arquivo no driver** (corrigida no meio da rodada): `logcat`, `hip` e
   `native-audio-ctx` eram nomeados só pela célula, então a 2ª perna (controle) sobrescreveu os
   arquivos da 1ª (`c1`). Correção: nome do arquivo passou a incluir o prefixo do braço. Consequência
   hoje: (a) o `logcat` da corrida 1 da `c1` não existe — a prova nativa dessa célula/braço está na
   corrida 3 (`r06b-c1nat`, **texto idêntico**); (b) `hip-*.txt`/`native-*.txt` legados foram
   renomeados para o braço `ctx0` (verificado por hash) e as 3 duplicatas foram removidas.
2. **WER preliminar inválido descartado**: antes da correção do nome, a comparação de WER leu
   `hip-<célula>.txt` já sobrescrito e mostrou "braço novo = controle". Refiz com os arquivos por
   `runId` (sempre corretos) e passei a usar `<runId>.txt`. Nenhum número do benchmark vem do
   conjunto sobrescrito.
3. **Ambiente `GIT_CONFIG_*`**: quebra os gates 5/6 se herdado (§4). Resolvido limpando as
   variáveis no processo que invoca os scripts.

---

## 8. Confirmações inegociáveis

- **Anti-wipe:** nenhum `connectedDebugAndroidTest`, nenhum teste de instrumentação rodado pelo
  Gradle; nenhum `adb uninstall`; nenhum `pm clear`. Só `adb install -r` dos APKs do flavor
  **isolado** (`br.gov.sp.pcsp.whisperlab` + `.whisperlab.test`). `br.gov.sp.pcsp.launcher` **não
  foi instalado nem tocado** (o pacote nativo v15 dele foi apenas **lido** para auditoria de sha).
- **Sem download de modelos:** `ggml-base.bin`, `ggml-large-v3-turbo-q5_0.bin` e os PCMs de fixture
  já estavam no aparelho; o driver não baixa nada.
- **Sem commit/push:** árvore de trabalho preservada; `HEAD` continua `4bf079e` (nenhum commit novo).
- **WIP alheio preservado:** 109 entradas de `git status` (80 untracked + 29 modificados). Minhas
  edições ficaram restritas a: `LiveAudioCtxWindow.kt` (novo), `R06bAudioCtxLiveTest.kt` (novo),
  `WhisperSessionController.kt`, `WhisperActivity.kt` (2 sítios + KDoc), `WhisperLabSeams.kt`
  (lab + `loader-prod`), `WhisperLabDrive.kt`, `R05LiveMatrixTest.kt` (runner), `MODULE-MAP.md`
  (1 linha) — todos em arquivos já modificados/untracked pelo WIP das rodadas anteriores, sempre
  de forma aditiva. Nenhum arquivo alheio (Granite E7, NPU, `PLANO-WHISPER-NPU.md` etc.) foi tocado.
- **Nativo intocado:** nenhum `.cpp/.hpp/.h/CMakeLists` alterado; nenhum ZIP regenerado;
  `NativeDependencyManager.kt` não alterado; nada publicado no R2; nada assinado.
- **Um defeito meu, corrigido na hora:** uma edição acidental em `WhisperSessionController.kt`
  (renomear `lastTranscribeStatus` para um "anchor" de documentação) foi desfeita na sequência
  imediata, no mesmo minuto, e conferida (`git status` limpo para esse arquivo antes da edição
  definitiva).

---

## 9. Recomendação de encerramento do plano

1. **Encerrar a investigação de `Whisper.cpp × CPU` em LIVE com o mecanismo atual**: o
   `audio_ctx` proporcional à janela está **integrado, testado e medido**, e resolveu o que a R05
   apontou como causa (custo fixo de 30 s no encoder). O que resta não é `audio_ctx`:
   **TTFT/cold-start** (~7 s do 1º grafo, igual nos dois braços) e **qualidade em janelas com
   cauda de silêncio** (loops).
2. **Se houver uma última rodada técnica** (exige autorização nova), o experimento cirúrgico é
   **um só**: piso/cauda de contexto (ex.: `max(ctx_janela, 768)` ≈ 15 s, ou somar ~10 s de
   silêncio a `posicoes` antes da margem) e re-medir as MESMAS 4 células + o pareado por janela.
   Se os loops desaparecerem e o RTF ficar < 0,35, o `Whisper.cpp × CPU base` passa a disputar o
   live com o `Onnx RT CPU small` (que hoje é o motor APROVADO da R06a).
3. **Não promover** `Whisper.cpp` em live nesta rodada (nem APK nem pacote nativo): a configuração
   é **WARN** e o produto continua com `Onnx RT`/CPP apenas na rota de arquivo.
4. **Manter no código** a integração e o braço de controle (inerte em produção): custo zero no APK
   normal, e é o instrumento exato de qualquer rodada futura sobre `audio_ctx`.
5. **Documentação**: benchmark, relatório e evidências em `docs/especialista/microfones/`
   (`benchmarks/R06b_…`, `relatorios/R06b_…`, `evidencias/R06b/` com `INDEX.md`).

**Aguardo o parecer final de encerramento do especialista.**
