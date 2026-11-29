# RELATÓRIO — Whisper.cpp · Rodada **T02** (benchmark de velocidade, rota arquivo)

**Data:** 2026-11-25, 02:26 → 09:20 (America/Sao_Paulo)
**Aparelho:** PJA110 / SM8550 (Android 13, `ro.build.display.id=PJA110_13.1.1.302(CN01)`), serial oficial `100.114.88.45:5555` (Wi-Fi).
**Executor:** agente de IA, tudo por ADB. **O usuário não tocou no aparelho.**
**Prompt:** `prompts/PROMPT-WHISPER-TESTES-T02.md` · **Plano:** `planos/PLANO-TESTES-WHISPER.md`
**Revisão anterior:** `revisoes/REVISAO-WHISPER-TESTES-T01.md`

---

## 1. Resumo executivo e veredito

A T02 **mediu a matriz de velocidade** do Whisper.cpp na rota arquivo, mas **não a completou**: a fase
quente da matriz longa ficou bloqueada por bateria (13 %). O que foi entregue é auditável e cobre
**todas as 24 combinações curtas** e **9 das 11 combinações longas admitidas**.

Números que definem a rodada:

- **218 registros** coletados: **202 `PASS`**, **14 `RECUSADO`** (por desenho), **2 `BLOQUEADO`**
  (controle negativo). Nenhum `FAIL`, nenhum `TIMEOUT`.
- **Vulkan ganha em 7 de 8** comparações CPU × Vulkan no áudio curto, e o ganho **cresce com o
  modelo**: `tiny` −9 % (CPU ganha), `base` +17 %, `small` +40 %, `v3Turbo` +30 %.
- **No áudio longo a ordem se mantém**, mas o RTF cai: `tiny` CPU 0,167 × Vulkan 0,281 (CPU ganha
  por 68 %), `base` 0,344 × 0,309, `small` 1,139 × 0,755, `v3Turbo` 5,572 × 4,294.
- **OpenCL perde em tudo** e é **recusado por desenho** em `v3Turbo` (14/14 repetições).
- **`v3Turbo` longo é inviável na prática**: 27,4 min (CPU) e 21,1 min (Vulkan) para 294 s de áudio.
- **Achado de método que muda a leitura da T01:** o produto **libera o modelo ao fim de cada job**
  (`WhisperActivity.kt:3068`), então **nenhuma repetição é "quente confirmado"** — 218/218 com
  `reuso_contexto=false`. Todas são **processo reaproveitado / contexto recarregado**.
- **Defeito novo `DEF-WCPP-006`**: ANR `MainThread worked timeout` da ColorOS mata o processo do lab
  em células OpenCL. **5 reproduções**, incluindo uma célula longa que rodou 31,7 min e morreu sem
  gravar amostra.

**Veredito: T02 PARCIALMENTE ACEITÁVEL.** A matriz curta está completa e comparável; a matriz longa
tem a fase fria completa e a quente bloqueada por bateria, com spec pronto e retomável. Nenhuma
correção de produção foi feita.

---

## 2. Estado inicial e final do aparelho

Inventário completo: `evidencias/T02/00-prevoo/`.

### 2.1 Pacotes e APK

| Item | Início (02:26) | Fim (09:20) |
|---|---|---|
| `br.gov.sp.pcsp.launcher` | `versionName` 1.519 / `versionCode` 82 | **inalterado** |
| `br.gov.sp.pcsp.whisperlab` | `1.519-lab`, APK `4f5cafe9…0775` | **inalterado** |
| `br.gov.sp.pcsp.whisperlab.test` | APK `91d1b783…1d92` (build T02) | **inalterado** |

SHA do APK de teste instalado **conferido contra o build local** (`00-prevoo/16` × `18`): idêntico.

### 2.2 Pacote nativo e `.so` efetiva

`libsig_whisper.so` = **`e937ed6b0737cd5c2ca123a19817e21b74846f43517c25f035de94af4f9e0723`**
(64 570 368 B) — a mesma v15 da T01, no lab e no launcher, no início e no fim.
Evidência: `00-prevoo/21-lab-so-sha256.txt`.

### 2.3 Modelos ggml (reutilizados da T01, sem novo download)

| Arquivo | Bytes | Lab | Launcher |
|---|---:|---|---|
| `ggml-tiny.bin` | 77 691 713 | presente | presente |
| `ggml-base.bin` | 147 951 465 | presente | presente |
| `ggml-small.bin` | 487 601 967 | presente | presente |
| `ggml-large-v3-turbo.bin` | 1 624 555 275 | presente | presente |

SHA-256 conferido no aparelho (`00-prevoo/31`, `33`). Nenhum download novo.

### 2.4 Fixtures (reutilizadas da T01, hash conferido no aparelho)

| ID | Duração | SHA-256 (início) |
|---|---:|---|
| `F-CURTO` | 12,090 s | `a2e0a081…ecbc` |
| `F-LONGO` | 294,410 s | `36293b12…a17d` |
| `F-PAR-A` / `F-PAR-B` / `F-SILENCIO` | — | conferidos |

### 2.5 Energia, térmica, armazenamento

| | Início | Fim |
|---|---|---|
| Bateria | 97 % | **13 %** |
| Temperatura da bateria | 30,5 °C | 35,5 °C (pico medido: **36,4 °C**) |
| Armazenamento livre | 648 G | 648 G |
| Root (Magisk) | `uid=0(root)` | idem |

**A bateria é o que bloqueou a fase quente longa** (§9). O teto de 38 °C **não** foi violado em
nenhuma célula; o resfriamento automático nunca precisou esperar.

### 2.6 WIP alheio preservado

`git status --porcelain` no início = **165** entradas. `HEAD` = `4bf079e1060b1c0e49fba5853d0bb0e275731186`,
branch `main`. Nenhum commit, nenhum push. Evidência: `00-prevoo/50-git-status.txt`, `51-git-head.txt`.

### 2.7 T01 preservada — verificação do manifesto histórico

O prompt exige "não sobrescreva T01". Rodei `scripts/t01_manifesto.ps1 -Verificar` no fim da rodada:

```
verificacao: 368 OK, 3 problemas (de 371 entradas)
```

**As 3 divergências são todas esperadas e nenhuma é evidência da T01:**

| Arquivo | Por que divergiu | É perda de dado? |
|---|---|---|
| `INDEX.md` | **adicionei** a linha da T02 e a seção "Entregas da T02" (o prompt manda atualizar o índice da campanha) | não — é adição, o conteúdo T01 está preservado |
| `defeitos/INDICE-DEFEITOS.md` | **adicionei** `DEF-WCPP-006` e a seção "Atualizações da T02" | não — é adição |
| `scripts/__pycache__/t01_harness.cpython-311.pyc` | bytecode Python regenerado ao **importar** o `t01_harness.py` (o driver T02 importa, não copia) | não — artefato de build, não é entregável |

**Confirmado intacto:** `manifestos/MANIFESTO-T01.sha256` (não modificado, 24/11 20:03),
**todas** as `evidencias/T01/**`, o relatório T01, os benchmarks T01 e **todas** as fichas `DEF-*`
da T01. Nenhum arquivo de evidência foi sobrescrito.

> O manifesto da T01 inclui a árvore inteira da campanha, então ele **sempre** vai divergir quando
> uma rodada nova acrescenta documentos. Por isso o manifesto da T02 (§10) tem escopo próprio —
> só o que a T02 produziu — para que os dois sejam verificáveis em separado.

---

## 3. O que foi executado — célula por célula

### 3.1 Instrumento novo (e por que o da T01 não servia)

Auditei `scripts/t01_harness.py` **antes** de rodar e ele **não** atendia à T02 em quatro pontos,
todos medidos:

| # | Problema | Consequência |
|---|---|---|
| 1 | `EVID`/`CELULAS_DIR` apontam para `evidencias/T01` | escreveria por cima da T01 |
| 2 | `dropar_caches()` roda `su -c 'echo 3 > /proc/sys/vm/drop_caches'` | **proibido** nesta rodada |
| 3 | `rodar_celula` chama `T01FileMatrixTest`, que abre **uma Activity por repetição** | **nunca houve reuso de contexto** |
| 4 | sem ledger retomável, sem prazo por tentativa longa | rodada longa não sobrevive a queda |

O item 3 foi **provado nos dados da T01**: `model_cache_hit=false` e `t_load_terminal_ms > 0` em
**39/39** repetições. O KDoc do próprio `T01FileMatrixTest` já declarava essa limitação.

**Entregues:** `app/src/androidTest/.../T02BenchmarkTest.kt` (runner, 1 Activity por célula) e
`scripts/t02_driver.py` (host, ledger append-only, prazos explícitos). O driver **importa** o T01
(`Adb`, `normalizar`, `wer`, `cer`, `veredito_oraculo`) em vez de copiar.

### 3.2 Dois defeitos do meu próprio instrumento (achados pelos controles do prompt)

**a) Bloqueio gravado fora da faixa coletada.** O runner gravava `BLOQUEADO` em `__r0.json`, mas o
host coleta `__r1..__rN` → a célula saía `PARCIAL` em vez de `BLOQUEADO`. O **controle negativo**
pegou. Corrigido.

**b) `beam`/`best_of` não chegavam ao motor — 96 repetições invalidadas.** `onCreate` copia as
preferências para os TextViews em `WhisperActivity.kt:470-471`, e `readDecodingSettings()` lê dos
**TextViews**, não das preferências. Eu gravava a preferência **depois** do launch. Resultado: 96
repetições rodaram com `beam_size` trocado. Corrigido (preferências antes do launch + reafirmação
dos controles + validação contra `native_params`). As 96 foram para
`evidencias/T02/celulas-invalidas-beam/` e **refeitas**.

### 3.3 Pré-voo e controle negativo

`python t02_driver.py prevoo` → **18/18 OK** (`00-prevoo/75-checagem-pre-condicoes.txt`).
`python t02_driver.py controle` → **OK** (`00-prevoo/80-controle-negativo.txt`): prova que o parser
não gera PASS por rc=0, arquivo velho ou texto não vazio.

### 3.4 A.4 — prova de reuso de contexto

Célula `a4-tiny-cpu-curto`, 1 processo novo + 5 repetições na mesma Activity:

| rep | PID | `context_owner` antes | depois | `model_cache_hit` | reuso |
|---:|---:|---:|---:|---|---|
| 1 | 32053 | 0 | 0 | false | não |
| 2–6 | 32053 | 0 | 0 | false | não |

**Mesmo PID, mas o contexto nativo é recarregado em toda repetição.** Motivo: `releaseLoadedModel()`
em `WhisperActivity.kt:3068` ao fim de cada job. Rotulado **"processo reaproveitado / contexto
recarregado"** — nunca "quente confirmado", como o prompt exige.

### 3.5 Matriz curta — 24 células (F-CURTO, 12,090 s)

> **Errata (T03, saneamento documental — sem reexecução):** a tabela abaixo foi
> regenerada do CSV final `benchmarks/BENCH-WHISPER-T02-VELOCIDADE.csv` pelo
> script `scripts/t03_errata_t02_35.py` (mesma agregação do BENCH §1; tabela
> gerada em `evidencias/T03/tabela-35-gerada.md`). Os valores publicados
> originalmente refletiam runs pré-correção do `beam`/`best_of` (96 repetições
> refeitas — ver §7, desvio 3) e divergiam do BENCH em todas as 24 células; a
> célula `c-base-opencl-padrao` passa de `PARCIAL` para `PASS` N=3 aqui porque
> as 3 repetições coletadas passaram — a incompletude (ANR matou o resto)
> continua registrada em §5.1, §7 (desvio 6) e `DEF-WCPP-006`.

Por célula: 1 processo novo (r1) + 1 aquecimento marcado (r2) + 5 quentes válidas (r3–r7).

| célula | status | N | t_load med (ms) | t_transc med (ms) | RTF med | RTF faixa |
|---|---|---:|---:|---:|---:|---|
| `c-tiny-cpu-padrao` | PASS | 6 | 176 | 2 789 | **0,231** | 0,212–0,268 |
| `c-tiny-cpu-rapido` | PASS | 6 | 174 | 2 302 | 0,190 | 0,188–0,204 |
| `c-tiny-vulkan-padrao` | PASS | 6 | 200 | 3 039 | 0,251 | 0,240–0,417 |
| `c-tiny-vulkan-rapido` | PASS | 6 | 196 | 2 094 | 0,173 | 0,167–0,377 |
| `c-tiny-opencl-padrao` | PASS | 6 | 232 | 38 558 | 3,189 | 3,174–3,282 |
| `c-tiny-opencl-rapido` | PASS | 6 | 194 | 9 764 | 0,808 | 0,790–0,832 |
| `c-base-cpu-padrao` | PASS | 6 | 296 | 5 998 | 0,496 | 0,469–0,544 |
| `c-base-cpu-rapido` | PASS | 6 | 286 | 5 284 | 0,437 | 0,412–0,444 |
| `c-base-vulkan-padrao` | PASS | 6 | 323 | 5 001 | 0,414 | 0,391–0,488 |
| `c-base-vulkan-rapido` | PASS | 6 | 323 | 4 294 | 0,355 | 0,297–0,478 |
| `c-base-opencl-padrao` | PASS | 3 | 347 | 70 182 | 5,805 | 5,799–5,810 |
| `c-base-opencl-rapido` | PASS | 6 | 340 | 19 946 | 1,650 | 1,604–1,671 |
| `c-small-cpu-padrao` | PASS | 6 | 822 | 20 892 | 1,728 | 1,665–1,798 |
| `c-small-cpu-rapido` | PASS | 6 | 918 | 18 750 | 1,551 | 1,522–1,557 |
| `c-small-vulkan-padrao` | PASS | 6 | 945 | 12 486 | 1,033 | 0,990–1,150 |
| `c-small-vulkan-rapido` | PASS | 6 | 949 | 10 998 | 0,910 | 0,839–1,005 |
| `c-small-opencl-padrao` | PASS | 6 | 811 | 214 142 | 17,712 | 17,648–17,780 |
| `c-small-opencl-rapido` | PASS | 6 | 822 | 90 792 | 7,510 | 7,443–7,585 |
| `c-v3Turbo-cpu-padrao` | PASS | 6 | 3 015 | 108 626 | **8,985** | 8,736–9,765 |
| `c-v3Turbo-cpu-rapido` | PASS | 6 | 3 022 | 105 804 | 8,751 | 8,628–10,042 |
| `c-v3Turbo-vulkan-padrao` | PASS | 6 | 3 095 | 75 993 | **6,286** | 6,219–6,464 |
| `c-v3Turbo-vulkan-rapido` | PASS | 6 | 2 633 | 73 222 | 6,056 | 6,023–6,241 |
| `c-v3Turbo-opencl-padrao` | **RECUSADO** | 0 | — | — | — | — |
| `c-v3Turbo-opencl-rapido` | **RECUSADO** | 0 | — | — | — | — |

**A recusa por desenho, medida 14/14.** Mensagem real do produto:

> `Erro: backend divergente: pedido=GPU+OpenCL efetivo=0 — célula inválida`

O laboratório **recusa a célula** em vez de medir CPU achando que é OpenCL
(`WhisperActivity.kt:2709-2713`). O guard nativo está em `whisper_jni.cpp:1788-1802`
(`sig_ocl_guard_reason`: Adreno A7x + `audio_state>=1280 && audio_layer>=32`).

### 3.6 Varredura de threads na CPU (F-CURTO, perfil padrão)

| modelo | 2 threads | 4 threads | 6 threads | 7 threads | 8 threads |
|---|---:|---:|---:|---:|---:|
| `tiny` | 4 010 ms | **2 691 ms** | 3 009 ms | 2 964 ms | 3 201 ms |
| `small` | 31 530 ms | 20 328 ms | 19 706 ms | **18 954 ms** | — |

(mediana de `t_total_ms`, N=4–12 por configuração)

**Achado: `threads=8` é clampado para 7.** O `native_params` mostra `threads_capacity=7` e
`threads_avail_cpus=7`. O clamp é **legítimo** (capacidade do aparelho), então essas repetições são
rotuladas `CLAMP` com o número efetivo — **não** `INVALIDO`. Distinção que o instrumento faz
explicitamente: divergência de `beam` invalida; clamp de threads só rotula.

**`tiny` satura em 4 threads** (6 e 8 não melhoram, pioram). **`small` continua ganhando até 7.**

### 3.7 Matriz longa — fase fria, 11 células (F-LONGO, 294,410 s)

| célula | status | t_load (ms) | t_total (ms) | RTF | WER |
|---|---|---:|---:|---:|---:|
| `l-tiny-cpu-padrao` | PASS | 160 | 49 313 | **0,167** | 0,119 |
| `l-tiny-vulkan-padrao` | PASS | 192 | 82 812 | 0,281 | 0,156 |
| `l-tiny-opencl-padrao` | PASS | 8 893 | 1 664 443 | 5,632 | 0,190 |
| `l-base-cpu-padrao` | PASS | 385 | 101 651 | **0,344** | **0,094** |
| `l-base-vulkan-padrao` | PASS | 328 | 91 429 | 0,309 | 0,098 |
| `l-base-opencl-padrao` | **PARCIAL** | — | — | — | — |
| `l-small-cpu-padrao` | PASS | 948 | 336 252 | 1,139 | 0,147 |
| `l-small-vulkan-padrao` | PASS | 1 139 | 223 136 | 0,755 | 0,156 |
| `l-small-opencl-padrao` | **PARCIAL** | — | — | — | — |
| `l-v3Turbo-cpu-padrao` | PASS | 3 012 | 1 643 566 | **5,572** | 0,119 |
| `l-v3Turbo-vulkan-padrao` | PASS | 3 556 | 1 267 742 | **4,294** | 0,134 |

As duas `PARCIAL` são o `DEF-WCPP-006` (§5): ANR da ColorOS durante o compute OpenCL.

---

## 4. Tabelas de métricas

- **`benchmarks/BENCH-WHISPER-T02-VELOCIDADE.md`** — 6 seções (células, todas as repetições,
  ranking pareado, qualidade, ambiente, recusas).
- **`benchmarks/BENCH-WHISPER-T02-VELOCIDADE.csv`** — 218 linhas, 34 colunas.

### 4.1 Ranking CPU × Vulkan (RTF mediana, quentes válidas)

**F-CURTO:**

| modelo | perfil | CPU | Vulkan | vencedor | ganho |
|---|---|---:|---:|---|---:|
| `tiny` | padrão | **0,231** | 0,251 | **CPU** | −9 % |
| `tiny` | rápido | 0,190 | **0,173** | Vulkan | +9 % |
| `base` | padrão | 0,496 | **0,414** | Vulkan | +17 % |
| `base` | rápido | 0,437 | **0,355** | Vulkan | +19 % |
| `small` | padrão | 1,728 | **1,033** | Vulkan | +40 % |
| `small` | rápido | 1,551 | **0,910** | Vulkan | +41 % |
| `v3Turbo` | padrão | 8,985 | **6,286** | Vulkan | +30 % |
| `v3Turbo` | rápido | 8,751 | **6,056** | Vulkan | +31 % |

**F-LONGO (fria):**

| modelo | CPU | Vulkan | vencedor | ganho |
|---|---:|---:|---|---:|
| `tiny` | **0,167** | 0,281 | **CPU** | −68 % |
| `base` | 0,344 | **0,309** | Vulkan | +10 % |
| `small` | 1,139 | **0,755** | Vulkan | +34 % |
| `v3Turbo` | 5,572 | **4,294** | Vulkan | +23 % |

### 4.2 Qualidade (WER/CER com S/D/I)

**F-CURTO** (mediana, N=6 por célula):

| modelo | WER | CER | marcador reconhecido |
|---|---:|---:|---|
| `tiny` | 0,263 | 0,162 | 6/6 |
| `base` | **0,526** | 0,190 | **0/6** |
| `small` | 0,421 | 0,163 | 6/6 |
| `v3Turbo` | 0,263 | 0,151 | 6/6 |

**F-LONGO:**

| modelo | WER | CER |
|---|---:|---:|
| `base` | **0,094** | 0,022 |
| `tiny` | 0,119 | 0,042 |
| `v3Turbo` | 0,134 | 0,083 |
| `small` | 0,147 | 0,089 |

**`base` é o pior no curto e o melhor no longo** — confirma a observação da T01, mas **não** se
extrapola para português geral: curto e longo têm **conteúdo diferente**, não só duração.

### 4.3 Carga do modelo (`t_load`)

| modelo | mediana | faixa |
|---|---:|---|
| `tiny` | 190 ms | 138–7 171 |
| `base` | 322 ms | 268–8 286 |
| `small` | 860 ms | 762–7 952 |
| `v3Turbo` | 3 010 ms | 2 508–3 495 |

Os máximos altos são as **primeiras repetições** (processo novo, modelo frio do disco). As quentes
ficam na faixa baixa — mas **não** são cache hit (§3.4): o arquivo é relido, só o page cache do SO
está quente.

---

## 5. Achados — `DEF-*` novos/atualizados

| ID | Título | Sev. | Estado na T02 | Ficha |
|---|---|---|---|---|
| `DEF-WCPP-006` | **NOVO** — ANR `MainThread worked timeout` mata o processo do lab em células OpenCL | S3 | **confirmado 5/5** | [ficha](../defeitos/DEF-WCPP-006.md) |
| `DEF-WCPP-004` | `tiny`/`base` com texto PT-BR ruim | S3 | **medido**: `base` WER 0,526 no curto, marcador 0/6 | [ficha](../defeitos/DEF-WCPP-004.md) |
| `DEF-WCPP-005` | Chunk definitivo CPU `base` com RTF ≈ 1 | S3 | **não remedido** (escopo T04) | [ficha](../defeitos/DEF-WCPP-005.md) |
| `DEF-WCPP-002` | Texto exibido não é o da transcrição | S2 | **sem nova evidência**: oráculo OK em 176/218 | [ficha](../defeitos/DEF-WCPP-002.md) |

### 5.1 `DEF-WCPP-006` em detalhe

Cinco ANRs do pacote do lab, todos `Subject: MainThread worked timeout`:

| `Process-Runtime` | Reps coletadas | Célula |
|---:|---:|---|
| 98 710 ms | 1 de 7 | `c-base-opencl-padrao` |
| 102 853 ms | 1 de 7 | `c-base-opencl-rapido` |
| 312 227 ms | 4 de 7 | `c-base-opencl-padrao` |
| **1 903 394 ms** | **0 de 1** | `l-base-opencl-padrao` |
| 345 471 ms | 0 de 1 | `l-small-opencl-padrao` |

**Duas assinaturas de stack distintas** na thread `main`:

- **A** (ANRs 1, 2, 4): main ociosa no looper (`__epoll_pwait` → `Looper::pollInner`).
- **B** (ANR 3): main **presa no desenho de hardware** —
  `HardwareRenderer.nSyncAndDrawFrame` → `ThreadedRenderer.draw` → `ViewRootImpl.performTraversals`.

A assinatura B dá o elo causal: **contenção de GPU** entre a inferência OpenCL e o compositor da UI.
O processo consumia 10 % de CPU enquanto o `system_server` consumia 108 % — não é deadlock de lógica.

**Agravo no caminho longo:** a célula `l-base-opencl-padrao` rodou **31,7 min** e morreu **sem gravar
nenhuma amostra**, porque o registro só é escrito ao fim da repetição. Isso é uma **limitação do meu
instrumento**, registrada em §9.

---

## 6. Comandos relevantes e exit codes

| # | Comando | RC | Log |
|---|---|---:|---|
| 1 | `.\gradlew.bat -PwhisperLab=true :app:assembleWhisperlabDebugAndroidTest` | **0** (6 builds) | `…\logs\t02-build-lab{1..6}.log` |
| 2 | `adb install -r app-whisperlab-debug-androidTest.apk` | **0** (6×) | `…\logs\t02-install{1..6}.log` |
| 3 | `python t02_driver.py prevoo` | 0 (18/18) | `evidencias/T02/00-prevoo/75-…txt` |
| 4 | `python t02_driver.py controle` | 0 | `evidencias/T02/00-prevoo/80-…txt` |
| 5 | `python t02_driver.py celulas --spec spec-t02-a4.json` | 0 | `…\logs\t02-a4.log` |
| 6 | `python t02_driver.py celulas --spec spec-t02-curta.json` | 0 (24 células) | `…\logs\t02-curta{,2,3}.log` |
| 7 | `python t02_driver.py celulas --spec spec-t02-threads.json` | 0 (6 células) | `…\logs\t02-threads{,2}.log` |
| 8 | `python t02_driver.py celulas --spec spec-t02-longa-fria.json` | 0 (11 células) | `…\logs\t02-longa-fria.log` |
| 9 | `python t02_driver.py analisar --rodada T02` | 0 | `benchmarks/` |

Nenhum build/instalação com `RC != 0` foi seguido de célula.

---

## 7. Desvios do prompt e por quê

| # | Desvio | Motivo | Impacto |
|---|---|---|---|
| 1 | **Driver novo (`t02_driver.py`) em vez de reusar `t01_harness.py`** | Os 4 problemas medidos em §3.1 (paths T01, `drop_caches`, Activity por repetição, sem ledger) | O T01 é **importado**, não copiado; nenhum artefato T01 foi tocado |
| 2 | **Runner novo (`T02BenchmarkTest.kt`)** | O `T01FileMatrixTest` abre Activity por repetição → sem reuso de contexto | Nenhum runner anterior alterado |
| 3 | **96 repetições refeitas** | Bug de instrumento: `beam`/`best_of` não chegavam ao motor (§3.2b) | As invalidadas ficam em `celulas-invalidas-beam/`; nenhum valor antigo no relatório |
| 4 | **Fase quente longa NÃO executada** | Bateria em 13 %; ~2 h de orçamento e ~25 % de carga | Spec pronto e retomável (§9) |
| 5 | **`threads=8` rotulado `CLAMP`, não `INVALIDO`** | O aparelho tem 7 CPUs (`threads_capacity=7`); clamp é legítimo | Medição válida, com o número efetivo na coluna |
| 6 | **`base-opencl` curto com 3 reps em vez de 5** | ANR da ColorOS matou o processo na rep 4 | Registrado como `PARCIAL`; não se inventam as faltantes |

---

## 8. Confirmações obrigatórias

- **Anti-wipe:** nenhum `adb uninstall`, nenhum `pm clear`, nenhum `connectedAndroidTest`.
  Instalações: 6× `adb install -r` **apenas** no `.test` do laboratório.
- **Zero alteração de produção:** nenhuma edição em `app/src/main/**`, `NativeDependencyManager.kt`
  ou pacotes nativos. O launcher não foi instalado nem aberto.

  **Prova:** o `git status` mostra **23** entradas em `app/src/main/**` no início **e** no fim —
  **o mesmo conjunto, arquivo por arquivo** (`Compare-Object` = idêntico). São **WIP alheio
  pré-existente**, não alteração minha. Confirmado por data de modificação: o arquivo de produção
  mais recente é `WhisperActivity.kt` de **24/11 06:34**, mais de 19 h antes do início da T02
  (25/11 02:26). **Nenhum** arquivo de produção tem `LastWriteTime` posterior ao início da rodada.
  Evidência: `00-prevoo/50-git-status.txt` × `00-prevoo/60-wip-main-sha256-fim.txt`.
- **Zero publicação/commit/push:** nenhuma operação de git de escrita. `HEAD` e branch inalterados.
- **WIP alheio preservado:** os 23 arquivos de produção acima, mais os demais do `git status`
  inicial (165 entradas). Os únicos arquivos novos meus são `T02BenchmarkTest.kt`,
  `t02_driver.py`, `t02_manifesto.ps1` e os `spec-t02-*.json`.
- **Sem áudio real:** todas as fixtures são TTS da T01, hashes conferidos no aparelho.
- **`drop_caches` NÃO usado** (proibido nesta rodada). "Frio" = `am force-stop` do pacote do lab.
  **O page cache do SO não é controlado** — declarado em §3.4.
- **Regra "ausência de log não é evidência":** aplicada em três pontos — (a) o backend efetivo vem de
  `WhisperNative.effectiveBackendKind()`, nunca do pedido; (b) os parâmetros efetivos vêm do
  `native_params` do motor, e divergência **invalida** a repetição; (c) o leitor de artefato rejeita
  `cat:`/`ls:`/`run-as:` (o controle negativo prova).

---

## 9. Pendências e sugestões

### 9.1 Bloqueio declarado: fase quente da matriz longa

**Motivo:** bateria em **13 %** ao fim da fase fria. A fase quente custaria ~2 h e ~25 % de carga.
O prompt proíbe iniciar célula acima de 38 °C e a rodada não deve arriscar desligamento no meio.

**Spec pronto:** `scripts/spec-t02-longa-quente-orc.json` — 9 células `lq-*`, com IDs próprios para
não colidir com as frias, e repetições reduzidas conforme o prompt (RTF > 2 → 1 quente).

**Comando retomável:**

```powershell
cd D:\Projetos\SIG\docs\especialista\whisper\testes\scripts
python t02_driver.py celulas --spec spec-t02-longa-quente-orc.json --prefixo t02longaquente
python t02_driver.py analisar --rodada T02
```

O ledger retoma de onde parou: as 9 células `l-*` já feitas são puladas automaticamente.

### 9.2 Limitação do instrumento a corrigir

**O registro só é escrito ao fim da repetição.** Uma morte no meio do compute (como em
`l-base-opencl-padrao`, 31,7 min) perde a amostra inteira. Correção: gravar um registro parcial
`__rN__parcial.json` no início do compute e atualizá-lo no fim. **Não implementado nesta rodada**
para não invalidar as células já coletadas.

### 9.3 Sugestões para a T03 (integridade do texto)

- O oráculo de 5 fontes ficou **OK em 176/218** registros; os 42 restantes são `MARCADOR_AUSENTE`
  (26, todos `base`) e `VAZIO` (16, todos recusa/bloqueio). **Nenhum `STALE`, `MISTURA` ou
  `ARQUIVO≠TELA`** apareceu no caminho normal — reforça que o bug do usuário é de **estado**, não de
  caminho normal.
- Começar pelo **S7** (`lastSession` nulo após `recreate`), que é o único caminho medido na T01 em
  que o usuário vê texto e não consegue salvá-lo.

### 9.4 Sugestões para a T04 (microfones)

- `DEF-WCPP-005` (RTF ≈ 1 no chunk definitivo) **não** foi remedido aqui — é escopo da T04.
- O `DEF-WCPP-006` deve ser reavaliado no ao vivo: se o ANR também ocorre com microfone, o impacto
  no usuário é maior que "perder uma célula de laboratório".

---

## 10. Arquivos produzidos nesta rodada

**Manifesto com SHA-256 de todos:** `manifestos/MANIFESTO-T02.sha256`.

### Documentos

| Caminho | O que é |
|---|---|
| `relatorios/RELATORIO-WHISPER-TESTES-T02.md` | este relatório |
| `benchmarks/BENCH-WHISPER-T02-VELOCIDADE.md` | tabela consolidada (gerada do CSV) |
| `benchmarks/BENCH-WHISPER-T02-VELOCIDADE.csv` | 218 linhas × 34 colunas |
| `defeitos/DEF-WCPP-006.md` | ficha nova (ANR OpenCL) |
| `evidencias/T02/INDEX.md` | índice de cada arquivo de evidência |

### Scripts

| Caminho | O que faz |
|---|---|
| `scripts/t02_driver.py` | driver de host: `prevoo`, `controle`, `ledger`, `matriz`, `celulas`, `analisar` |
| `scripts/spec-t02-curta.json` | 24 células da matriz curta |
| `scripts/spec-t02-threads.json` | 6 células da varredura de threads |
| `scripts/spec-t02-longa-fria.json` | 11 células longas (fase fria) |
| `scripts/spec-t02-longa-quente-orc.json` | 9 células longas (fase quente, **pendente**) |
| `scripts/spec-t02-a4.json`, `spec-t02-val.json` | validação do instrumento |

### Teste (androidTest do flavor `whisperlab`)

| Caminho | O que faz |
|---|---|
| `app/src/androidTest/java/br/gov/sp/pcsp/launcher/T02BenchmarkTest.kt` | runner de benchmark: 1 Activity por célula, prova de reuso, validação de parâmetros efetivos, watchdog de Activity morta |

### Evidências

`evidencias/T02/00-prevoo/` (17) · `celulas/` (41 diretórios) · `celulas-invalidas-beam/` (30,
quarentena do bug de instrumento) · `t02_ledger.jsonl` · `t02_ledger_pre_fix.jsonl` ·
`t02_ledger_invalido_beam.jsonl`.

> Áudio e APKs ficam **fora do git**, em `C:\Temp\sig-whisper-testes\`.

---

## Anexo A — por que os números de RTF são comparáveis

`t_transcribe_ms = t_total_ms − t_load_terminal_ms`, com `t_load_ms` lido do **terminal do motor**
(`model loaded in …`, emitido por `WhisperActivity.kt:2735`). O `t_compute_terminal_ms`
(`whisper_full_parallel returned in …`, `WhisperActivity.kt:2961`) é a segunda testemunha e vai no
CSV como `rtf_nativo`.

**`total − carga` é pós-carga, não compute.** Os dois são reportados separadamente, como o prompt
exige. Quando o `t_compute_terminal_ms` não aparece no terminal (aconteceu em 6 repetições), o
`rtf_nativo` sai `null` com motivo — nunca é inferido.

## Anexo B — o que "quente" significa nesta rodada

O prompt pede "reuso **real** do contexto: mesmo PID não basta". O instrumento prova por dois
fatos independentes:

1. `model_cache_hit` — evento emitido **somente** no fast-path de `ModelLoadCache.tryReuse`
   (`WhisperActivity.kt:4684`);
2. `context_owner` (`WhisperNative.contextOwnerSafe()`) antes e depois da repetição.

**Resultado: 218/218 com `reuso_contexto=false`.** O produto libera o modelo ao fim de cada job
(`WhisperActivity.kt:3068`), então a repetição seguinte recarrega. Todas as repetições estão
rotuladas **"processo reaproveitado / contexto recarregado"** — nunca "quente confirmado".
