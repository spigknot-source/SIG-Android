# DEF-WCPP-005 — Chunk definitivo do Whisper.cpp CPU `base` no ao vivo com RTF ≈ 1

| Campo | Valor |
|---|---|
| **Severidade** | **S3** (degradação: o ao vivo não acompanha o tempo real, a fila cresce) |
| **Motor** | Whisper.cpp |
| **Modelo / hardware** | `base` na **CPU** (o gargalo é o encoder de 30 s fixo) |
| **Rota** | microfone vermelho (chunk definitivo) |
| **Rodada em que foi visto** | campanha `microfones` R05/R06b · **T01** (releitura + contraste arquivo) · **T04** (PROVADO no ao vivo: matriz VAD base-CPU) |
| **Estado** | **CONFIRMADO na R05/R06b; NÃO remedido no ao vivo nesta rodada** (ver §4 — limite honesto) |

## 1. O defeito

No caminho **ao vivo**, o chunk **definitivo** do Whisper.cpp na CPU com `base`
gasta aproximadamente o mesmo tempo que a duração do áudio que ele transcreve
(RTF ≈ 1). Como o produto entrega um chunk definitivo a cada janela, a fila
cresce e o texto final fica cada vez mais atrás do que foi falado.

## 2. Causa já caracterizada (R05/R06b) — continua verdadeira

O encoder do Whisper.cpp é **fixo em 30 s**. Quando `audio_ctx` fica no default
(30 s), cada janela de 4–11 s paga o custo do encoder de 30 s. A campanha
`microfones` mediu isso e a R06b introduziu a janela proporcional
(`LiveAudioCtxWindow.amostrasParaPedido`), com braço de controle por
`WhisperLabSeams.audioCtxWindowOff()`.

- `app/src/main/java/br/gov/sp/pcsp/launcher/LiveAudioCtxWindow.kt` — janela proporcional.
- `app/src/main/cpp/whisper_jni.cpp` — `native params` no terminal traz `threads=`, `ctx=` e a decisão.
- `docs/especialista/microfones/benchmarks/R06b_AUDIO_CTX_WHISPER_CPP.md` — medição original.

## 3. O que a T01 mede e o que NÃO mede

| Medido na T01 | Onde |
|---|---|
| RTF da rota **arquivo** (uma janela, áudio inteiro) para os 4 modelos × 3 backends | `benchmarks/BENCH-WHISPER-T01-SMOKE.md` §1 |
| `threads_pedidas` efetivas no terminal (`watermark` do seletor) | coluna `threads` no CSV |
| Backend efetivo | coluna `backend_efetivo_label` no CSV |

| **Não** medido na T01 (fica para a **T04**) | Por quê |
|---|---|
| RTF **por chunk** no ao vivo, fila e `Δ_ui` | a T01 roda a sonda do `DEF-WCPP-001` com `tiny`; a matriz ao vivo é escopo declarado da T04 |

Portanto esta ficha **não** recebe número novo do ao vivo nesta rodada. O que a
T01 acrescenta é o **contraste**: na rota arquivo, o mesmo `base` na CPU transcreve
12,090 s de áudio em `t_transcribe` bem abaixo de 12 s (ver BENCH §1) — o
problema do ao vivo **não** é o modelo ser lento no total, é o **custo fixo por
janela** (encoder de 30 s dividido entre janelas curtas).

## 4. Reprodução (para a T04)

```bash
S=100.114.88.45:5555
# ao vivo, base + CPU, PCM de 60 s, parar no fim do áudio
python docs/especialista/whisper/testes/scripts/t01_harness.py --serial $S \
    live --reps 1 --model base --pcm F-PAR-A.pcm --stop-ms 11000
# ler src_status (Ao vivo N s), src_terminal (native params: ctx=... threads=...)
# e o JSONL: eventos live_chunk_* com decode_ms por chunk
```

## 5. Evidências já existentes

- `docs/especialista/microfones/relatorios/R06b_RELATORIO.md`
- `docs/especialista/microfones/benchmarks/R06b_AUDIO_CTX_WHISPER_CPP.md`
- `docs/especialista/microfones/benchmarks/R05_MATRIZ_COMPLETA.md`
- T01: `benchmarks/BENCH-WHISPER-T01-SMOKE.md` §1 (contraste arquivo × janela)

## 7. Medição T04 — chunk definitivo `base`/CPU no ao vivo (**REMEDIDO? NÃO**)

Matriz VAD da T04 (`base` CPU, fixtures C1 75 s e C5 121 s, perfis B0/C1/C2/C2_700):

| Perfil | Fixture | TTFT (n=1–2) | Δ_ui p50 | lag p95 | idx_peak | stop_fin |
|---|---|---:|---:|---:|---:|---:|
| B0 | C1 | 8,7 s | 22,9 s | 6,5 s | 3 | 73–77 s |
| B0 | C5 | 9,4 s | 9,7 s | 4,4 s | 1 | 14,5 s |
| C1 | C1 | 8,6 s | 15,5 s | 0,04 s | 8 | 133 s |
| C1 | C5 | 11,3 s | 10,6 s | 7,3 s | 10 | 150 s |
| C2 | C1 | 8,9 s | 14,9 s | 3,7 s | 4 | 89 s |
| C2 | C5 | 9,7 s | 8,8 s | 7,3 s | 10 | 164 s |
| C2_700 | C1 | 8,9 s | 14,3 s | 2,9 s | 7 | 109 s |
| C2_700 | C5 | 9,6 s | 8,9 s | 7,7 s | 10 | 171 s |

Achado novo da T04: em C5, os perfis de janela curta (C1/C2/C2_700, teto 8–9 s)
degradam MUITO além da B0 (teto 15 s): `idx_peak` 10 × 1, `stop_finalize`
150–171 s × 14,5 s. Janelas mais curtas = mais invocações do encoder de 30 s
por minuto de áudio — o gargalo é por janela, não por amostra.

(`BENCH-WHISPER-T04-LIVE-B0.md` + `.csv`; `preview_ok_n=0` em B0/C1 por desenho —
prévia desligada nesses perfis; ver disjuntor no relatório T04.)

Leitura: o chunk definitivo `base`/CPU leva ~6,4–6,8 s de decode por janela
(`ttft_motor`, `live_window.wall_ms`) contra janelas de áudio de 2–9 s — a fila
anda no limite (`idx_peak` 3–8, `spool_peak` ~1 MB) e o dreno no Parar leva
dezenas de segundos. O `audio_ctx` proporcional da R06b atua no caminho de
prévia; o definitivo continua com `audio_ctx=0` (encoder 30 s fixo). **Não
remedido no produto** — a correção (default proporcional p/ todo modelo)
segue para a campanha de correções.

## 8. Sem correção (mantido)

A correção (default de `audio_ctx` proporcional para todo modelo, ou encoder
variável) é decisão de produto da campanha de correções; a T04 deve medir o
antes/depois por modelo.
