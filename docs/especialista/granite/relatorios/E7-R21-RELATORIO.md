# E7-R21 — despacho integrado fechado no PC, contenção emitida e prazos provados (para parecer, sem campo)

**23/11/2026 · F10 · revisão `20261123.05` (schema `20261123.5`) · tentativa `E7-R21-20261123`.** Status: **entregue para parecer; `host_passa` só se todos os gates offline comprovados, e mesmo assim não é autorização de campo.** Rodada exclusivamente offline em cópia isolada do código final R20 em `D:/Projetos/granite-lab/build/E7-R21-resultados-20261123/host/` (R14–R20 preservados, nenhum byte resselado). **Zero ADB real, inclusive leitura; zero janela/trava de campo, reserva, launch, forward, contenção ou retirada reais. Nenhuma autorização pedida; nada tocou a trava física.**

## Última fronteira atingida em A

CLI única, mesmo dispatcher/supervisor: **1 reserva simulada, 1 `am start -W` simulado, 0 contenções, `COLD` e `running` observados, terminal válido, três pares begin/out, coleta íntegra, WAV/plano retirados e `closure=true`.** O RED inicial travava em `plano_job` (driver montava/valida plano R20, `e7r19_coleta` revalidava com contrato R19 e mapeador ACQ R19; nonce R20 recusado como "fora do formato da tentativa R18"). Correção por contrato único R21 para tentativa/batch/nonce, plano/sidecar, caminho do WAV (`e7r21/inputs/pt_br_1550.wav`), ledger (`execution-ledger-e7r21.jsonl`), coletor, mapeador ACQ e dublê — sem trocar nonce no plano coletado, sem relaxar regex, sem controles de lote antigo. Chamada ao validador ativo e vínculo plano enviado/copiado/selado provados; negativo com nonce de outra tentativa e outro lote.

## Primeira causa por caso e efeitos medidos (separados de intenção)

| Caso | Primeira causa | Efeito medido | Intenção (não efeito) |
|---|---|---|---|
| A nominal | — (verde) | 1 launch, 0 paradas, coleta completa, 3 forwards, retirada provada, `closure=true` | — |
| D gap 5,7 s | `limite_amostra` | 1 `am force-stop` ao transporte falso, 2 ausências estritas posteriores mesmo boot, parada confirmada, `closure=false` | journal `pedido` registrado antes do transporte |
| G 36,3 °C | `termica` | 1 emissão, 2 ausências, confirmada, `closure=false` | idem |
| H1 PID trocado / H2 lease expirado | guarda no ponto de efeito | **0 chamadas** ao transporte, 0 retiradas | pedido recusado antes do journal |
| F -W 181 s | `launch_falhou` (prazo, 120 s LAUNCH_MAX) | 1 emissão pendente, `retorno_w=false`, 121 amostras válidas, sem terminal aceito | -W nunca retorna nos 181 s; limite mais cedo preservado |
| Limites | fronteiras | 4,999/5/5,001 s e 179,999/180/180,001 s decididos sem arredondar | saldos reais, sem piso |
| Q rm sem efeito / R listagem rc=1 | retirada | `retirada_pendente`, `rc!=0`, `closure=false`, célula válida preservada | bytes arquivados + SHA antes do rm |
| N1 ACQ ausente | gate pré-emissão | **0 launches**, gate registrado, reserva consumida sem reaproveito | — |
| N2 ACQ pós-perdida | prova temporal | terminal observado, célula não validada, sem closure | — |
| S destino surge / T coletor morre | staging/coleta | 0 launches / aborta `coletor`, sem verde | — |

Contenção: emissor sem `identidade.ok` (campo inexistente); validação real no ponto de efeito após I/O do journal (ato/janela/lease/token/endpoint/identidade congelada pacote/u0/boot/PID único/starttime/nonce) com releitura viva; callback com revalidação atual, não Boolean congelado. Sem pretensão de atomicidade onde `force-stop` é por pacote; premissa de exclusão pela trava documentada. `limite_amostra`/`termica` preservadas como primeira causa mesmo se a contenção falhar.

## Operações reais: zero

Sem ADB real, sem leitura real, sem janela/trava de campo, sem reserva/launch/forward/force-stop/retirada reais. Dublê com raízes interna (`run-as`) e externa realmente distintas (nunca aliases do `files`), RC/saída genuínos do Bash sobre árvore falsa temporária, pins positivos/negativos. Staging isolado por nonce (`.staging-<nonce>-<sha>-<nome>`), revalidado antes de criar/push/publicar/limpar; `set -C` com não-sobrescrita demonstrada por bytes, inclusive corrida consulta→publicação.

## F10 e pendências

F10.01/.02 parciais (só PC); F10.03–.08 não executadas; fonte→build parcial, `config_id` confirmatório não congelado; F01 com 886 forwards projetados e 202 revisões humanas pendentes. Pré-voo formal (duas amostras mesmo boot ≥20 s, AC, bateria >50%, ≤36 °C, carga, MemAvailable) e H1 (MemAvailable, VmHWM, ≤5 s entre fins, H1 ≤180 s) verificados no dublê; ambiente Granite OnePlus 15 CPH2747/SM8850, APK e6r23/12, ORT 1.29.0/QAIRT v81, H1-8 `pt_br_1550` (`runs=1`, 1 slot, encoder HTP sem fallback, T400→T400→T200, projetor CPU, `int8b-blk128` CPU/6 threads, `PRESERVE`, 6 escopos CTC) preservados; R3 só formato.

**Entregue para parecer; não abrir campo.**
