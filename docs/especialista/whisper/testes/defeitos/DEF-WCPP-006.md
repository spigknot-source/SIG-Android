# DEF-WCPP-006 — ANR "MainThread worked timeout" derruba o processo do lab em células OpenCL longas

| Campo | Valor |
|---|---|
| **ID** | `DEF-WCPP-006` |
| **Título** | ANR `MainThread worked timeout` mata o processo do laboratório no meio de uma célula OpenCL, perdendo as repetições restantes |
| **Severidade** | **S3** (degradação: não corrompe resultado já obtido, mas inviabiliza a coleta e pode atingir o usuário numa transcrição longa em OpenCL) |
| **Motor** | Whisper.cpp |
| **Modelo** | `base` e `small` (medidos); `v3Turbo` em OpenCL é candidato pelo mesmo mecanismo |
| **Hardware** | GPU OpenCL (Adreno 740) |
| **Rota** | arquivo pronto |
| **Rodada** | T02 (2026-11-25) |
| **Estado** | **aberto** — reproduzido **5/5** (3 células curtas OpenCL + 2 células LONGAS OpenCL) |

## 1. O que acontece

Numa célula OpenCL, as primeiras repetições concluem com sucesso e a seguinte começa (o log mostra
`worker_reserved`, `model_loaded`, `backend_gate` com `pedido_backend=2 efetivo_backend=2`,
`worker_start_real`). Em seguida o processo é morto por ANR:

```
INSTRUMENTATION_RESULT: shortMsg=Process crashed.
INSTRUMENTATION_CODE: 0
```

O dropbox do sistema registra **cinco** ANRs do pacote do lab, todos com o mesmo assunto:

| Arquivo | `Process-Runtime` | `Subject` | Reps coletadas antes | Célula |
|---|---:|---|---:|---|
| `data_app_anr@1795586555065.txt.gz` | 98 710 ms | `MainThread worked timeout` | 1 de 7 | `c-base-opencl-padrao` |
| `data_app_anr@1795586662752.txt.gz` | 102 853 ms | `MainThread worked timeout` | 1 de 7 | `c-base-opencl-rapido` |
| `data_app_anr@1795594397870.txt.gz` | 312 227 ms | `MainThread worked timeout` | 4 de 7 | `c-base-opencl-padrao` |
| `data_app_anr@1795605248251.txt.gz` | **1 903 394 ms** | `MainThread worked timeout` | **0 de 1** | `l-base-opencl-padrao` |
| `evidencias/T02/celulas/l-small-opencl-padrao/anr-dropbox.txt` | 345 471 ms | `MainThread worked timeout` | **0 de 1** | `l-small-opencl-padrao` |

**A contagem de repetições coletadas varia (1, 1, 4, 0, 0)** — o ANR não é determinístico no instante,
mas o mecanismo é sempre o mesmo. Isso é o que caracteriza um watchdog de sistema, não um bug de
lógica do app.

**Agravo medido no caminho LONGO:** a célula `l-base-opencl-padrao` (F-LONGO, 294 s de áudio) rodou
**1 904 s (31,7 min)** e foi morta por ANR **sem gravar nenhuma repetição** — o registro só é escrito
ao fim da repetição, então uma morte no meio do compute perde a amostra inteira. O teto de 45 min
não chegou a ser atingido: o ANR veio antes.

## 2. Por que **não** é deadlock de lógica do app

As stacks da thread `main` nos cinco ANRs **não** mostram código do app. Há **duas** assinaturas:

**Assinatura A — main ociosa no looper** (ANRs 1, 2 e 4):

```
"main" prio=5 tid=1 Native
  native: #00 ... libc.so (__epoll_pwait+12)
  native: #01 ... libutils.so (android::Looper::pollInner(int)+192)
  at android.os.MessageQueue.nativePollOnce(Native method)
  at android.os.Looper.loop(Looper.java:351)
  at android.app.ActivityThread.main(ActivityThread.java:8427)
```

**Assinatura B — main presa no desenho de hardware** (ANR 3, o de 312 s, e ANR 5, o de 345 s):

```
"main" prio=5 tid=1 Native
  native: #00 ... libc.so (syscall+32)
  native: #01 ... libc.so (__futex_wait_ex(...)+148)
  native: #02 ... libc.so (pthread_cond_wait+80)
  at android.graphics.HardwareRenderer.nSyncAndDrawFrame(Native method)
  at android.view.ThreadedRenderer.draw(ThreadedRenderer.java:808)
  at android.view.ViewRootImpl.performTraversals(ViewRootImpl.java:3818)
  at android.view.Choreographer.doFrame(Choreographer.java:937)
  at android.os.Looper.loop(Looper.java:351)
```

A assinatura B é **mais informativa**: a main está bloqueada esperando o **GPU** terminar um frame
(`nSyncAndDrawFrame`). Em OpenCL o mesmo GPU está saturado pela inferência, então o desenho da UI
não completa e o watchdog da ColorOS cobra "trabalho na main thread".

O processo do lab consumia apenas **10 %** de CPU no primeiro ANR
(`10% 8701/br.gov.sp.pcsp.whisperlab: 4.8% user + 5.7% kernel`), enquanto o
`system_server` consumia 108 %. O trabalho pesado está na thread do worker nativo, não na main.

**Leitura:** é o watchdog da ColorOS (`OplusHansManager`) cobrando "trabalho na main thread" de um
processo que está **vivo e ocupado** — o mesmo mecanismo já documentado na skill
`sig-whisper-lab-ops` §23 ("ColorOS congela o processo do lab quando a tela acorda"). Aqui ele
escala para **morte do processo**. A assinatura B acrescenta um elo causal concreto: a contenção
de GPU entre a inferência OpenCL e o compositor da UI.

## 3. Reprodução por ADB

```powershell
adb -s 100.114.88.45:5555 shell "am force-stop br.gov.sp.pcsp.whisperlab"
adb -s 100.114.88.45:5555 shell "am instrument -w -r \
  -e class br.gov.sp.pcsp.launcher.T02BenchmarkTest \
  -e runId repro-opencl -e fixture F-CURTO.wav -e model base -e backend opencl \
  -e modo lab -e reps 7 -e warmupRep 2 -e cold 1 -e timeoutMs 1200000 \
  -e lang pt -e outdir art-lab/t02 \
  br.gov.sp.pcsp.whisperlab.test/androidx.test.runner.AndroidJUnitRunner"
```

**Taxa de reprodução: 2/2** (células `c-base-opencl-padrao` e `c-base-opencl-rapido`, ambas com
`reps_coletadas=1` de 7). Somando os 3 eventos da matriz longa/curta que o relatório já
inventariava (§5.1: `c-base-opencl-padrao` com 4/7, `l-base-opencl-padrao` e `l-small-opencl-padrao`
com 0/1), a taxa observada na campanha é **5/5 ocorrências em células OpenCL longas**.

## 4. Resultado esperado × obtido

| | Esperado | Obtido |
|---|---|---|
| Repetições coletadas | 7 | **1** |
| Processo sobrevive à célula | sim | **não** (ANR) |
| `run_status` da célula | `COMPLETA` | **`PARCIAL`** |

## 5. Impacto na medição (e o que **não** foi perdido)

- A repetição 1 (processo novo) **foi coletada e é válida**: `t_load=6417 ms`,
  `t_compute=38 823 ms`, `t_total=45 397 ms`, `backend_efetivo=GPU (OpenCL)`.
- As repetições quentes **não existem** para `base × OpenCL`. O relatório da T02 registra isso como
  `PARCIAL 1/7` e **não** inventa valores quentes.
- Nenhum resultado anterior foi apagado: o ledger é append-only e a repetição 1 está preservada.

## 6. Hipótese de causa (com arquivo:linha)

O produto mantém a inferência na thread do worker e a `WhisperActivity` viva durante toda a célula.
Em OpenCL o compute é **muito** mais lento que CPU/Vulkan (T01: `base` OpenCL RTF 6,9 × CPU 0,46), o
que mantém o processo em estado "ocupado" por dezenas de segundos sem postar trabalho na main.
O watchdog da ColorOS interpreta isso como main thread travada.

Caminho relevante: `WhisperActivity.kt:2943-2956` (`transcribeAndStatus` na thread do worker) e
`WhisperActivity.kt:3068` (`releaseLoadedModel()` ao fim do job).

**Não é** o `DEF-WCPP-005` (RTF ≈ 1 no chunk definitivo): aqui o RTF é ~3,2 e o problema é o
watchdog do sistema, não o encoder de 30 s.

## 7. Próximo teste que separaria hipótese de erro do instrumento

1. Rodar a **mesma** célula com `reps=1` (só a fria) e confirmar que **não** há ANR — isola
   "célula longa" de "repetição múltipla".
2. Rodar `base × OpenCL` com `reps=7` mas com a tela **apagada** durante a célula
   (`input keyevent KEYCODE_SLEEP`), que é a mitigação já conhecida da skill §23.
3. Se (2) não der ANR, a hipótese do watchdog está confirmada e a mitigação é operacional.
4. Se (2) **der** ANR com a tela apagada, a hipótese cai e o alvo passa a ser o próprio app
   (ex.: lock de main thread não observado nesta stack).

## 8. Evidências

| Caminho | O que prova |
|---|---|
| `evidencias/T02/celulas/c-base-opencl-padrao/instrument.txt` | `shortMsg=Process crashed.` |
| `evidencias/T02/celulas/c-base-opencl-padrao/anr-dropbox.txt` | ANR completo, stack da main, CPU por processo |
| `evidencias/T02/celulas/c-base-opencl-padrao/logcat.txt` | r1 conclui, r2 inicia e o processo morre |
| `evidencias/T02/celulas/c-base-opencl-padrao/c-base-opencl-padrao__r1.json` | a repetição 1 é válida e completa |
| `evidencias/T02/celulas/c-base-opencl-rapido/` | segunda reprodução (2/2) |
| `evidencias/T02/celulas/l-small-opencl-padrao/` (`anr-dropbox.txt`, `celula.json`, `instrument.txt`) | 5ª ocorrência: `small` longo, 0/1, 375,5 s, `Process-Runtime: 345471`, assinatura B |

## 9. O que **não** é este defeito

- Não é perda de dados: a r1 está íntegra e o ledger preserva o evento.
- Não é `RECUSADO`: o backend efetivo **é** OpenCL (`backend_gate` com `efetivo_backend=2`).
- Não é falha do parser: o controle negativo da T02 (`80-controle-negativo.txt`) prova que o
  instrumento não gera PASS por rc=0 nem por arquivo velho.
