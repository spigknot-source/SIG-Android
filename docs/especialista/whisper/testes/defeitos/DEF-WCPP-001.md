# DEF-WCPP-001 — Parar normal do microfone vermelho termina como "parcial — pipeline recusou leitura"

| Campo | Valor |
|---|---|
| **Severidade** | **S2** (resultado errado: o veredito acusa perda de dados que não houve) |
| **Motor** | Whisper.cpp (rota microfone vermelho / ao vivo) |
| **Modelo / hardware** | `tiny` na CPU (reprodução da T01); o caminho é independente de modelo/backend |
| **Rota** | microfone vermelho, PCM injetado, parada no meio da fala |
| **Rodada em que foi visto** | semente (screenshot CPH2747 24/11 16:57) · **T01** (checagem) · **T04** (quantificado: 13/17 no meio da fala, 0/73 no EOF) |
| **Estado** | **CONFIRMADO por leitura de código + reproduzido no lab** (ver §Taxa) |

## 1. Resultado esperado × obtido

| | Esperado | Obtido |
|---|---|---|
| Veredito ao apertar **Parar** com áudio já transcrito | `sucesso` (ou `parcial` **só** se houve perda real de amostra) | `parcial` |
| Motivo na `statusLine` | nenhum, ou `— fim da fonte (EOF)` / `— parado pelo usuário` | `— pipeline recusou leitura` |
| Amostras | `ok + silêncio + falha + canceladas = capturadas` | a soma continua **balanceada** (nenhuma amostra perdida) |

## 2. Reprodução por ADB

```bash
adb connect 100.114.88.45:5555
S=100.114.88.45:5555

# pré-requisitos: lab instalado e provisionado
python docs/especialista/whisper/testes/scripts/t01_harness.py --serial $S provisionar
python docs/especialista/whisper/testes/scripts/t01_harness.py --serial $S prevoo

# uma célula: tiny na CPU, PCM F-PAR-A (11,6 s), Parar 4 s depois de "Ouvindo"
python docs/especialista/whisper/testes/scripts/t01_harness.py --serial $S \
    live --reps 3 --model tiny --pcm F-PAR-A.pcm --stop-ms 4000
```

Equivalente em instrumentação crua:

```bash
adb -s $S shell am instrument -w -r \
  -e class br.gov.sp.pcsp.launcher.T01LiveStopTest \
  -e runId live-tiny-stop -e model tiny -e pcm F-PAR-A.pcm -e stopMs 4000 -e reps 3 \
  br.gov.sp.pcsp.whisperlab.test/androidx.test.runner.AndroidJUnitRunner
```

## 3. Taxa de reprodução — **3/3 (100 %)**

Execução: `python t01_harness.py live --reps 3 --model tiny --pcm F-PAR-A.pcm --stop-ms 4000`
(PCM de 11,6 s; **Parar 4 s** depois de `Ouvindo`, no meio da fala).

| Rep | `verdict` | Contém "pipeline recusou leitura" | Amostras | `isBalanced` | `resumo` (cartão) |
|---:|---|---|---|---|---|
| 1 | **`parcial`** | **sim** | `ok=65600 silencio=0 falha=0 canceladas=0 perdidas=0+0` | **`true`** | `Status: Concluído` |
| 2 | **`parcial`** | **sim** | `ok=64000 silencio=0 falha=0 canceladas=0 perdidas=0+0` | **`true`** | `Status: Concluído` |
| 3 | **`parcial`** | **sim** | `ok=64000 silencio=0 falha=0 canceladas=0 perdidas=0+0` | **`true`** | `Status: Concluído` |

`statusLine` da repetição 1 (real, recortada):

```
Ao vivo 12.5s — parcial: trechos=2 falhas=0 semFala=0 cancelados=0 zeroDigitalIgnorados=0
| amostras ok=65600 silencio=0 falha=0 canceladas=0 perdidas=0+0
| janela unico=65600 contexto=32000
| plano: janelas=2 cortesForcados=1 caudas=1 lacunas=0 incertas=0(0amostras) silencioIgnorado=0amostras
— pipeline recusou leitura
```

Logcat da mesma repetição (prova de que **não houve perda**):

```
live pcm finalizado (cancelled=false) counters=produced=64000 captured=64000 enqueued=96000
unique=64000 contextual=32000 processed=64000 ok=64000 silence=0 failed=0 cancelled=0
lost=0 lateLost=0 oddBytes=0 ... eof=false stalled=false balanced=true
```

### 3.1 Agravante medido nesta rodada: a tela mostra DOIS vereditos contraditórios

Na **mesma** execução, com o **mesmo** estado:

| Fonte | Texto |
|---|---|
| `status` (statusLine) | `Ao vivo 12,5 s — **parcial** … — pipeline recusou leitura` |
| `resumo_text` (cartão) | `Modelo: tiny · Hardware: CPU · Áudios transcritos: 1 (Streaming) · Total de áudio transcrito: 4,1 s · Tempo de processamento: 7,1 s · Eficiência: 0,576x · **Status: Concluído**` |

O cartão diz **Concluído**; a linha de status diz **parcial** — 3/3 repetições.
A razão é que o cartão usa `statusLive`, que consulta `liveStopDoUsuario`
(`WhisperActivity.kt:6722-6731`), enquanto o veredito textual vem de
`LiveJobSupport.verdict` (`LiveJobSupport.kt:384-390`), que **não** recebe esse
flag. Isso transforma um defeito de rótulo em **contradição interna visível ao
usuário** — eleva a leitura para S2.


## 4. Evidências

- `evidencias/T01/celulas/live-tiny-stop/` — JSON por repetição (`src_status`, `src_tela`, `src_terminal`),
  `logcat.txt` (contém `live pcm counters: … balanced=…`), `instrument.txt`.
- Código: ver §5.

## 5. Hipótese de causa (arquivo:linha)

Cadeia causal, leitura direta do código:

1. **`app/src/main/java/br/gov/sp/pcsp/launcher/LivePcmPipeline.kt:275`**
   `feed()` devolve `0` não só quando o pipeline *recusa*, mas também quando
   `!accepting || stopping || cancelled` — ou seja, no **encerramento normal**
   disparado pelo próprio Parar.

   ```kotlin
   fun feed(bytes: ByteArray, length: Int): Int {
       ...
       if (!accepting || stopping || cancelled) return 0
   ```

2. **`LiveTranscriptionCoordinator.kt:171-173`** — o leitor trata `feed(...) == 0`
   como recusa do pipeline e rotula o término inteiro:

   ```kotlin
   if (even > 0 && pipeline.feed(data, even) == 0) {
       noteFragmentDropped()
       return ReaderOutcome("pipeline-rejected", samplesRead, odd, fragmentDropped)
   }
   ```

3. **`LiveJobSupport.kt:376-378`** — `pipeline-rejected` entra em `interrupted`:

   ```kotlin
   val interrupted: Boolean
       get() = sourceFailure != null || storageFailure != null || sourceStalled ||
           readerReason == "source-error" || readerReason == "stalled" ||
           readerReason == "pipeline-rejected"
   ```

4. **`LiveJobSupport.kt:384-390`** — `interrupted` força o veredito `parcial` antes de
   olhar as amostras:

   ```kotlin
   val verdict: String
       get() = when {
           cancelled -> "cancelado"
           interrupted || failedChunks > 0 || hasLoss || listenerErrors > 0 -> "parcial"
           okSamples > 0 -> "sucesso"
           else -> "sem-fala"
       }
   ```

5. **`LiveJobSupport.kt:409`** — a linha de status recebe o texto ambíguo:

   ```kotlin
   readerReason == "pipeline-rejected" -> append(" — pipeline recusou leitura")
   ```

**Conclusão:** a parada do usuário e a recusa do pipeline compartilham o mesmo
sinal (`feed()==0`). `LiveJobSupport.kt:6728` já distingue
`liveStopDoUsuario` para o status **Erro**, mas o veredito textual da
`statusLine()` não recebe essa informação — o rótulo `pipeline-rejected` é
decidido antes, no coordenador, sem consultar o motivo da parada.

**Não é perda de dados:** `LivePcmCounters.isBalanced()` continua `true`
(verificado em `logcat.txt` da célula). O defeito é de **rótulo e de veredito**,
não de amostra.

## 7. Quantificação T04 (microfone vermelho, Whisper.cpp)

Medido em todas as paradas normais da T04 (`status_final` de cada rep;
`benchmarks/BENCH-WHISPER-T04-LIVE.csv`, coluna `pipeline_rejected`):

| Tipo de parada | Reps | Com `pipeline recusou leitura` | Taxa |
|---|---|---:|---|
| `Parar` no meio da fala (células `cauda-*`, stopMs no meio da frase final) | 17 | 13 | **76 %** |
| `Parar` no fim do áudio / EOF (todas as demais células `v-*`, `b0-*`, `vad-*`) | 73 | 0 | **0 %** |

A contradição cartão × status (ficha §3.1) **reproduz na T04**: ex.
`cauda-tiny-cpu-c4 r1` — status `Ao vivo 35,4 s — parcial: … pipeline recusou
leitura` com cartão `Status: Concluído`; `cauda-base-vk-c5 r1` — idem
(`Ao vivo 143,6 s — parcial` × cartão `Concluído`). Em todas as 13 ocorrências,
`balanced=true` e `perdidas=0` (logcat `live pcm counters` / JSONL): rótulo
falso, sem perda de amostra — severidade S2 mantida (veredito errado visível
ao usuário).

## 8. Sem correção

Nada. Esta ficha é diagnóstico; a correção pertence à campanha de correções
(candidata: devolver um `ReaderOutcome("stopped")` quando `stopping && !cancelled`,
e mapear `stopped` para `— parado pelo usuário` em `LiveJobSupport.kt:409`).
