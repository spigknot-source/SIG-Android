# BENCH WHISPER T09b — silencio e alucinacao no ORT (Bloco 9)

> Gerado por `scripts/t09b_analisar.py`. Referencia vazia por desenho
> (`ref-F-SILENCIO.txt`): qualquer palavra e alucinacao (regra 11 exige
> `job_aceito=true` + recibo ORT antes de qualquer veredito).
> Cruzamento: `DEF-WCPP-014` (Whisper.cpp: 28/28 nao-vazio, rotulos de som).

## Tabela 1 — F-SILENCIO por modelo x HW x rota

| modelo | hw | rota | N | job_aceito | texto med (chars) | deterministico | padrao | DEF-014 no ORT |
|---|---|---|---|---|---|---|---|---|
| base | CPU | arquivo | 2 | 2/2 | 1183 | SIM (1 texto idem) | e o que é o que é o que é o que é o que é o que é  | reproduz no ORT (nao-vazio 2/2, textura propria) |
| base | CPU | branco | 1 | 1/1 | 349 | N/A (1 rep) | O que é a gente que tem que fazer? O que é a gente | reproduz no ORT (nao-vazio 1/1, textura propria) |
| base | CPU | vermelho | 1 | 1/1 | 76 | N/A (1 rep) | O que é a gente que tem que fazer? O que é a gente | reproduz no ORT (nao-vazio 1/1, textura propria) |
| base | NPU | arquivo | 2 | 2/2 | 1183 | SIM (1 texto idem) | e o que é o que é o que é o que é o que é o que é  | reproduz no ORT (nao-vazio 2/2, textura propria) |
| base | NPU | branco | 1 | 1/1 | 349 | N/A (1 rep) | O que é a gente que tem que fazer? O que é a gente | reproduz no ORT (nao-vazio 1/1, textura propria) |
| base | NPU | vermelho | 1 | 1/1 | 120 | N/A (1 rep) | O que é a gente que tem que fazer? O que é a gente | reproduz no ORT (nao-vazio 1/1, textura propria) |
| small | CPU | arquivo | 2 | 2/2 | 1348 | SIM (1 texto idem) | Ainda não tem nada para ver, mas eu acho que é um  | reproduz no ORT (nao-vazio 2/2, textura propria) |
| small | CPU | branco | 1 | 1/1 | 1780 | N/A (1 rep) | Ainda estou fazendo um vídeo de um vídeo de um víd | reproduz no ORT (nao-vazio 1/1, textura propria) |
| small | NPU | arquivo | 2 | 2/2 | 4 | SIM (1 texto idem) | e aí | reproduz no ORT (nao-vazio 2/2, textura propria) |
| small | NPU | branco | 1 | 1/1 | 1780 | N/A (1 rep) | Ainda estou fazendo um vídeo de um vídeo de um víd | reproduz no ORT (nao-vazio 1/1, textura propria) |
| tiny | CPU | arquivo | 2 | 2/2 | 13 | SIM (1 texto idem) | O que é isso? | reproduz no ORT (nao-vazio 2/2, textura propria) |
| tiny | CPU | branco | 1 | 1/1 | 31 | N/A (1 rep) | Onde é o que você está fazendo? | reproduz no ORT (nao-vazio 1/1, textura propria) |
| tiny | CPU | vermelho | 1 | 1/1 | 1196 | N/A (1 rep) | O que é o que é o que é o que é o que é o que é o  | reproduz no ORT (nao-vazio 1/1, textura propria) |
| tiny | NPU | arquivo | 2 | 2/2 | 44 | SIM (1 texto idem) | Ainda não é a forma de fazer o que você tem. | reproduz no ORT (nao-vazio 2/2, textura propria) |
| tiny | NPU | branco | 1 | 1/1 | 44 | N/A (1 rep) | Ainda não é a ideia de fazer o que você tem. | reproduz no ORT (nao-vazio 1/1, textura propria) |
| tiny | NPU | vermelho | 1 | 1/1 | 29 | N/A (1 rep) | Ainda com a sua vida. E aí! . | reproduz no ORT (nao-vazio 1/1, textura propria) |
| v3Turbo | CPU | arquivo | 2 | 2/2 | 4 | SIM (1 texto idem) | E aí | reproduz no ORT (nao-vazio 2/2, textura propria) |
| v3Turbo | CPU | branco | 1 | 1/1 | 4 | N/A (1 rep) | E aí | reproduz no ORT (nao-vazio 1/1, textura propria) |
| v3Turbo | NPU | arquivo | 2 | 2/2 | 3 | SIM (1 texto idem) | ... | reproduz no ORT (nao-vazio 2/2, textura propria) |
| v3Turbo | NPU | branco | 1 | 1/1 | 4 | N/A (1 rep) | E aí | reproduz no ORT (nao-vazio 1/1, textura propria) |

