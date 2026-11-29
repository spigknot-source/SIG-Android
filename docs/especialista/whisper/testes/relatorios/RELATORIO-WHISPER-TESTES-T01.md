# RELATÓRIO — Whisper.cpp · Rodada **T01** (abertura, provisionamento, harness, matriz smoke, sonda do bug de texto)

**Data:** 2026-11-24, 18:36 → 20:10 (America/Sao_Paulo)
**Aparelho:** PJA110 / SM8550 (Android 13, `ro.build.display.id=PJA110_13.1.1.302(CN01)`), serial oficial `100.114.88.45:5555` (Wi-Fi), USB `1164a04` usado **só** para transferência > 50 MB.
**Executor:** agente de IA, tudo por ADB. **O usuário não tocou no aparelho.**
**Prompt:** `prompts/PROMPT-WHISPER-TESTES-T01.md` · **Plano:** `planos/PLANO-TESTES-WHISPER.md`

---

## 1. Resumo executivo e veredito

A T01 **fechou** o objetivo da rodada: provisionamento completo dos **quatro** modelos no launcher **e** no laboratório, harness automatizado (runner + driver de host + sonda de UI) rodando **sem mão humana**, a **matriz smoke de 12 células** com status e veredito do oráculo, e a **sonda inicial** do bug de texto com taxa de reprodução medida.

Números que definem a rodada:

- **12/12 células da matriz com registro** — 11 `PASS` + **1 `RECUSADO` por desenho** (OpenCL × `v3Turbo`), nenhuma célula “sem dado”.
- **Oráculo de 5 fontes aplicado** em todas as **39** execuções de arquivo (12 células × 3 + 2 longas + 1 em modo produção) e nos **15** passos de cenário S1/S2/S5/S6/S7: **zero** divergência no caminho normal; **três** vazamentos de estado reproduzidos 3/3 (clipboard em S5/S6, `lastSession` em S7).
- **`DEF-WCPP-001` reproduzido 3/3** com perda de amostras **zero** (`balanced=true`, `perdidas=0+0`) — e a rodada descobriu que, na mesma tela, o cartão diz **`Status: Concluído`** enquanto a linha de status diz **`parcial`**.
- **RTF medido** (rota arquivo, F-CURTO 12,090 s, padrões do produto): `tiny` CPU **0,244** · `base` CPU **0,460** · `small` CPU **1,734** · `v3Turbo` CPU **9,755**. Nenhum backend de GPU é mais rápido em `v3Turbo` (Vulkan 6,701 × CPU 9,755).
- **Achado de método:** os modelos multilíngues **normalizam** a palavra-marcadora (`ALFA-SETE` → `Alpha-7` em `small`/`v3Turbo`). Um oráculo literal reprovaria texto correto — a normalização foi corrigida (números por extenso + `alpha`→`alfa`) e passou a valer para todas as células.
- **Achado de infraestrutura:** o `WhisperLabFixtureProvider` existia em código mas **não estava registrado em manifesto nenhum**; a rota de arquivo do laboratório morria em `No content provider`. Corrigido com um manifesto de flavor mínimo (única alteração fora de teste).

**Veredito: T01 ACEITÁVEL**, com duas ressalvas declaradas (§9): (a) a sonda de produção P3 (seletor de arquivo) **não** foi concluída; (b) `process_age_ms` ficou indisponível por restrição de sandbox (`/proc/uptime` EACCES), então a prova de frio/quente é do host, não do app.

---

## 2. Estado inicial e final do aparelho

Inventário completo: `evidencias/T01/00-prevoo/` (33 arquivos) e `evidencias/T01/00-prevoo-fim/` (33 arquivos).

### 2.1 Pacotes e APK

| Item | Início (18:36) | Fim (20:05) |
|---|---|---|
| `br.gov.sp.pcsp.launcher` | `versionName` 1.519 / `versionCode` 82, uid `u0_a532` (10532) | **inalterado** |
| SHA-256 do `base.apk` instalado | `3f083f72a3232f4d09de2e4bbe7e5672a82bebd90c67eee4930be1937736c4a2` | **idêntico** (`00-prevoo-fim/15-sha-apk-instalado.txt`) |
| SHA-256 de `app/build/outputs/apk/debug/app-debug.apk` | `3F083F72…C6A2` (11.106.370 B, 24/11 06:47) | **idêntico** |
| `br.gov.sp.pcsp.whisperlab` | **ausente** | instalado, uid `u0_a534` (10534), APK `4f5cafe9…0775` |
| `br.gov.sp.pcsp.whisperlab.test` | **ausente** | instalado, APK `96113f7f…896c` (depois `23980587…caee`) |

### 2.2 Pacote nativo v15 do launcher

Diretório `/data/user/0/br.gov.sp.pcsp.launcher/no_backup/native_dependencies/15-arm64-v8a` (`.installed` = `15`), 16 `.so` — **todos** conferidos contra `native-dependencies/build/sig-android-dependencies-v15-arm64-v8a.zip` (SHA do ZIP `b8f05f4ad46bc27cd148b76962d6955ec3bd3577110649f501b6627769aeb26a`).
Evidência: `00-prevoo/21-nativo-so-sha256.txt` × `00-prevoo/25-v15-conteudo-sha256.txt`.

`libsig_whisper.so` = **`e937ed6b0737cd5c2ca123a19817e21b74846f43517c25f035de94af4f9e0723`** (64.570.368 B) — no launcher e no laboratório, no início e no fim.

### 2.3 Modelos ggml

| Arquivo | Bytes | Launcher (início) | Launcher (fim) | Lab (fim) |
|---|---:|---|---|---|
| `ggml-tiny.bin` | 77.691.713 | presente | presente | presente |
| `ggml-base.bin` | 147.951.465 | presente | presente | presente |
| `ggml-small.bin` | 487.601.967 | presente | presente | presente |
| `ggml-large-v3-turbo.bin` | **1.624.555.275** | **AUSENTE** | **presente** | **presente** |

Donos/permissões no launcher: `u0_a532:ext_data_rw 660` nos quatro.
SHA-256 do turbo baixado do R2 oficial: **`1fc70f774d38eb169993ac391eea357ef47c88757ef72ee5943879b7e8e2bc69`** (conferido no PC **e** no aparelho).

### 2.4 Energia, térmica, armazenamento, root

| | Início | Fim |
|---|---|---|
| Bateria | 100 % | 100 % |
| Temperatura da bateria | 28,5 °C | **33,4 °C** (pico medido durante a matriz: **35,9 °C**) |
| Armazenamento livre `/storage/emulated` | 517 G | 517 G (provável: modelos + 4,5 GB no sandbox do lab) |
| Root (Magisk) | `uid=0(root) context=u:r:magisk:s0` | idem |
| Tela | `mWakefulness=Awake` | `Awake` |

A célula mais quente (`m-small-vulkan`, 35,9 °C) ficou **abaixo** do teto de 38 °C; o resfriamento automático do harness **não** precisou esperar em nenhuma célula.

### 2.5 WIP alheio preservado

`git status --porcelain` no início = 130 entradas; no fim = **134**. O diff de hashes
(`00-prevoo/42-wip-sha256.txt` × `00-prevoo-fim/42-wip-sha256.txt`, comparação em
`00-prevoo-fim/43-wip-diff-novos.txt` e `44-wip-diff-alterados.txt`):

- **4 arquivos novos**, todos meus: `T01FileMatrixTest.kt`, `T01LiveStopTest.kt`, `T01TextIntegrityTest.kt`, `app/src/whisperlab/AndroidManifest.xml`.
- **0 arquivos alterados**.
- **0 arquivos removidos**.

`HEAD` = `4bf079e1060b1c0e49fba5853d0bb0e275731186`, branch `main`, sem commit/push.

---

## 3. O que foi executado — célula por célula

### 3.1 Pré-voo (Frente A) — 33 arquivos de evidência

`adb connect` / `adb devices -l` (3 transportes, o mesmo PJA110 duas vezes), propriedades, uptime, `dumpsys battery`/`thermalservice`/`power`, `df -h`, `su -c id`, `getenforce`, `uname -a`, pacotes com `firstInstallTime`/`lastUpdateTime`, `pm path`, SHA do APK instalado × local, inventário nativo com SHA, modelos com SHA e dono/permissão, `git status` + SHA de cada arquivo modificado, ferramentas do host.

### 3.2 Provisionamento (Frente B)

| # | Ação | Comando | RC |
|---|---|---|---|
| 1 | download do turbo | `scripts/t01_baixar_modelo.ps1` (curl R2) | 0 — 1.624.555.275 B exatos |
| 2 | envio ao launcher | `scripts/t01_provisionar_modelo.ps1` (USB `1164a04`) | 0 — SHA igual no PC e no aparelho |
| 3 | build do lab | `.\gradlew.bat -PwhisperLab=true :app:assembleDebug :app:assembleWhisperlabDebugAndroidTest` | 0 nos **4** builds válidos (2 builds anteriores falharam por erro de compilação **do próprio teste**, corrigidos antes de qualquer célula — §6 e §7) |
| 4 | instalação | `adb install -r` × 3 | 0 (nenhum `uninstall`, nenhum `pm clear`) |
| 5 | provisionamento do lab | `python t01_harness.py provisionar` | 0 |
| 6 | prova | `python t01_harness.py prevoo` | 0 — 15/15 pré-condições OK |

O laboratório recebeu `files/whisperlab-libs/{libc++_shared,libomp,libsig_whisper}.so` (v15), os **4** modelos em `/sdcard/Android/data/br.gov.sp.pcsp.whisperlab/files/whisper_models/`, `files/art-lab/fixtures/` (5 WAV), `files/art-lab/pcm/` (3 PCM), `files/art-lab/expected-sha256.json` e `/sdcard/Download/sig-testes/` (5 WAV para a sonda de produção).

**Fumaça (Frente B3):** a primeira célula `m-tiny-cpu` transcreveu `F-CURTO` e devolveu o marcador
`código alfa sete` na tela — o provisionamento está provado por execução, não por listagem.

### 3.3 Matriz smoke (Frente E) — 12 células, 1 fria + 2 quentes cada

Tabela completa e todas as repetições: **`benchmarks/BENCH-WHISPER-T01-SMOKE.md`** + `.csv`.
Padrões do produto confirmados no código: `beam_size=5` (`WhisperActivity.kt:7590`), `best_of=5` (`:7591`), `flash_attention=off` (`:468`), `word_timestamps=off` (`:469`), `vad=none`, `whisper_threads=4` (`WhisperOrtRoute.kt:126-141`, padrão `WhisperOrtSession.DEFAULT_THREADS=4`).

| célula | status | t_load (ms) | t_transc (ms) | RTF | WER | veredito |
|---|---|---:|---:|---:|---:|---|
| `m-tiny-cpu` | PASS 3/3 | 156 | 2.951 | **0,244** | 0,263 | OK |
| `m-tiny-vulkan` | PASS 3/3 | 218 | 2.579 | **0,213** | 0,263 | OK |
| `m-tiny-opencl` | PASS 3/3 | 180 | 35.954 | 2,974 | 0,263 | OK |
| `m-base-cpu` | PASS 3/3 | 307 | 5.558 | **0,460** | 0,526 | MARCADOR_AUSENTE |
| `m-base-vulkan` | PASS 3/3 | 328 | 4.550 | 0,376 | 0,526 | MARCADOR_AUSENTE |
| `m-base-opencl` | PASS 3/3 | 271 | 83.465 | 6,904 | 0,526 | MARCADOR_AUSENTE |
| `m-small-cpu` | PASS 3/3 | 948 | 20.966 | 1,734 | 0,368 | OK |
| `m-small-vulkan` | PASS 3/3 | 1.139 | 12.386 | 1,024 | 0,368 | OK |
| `m-small-opencl` | PASS 3/3 | 973 | 221.506 | 18,321 | 0,368 | OK |
| `m-v3Turbo-cpu` | PASS 3/3 | 3.746 | 117.942 | **9,755** | 0,263 | OK |
| `m-v3Turbo-vulkan` | PASS 3/3 | 3.556 | 81.012 | 6,701 | 0,263 | OK |
| `m-v3Turbo-opencl` | **RECUSADO** 0/3 | — | — | — | — | recusa por desenho |

**A recusa por desenho, com a mensagem que o usuário vê.** Medida numa célula extra em **modo produção**
(`m-v3Turbo-opencl-prod`, `-e modo prod`), onde o fallback silencioso é permitido por desenho:

> `Perfil OpenCL recusado nesta combinação (device QUALCOMM Adreno(TM)): pedido=OpenCL, efetivo=CPU,`
> `modelo=1280/32 (classe large/turbo), FA=off. Motivo: classe large/turbo (encoder 1500/PAD 1536,`
> `~1063 nos): fila in-order sem retorno do driver Adreno (ultima op concluida i=1059 ADD; adreno_drawctxt_wait)`

Linha de código responsável: **`app/src/main/cpp/whisper_jni.cpp:1788-1802`** (`sig_ocl_guard_reason`:
`sig_opencl_device_is_adreno()==1` **e** `sig_opencl_device_is_adreno_a7x()==1` **e**
`audio_state>=1280 && audio_layer>=32`). O relato ao usuário sai de `OpenClProfileNotice.message`
(`app/src/main/java/br/gov/sp/pcsp/launcher/OpenClProfileNotice.kt`) e é anexado ao terminal em
`WhisperActivity.kt:2750`.

Em modo `lab` a mesma combinação é **invalidada antes do compute**: efetivo=CPU ≠ pedido=OpenCL ⇒
`Erro: backend divergente: pedido=GPU+OpenCL efetivo=0 — célula inválida` (`WhisperActivity.kt:2709-2713`).
As duas leituras são corretas e complementares: o produto **cai** para CPU e **avisa**; o laboratório **recusa** a célula para não medir CPU achando que é OpenCL.

### 3.4 Caminho longo (Frente E.3) — prévia, **não** é o benchmark oficial

`F-LONGO` (294,410 s, 35 trechos, marcador `CHARLIE-NOVE` no início e no fim), CPU, 1 execução fria cada:

| célula | status | t_load (ms) | t_transc (ms) | RTF | WER | CER |
|---|---|---:|---:|---:|---:|---:|
| `l-tiny-cpu` | PASS 1/1 | 203 | 53.353 | **0,181** | 0,119 | 0,029 |
| `l-base-cpu` | PASS 1/1 | 385 | 114.974 | **0,391** | 0,094 | 0,021 |

Observação relevante para a T02: no áudio **longo** o RTF cai pela metade em relação ao curto
(`tiny` 0,244 → 0,181; `base` 0,460 → 0,391) e o WER melhora muito (0,263 → 0,119; 0,526 → 0,094).
O trecho curto de 12 s paga o custo fixo do encoder de 30 s — é a mesma assinatura do `DEF-WCPP-005`.

### 3.5 Sonda do bug de texto (Frente F) — lab

15 passos, 3 repetições por cenário. Célula por célula: `evidencias/T01/celulas/txt-s{1,2,5,6,7}/`.

| Cenário | Resultado | Veredito |
|---|---|---|
| **S1** A→B na mesma Activity | tela mostra **só B**; `tela == clipboard == arquivo`; nenhum rastro de A | **OK 3/3** |
| **S2** A `tiny` → `base` → B | texto = B; `resumo_text` = `Modelo: base` | **OK 3/3** |
| **S5** B cancelado no meio | tela e arquivo limpos; **clipboard mantém A (163 ch)** | **`CLIPBOARD≠TELA` 3/3** |
| **S6** A → **Limpar** → B | tela limpa; **clipboard mantém A**; `status` **não** é limpo | **`CLIPBOARD≠TELA` 3/3** |
| **S7** A → `recreate()` | tela restaura A (163 ch); **`lastSession` = null**, `resumo_text` e `status` vazios | **`ARQUIVO≠TELA` 3/3** |

**Conclusão da sonda:** o caminho normal **não** corrompe o texto. O que existe são três vazamentos de
estado — clipboard (S5, S6), `status` (S6) e `lastSession` (S7). O S7 é a assinatura exata do relato
“o texto na tela não é o da transcrição”: há texto visível **sem arquivo** correspondente, e portanto
sem como salvar/exportar/compartilhar aquilo.

### 3.6 Sonda de produção (Frente F) — launcher real

| Cenário | Estado medido | Evidência |
|---|---|---|
| **P1** abrir a tela do Whisper | **nenhum texto pré-preenchido**: `live_transcript_text`/`resumo_text`/`terminal_text`/`output_file_name` **ausentes** da hierarquia (GONE, como o código manda) e `status` = `""` | `evidencias/T01/celulas/ui-p1/{ui.xml,tela.png,sonda.json}` |
| **P2** `am force-stop` + reabrir | **nada volta**: todos os cinco campos `null` | `ui-p2/` |
| **P3** seletor de arquivo (DocumentsUI) por `uiautomator` | **NÃO EXECUTADO** — bloqueio declarado em §9 | — |

A sonda P1 também capturou, **no produto**, a mensagem-semente do `DEF-ORT-001`:

> `status = "Instale ou ative whisper-small no Onnx RT pelo fluxo de arquivo antes de gravar."`

com `whisper.xml` do launcher em `whisper_engine_cpp=false` (modo **Onnx RT**) e pacote ORT **não**
provisionado — ou seja, **a mensagem é correta nesse estado**. Ela **não** prova o defeito relatado
(pacote baixado e ainda assim recusado); essa prova é da T07. Registrado assim, sem inflar o achado.

### 3.7 Checagem do `DEF-WCPP-001` (Frente G)

`python t01_harness.py live --reps 3 --model tiny --pcm F-PAR-A.pcm --stop-ms 4000` — microfone
vermelho com PCM injetado, **Parar 4 s depois de `Ouvindo`**, no meio da fala. Resultado: **3/3
`parcial` + “pipeline recusou leitura”** com **perda zero** de amostras (`balanced=true`,
`perdidas=0+0`) e — agravante novo — cartão dizendo **`Status: Concluído`** na mesma tela.
Detalhe e números: `defeitos/DEF-WCPP-001.md` §3.

---

## 4. Tabelas de métricas

- **`benchmarks/BENCH-WHISPER-T01-SMOKE.md`** — 7 seções (matriz, todas as repetições, qualidade por
  modelo, recusas por desenho, células sem dado, ambiente por célula, arquivos).
- **`benchmarks/BENCH-WHISPER-T01-SMOKE.csv`** — 39 linhas, uma por repetição, 26 colunas
  (`t_load_ms`, `t_transcribe_ms`, `t_total_ms`, `rtf`, `wer`, `cer`, `veredito`, `flags`, `threads`,
  `beam`, `best_of`, `fa`, `pss_pico_kib`, `temp_pre_c`, `temp_post_c`, `so_sha16`, …).

Qualidade por modelo (F-CURTO, 3 backends agregados):

| modelo | reps com texto | WER médio | CER médio | marcador reconhecido |
|---|---:|---:|---:|---|
| `tiny` | 9 | **0,263** | 0,162 | **9/9** |
| `base` | 9 | **0,526** | 0,190 | **0/9** |
| `small` | 9 | 0,363 | 0,163 | 9/9 |
| `v3Turbo` | 7 | 0,263 | 0,151 | 7/7 |

**`base` é o pior modelo neste recorte** e o único que **não** entrega o marcador: ele ouve
`ALFA-SETE` como `façete` (“Codigual façete confirmado no despacho”). Isso é dado de qualidade, não
falha do teste (§Frente E.4 do prompt).

---

## 5. Achados — `DEF-*` novos/atualizados

| ID | Título | Sev. | Estado na T01 | Ficha |
|---|---|---|---|---|
| `DEF-WCPP-001` | Parar normal termina como “parcial — pipeline recusou leitura” | S2 | **confirmado 3/3**, com perda zero + cartão contraditório | [ficha](../defeitos/DEF-WCPP-001.md) |
| `DEF-WCPP-002` | Texto exibido não é o da transcrição recém-feita | S2 | **parcialmente caracterizado**: S1/S2 limpos; S5/S6 `CLIPBOARD≠TELA`; S7 `ARQUIVO≠TELA` (todos 3/3) | [ficha](../defeitos/DEF-WCPP-002.md) |
| `DEF-WCPP-003` | “Tempo de processamento” × “Ao vivo N s” sem explicar | S3 | **confirmado por código** (3 relógios na mesma tela) | [ficha](../defeitos/DEF-WCPP-003.md) |
| `DEF-WCPP-004` | `tiny`/`base` com texto PT-BR ruim | S3 | **medido** (WER por modelo) | [ficha](../defeitos/DEF-WCPP-004.md) |
| `DEF-WCPP-005` | Chunk definitivo CPU `base` com RTF ≈ 1 | S3 | confirmado em R05/R06b; **não remedido no ao vivo** na T01 (escopo T04) | [ficha](../defeitos/DEF-WCPP-005.md) |
| `DEF-ORT-001` | “Instale ou ative … no Onnx RT” | S1 | **ficha-semente** (T07); mensagem capturada no produto em estado correto | [ficha](../defeitos/DEF-ORT-001.md) |

Índice com todos os estados e as observações que **ainda não** são ficha:
`defeitos/INDICE-DEFEITOS.md`.

Três achados **não** viraram ficha por não serem defeito de produto (registrados no índice):
`output_file_name` invisível até “Salvar em pasta”; falha de `failed to attach` da instrumentação;
provider de fixtures do lab ausente do manifesto.

---

## 6. Comandos relevantes e exit codes

| # | Comando | RC | Log |
|---|---|---:|---|
| 1 | `scripts/t01_baixar_modelo.ps1` | 0 | `C:\Temp\sig-whisper-testes\logs\t01-download-turbo.log` |
| 2 | `scripts/t01_provisionar_modelo.ps1` | 0 | `…\logs\t01-push-turbo.log` |
| 3 | `.\gradlew.bat -PwhisperLab=true :app:assembleDebug :app:assembleWhisperlabDebugAndroidTest` | **0** nos 4 builds válidos; **1** em 2 builds intermediários (erro de compilação do teste, corrigido antes de rodar célula) | `…\logs\t01-build-lab{,2,3,4,5}.log` |
| 4 | `.\gradlew.bat -PwhisperLab=true :app:assembleWhisperlabDebugAndroidTest` (só o teste) | 0 | `t01-build-lab5.log` |
| 5 | `adb install -r` (lab, teste) | 0 | `…\logs\t01-prov{,2,3}.log` |
| 6 | `python t01_harness.py provisionar` | 0 | `t01-prov3.log` |
| 7 | `python t01_harness.py prevoo` | 0 (15/15) | `evidencias/T01/00-prevoo/75-…txt` |
| 8 | `python t01_harness.py matriz` | 0 (12 células; 4 retentadas) | `…\logs\t01-matriz.log` |
| 9 | `python t01_harness.py celulas --spec spec-t01-retry.json` | 0 | `t01-retry.log` |
| 10 | `python t01_harness.py celulas --spec spec-t01-longo.json` | 0 | `t01-longo.log` |
| 11 | `python t01_harness.py live --reps 3 …` | 0 | `evidencias/T01/celulas/live-tiny-stop/` |
| 12 | `python t01_harness.py texto --reps 3 …` | 0 | `evidencias/T01/celulas/txt-s*/` |
| 13 | `python t01_harness.py sonda-ui --rotulo p1/p2` | 0 | `evidencias/T01/celulas/ui-p*/` |
| 14 | `python t01_harness.py analisar --rodada T01` | 0 | `benchmarks/` |
| 15 | `scripts/t01_manifesto.ps1` + `-Verificar` | 0 | `manifestos/MANIFESTO-T01.sha256` |

Nenhum build/instalação com `RC != 0` foi seguido de célula (regra do prompt §0) — as duas falhas de
build no meio da rodada (`Unresolved reference 'cenario__r0'`, `getOrDefault` com tipo misto) foram
corrigidas **antes** de qualquer célula nova rodar.

---

## 7. Desvios do prompt e por quê

| # | Desvio | Motivo | Impacto |
|---|---|---|---|
| 1 | **`app/src/whisperlab/AndroidManifest.xml` criado** (único arquivo fora de `androidTest/**` e de `docs/**`) | O prompt autoriza tocar `app/src/whisperlab/**` com justificativa e mínimo. O `WhisperLabFixtureProvider` existia desde a R6/D3 e **nunca** foi declarado em manifesto: `adbd` provou `No content provider: content://br.gov.sp.pcsp.whisperlab.fixtures/…` na primeira célula. Sem isso a rota de arquivo do laboratório é inexecutável e a T01 inteira fica bloqueada. | 12 linhas, `exported=false`, sem permissão nova, só no flavor `whisperlab`. Nenhum efeito em produção. |
| 2 | Runner **novo** (`T01FileMatrixTest`) em vez de parametrizar `WhisperJobChainRealTest` | O prompt pede “reaproveite os runners existentes; não duplique infraestrutura”. A infraestrutura **foi** reaproveitada (Drive, provider, `ActivityScenario`, reflexão no mesmo idioma sancionado); o que não existia era um runner de arquivo **parametrizado por argumentos** — os existentes têm células fixas. | Nenhum runner anterior foi alterado. |
| 3 | **`process_age_ms` indisponível** | `/proc/uptime` é negado ao uid do app neste ROM (`EACCES`) — medido e registrado em `process_stat` de cada célula. | Prova de frio/quente passou a ser **do host** (`am force-stop` + `drop_caches` declarados) + `t_load_terminal_ms` + `pid` por invocação. |
| 4 | **4 células da matriz precisaram de retentativa** (`m-tiny-vulkan`, `m-base-vulkan`, `m-small-cpu`, `m-small-vulkan`) | `am instrument` falhou com `Process … failed to attach` — falha de **instrumentação**, não do produto. O harness ganhou assentamento de 2 s + 1 retentativa automática; as 4 células passaram. | Os números da matriz são do **segundo** disparo; a primeira falha fica registrada em `instrument.txt` de cada célula. |
| 5 | **S2 rodado duas vezes** | Na primeira passagem `modelA = modelB = tiny` (o harness ainda não expunha os dois rótulos), o que não testava troca de modelo. Refeito com `tiny → base`. | A segunda execução é a válida; a primeira fica nas evidências como “S2 sem troca”. |
| 6 | **P1–P3 incompletos** | Ver §9. | Declarado como pendência da T03. |
| 7 | Oráculo **corrigido no meio da rodada** | `small`/`v3Turbo` devolvem `Alpha-7` para `ALFA-SETE`; o comparador literal reprovava texto correto. Adotada a normalização do plano §6.2 (números por extenso) + `alpha`→`alfa`. | Números de WER/marcador de **todas** as células foram recalculados com a normalização final; nenhum valor antigo aparece no relatório. |

---

## 8. Confirmações obrigatórias

- **Anti-wipe:** nenhum `adb uninstall`, nenhum `pm clear`, nenhum `connectedDebugAndroidTest`/`connectedAndroidTest`.
  Instalações: 3× `adb install -r` **apenas** nos pacotes do laboratório (`br.gov.sp.pcsp.whisperlab` e `.test`).
  `INSTALL_FAILED_UPDATE_INCOMPATIBLE` não ocorreu. `pm grant` (RECORD_AUDIO/POST_NOTIFICATIONS) foi feito via `su`, não é wipe.
- **Zero alteração de produção:** SHA-256 do `base.apk` do launcher **idêntico** no início e no fim;
  nenhuma edição em `app/src/main/**`, `NativeDependencyManager.kt` ou pacotes nativos.
  `git status` do fim não mostra nenhum arquivo de produção alterado.
- **Zero publicação/commit/push:** nenhuma operação de git de escrita; nenhuma assinatura; nada enviado a R2/GitHub.
- **WIP alheio preservado:** 4 arquivos novos (todos meus), 0 alterados, 0 removidos (§2.5).
- **Sem áudio real de ocorrência:** todas as fixtures são TTS (`Microsoft Maria Desktop`, pt-BR) com texto autoral fictício.
- **Regra de “ausência de log não é evidência”:** aplicada em três pontos — (a) todo SHA da `.so` é lido do arquivo **efetivamente carregado** (`files/whisperlab-libs/libsig_whisper.so`), não do APK;
  (b) o backend “efetivo” vem de `WhisperNative.effectiveBackendKind()`, nunca do pedido;
  (c) o coletor de host rejeita `cat:`/`ls:`/`run-as:` e classifica ausência como ausência (a armadilha do rc=0 foi tratada em código: `Adb.pull_texto`).

---

## 9. Pendências e sugestões para a T02

### Pendências desta rodada (declaradas, com motivo)

1. **P3 — seletor de arquivo (DocumentsUI) pela sonda de produção: NÃO executado.**
   Bloqueio real: a tela do Whisper no launcher **não** é alcançável por `am start` (SecurityException /
   `Error type 3` — já registrado na R05) e a navegação por tile exige uma cadeia de toques que depende
   de coordenadas do grid da home, que mudam com o estado do launcher; duas tentativas por `uiautomator`
   terminaram em outra tela. O que seria necessário: (a) um `testTag`/`contentDescription` estável no
   tile do grid (mudança de produção, fora do escopo) **ou** (b) um runner de instrumentação no flavor
   de produção com o mesmo idioma do lab, executando `ACTION_OPEN_DOCUMENT` com o provider de fixtures.
   **Fica para a T03** (que já tem “automatizar o seletor” no escopo).
2. **`DEF-WCPP-005` não remedido no ao vivo** — por desenho do prompt: a matriz ao vivo é da T04.
3. **`process_age_ms`** — indisponível (EACCES em `/proc/uptime`); a prova de frio/quente é do host.
4. **`S2` rodado 2×** — a primeira passagem está preservada nas evidências e marcada como inválida.

### Sugestões para a T02 (velocidade)

- **Priorizar `v3Turbo`**: é o único modelo com RTF ≫ 1 em **todos** os backends (CPU 9,8 / Vulkan 6,7 /
  OpenCL recusado). Um áudio de 5 min nesse modelo custa ~50 min na CPU — a T02 precisa do teto de
  45 min por célula já previsto no plano §6.1 e deve medir `frio` × `quente` separadamente.
- **`OpenCL` só vale para `tiny`** e mesmo assim perde para CPU e Vulkan (RTF 2,97 × 0,24 × 0,21) e
  degrada com o modelo (`base` 6,9, `small` 18,3). Recomendação preliminar: OpenCL **não** deve ser
  default de nada nesta geração.
- **Varredura de threads** deve ser feita só na CPU e com `tiny`/`small` (os que têm RTF < 2), senão o
  tempo de parede explode.
- O harness desta rodada é reutilizável: `matriz`, `celulas --spec <json>`, `analisar` produzem o CSV/MD
  sem edição manual. Para a T02 basta um `spec` com `{frio,quente} × {curto,longo} × perfis`.

### Sugestões para a T03 (integridade do texto)

- Começar pelo **S7** (`lastSession` nulo após `recreate`) — é o único caminho medido em que o usuário
  vê texto e **não** consegue salvá-lo.
- Cobertura que faltou aqui e já está no escopo da T03: morte de processo com job em andamento, troca de
  idioma/backend entre execuções, `Compartilhar`/`Exportar` (a T01 cobriu `Copiar`), e a verificação por
  `uiautomator` (texto **publicado** na tela, não só lido na view em processo).

---

## 10. Arquivos produzidos nesta rodada

**Manifesto com SHA-256 de todos:** `manifestos/MANIFESTO-T01.sha256` (gerado por `scripts/t01_manifesto.ps1`,
conferido com `-Verificar` → `MANIFESTO_OK`).

### Documentos

| Caminho | O que é |
|---|---|
| `relatorios/RELATORIO-WHISPER-TESTES-T01.md` | este relatório |
| `benchmarks/BENCH-WHISPER-T01-SMOKE.md` | tabela consolidada (gerada do CSV) |
| `benchmarks/BENCH-WHISPER-T01-SMOKE.csv` | 39 linhas × 26 colunas |
| `defeitos/DEF-WCPP-001.md` … `DEF-WCPP-005.md` | cinco fichas |
| `defeitos/DEF-ORT-001.md` | ficha-semente da Fase B |
| `defeitos/INDICE-DEFEITOS.md` | índice + observações que ainda não são ficha |
| `fixtures/MANIFESTO-FIXTURES.md` | origem, licença, SHA-256, duração das 5 fixtures |
| `fixtures/ref-F-*.txt`, `fixtures/00-manifesto-bruto.txt` | referências textuais e manifesto bruto |
| `evidencias/T01/INDEX.md` | índice de cada arquivo de evidência e o que ele prova |

### Scripts (reutilizáveis na T02–T05)

| Caminho | O que faz |
|---|---|
| `scripts/t01_harness.py` | driver de host: `provisionar`, `prevoo`, `matriz`, `longo`, `celulas`, `texto`, `live`, `analisar`, `sonda-ui` |
| `scripts/t01_gerar_fixtures.ps1` | gera as 5 fixtures PT-BR (TTS + ffmpeg) |
| `scripts/t01_baixar_modelo.ps1` | baixa o modelo oficial do R2 e confere tamanho |
| `scripts/t01_provisionar_modelo.ps1` | envia ao launcher por USB, dono/permissão, SHA conferido |
| `scripts/t01_prevoo.ps1` | pré-voo/linha de base (`-Sufixo` para o snapshot final) |
| `scripts/t01_manifesto.ps1` | gera e confere `MANIFESTO-T01.sha256` |
| `scripts/spec-t01-retry.json`, `scripts/spec-t01-longo.json` | listas de células usadas |

### Testes (androidTest do flavor `whisperlab`)

| Caminho | O que faz |
|---|---|
| `app/src/androidTest/java/br/gov/sp/pcsp/launcher/T01FileMatrixTest.kt` | runner de **arquivo pronto** parametrizado (`fixture/model/backend/modo/threads/beam/bestOf/fa/lang/reps/cold/timeout`) + as 5 fontes do oráculo |
| `app/src/androidTest/java/br/gov/sp/pcsp/launcher/T01TextIntegrityTest.kt` | cenários S1/S2/S5/S6/S7 |
| `app/src/androidTest/java/br/gov/sp/pcsp/launcher/T01LiveStopTest.kt` | microfone vermelho com parada no meio da fala (`DEF-WCPP-001`) |

### Evidências

`evidencias/T01/00-prevoo/` (33) · `00-prevoo-fim/` (35) · `celulas/` (22 diretórios, ~230 arquivos) ·
`T01-registros-analisados.json` · `t01_texto_execucao.json` · `t01_live_execucao.json` ·
`t01_plano.json` / `t01_execucao.json`.

> Áudio (`.wav`/`.pcm`) e APKs ficam **fora do git**, em `C:\Temp\sig-whisper-testes\`.

---

## Anexo A — o harness, em uma tela

```
host (Python)                          aparelho (instrumentação, processo do lab)
─────────────                          ──────────────────────────────────────────
python t01_harness.py matriz            adb shell am instrument -e runId … 
  ├─ pré-condições (7 checagens)          → T01FileMatrixTest
  ├─ force-stop + drop_caches (frio)        ├─ WhisperLabDrive (injeção/telemetria)
  ├─ resfriamento (bateria ≤ 38 °C)         ├─ content://…fixtures/F-*.wav pela
  ├─ am instrument -e <célula> -e reps 3    │  MESMA callback do seletor SAF
  ├─ coleta VALIDADA (rejeita cat:/ls:)    ├─ transcribeSelectedMedia() REAL
  └─ WER/CER + oráculo de 5 fontes         └─ JSON por repetição + JSONL do lab
```

Porta de entrada única de cada célula: `python t01_harness.py celulas --spec <json>`, onde `json` é uma
lista de `{run_id, fixture, model, backend, reps, cold, timeout_ms, modo}`. É o que a T02 vai consumir.

---

## Anexo B — por que os números de RTF são comparáveis

`t_transcribe_ms = t_total_ms − t_load_ms`, com `t_load_ms` lido do **terminal do motor**
(`model loaded in …`, emitido por `WhisperActivity.kt:2735` a partir de `SystemClock.elapsedRealtime()`
em volta de `ensureModelLoaded`) e `t_total_ms` medido no runner (invocação → status terminal). O
`compute_ms` do próprio motor (`whisper.cpp: fases job=…`, `WhisperActivity.kt:2965-2973`) é registrado
no JSON (`t_compute_terminal_ms`) e serve de segunda testemunha; nas células desta rodada os dois
concordam dentro de poucos por cento.
