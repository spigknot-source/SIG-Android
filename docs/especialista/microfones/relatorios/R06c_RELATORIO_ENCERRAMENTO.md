# R06c — Relatório de encerramento (`audio_ctx` desligado no definitivo do `Whisper.cpp`)

**Data:** 2026-11-24 06:31–06:57 (America/Sao_Paulo) · **Dispositivo:** PJA110 (`1164a04` USB, SM8550, Android 13)
**Escopo:** APK-only · **Sem** alteração nativa/C++ · **Sem** regenerar ZIPs · **Sem** baixar modelos
**Decisão do usuário:** Opção A aprovada (fechamento seguro imediato) + instalação no PJA110 para teste manual.
**Evidências:** `docs/especialista/microfones/evidencias/R06c/` (índice: `INDEX.md`)
**Antecessor:** `R06b_RELATORIO.md` (benchmark `R06b_AUDIO_CTX_WHISPER_CPP.md`)

---

## 0. Resumo executivo

| Frente | Estado | Resultado |
|---|---|---|
| 1 — Desligar `WinMode.WINDOW` nos chunks definitivos | **fechada** | `transcribeLiveChunk` voltou ao default seguro (`audio_ctx = 0`). `WinMode.WINDOW` ficou **só** na prévia descartável (`transcribeLivePreviewCpp`) — 1 sítio, travado por teste. 3 arquivos tocados, **0 linha de C++**. |
| 2 — Gates obrigatórios | **fechada** | **6/6 com exit 0**: `testDebugUnitTest` (**1818 testes**, 0 falhas, 3 skipped), `lintDebug`, `assembleDebug`, `-PwhisperLab=true assembleDebug`, `validate-agent-harness.tests.ps1 -Quiet`, `check-module-map.ps1 -Quiet`. |
| 3 — Instalação segura no PJA110 | **fechada** | `adb -s 1164a04 install -r` → **Success**. `lastUpdateTime` **2026-11-24 06:51:43**, `firstInstallTime` **preservado** (23/11 16:54:30). **1.254.892 KB** (~1,20 GiB) de modelos/nativos com manifesto **byte-a-byte idêntico** antes × depois (SHA-256 do manifesto igual). Nenhum `uninstall`/`pm clear`. |

**Conclusão:** o produto está no **estado seguro** para teste manual — o texto final não herda os loops de
repetição que a R06b mediu (WER@N2 34 % → 130 %), e o ganho de RTF fica restrito às prévias que o usuário
nem vê. APK debug instalado in-place no PJA110, dados e modelos intactos.

---

## 1. Frente 1 — `WinMode.WINDOW` desligado no definitivo

### 1.1 O que foi decidido

A R06b provou duas coisas ao mesmo tempo:

* o ganho é grande — decode por janela **7.753 → 2.347 ms (3,3×)**, RTF p50 **0,81 → 0,24**, fila `hw` **4 → 1**,
  `stop_finalize` **48,7 s → 0,58 s**;
* o custo é inaceitável no texto final — com o contexto reduzido, **2–4 de 11** janelas definitivas entram em
  **loop de repetição** e o **WER@N2 sobe de 34 % para 130 %**.

A assimetria que resolve o impasse: **a prévia é descartável**. `transcribeLivePreviewCpp` alimenta só o
parcial transitório da tela e **nunca entra no `LiveTextCommitter`** — um loop ali desaparece no recorte
seguinte. O chunk definitivo é o oposto: ele é a fonte do texto que vai para o usuário.

Por isso o fechamento seguro move a alavanca **para o único lugar onde ela é grátis**:

| Caminho | `audio_ctx` | `WinMode.WINDOW` | Justificativa |
|---|---|---|---|
| `transcribeLivePreviewCpp` (prévia 2–8 s) | proporcional à janela | **SIM** | descartável, nunca committada |
| `transcribeLiveChunk` (definitivo 2–11 s) | **0 → 1.500 posições** | **NÃO** | é o texto final; loops inaceitáveis |
| `transcribeLiveRepairPcm` (reparo) | default | NÃO | já era default desde a R05 |
| caminho de arquivo / lote | default | NÃO | nunca teve janela medida |

### 1.2 Arquivos alterados

| Arquivo | Tipo | Mudança |
|---|---|---|
| `app/src/main/java/br/gov/sp/pcsp/launcher/WhisperActivity.kt` | código | remove `audioCtxWindowSamples = …` do `transcribeLiveChunk`; KDoc dos dois sítios |
| `app/src/main/java/br/gov/sp/pcsp/launcher/LiveAudioCtxWindow.kt` | KDoc | documenta que o produto aplica `WinMode.WINDOW` **só nas prévias** |
| `app/src/test/java/br/gov/sp/pcsp/launcher/R06bAudioCtxLiveTest.kt` | teste | contrato passa a exigir **exatamente 1** sítio + proíbe janela no definitivo/reparo/arquivo |

Nenhum outro arquivo de produção, teste, C++, Gradle ou de dependências nativas foi tocado (§4).

### 1.3 Diff resumido — `WhisperActivity.kt` (`transcribeLiveChunk`, linhas 7045–7060)

```diff
                     liveSettings.vadModelPath,
-                    chunkCallback,
-                    // R06b — audio_ctx PROPORCIONAL à janela DEFINITIVA
-                    // (2–11 s): o encoder deixa de rodar os 30 s fixos
-                    // (`audio_ctx = 0` → 1.500 posições) e passa a cobrir só as
-                    // amostras enviadas (R05: RTF 1,0–1,7× e fila `hw=4–7`).
-                    audioCtxWindowSamples = LiveAudioCtxWindow.amostrasParaPedido(
-                        pcm.size,
-                        !WhisperLabSeams.audioCtxWindowOff()
-                    )
+                    chunkCallback
+                    // R06c — a janela DEFINITIVA (2–11 s) fica no DEFAULT SEGURO
+                    // (`audio_ctx = 0` → 1.500 posições), SEM `WinMode.WINDOW`.
+                    // A R06b provou que o contexto reduzido é 3,3× mais rápido
+                    // (RTF p50 0,81 → 0,24), mas degenera em LOOPS DE REPETIÇÃO
+                    // em 2–4/11 janelas definitivas (WER@N2 34 % → 130 %). No
+                    // texto final isso é inaceitável: a Otimização do encoder
+                    // volta ao default e o ganho de RTF fica só na PRÉVIA
+                    // descartável (`transcribeLivePreviewCpp`, que nunca entra no
+                    // `LiveTextCommitter`).
                 )
```

Diff isolado completo (frente 1, Activity): `evidencias/R06c/frente1-whisperactivity.diff`.
O `git diff` contra `HEAD` **não** serve como recorte desta rodada: o arquivo já vinha modificado pelo WIP
das rodadas R01–R06b (1.106 inserções contra o `HEAD`). O diff acima é reconstruído a partir do estado
armazenado (antes) × arquivo atual (depois), e cobre **apenas** a mudança da R06c.

O sítio da prévia **permaneceu** e ganhou o comentário que explica por que ele é o único:

```kotlin
// R06c — ESTE é o ÚNICO sítio com `WinMode.WINDOW`: a prévia
// é DESCARTÁVEL (nunca entra no `LiveTextCommitter`), então um
// loop de repetição aqui some no próximo recorte e não
// contamina o texto final. O chunk definitivo fica no default
// seguro (`audio_ctx = 0`) — ver `transcribeLiveChunk`.
audioCtxWindowSamples = LiveAudioCtxWindow.amostrasParaPedido(
    request.pcm.size,
    !WhisperLabSeams.audioCtxWindowOff()
)
```

### 1.4 Diff resumido — `LiveAudioCtxWindow.kt` (KDoc)

Título e parágrafo novo documentando o escopo real (`evidencias/R06c/frente1-liveaudioctxwindow.diff`):

```diff
- * R06b — `audio_ctx` PROPORCIONAL À JANELA no `Whisper.cpp` ao vivo.
+ * R06b/R06c — `audio_ctx` PROPORCIONAL À JANELA nas PRÉVIAS do `Whisper.cpp`
+ * ao vivo.
...
+ * ## Onde o produto aplica `WinMode.WINDOW` (R06c — fechamento seguro)
+ *
+ * O produto pede janela **apenas nas PRÉVIAS DESCARTÁVEIS** do `Whisper.cpp`
+ * (`WhisperActivity.transcribeLivePreviewCpp`, 2–8 s). É o ÚNICO sítio com
+ * `audioCtxWindowSamples = amostrasParaPedido(...)`.
+ * ...
+ * Por isso o chunk DEFINITIVO (`transcribeLiveChunk`), o passe de reparo
+ * (`transcribeLiveRepairPcm`) e o caminho de ARQUIVO continuam no default seguro
+ * (`audio_ctx = 0`, 1.500 posições). A ausência de `WinMode.WINDOW` nesses três
+ * caminhos é travada por teste (`R06bAudioCtxLiveTest`).
```

O KDoc de `amostrasParaPedido` também deixou de afirmar que "o audio_ctx acompanha a janela" em geral:
agora diz que acompanha **a janela do sítio que chamar** e que **o chunk definitivo nem chama a função**.

### 1.5 Contrato de teste (vacina formalizada)

O teste antigo (`os dois sitios ao vivo do WhisperActivity passam a janela medida`) exigia **2** sítios.
Ele foi **substituído** por dois testes que travam o novo contrato:

| Teste | O que exige |
|---|---|
| `somente a previa descartavel do WhisperActivity pede a janela medida` | **exatamente 1** ocorrência de `amostrasParaPedido`, **exatamente 1** de `audioCtxWindowOff()`, e o sítio remanescente está **dentro** do corpo de `transcribeLivePreviewCpp` |
| `chunk definitivo reparo e caminho de arquivo NAO pedem janela` | o corpo de `transcribeLiveChunk` **não** contém `audioCtxWindowSamples`/`amostrasParaPedido`/`audioCtxWindowOff`; o de `transcribeLiveRepairPcm` **não** contém nenhum dos três nem `amostrasDaJanela`; e o arquivo inteiro tem **1** atribuição de `audioCtxWindowSamples` |

O recorte do corpo usa `corpoDaFuncao(texto, nome)` — âncora no cabeçalho `private fun <nome>(` até a
próxima função irmã —, em vez de comparar strings soltas (que davam falso-verde).
Testes renomeados para não mentir: `fio da previa leva win window com as amostras` e
`controller envia janela proporcional na previa ao vivo` (o segundo agora exercita duas prévias, 3 s e 8 s).
Todos os demais testes do seam (`amostrasDaJanela`, `pedido`, `ctxDeJanela`, `semJanela`, wire, fallback
`UnsatisfiedLinkError`, recusa do contexto LITERAL, precedência do lab) **permaneceram intactos**.

**Prova RED (a vacina pega a regressão):** reintroduzi temporariamente o sítio no definitivo e rodei a suíte
focal — **2 falhas** (`chunk definitivo reparo…` e `somente a previa…`, exit 1). Restaurado o fonte e
confirmado **18/18** verdes. Logs: `evidencias/R06c/gates-test-r06b-redcheck.log` e
`gates-test-r06b-focal.log`.

---

## 2. Frente 2 — Gates

| # | Gate | Exit | Evidência | Observação |
|---|---|---:|---|---|
| 1 | `.\gradlew.bat :app:testDebugUnitTest` | **0** | `gates-test.log`, `gates-test-totais.txt` | **1818 testes** / 198 suítes / 0 falhas / 0 erros / 3 skipped — contagem lida dos `TEST-*.xml` (o stdout do Gradle não imprime total quando tudo passa) |
| 2 | `.\gradlew.bat :app:lintDebug` | **0** | `gates-lint.log` | 2m52s, com `-Dorg.gradle.jvmargs="-Xmx3g -XX:MaxMetaspaceSize=768m"` |
| 3 | `.\gradlew.bat :app:assembleDebug` | **0** | `gates-assemble.log` | `app-debug.apk` 11.106.370 B |
| 4 | `.\gradlew.bat -PwhisperLab=true :app:assembleDebug` | **0** | `gates-assemble-lab.log` | `app-whisperlab-debug.apk` 11.556.626 B |
| 5 | `& .\scripts\tests\validate-agent-harness.tests.ps1 -Quiet` | **0** | `gates-harness.log` | saída vazia, como exige o contrato `-Quiet` |
| 6 | `& .\scripts\check-module-map.ps1 -Quiet` | **0** | `gates-modmap.log` | saída vazia |

Contagem total JVM: **1818 testes** (a R06b tinha 1.817 — a R06c soma **+1** porque o teste único da
seção 7 virou **dois**; o arquivo `R06bAudioCtxLiveTest` passou de 17 para **18 casos**).

### 2.1 Nota de ambiente (não é falha de código)

Os gates 5 e 6 **falharam na primeira execução** com `missing config key GIT_CONFIG_KEY_0` → `git` saía 128
(`etapa git-diff-check falhou`). Causa: o shell desta sessão herda `GIT_CONFIG_COUNT=10` com
`GIT_CONFIG_VALUE_*` **sem** os `GIT_CONFIG_KEY_*` correspondentes — qualquer invocação do `git` aborta.
Removidas essas variáveis no processo do gate, ambos passaram com exit 0 e sem saída. Está registrado em
`evidencias/R06c/gates-resumo.txt` para quem reexecutar não confundir com regressão.

---

## 3. Frente 3 — Instalação no PJA110

### 3.1 Estado antes

| Item | Valor |
|---|---|
| transportes | USB `1164a04` **e** wireless `100.114.88.45:5555` (usei o **USB**) |
| versão instalada | `versionCode=82`, `versionName=1.519` |
| `lastUpdateTime` | 2026-11-23 16:54:30 |
| `firstInstallTime` | 2026-11-23 16:54:30 |
| dados privados | `no_backup/native_dependencies/15-arm64-v8a` (145.487 KB), `no_backup/whisper-npu/3` (965.083 KB), `no_backup/qairt/v1` (144.319 KB) |
| dados externos | `/sdcard/SIG/{Whisper 21, Prompts 13, Granite Speech 45, Nomes, Servidores}` |

O comando usado foi **exclusivamente**:

```
adb -s 1164a04 install -r app\build\outputs\apk\debug\app-debug.apk
  → Performing Streamed Install
  → Success      (exit 0)
```

**Nenhum** `adb uninstall`, **nenhum** `pm clear`, **nenhum** `connectedDebugAndroidTest`. Não houve
`INSTALL_FAILED_UPDATE_INCOMPATIBLE` (não houve troca de assinatura), então não foi necessário parar.

### 3.2 Estado depois

| Item | Antes | Depois | Leitura |
|---|---|---|---|
| `versionCode` / `versionName` | 82 / 1.519 | **82 / 1.519** | mesmo pacote, atualização in-place |
| `lastUpdateTime` | 23/11 16:54:30 | **24/11 06:51:43** | instalação efetiva |
| `firstInstallTime` | 23/11 16:54:30 | **23/11 16:54:30** | **preservado** ⇒ não foi instalação limpa |
| `codePath` | `…~~b8QtGpaQ…` | `…~~DCcJyiFa…` | diretório novo de código (normal) |
| SHA-256 do `base.apk` no aparelho | — | `3f083f72…6c4a2` | **idêntico** ao APK local |
| modelos + nativos (manifesto) | `8CCB3EBD…F3EC5` | `8CCB3EBD…F3EC5` | **byte-a-byte igual** |
| payloads após abrir o app | — | `8CCB3EBD…F3EC5` | o launch **não** tocou em modelos/nativos |

Evidências: `device-pre-install.txt`, `device-dados-pos-install.txt`, `device-payloads-antes.txt`,
`device-payloads-depois.txt`, `device-payloads-pos-launch.txt`, `device-install.log`,
`device-apk-verificacao.txt`.

### 3.3 Prova no binário instalado (não só no build)

Puxei o `base.apk` **do aparelho** (SHA-256 igual ao build) e rodei `dexdump -d` nos 6 `classes*.dex`:

| Medida | Resultado |
|---|---|
| invokes de `LiveAudioCtxWindow.amostrasParaPedido/amostrasDaJanela` | **2**: 1 dentro do próprio `amostrasParaPedido` (chama `amostrasDaJanela`) + **1 em `transcribeLivePreviewCpp`** |
| invokes de `WhisperLabSeams.audioCtxWindowOff` | **1**: em `transcribeLivePreviewCpp` |
| `transcribeLiveChunk` | presente no dex, **sem** invoke de janela nem do braço de controle |
| `transcribeLivePreviewCpp`, `transcribeLiveRepairPcm` | presentes no dex |

Ou seja: **o APK que está rodando no PJA110 carrega o fechamento da Frente 1**. Arquivo:
`device-dex-callsites.txt`.

### 3.4 Smoke test

App aberto (`am start -n br.gov.sp.pcsp.launcher/.MainActivity`) → `pid=31487`, **0** ocorrência de
`FATAL EXCEPTION` / `UnsatisfiedLinkError` no `logcat` (`-b crash` vazio) e modelo/nativos intactos após o
launch. Aparelho devolvido ao launcher (`KEYCODE_HOME`).

---

## 4. Confirmações de escopo

* **Zero alteração nativa/C++.** `git status --porcelain -- app/src/main/cpp native-dependencies
  NativeDependencyManager.kt QairtDependencyManager.kt` → **vazio**; `git diff --stat` do mesmo escopo →
  **vazio**. `app/src/main/cpp/whisper_jni.cpp` segue com mtime **2026-10-31 19:56** (não tocado).
  Evidência: `escopo-sem-alteracao-nativa.txt`.
* **`NativeDependencyManager.kt` intocado** ⇒ nenhum ZIP nativo foi regenerado nem republicado; o pacote
  v15 do R2 continua sendo o usado e o app valida SHA-256 como antes.
* **Nenhum download de modelo** — o app já tinha tudo instalado; o launch não disparou download
  (manifesto de payloads inalterado após abrir).
* **WIP alheio preservado:** a árvore segue com 29 arquivos modificados e 87 não rastreados **anteriores a
  esta rodada** (R01–R06b, NPU R134/R135, Granite E7). **Nenhum** `git add`, **nenhum** commit, **nenhum**
  push, **nenhum** stash e **nenhuma** reversão de arquivo alheio. As únicas escritas no repositório foram os
  3 arquivos da Frente 1 + os artefatos de documentação da R06c.
* **`O:\` (SMB do celular) não foi usado** — não era necessário (instalação direta via USB) e o arquivo lá é
  o canal de release; o APK desta rodada está em `app\build\outputs\apk\debug\app-debug.apk`
  (SHA-256 `3F083F72A3232F4D09DE2E4BBE7E5672A82BEBD90C67EEE4930BE1937736C4A2`).

---

## 5. Roteiro de teste manual no aparelho (3 passos)

O app já está instalado e atualizado no PJA110 (`1164a04`). Para validar o microfone vermelho:

1. **`Onnx RT small` com fala contínua (~60 s).** Abra *Ferramentas → Oitiva*, escolha `Onnx RT small`,
   toque no **microfone vermelho** e fale sem parar por cerca de um minuto, com o texto aparecendo no quadro.
   O que observar: o texto acompanha a fala sem travar e **sem repetir a mesma frase em sequência** no
   texto final.
2. **Pausa curta no meio (2–3 s) e retomada.** Pare de falar por 2–3 s e volte a falar dentro da mesma
   gravação. O que observar: na retomada o texto continua de onde parou, **sem reescrever** o trecho
   anterior, e o contador de tempo/tamanho da fila não cresce sem parar.
3. **Parada no meio da frase.** Peça a parada (botão de parar) enquanto a frase ainda está sendo dita.
   O que observar: a finalização entrega o texto até onde havia fala e **termina rápido**, sem travar em
   "Finalizando" e sem repetição nem linha duplicada no resultado final.

Se em qualquer passo aparecer **loop de repetição** ou texto duplicado no **texto final**, o problema não é
mais o `audio_ctx` (o definitivo está em `audio_ctx = 0` desde esta rodada) — nesse caso anote o modelo, o
tempo de fala e a frase repetida, porque a investigação passa a ser do caminho ONNX/VAD ou do committer.

---

## 6. O que ficou aberto (para a próxima rodada)

1. **TTFT não melhorou** (cold-start, já registrado na R06b) — não é afetado por esta rodada.
2. **A prévia ainda usa `WinMode.WINDOW`.** Ela é descartável, mas o ganho de UX (parcial mais rápido) só
   vale se o loop não vazar para o parcial visível. Vale medir na próxima bateria se o parcial mostra
   repetição em tela — se mostrar, o próximo passo é o braço de controle (`audioCtxWindowOff`) desligado por
   padrão **também** na prévia, ou um piso de contexto (ex.: `max(ctx_de_janela, N)`), que é a hipótese que a
   R06b já apontou (§6/§7).
3. **`Whisper.cpp × CPU base` em live continua NÃO aprovado** como rota de produto: a alavanca de contexto
   está disponível mas não pode ser usada no definitivo sem um piso de contexto que mate os loops. A rota
   `Onnx RT small` segue sendo a recomendada para o microfone vermelho.
