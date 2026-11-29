# DEF-WCPP-011 — Reparo de região retida reescreve trecho COMMITTED no ao vivo

| Campo | Valor |
|---|---|
| **Severidade** | **S2** (resultado errado: texto confirmado muda sob os olhos do usuário) |
| **Motor** | Whisper.cpp (rota microfone vermelho, ao vivo) |
| **Modelo / hardware** | todos (`tiny`/`base`/`small`, CPU/Vulkan); perfis B0/C1/C2/C2_700 |
| **Rota** | microfone vermelho (PCM injetado), runs completas até o EOF/dreno |
| **Rodada em que foi visto** | **T04** (47/95 reps com ≥1 reescrita; T03 S10 tinha 0/937) |
| **Estado** | **aberto** — reproduzido em massa, mecanismo localizado (reparo), sem correção |

## 1. O defeito

O `LiveTranscriptRenderer` promete que o prefixo `[0, committed_end)` é imutável
(ver `LiveTextCommitter`/`analisarAmostras` da T03). Na T04, a amostragem a 1 Hz
de `live_transcript_text` + `committed_end` flagra reescritas desse prefixo em
**47 de 95 reps** (C2: 28 · B0: 9 · C1: 5 · C2_700: 5), no meio da sessão e no
dreno final — contra **0/937** da T03 S10 (C2, `tiny`, C1, parada mid-audio).

Exemplo real (`v-tiny-vk-c5 r1`, amostra 44, `committed_end` anterior = 93):

- antes: `…poste com a Lampada que amada pra que chamou ao`
- depois: `…com Diego Eixo 2, iniciu do registro continuo do turno da manha. A set`

O reparo de uma região retida (`live_repair`/`pending_repair`, `held`/`retained_bytes`
no JSONL) reordena/re-decodifica o trecho e o commit publicado muda. Não é
alucinação do modelo: é o pipeline revisando texto já marcado COMMITTED
(visual `#FFB8F7FF` normal).

## 2. Por que a T03 não viu

A S10 parava no meio do áudio (`stopMs=30000` em 75 s): sem dreno completo e sem
reparo final. As reescritas T04 concentram-se (a) no dreno/flush pós-Parar e
(b) em fixtures longas (C5, 121 s) com mais regiões retidas — mas há casos
mid-run (amostra 44/121). Células C1 completas (`v-*-c1`, full-run) têm 0 em
vários casos; C5 quase sempre tem ≥1.

## 3. Reprodução por ADB

```powershell
adb -s 100.114.88.45:5555 shell "am instrument -w -r -e class br.gov.sp.pcsp.launcher.T04LiveTest -e runId rep -e cena LIVE -e pcm F-LIVE-C5.pcm -e model tiny -e backend 1 -e strategy b0 -e stopMs 123000 -e reps 1 -e churnMs 1000 -e caudaFim zuluoito -e timeoutMs 420000 -e outdir art-lab/t04 br.gov.sp.pcsp.whisperlab.test/androidx.test.runner.AndroidJUnitRunner"
python docs/especialista/whisper/testes/scripts/t04_analisar.py  # committed_reescritas por rep
```

## 4. Evidências

- `evidencias/T04/celulas/v-*/v-*__LIVE__r*__amostras.jsonl` (texto+spans+`committed_end` a 1 Hz) + `BENCH-WHISPER-T04-LIVE.csv` (coluna `committed_reescritas`).
- JSONL: eventos `live_repair`/`live_commit_b` (`held`/`pending_repair` > 0) nas mesmas sessões.

## 5. Hipótese de causa (arquivo:linha, sem correção)

- `LiveTextCommitter.kt` (fronteira COMMITTED por geração) × `LiveTranscriptionCoordinator`
  (reparo deferido de região retida): o reparo re-publica o segmento e o renderer
  recompõe o texto exibido sem preservar o prefixo comprometido.
- `WhisperActivity.kt` (dreno no `completeLiveMicStop` + `flush()` do `LiveVadSegmenter`):
  o flush final dispara a última rodada de reparos sobre texto já COMMITTED.

**Sem correção nesta campanha.**
