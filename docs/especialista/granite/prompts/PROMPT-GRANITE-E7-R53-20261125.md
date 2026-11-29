# Granite Lab — E7 R53: preparar o editor EXTENDED, sem campo

**F10 · tentativa `E7-R53-20261125`.** Primeiro crie `todo_write`: isolar o delta, provar o nível, gerar e selar o APK. Leia o [parecer R52](<../pareceres/PARECER-E7-R52-20261125.md>). **Só PC, zero ADB.** Não instale nem execute APK. Não reabra CPU-2F, F01, A8, NPU, Vulkan, E8 ou E9.

## Delta único

- Parta do controle E6-R23, não da sonda R50. A única mudança de sessão do editor CPU é `nivel=EXTENDED` (`EXTENDED_OPT`). Mantenha BASIC/6T, pesos `int8b-blk128`, grafo e dados originais. Não ligue profiling, não mude threads, arena, encoder, projetor nem o default sem plano.
- O plano é opt-in e nomeia explicitamente `EXTENDED`. Sem esse plano, o caminho H1 permanece BASIC. Recuse qualquer plano que peça ALL, 8 threads, outro grafo ou S145.
- Prove no host, com dublê: default BASIC; plano EXTENDED seleciona `EXTENDED_OPT`; plano inválido não abre sessão. Teste que só imprime a constante não conta. Gere `:app:assembleDebug` local e sele SHA, tamanho, pacote e ABI. Não substitua o controle instalado (`f4bc3435…391f4`, 64 hex).

**Relatório obrigatório:** `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R53-RELATORIO.md`, evidências em `evidencias/E7-R53/`, JSON schema v3 + `FormatChecker` e manifesto com o JSON na primeira linha e o Markdown coberto. Campo só em ordem posterior, com aprovação do APK exato e janela confirmada. A meta de triagem (≥8% no `llm.run` não instrumentado) não é medida nesta rodada.
