# R06b — `audio_ctx` Proporcional à Janela no `Whisper.cpp` ao Vivo (`Whisper.cpp × CPU`)

**Data:** 2026-11-24 · **Dispositivo:** PJA110 (`1164a04` USB, SM8550, Android 13) · **Flavor:** `whisperlab` (`-PwhisperLab=true`)
**Prompt:** `docs/especialista/microfones/prompts/` (R06b) · **Plano mestre:** `planos/PLANO_MESTRE_MICROFONE_VERMELHO.md` §2 (SLOs)
**Evidências:** `docs/especialista/microfones/evidencias/R06b/` (índice em `INDEX.md`)
**Relatório:** `docs/especialista/microfones/relatorios/R06b_RELATORIO.md`
**Caminho seguido:** **Caminho A (APK-only)** — a `libsig_whisper.so` já instalada suporta
`transcribeOwnedReq` + `WinMode::WINDOW` (prova em §1); nenhuma linha de C++ foi alterada.

---

## 0. Resposta curta

| Pergunta | Resposta medida |
|---|---|
| O encoder parou de rodar 30 s fixos por janela? | **SIM.** `audio_ctx` efetivo por janela: **86–636** posições (vs 1.500 fixas), 0 recusas, atestado nativo `lab_audio_ctx_janela=` em todas as células do braço novo. |
| O decode por janela ficou mais rápido? | **SIM, 3,3×.** Janela de ~8,5 s de áudio: **7.753 ms → 2.347 ms** (regime quente); RTF p50 **0,81 → 0,24**; RTF médio quente **0,86 → 0,25**. |
| A fila parou de crescer? | **SIM.** `indexHighWatermark` **4 → 1**; `lag` slope **+406 → +71 ms/s**; `lag` final **61,0 s → 13,1 s**. |
| O `stop_finalize` caiu? | **SIM.** **48,7 s → 0,58 s** (run 1) / 5,03 s (run 2) vs 52,7 s arquivado na R05. |
| O TTFT melhorou? | **NÃO.** 9,1 s → 9,7/11,2 s. O TTFT é dominado pelo **cold-start do 1º grafo** (~6,6–7,1 s nos DOIS braços), não pelo custo do encoder. |
| O texto piorou? | **SIM, em parte das janelas.** 2–4 janelas por 11 entram em **loop de repetição** com o contexto reduzido; nas demais o texto é praticamente idêntico ao braço de controle. |
| `Whisper.cpp × CPU base` é viável em live? | **AINDA NÃO.** Ver §6. O `audio_ctx` proporcional é a alavanca certa, mas sozinho não fecha TTFT/Δ_ui e introduz regressão de qualidade em janelas específicas. |
| `Whisper.cpp × CPU v3Turbo`? | **Fora de escopo, confirmado.** TTFT **133,9 s → 20,5 s** (ganho enorme), mas RTF quente **4,4** e TTFT 20,5 s. |

---

## 1. Frente 1 — auditoria da capacidade nativa (Caminho A)

### 1.1 O que já existia no fonte (nada foi recompilado)

| Peça | Arquivo | Estado |
|---|---|---|
| Derivador de contexto | `app/src/main/cpp/sig_audio_ctx.h` (`sig_audio_ctx_de_janela`) | `posicoes = ceil(n/320)`; `ctx = posicoes + ceil(posicoes/8)` (margem 12,5 %); **recusa** (`return 0`) quando `ctx > ctx_do_modelo`. |
| Aplicação no compute | `app/src/main/cpp/whisper_jni.cpp:2455-2483` | `req.win == WinMode::WINDOW` → `params.audio_ctx = sig_audio_ctx_de_janela(samples.size(), modelo_ac)` + log `lab_audio_ctx_janela=%d amostras=%lld posicoes=%lld modelo=%d`; recusa → `lab_audio_ctx_recusado` e default preservado. |
| Atestado pedido × aplicado | `whisper_jni.cpp:2529+` | `attempt_req ... win=window win_samples=<n> ... fonte=pedido aplicado_audio_ctx=<n> motivo=janela_pcm_real`. |
| Fio do pedido | `AttemptRequest.toWire()` | `;win=window;win_samples=<amostras>` (validado de novo em `sig_attempt_request.h`: `win=window` sem amostras é inválido). |
| Entrada aditiva JNI | `WhisperNative.transcribeOwnedReq` (`WhisperNative.kt:138-149`) | `attemptRequestApiVersion()` devolve **2** (`whisper_jni.cpp:2105-2107`). |

### 1.2 A `.so` REALMENTE instalada (e a de produção) suporta

Puxada por `adb exec-out run-as ... cat` (USB), símbolos por `llvm-nm -D` (NDK 27.2):

```
$ llvm-nm -D --defined-only libsig_whisper.so | Select-String 'transcribeOwnedReq|attemptRequestApiVersion'
0000000001f758b4 T Java_br_gov_sp_pcsp_launcher_WhisperNative_attemptRequestApiVersion
0000000001f7c2e8 T Java_br_gov_sp_pcsp_launcher_WhisperNative_transcribeOwnedReq
```

| Artefato | Origem | Bytes | SHA-256 |
|---|---|---:|---|
| `libsig_whisper.so` do lab | `files/whisperlab-libs/` (`br.gov.sp.pcsp.whisperlab`) | 64.570.368 | `e937ed6b0737cd5c2ca123a19817e21b74846f43517c25f035de94af4f9e0723` |
| `libsig_whisper.so` do pacote nativo **v15** | `no_backup/native_dependencies/15-arm64-v8a/lib/` (`br.gov.sp.pcsp.launcher`) | 64.570.368 | **idêntico** (`e937ed6b…`) |

Corroboração em runtime: o `cell_header` de TODAS as células R06b carrega
`producer_id = e937ed6b0737cd5c…` — a lib que rodou é exatamente a auditada.
Strings de diagnóstico presentes no binário: `lab_audio_ctx_janela` (1×),
`lab_audio_ctx_recusado` (2×), `win_samples` (4×), `janela_pcm_real` (1×).

**Conclusão da Frente 1:** `transcribeOwnedReq` + `WinMode::WINDOW` estão
presentes e funcionais na lib em uso **e** na do produto (v15). Nenhum bug
observado. ⇒ **Caminho A**, sem build nativo, sem `verify-native-dependencies`,
sem publicação no R2 e sem re-assinatura.

---

## 2. Frente 2 — integração no caminho ao vivo (APK-only)

### 2.1 O que mudou

| Arquivo | Mudança |
|---|---|
| `app/src/main/java/.../LiveAudioCtxWindow.kt` **(novo)** | Seam PURO: `amostrasDaJanela(bytes)` (PCM16 ⇒ `/2`), `amostrasParaPedido(bytes, janelaLigada)`, `pedido(base, amostras)` (liga `WinMode.WINDOW` sem sobrescrever escolha explícita do lab), **espelho de `sig_audio_ctx_de_janela`** (`posicoes`/`ctxDeJanela` com a recusa acima do modelo) e `semJanela`/`somenteJanela` para o fallback. |
| `WhisperSessionController.kt` | `transcribeAndStatus(..., audioCtxWindowSamples: Long = 0L)`; o pedido da tentativa passa por `LiveAudioCtxWindow.pedido(...)`; no `UnsatisfiedLinkError` de `transcribeOwnedReq` o teste de equivalência é feito **sem a janela** (janela é otimização) e a transcrição cai em `transcribeOwned` com `audio_ctx` default; contexto LITERAL do lab continua recusado (`UNSUPPORTED`). |
| `WhisperActivity.kt` | **Prévia** (`transcribeLivePreviewCpp`) e **definitivo** (`transcribeLiveChunk`) passam `audioCtxWindowSamples = LiveAudioCtxWindow.amostrasParaPedido(pcm.size, !WhisperLabSeams.audioCtxWindowOff())`. **Arquivo/lote e o passe de reparo ficam no default** (decisão: comparabilidade limpa com a R05). |
| `WhisperLabSeams.kt` (lab + `loader-prod`) | `audioCtxWindowOff()` — braço de controle A/B no MESMO binário (lab); no APK normal é **sempre `false`** (produção nunca desliga a janela). |
| `WhisperLabDrive.kt` | `audioCtxWindowOff` (reset entre células). |
| `app/src/androidTest/.../R05LiveMatrixTest.kt` | Args `-e prefix` (runId sem colidir com a R05) e `-e audioctx window|default` (braço); células novas `cpp-cpu-base-c2-c3` e `therm-c2-cpp-base`. |
| `MODULE-MAP.md` | 1 linha para `LiveAudioCtxWindow.kt`. |

### 2.2 Retrocompatibilidade e segurança (contratos testados)

`app/src/test/java/.../R06bAudioCtxLiveTest.kt` — **17 testes**, 0 falhas:

1. Amostras = bytes/2 (2 s, 8 s, 9 s, 11 s) e tamanhos inválidos ⇒ 0.
2. Prévia (2–8 s) e definitivo (2–11 s) pedem `WinMode.WINDOW` com as amostras medidas.
3. Pedido explícito do lab (literal ou janela já pedida) **nunca** é sobrescrito (mesma instância).
4. Caminho de ARQUIVO ⇒ `win=default`, sem chave `win_samples`.
5. Espelho exato do nativo: 2 s→113, 9 s→507, 11 s→619; **recusa** 30 s (480.000 amostras ⇒ 1.688 > 1.500) e 420.000→1.478 aceito.
6. Fio: `;win=window;win_samples=<n>;` e `validate()==null`.
7. Controller: as DUAS chamadas ao vivo enviam `win_samples=48000` e `144000`.
8. **Fallback**: lib sem `transcribeOwnedReq` ⇒ texto entregue, `transcribeOwned` chamado 1×, **sem exceção** e sem `UNSUPPORTED`; log `audio_ctx proporcional a janela indisponivel`.
9. Lib sem a entrada aditiva **ainda RECUSA** contexto literal (`UNSUPPORTED`, 0 inferências na rota legada).
10. Contrato de fonte: os dois sítios ao vivo do `WhisperActivity` passam a janela e o reparo **não**.
11. Braço de controle: `audioCtxWindowOff()` = `false` em produção ⇒ janela sempre ligada.

---

## 3. Frente 3 — método da medição no PJA110

- **A/B no MESMO binário e no mesmo dia**: `-e audioctx window` (novo) × `-e audioctx default` (`audio_ctx = 0`, comportamento R05). Isso remove a confusão build/termo entre "antes" e "depois".
- **Validação do controle**: o braço `default` reproduziu a célula arquivada da R05 **bit a bit** — `r05-cpp-cpu-base-c2-c1.txt` e `r06b-ctx0-cpp-cpu-base-c2-c1.txt` são **idênticos** (1.170 chars) e as métricas batem (TTFT 9.127 vs 9.144; `hw` 4 vs 4; `lag` slope +435 vs +406 ms/s).
- **RTF por janela** (`rtf_windows.py`): RTF = `wall_ms / (decode_samples/16000·1000)`; estatística no **regime quente** (a 1ª janela paga alocação/threads do 1º grafo em ambos os braços: 6,6–7,1 s).
- **WER no método da R05** (`wer_r06b.py`): tokens `[a-zà-úâêîôûãõç]+`, marcadores `[...]` do fixture removidos, ref × N com **N da volta mais próxima** (`hip/ref`). O método foi **validado contra os quatro números publicados** da R05: B0 **76,11 %**, C1 **69,44 %**, C2 **59,44 %**, C2_700 **56,67 %** (reprodução exata). Para comparar braços, **N é fixo por célula** (vindo do braço de controle) — ΔWER não pode virar artefato de comprimento do hyp.
- **WER simétrico** (`/max(|ref|,|hyp|)`): auxiliar, robusto à diferença de COBERTURA (o braço com fila saudável entrega mais áudio no mesmo tempo).
- Cada célula: JSONL do lab (`files/art-lab/c3-<run>.jsonl`), fulltext, logcat integral (4,1–4,3 MB no térmico) e `analyze_live_metrics.py --ref … --hip …`.
- Sem `connectedDebugAndroidTest` contra `br.gov.sp.pcsp.launcher`, sem `adb uninstall`, sem download de modelo, só `install -r` do flavor `whisperlab`.

---

## 4. Comparativo antes × depois — `Whisper.cpp × CPU base`

### 4.1 Cenário 1 — fala contínua 75 s (`C2`), beam=1/bestOf=1

| Métrica | R05 arquivado (`audio_ctx=0`) | A/B hoje `ctx0` (controle) | **R06b `window`** | Δ (controle → window) |
|---|---:|---:|---:|---|
| `audio_ctx` efetivo | 1.500 (fixo) | 1.500 (fixo) | **86–636** | −79 % a −94 % |
| TTFT (`first_visible_ms`) | 9.127 | 9.144 | 9.664 / 11.205 | **+0,5 a +2,1 s** (pior) |
| `Δ_ui` p50 / p95 | 9.455 / 19.098 | 13.271 / 18.414 | **3.780 / 8.997** | −9,5 s / −9,4 s |
| `lag` p50 / final | 30.728 / 65.143 | 31.286 / 61.020 | **7.734 / 13.089** | −23,6 s / −47,9 s |
| `lag` slope | +435 ms/s | +406 ms/s | **+71 / +102 ms/s** | fila deixa de crescer |
| fila `hw` | 4 | 4 | **1** | −3 |
| fila p95 (bytes) | 399.744 | 412.944 | 236.800 | −43 % |
| `stop_finalize_ms` | 52.670 | 48.659 | **583** / 5.026 | −48,1 s |
| publicações / chars | 12 / 1.170 | 12 / 1.170 | 20 / 1.419 | +21 % de texto entregue |
| RTF quente p50 | — | **0,81** | **0,24** | **−70 %** |
| wall por janela (quente) | — | **7.753 ms** | **2.347 ms** | **3,3× mais rápido** |
| WER@N2 / WER simétrico | 59,44 % / 57,22 % | 59,44 % / 57,22 % | **73,89 % / 58,59 %** | +14,45 pp / +1,37 pp |

Leitura: a fila **para de crescer**, o decode cai ~3,3×, o `stop_finalize` sai de ~50 s para
sub-segundo, e 21 % mais áudio é transcrito no mesmo tempo. O WER@N2 sobe porque o braço novo
**entrega mais texto** (227 palavras vs 187) — e parte desse texto excedente é **loop de
repetição** (§4.5). O WER simétrico (58,59 vs 57,22) mostra que, descontada a cobertura, a
qualidade global é praticamente a mesma.

### 4.2 Cenário 2 — pausas curtas 60 s (`C2`)

| Métrica | `ctx0` (controle) | **`window`** | Δ |
|---|---:|---:|---|
| TTFT | 8.943 | **3.104** | −5,8 s (**PASS** ≤ 3,0? 3,10 → WARN) |
| `Δ_ui` p50 / p95 | 12.447 / 45.111 | **6.876 / 12.706** | −4,5 s / −32,4 s |
| `lag` p50 / final / slope | 47.588 / 71.064 / +506 | **11.147 / 17.950 / +200** | fila controlada |
| fila `hw` | 5 | **2** | −3 |
| `stop_finalize_ms` | 58.650 | **5.527** | −53,1 s |
| chars / palavras | 715 / 108 | **1.446 / 229** | +102 % de texto |
| RTF quente p50 | 0,96 | **0,23** | −76 % |
| WER@N2 / simétrico | **34,26 %** / 34,26 % | 130,56 % / **61,57 %** | +96,3 pp / +27,3 pp |

Este é o cenário que expõe o problema: o controle **não cobre os 60 s** (108 palavras contra
142 da referência), então o WER@N2 dele é artificialmente baixo (basicamente deleções); o braço
novo cobre tudo e **insere 87 palavras** — a maior parte em **loops** (§4.5).

### 4.3 Cenário 3 — ruído 60 s (`C2`)

| Métrica | `ctx0` (controle) | **`window`** | Δ |
|---|---:|---:|---|
| TTFT | 8.728 | **6.753** | −2,0 s |
| `Δ_ui` p50 / p95 | 13.649 / 40.219 | **4.498 / 8.545** | |
| `lag` p50 / final / slope | 41.023 / 57.810 / +439 | **6.010 / 12.864 / +38** | |
| fila `hw` | 3 | **1** | |
| `stop_finalize_ms` | 45.641 | **354** | −45,3 s |
| chars / palavras | 857 / 133 | 808 / 126 | −4 % |
| RTF quente p50 | 0,65 | **0,22** | −66 % |
| WER@N3 / simétrico | 81,20 % / 71,43 % | **72,65 % / 67,46 %** | **−8,55 pp / −3,97 pp** |

Em ruído o braço novo é **melhor também em qualidade** (−8,55 pp): sem fila, as janelas boas
são decodificadas em ordem e o texto não é cortado.

### 4.4 Cenário 4 — parada no meio da frase (`c2-c4-stop2`, 4,5 s)

| Métrica | R05 arquivado | **R06b `window`** | Δ |
|---|---:|---:|---|
| TTFT | 8.216 | **3.038** | −5,2 s |
| `stop_finalize_ms` | 9.045 | **1.499** | −7,5 s |
| `lag` p50 / final | 7.781 / 9.424 | **1.838 / 1.838** | −5,9 s / −7,6 s |
| fila `hw` | 1 | **1** | = |
| WER@N1 | 60,00 % | 60,00 % | **=** (sem perda de cauda) |

Sem perda da última frase e sem dreno pós-stop: a cauda é liberada em **1,5 s** (SLO ≤ 3,0 s).

### 4.5 O achado que impede o PASS: loops de repetição em janelas específicas

A comparação **jANELA A JANELA** (mesmo `window_index`, mesmo PCM, mesmo beam/bestOf — só o
`audio_ctx` muda) mostra dois grupos:

| Célula | janelas decodificadas nos 2 braços | texto praticamente idêntico | janelas com loop |
|---|---:|---:|---:|
| `cpp-cpu-base-c2-c1` | 11 | 9 | **2** (i=5: 12→27 palavras; i=10: 17→34) |
| `cpp-cpu-base-c2-c2` | 11 | 7 | **4** (i=2: 12→**89**; i=7: 12→34; i=8: 10→19; i=9: 11→22) |

Exemplo real (`c2`, `window_index=2`, 7,06 s de áudio, idêntico nos dois braços):

```
ctx0   (wall 6.625 ms): "vestígios. Em seguida, ouviu as testemunhas e anotou os dados
                         dos envolvidos. ouvidos. O perito foi acionado ..."
window (wall 2.892 ms): "vestíangios. Em seguida, ouviu as testemunhas e anotou os dados
                         dos envolvidos.  Em seguida, ouviu as testemunhas e anotou os dados
                         dos envolvidos.  (... 7× ...) ouvidos. O perito foi acionado ..."
```

Mecanismo (hipótese sustentada pelo código, **não** provada por instrumentação nesta rodada):
com `audio_ctx = 0` o whisper usa 1.500 posições e o mel é preenchido até ~30 s, então uma
janela de 7 s chega ao decoder **com silêncio de cauda**. Com `ctxDeJanela` a fatia é
`2·n_ctx` quadros de mel **sem** essa cauda (`whisper.cpp`, `log_mel_spectrogram`/encoder:
`i1 = min(mel_offset + 2*n_ctx, mel.n_len)`) — o decoder, treinado com 30 s, completa a
"duração esperada" repetindo o último segmento. As janelas afetadas são as que terminam em
silêncio/pausa.

**Consequência para o veredito:** o critério de rejeição do Plano Mestre cita explicitamente
"duplicações/cortes sistemáticos"; 4 janelas em 11 é sistemático **na célula `c2`**. É a razão
para o WER@N2 de 130,56 % e para a classificação de qualidade não ser PASS.

### 4.6 Estabilidade térmica — `therm-c2-cpp-base` (contínuo 225 s = 3 min 45 s)

| item | valor |
|---|---|
| Bateria / temperatura | **100 %**; **28,8 °C (início) → 29,0 °C (meio, 02:18) → 29,6 °C (fim)** ⇒ **+0,8 °C**, sem throttling |
| janelas / publicações | 31 / 32 (36 % mais publicações que a térmica ORT da R05) |
| texto final | 3.967 chars / 641 palavras (cobre ~7,1 blocos de referência dos ~7 que os 225 s contêm) |
| RTF por terço | 1,013 (1ª janela fria) → **0,312** → **0,339** ⇒ **sem degradação** |
| `Δ_ui` p50 / p95 | 5.944 / 14.851 ms |
| `lag` p50 / final / slope | 11.481 / 18.208 / **+24 ms/s** (deriva ≈ 0,5 %) |
| fila `hw` / p95 | **2** / 292.384 B (não cresce no fim) |
| `stop_finalize_ms` | 6.045 (dreno do resto da fila no Parar; ~7 janelas pendentes) |
| WER@N7 (régua do bloco×7) | 74,13 % (patamar do `base` neste áudio; a térmica não é teste de qualidade) |

**PASS térmico**: nenhuma deriva monotônica, `hw` estável em 2, temperatura +0,8 °C.

### 4.7 Sanidade `Whisper.cpp × CPU v3Turbo` (`r06b-cpp-cpu-turbo-c2-c1`)

| Métrica | R05 (`audio_ctx=0`) | **R06b `window`** |
|---|---:|---:|
| TTFT | **133.923 ms** | **20.458 ms** (−85 %) |
| `audio_ctx` efetivo | 1.500 | 86 / 592 / 619 |
| RTF por janela | — | 10,5 (1ª, 1,52 s) / **4,4** (10,5 s) |
| fila `hw` | — | 8 |
| terminal | publicou 2× e travou no dreno | cancelado pelo runner no teto (2 publicações, texto de 1 char) |

O `audio_ctx` proporcional **corta 113 s de TTFT** do v3Turbo, mas **RTF 4,4 na janela em
regime** mantém o modelo **fora** de qualquer SLO de live em CPU. Nenhuma mudança de veredito.

---

## 5. Classificação contra os SLOs do Plano Mestre §2

`Whisper.cpp × CPU base` está na classe **"rápidos"** da tabela do Plano Mestre
(`ORT NPU, ORT CPU tiny/base, CPP tiny/base/Vulkan`). A R05 julgou essa célula pela coluna
"pesados"; aqui as duas colunas são dadas para não esconder a régua.

| SLO (Plano Mestre §2) | meta "rápidos" | meta "pesados" | R05 (`ctx0`) | **R06b (`window`)** | classificação |
|---|---|---|---|---|---|
| TTFT | ≤ 3,0 s | ≤ 5,0 s | 9,1 s | 9,7–11,2 s (c1) / 3,1 s (c2) | **FAIL** — e o braço novo não ajuda (cold-start) |
| `Δ_ui` fala contínua | p50 ≤ 2,5 / p95 ≤ 4,0 s | p50 ≤ 4,5 / p95 ≤ 7,5 s | 9,5 / 19,1 s | **3,8 / 9,0 s** | **WARN** — cumpre a meta "pesado" de p50, erra p95 nas duas classes (era FAIL em ambas) |
| `lag` e fila | p95 ≤ 4,0 s; `hw` ≤ 2; deriva ≈ 0 | sem crescimento; `hw` ≤ 3 | p95 60,8 s; `hw` 4; +435 ms/s | p95 16,2 s; **`hw` 1**; **+71 ms/s** | **WARN** — fila e deriva PASSAM; `lag` p95 acima da meta rápida |
| **RTF (critério da R06b)** | **< 0,80** | — | 0,81 p50 / 1,18 médio | **0,24 p50 / 0,25 médio** | **PASS** |
| WER | ΔWER ≤ +1,0 pp vs `B0` | idem | `C2` 59,44 % vs `B0` 76,11 % = −16,7 pp | 73,89 % vs `B0` 76,11 % = **−2,2 pp** | **WARN** — pela letra do SLO passa (−2,2 pp), mas há **duplicações em 2–4 janelas/11** ⇒ critério de rejeição "duplicações sistemáticas" tocado no `c2` |
| Parada | `stop_finalize` ≤ 3,0 s; 0 % perda de cauda | ≤ 6,0 s | 52,7 s (**FAIL**) | **0,58 s** (c1 run 1) / 5,03 s (run 2) / **1,50 s** (c4) | **PASS** (run 1 e c4) / WARN (run 2) |
| Estabilidade | `hw` estável, sem deriva, sem ANR | idem | fila crescente | `hw` 1–2, slope +24…+102 ms/s, 0 ANR, 0 reescrita de `COMMITTED` | **PASS** |

### Classificação final da célula

> **`Whisper.cpp × CPU base` com `audio_ctx` proporcional à janela = WARN.**
> É a **primeira configuração de `Whisper.cpp` em live que não cresce fila** e que cabe no
> orçamento de tempo real por janela (RTF 0,24 vs 0,81). Não é PASS porque (a) TTFT continua
> ~9,7 s — fora de qualquer SLO — e (b) a redução do contexto introduz **loops de repetição**
> em uma minoria sistemática de janelas.

---

## 6. Veredito sobre a viabilidade do `Whisper.cpp × CPU` em live

1. **A hipótese da Fase 3 estava certa na direção e no tamanho.** O encoder de 30 s fixos era o
   gargalo dominante do `Whisper.cpp` em live: com o contexto da janela o decode por janela cai
   **7,75 s → 2,35 s** (3,3×) e a fila deixa de crescer. O custo de encoder reduzido explica
   ~70 % da parede por janela.
2. **O que sobra é o que o `audio_ctx` NÃO ataca**: (a) TTFT/cold-start do 1º grafo (~6,6–7,1 s
   presentes nos DOIS braços) e (b) o decode em si (RTF quente 0,24 ⇒ ~2,3 s por janela de 9 s,
   com fila `hw=1` mas `lag` p50 de 7,7 s acumulado).
3. **`Whisper.cpp × CPU base` NÃO está aprovado para live no PJA110.** Não por fila/RTF (isso
   agora passa), mas por TTFT e por regressão de qualidade em janelas de pausa.
4. **`Whisper.cpp × CPU v3Turbo` continua fora de escopo** (RTF 4,4 em regime; TTFT 20,5 s,
   mesmo com −85 %).
5. **Recomendação técnica objetiva para a próxima rodada (não autorizada aqui):** manter o
   `audio_ctx` proporcional e acrescentar **cauda de silêncio** ao contexto — piso mínimo de
   contexto (ex.: `max(ctx_janela, 768)` ≈ 15 s) **ou** `posicoes = ceil((n + 10 s·16000)/320)`
   — que é exatamente o que o decoder espera; re-medir as mesmas 4 células e o pareado por
   janela (`compare_paired_windows.py`) antes de qualquer promoção.
6. **Para o produto o caminho APK-only está pronto e seguro**: a janela viaja no pedido, o
   fallback para lib antiga é sem perda funcional, e o mecanismo de controle A/B é inerte no
   APK de produção.

---

## 7. Artefatos

`docs/especialista/microfones/evidencias/R06b/` — ver `INDEX.md` (JSONLs, `hip-*.txt`,
`*_metrics.json`, `rtf-*.json`, `wer-*.json`, `paired-*.json`, `native-audio-ctx-*.txt`,
`logcat-*.txt`, `thermal-*.txt`, gates e scripts de análise).
