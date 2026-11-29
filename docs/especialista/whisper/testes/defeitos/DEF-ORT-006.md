# DEF-ORT-006 — Cartão de resumo ao vivo exibe `Hardware: indisponível` em todas as rotas ORT (`resumo_hardware` nunca preenchido no ao vivo)

| Campo | Valor |
|---|---|
| **Severidade** | **S3** (UI/informativo: o cartão informa hardware errado; o motor executa na rota correta com recibo — sem impacto funcional) |
| **Motor** | Onnx RT — cartão de resumo ao vivo (`mostrarResumo`/`resumo_hardware`) |
| **Modelo / hardware** | todos medidos (`tiny`/`base`/`small` × `CPU`/`NPU`, `v3Turbo` × `NPU`/`HYBRID`) |
| **Rota** | microfone vermelho ao vivo (todas as rotas ORT) |
| **Rodada em que foi visto** | **T09** (`b4-turbo-hybrid-c5-r1`, `resumo_hardware="indisponível"` com motor em `htp-cpu`) · **T09b** (Bloco 6: `b6-*` — 6/6 com `resumo_hardware="indisponível"`, rotas `cpu`/`htp` com recibo) |
| **Estado** | **PROVADO em runtime** (T09 1/1 + T09b 6/6; CPU+NPU+HYBRID cobertos entre as duas rodadas). **Sem correção de código nesta campanha.** |

## 1. Resultado esperado × obtido

| | Esperado | Obtido |
|---|---|---|
| Cartão-resumo ao vivo, campo Hardware | rótulo da rota efetiva (`CPU` / `NPU …` / `NPU→CPU`) | **`indisponível`** em 100 % das células ao vivo ORT medidas (T09 + T09b), enquanto o motor executa a rota pedida com recibo (`htp`, `cpu`, `htp-cpu`) |
| Integridade da medição | — | `balanced=true`, `perdidas=0`; transcrição e recibos íntegros — o defeito é só o rótulo |

## 2. Causa raiz (hipótese, sem correção)

O resumo ao vivo não consulta `ortHardware()`/`rotaParaModelo` do despacho (o caminho de arquivo preenche `Modelo:`/`resumo_hardware` via `linhaResumo`; o terminal ao vivo monta o cartão por outro caminho sem o hardware). A investigar na campanha de correção (não aqui).

## 3. Reprodução

Qualquer célula ao vivo ORT do Bloco 6 (`b6-*__LIVE__r1.json`): campo `resumo_hardware == "indisponível"` com `logcat_rotas_distintas` não-vazio e `motor_ort_provado`.

## 4. Justificativa da severidade S3 (não S2/S4)

Não é S2 (o roteamento/resultado estão certos; só o rótulo mente) nem S4 (não é cosmético puro: o cartão é a única prova visível da rota para o usuário — um `indisponível` sistemático esconde `DEF-ORT-003`-class de problemas na tela).

## 5. Revalidação na T09b

Pendente o complemento das lives restantes (Bloco 6: `turbo-npu`, `tiny-cpu-c5`; Bloco 7: `base`/`v3Turbo` NPU × C1/C5); veredito preliminar com 7/7 indisponível. Fechamento no relatório final.
