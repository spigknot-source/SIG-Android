# DEF-WCPP-015 — Rota vermelha (CPP): a saída publicada no stop diverge do texto que a tela mostra depois

| Campo | Valor |
|---|---|
| **ID** | `DEF-WCPP-015` |
| **Título** | No microfone vermelho com o motor `Whisper.cpp`, o texto publicado na sessão de saída no instante do stop não é o texto que a tela exibe depois do render final (`ARQUIVO≠TELA`) |
| **Severidade** | **S2** (resultado ambíguo: a tela e o arquivo/Copiar mostram textos diferentes do MESMO job) |
| **Motor** | `Whisper.cpp` (rota ao vivo / microfone vermelho) |
| **Modelo / hardware** | `tiny`, CPU (medido) |
| **Rota** | microfone vermelho com PCM injetado; `whisper_engine_cpp=true` |
| **Rodada** | O1-R2 (2026-11-28) — célula **H7**, passo `tiny-vermelho` |
| **Estado** | **aberto** — 1/1 reproduzido na célula (o mesmo passo no motor ORT ficou coerente após o ajuste de instrumento) |

## 1. O que acontece

Com o motor `Whisper.cpp` na rota ao vivo (microfone vermelho), depois do stop:

| Fonte | Valor medido (H7 `h7-r6`) |
|---|---|
| tela (`live_transcript_text`) | `Proto o colo de alta 5 em cima. Aférica o domedidor 800 e 12 registrada.` (83 caracteres) |
| sessão de saída (`transcricoes.txt`) | **139 caracteres**, texto diferente do da tela |
| Copiar | igual ao **arquivo** (payload da sessão) |
| Exportar | permitido, entrega o arquivo da sessão |
| coerência das famílias | **`ARQUIVO!=TELA`** |

A sessão de saída **existe** e é internamente coerente (arquivo = Copiar =
Compartilhar = Exportar, mesmo `jobId`/geração/SHA do texto). O que diverge é a
**tela**, que continua sendo atualizada pela cauda de prévia do pipeline ao
vivo depois do terminal.

## 2. Por que acontece (leitura do código, sem correção)

- A publicação da saída da rota vermelha acontece no fim de
  `completeLiveMicStop()` (`WhisperActivity.kt`), com o texto do commit do
  `LiveTextCommitter` quando ele existe (ramo ORT) ou com o texto do widget
  quando não existe (ramo `Whisper.cpp`).
- No ramo `Whisper.cpp` o pipeline legado concatena segmentos
  (`liveTranscriptText.append(...)`) e a prévia transitória segue escrevendo no
  widget; o texto do widget no instante do stop não é o texto final que o
  render posterior exibe.
- O ajuste de instrumento da O1-R2 (esperar o render estabilizar antes de
  medir) **não** resolveu este passo — o que mostra que não é só atraso de
  medição: o conteúdo publicado e o conteúdo renderizado são diferentes.

## 3. Impacto

- O usuário vê um texto, copia outro e exporta o do arquivo. É a família de
  `DEF-WCPP-002` sobrevivendo **entre a tela e a sessão** na rota vermelha CPP.
- A sessão publicada é a MELHOR fonte (é o texto commitado + revisável do job);
  a tela é a pior. A correção pertence ao domínio de invariância de `COMMITTED`
  (O1-R3, `DEF-WCPP-011`), não à publicação de saída.

## 4. O que a O1-R2 fez a respeito

- A rota vermelha **passou a publicar sessão de saída** (`transcricoes.txt/html`,
  `log.txt`, `terminal.txt`, `saida.json` com identidade), o que antes não
  existia (`DEF-WCPP-009`): Exportar deixou de morrer em silêncio.
- A publicação do ramo ORT usa o texto do **commit** (`LiveTextCommitter.displayText()`)
  e não a prévia do widget — foi o que tornou a célula **H3** (vermelho ORT NPU)
  coerente nas três transições A→B→A.
- O ramo `Whisper.cpp` ficou como estava (sem committer disponível): registrado
  aqui como defeito aberto, célula **H7** `PARCIAL`.

## 5. Reprodução

```
adb -s 100.114.88.45:5555 shell "am instrument -w -r \
  -e class br.gov.sp.pcsp.launcher.O1R2DeviceTest#h7 -e o1r2_run_id h7-r6 \
  br.gov.sp.pcsp.whisperlab.test/androidx.test.runner.AndroidJUnitRunner"
```

Evidência: `evidencias/O1-R2/aparelho/H7/h7-r6.json` (check
`tiny_vermelho_fresco`), `h7-r6-logcat.txt` e os dumps `H7-tiny-verm-*-final.xml`.
