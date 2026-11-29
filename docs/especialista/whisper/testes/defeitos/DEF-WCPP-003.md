# DEF-WCPP-003 — Cartão do ao vivo mostra "Tempo de processamento" ao lado de "Ao vivo N s" sem explicar a diferença

| Campo | Valor |
|---|---|
| **Severidade** | **S3** (degradação: leitura ambígua, o usuário compara números de relógios diferentes) |
| **Motor** | Whisper.cpp (rota microfone vermelho) |
| **Modelo / hardware** | qualquer; o caso semente foi `base` na CPU |
| **Rota** | microfone vermelho |
| **Rodada em que foi visto** | semente (R05/R06b da campanha `microfones`) · **T01** (confirmado por código) · **T04** (medido em 95 reps: três relógios reconciliados) |
| **Estado** | **CONFIRMADO por leitura de código** (não é intermitente: os três números são de relógios distintos por desenho) |

## 1. Resultado esperado × obtido

| | Esperado | Obtido |
|---|---|---|
| Cartão do resumo ao fim do ao vivo | um número de tempo com significado único, ou rótulos que distingam captura × decode × transcrito | **três** durações diferentes na mesma tela, sem rótulo que explique a diferença |

Exemplo do relato: `Ao vivo 21,6 s` (statusLine, relógio de captura) ao lado de
`Tempo de processamento: 12 s` (soma do decode ativo). Um leitor razoável
conclui que "processou 12 s de 21,6 s", quando na verdade o numerador do cartão
é **áudio transcrito** e o denominador é **tempo de decode**.

## 2. Reprodução por ADB

```bash
S=100.114.88.45:5555
python docs/especialista/whisper/testes/scripts/t01_harness.py --serial $S \
    live --reps 1 --model base --pcm F-PAR-A.pcm --stop-ms 8000
# ler: src_status  (statusLine -> "Ao vivo N s — ...")
#      src_resumo  (cartão -> "Total de áudio transcrito" / "Tempo de processamento")
```

## 3. Evidência desta rodada

- `evidencias/T01/celulas/live-tiny-stop/` — em cada repetição, `src_status`
  traz `Ao vivo <captura> s` e `src_resumo` traz
  `Tempo de processamento: <decode> s`; os valores **não** são iguais.
- Código: §4.

## 4. Hipótese de causa (arquivo:linha)

`app/src/main/java/br/gov/sp/pcsp/launcher/WhisperActivity.kt:6740-6750`:

```kotlin
mostrarResumo(
    modelo = liveSettings.modelLabel,
    backendLabel = liveSettings.backendLabel,
    concluidos = if (statusLive == WhisperResumoStatus.CONCLUIDO) 1 else 0,
    total = 1,
    duracaoMs = transcritoMs.takeIf { it > 0L },       // amostras OK -> ms (6716)
    // Tempo ativo de decode acumulado do job; `null` só se nada
    // foi decodificado. A espera de captura NÃO entra aqui.
    tempoMs = liveDecodeWallMsTotal.takeIf { it > 0L }, // soma do decode
    statusResumo = statusLive,
```

E `WhisperResumo.linhas()` (`app/src/main/java/br/gov/sp/pcsp/launcher/WhisperResumo.kt`)
imprime, sem qualificar:

- `Total de áudio transcrito: <transcritoMs>`
- `Tempo de processamento: <liveDecodeWallMsTotal>`
- `Eficiência: <transcritoMs / liveDecodeWallMsTotal>x`

Enquanto a `statusLine()` (`LiveJobSupport.kt:393-401`) abre com
`Ao vivo <duracaoCapturaMs> — <veredito>`, que é **outro** relógio (captura de
parede, `LiveTranscriptionCoordinator` → `durationMs`).

Ou seja: três durações (`captura`, `transcrito`, `decode`) na mesma tela, com
apenas uma delas rotulada de forma que remeta ao áudio.

## 5. Observação adicional (rótulo de "Eficiência")

`Eficiência: 3,967x` no cartão (medido na célula `m-tiny-cpu` da T01) é
`transcrito/decode` — ou seja, "quantas vezes mais rápido que o tempo real de
decode". Como o RTF oficial do plano §6.1 é `t_transcribe / duração_do_áudio`,
o número da UI é o **inverso** do RTF e usa outro denominador. Não é erro de
aritmética; é ambiguidade de definição exposta ao usuário.

## 7. Medição T04 — os três relógios por célula (§6.4.4f)

Todas as reps T04 registram `captura_ms` (statusLine `Ao vivo`), `audio_ms`
(`okSamples/16`, cartão "Total de áudio transcrito") e `proc_ms`
(`liveDecodeWallMsTotal`, cartão "Tempo de processamento") em
`benchmarks/BENCH-WHISPER-T04-LIVE.csv` (colunas `captura_ms/audio_ms/proc_ms/eficiencia`).
Exemplos (rep 1):

| Célula | Captura | Áudio transcrito | Processamento (decode) | Eficiência exibida | 1/RTF confere? |
|---|---|---:|---:|---|---|
| `b0-tiny-cpu-c5` | 127,5 s | 121,0 s | 59 s | 2,045x | sim (121/59 = 2,05) |
| `b0-base-cpu-c5` | 137,2 s | 121,0 s | 96 s | 1,255x | sim (121/96 = 1,26) |
| `b0-small-cpu-c5` | 318,9 s | 121,0 s | 317 s | 0,382x | sim (121/317 = 0,38) |
| `cauda-base-vk-c5` | 143,6 s | 119,3 s* | 78 s | 1,538x | sim |

\* parada no meio da frase final (stopMs 118 s): transcrito < 121 s por desenho.

Em 100% das reps verificadas, `eficiência ≈ áudio_transcrito/decode` (inverso
do RTF do plano §6.1; ver ficha §5) e `captura ≥ áudio ≥ decode` nunca se
inverte — a ambiguidade de rótulo persiste (três números, um sem qualificador
de "captura"), mas os três relógios são mutuamente consistentes. Sem correção
nesta campanha.

## 8. O que fica para a correção (mantido da §6 original)

Unificar a definição (uma duração "de áudio" e uma "de processamento", ambas
nomeadas) e remover o terceiro número da mesma tela — decisão de produto, fora
do escopo desta campanha.
