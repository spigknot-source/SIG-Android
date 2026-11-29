# BENCH WHISPER T09 — integridade do texto (Bloco 8) e silencio/alucinacao (Bloco 9)

> Gerado por `scripts/t09_analisar.py`.
> **Bloco 8 = NAO_MEDIDO (instrumento)**: `despacharOrtParaTeste` devolveu
> `job_aceito=false` e o fallback de UI parou em "Midia selecionada."; nenhuma
> transcricao aconteceu. Os vereditos `STALE` gravados pelo runner sao artefato
> de comparacao de dois textos VAZIOS e estao ANULADOS aqui (regra 7).

## Tabela 1 — Bloco 8 (texto): estado real do instrumento

| cenario | modelo/hw | reps | job_aceito | status final | veredito do runner | veredito valido |
|---|---|---|---|---|---|---|
| S01-TINY | tiny/NPU | 1 | false | Mídia selecionada. | STALE | NAO_MEDIDO (instrumento) |
| S01-TINY | tiny/NPU | 1 | false | Mídia selecionada. | STALE | NAO_MEDIDO (instrumento) |
| S01-TINY | tiny/NPU | 1 | false | Mídia selecionada. | STALE | NAO_MEDIDO (instrumento) |
| S02-BASE | base/CPU | 1 | false | Mídia selecionada. | STALE | NAO_MEDIDO (instrumento) |
| S02-BASE | base/CPU | 1 | false | Mídia selecionada. | STALE | NAO_MEDIDO (instrumento) |
| S02-BASE | base/CPU | 1 | false | Mídia selecionada. | STALE | NAO_MEDIDO (instrumento) |
| S03-TINY | tiny/NPU | 1 | false |  | None | NAO_MEDIDO (instrumento) |
| S03-TINY | tiny/NPU | 1 | false |  | None | NAO_MEDIDO (instrumento) |
| S03-TINY | tiny/NPU | 1 | false |  | None | NAO_MEDIDO (instrumento) |
| S04-TINY | tiny/NPU | 1 | false | Mídia selecionada. | STALE | NAO_MEDIDO (instrumento) |
| S04-TINY | tiny/NPU | 1 | false | Mídia selecionada. | STALE | NAO_MEDIDO (instrumento) |
| S04-TINY | tiny/NPU | 1 | false | Mídia selecionada. | STALE | NAO_MEDIDO (instrumento) |
| S05-BASE | base/NPU | 1 | false |  | STALE | NAO_MEDIDO (instrumento) |
| S05-BASE | base/NPU | 1 | false |  | STALE | NAO_MEDIDO (instrumento) |
| S05-BASE | base/NPU | 1 | false |  | STALE | NAO_MEDIDO (instrumento) |

## Tabela 2 — Bloco 9 (F-SILENCIO, rota arquivo): estado real do instrumento

> **ATENCAO (regra 7):** nas células abaixo `job_aceito=false` e o status final é
> `Mídia selecionada.` — a transcrição **nunca rodou**. `texto_saida` vazio NÃO é
> evidência de ausência de alucinação: é ausência de execução. Bloco 9 = NAO_MEDIDO.

| modelo | hw | rep | texto de saida | job_aceito | status final | evidencia de alucinacao |
|---|---|---|---|---|---|---|
| base | CPU | 1 | '' | false | Mídia selecionada. | NAO_MEDIDO (job nao aceito) |
| small | NPU | 1 | '' | false | Mídia selecionada. | NAO_MEDIDO (job nao aceito) |
| tiny | CPU | 1 | '' | false | Mídia selecionada. | NAO_MEDIDO (job nao aceito) |
| tiny | NPU | 1 | '' | false | Mídia selecionada. | NAO_MEDIDO (job nao aceito) |
| turbo | CPU | 1 | '' | false | ORT: preparando áudio… | NAO_MEDIDO (job nao aceito) |
| turbo | NPU | 1 | '' | false | ORT: preparando áudio… | NAO_MEDIDO (job nao aceito) |

> Resumo Bloco 9: **0/6 células tiveram job aceito**. Sem job aceito não há
> medição de alucinação: o bloco entra como `NAO_MEDIDO (instrumento)` no relatório.

