# Granite Lab — E7 R48: perfil ARM64 do editor W8 original

**F10 · `E7-R48-20261125`.** Antes de começar, crie `todo_write`: fixar controle e entradas; preparar sonda mínima; executar perfil se autorizado; decidir e selar. Leia o [parecer R47](<../pareceres/PARECER-E7-R47-20261125.md>) e o [plano do editor](<../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md>). CPU-2F está arquivado nesta campanha. **Não instalar APK R47, não retomar sua integração nem consertar seu runner.** Esta rodada deve responder onde o editor original gasta tempo no OnePlus, não medir ganho de uma variante.

## Preparo no PC

- Fixe o editor original H1 da base E6-R23: CPU W8 `int8b-blk128`, ORT BASIC, seis threads e mesmas opções da R43. Identifique modelo, dados externos, ORT e hashes. Use a captura íntegra **S89** e **S130** congelada se confirmada; S145 só se já houver captura íntegra compatível, sem acrescentar inferência de encoder para obtê-la. Registre embeddings, posições, S, `validAudio`, slots e respectivas origens/SHAs; não fabrique formas faltantes.
- Verifique se uma sonda isolada existente aceita o grafo e as opções exatas com perfil por operador. Caso contrário, prepare somente a menor sonda de replay em cópia isolada do Lab E6-R23, sem CPU-2F, sem mudar pesos, precisão ou controle. Identifique fonte→APK, SHA e testes do contrato de entrada/saída. Não altere o SIG, o Lab original ou evidências. Se a sonda não estiver pronta ou se o uso de APK experimental não for aprovado, entregue o bloqueio; não improvise coleta.

## Campo diagnóstico — condicional

**Nenhum acesso ao OnePlus sem nova janela confirmada pelo Gustavo.** Se o perfil precisar de APK experimental, o APK exato exige aprovação separada antes de instalar ou usar. Com janela, use exclusivamente CPH2747 `100.108.27.64:5555`, AC, trava cooperativa própria, ambiente livre e bateria ≤36 °C antes de cada bloco. Sem dados válidos de condições ou memória, não prossiga. Não mexa em apps do usuário; preserve os brutos e libere só sua trava.

- No máximo **uma sessão diagnóstica e um forward perfilado por forma**, até duas formas, sem encoder/projetor residentes, sem retries. Confirme backend CPU, versão, BASIC e 6T efetivos. Separe abertura, `llm.run`, materialização da saída e CTC/decode; tempos com profiling são diagnósticos, não referência de latência de produto. Capture perfil ORT por nó, shapes/dtypes e atribuição; relate separadamente `MatMulNBits` do corpo, `lm_head`, atenção/normas/RoPE/casts e tempo não atribuído, sem somar eventos aninhados como se fossem tempo de parede. Se o dado não discriminar kernel, não atribua i8mm/KleidiAI nem declare gargalo físico. Confira saída e margem top-2/IDs quando houver referência comparável. Registre VmHWM e PSS pontual, parâmetros de entrada e telemetria; bloqueie o próximo bloco se não houver VmHWM válido ou passar de 3.145.728 KiB. Reserve cada sessão antes de iniciar e não substitua entradas após ver resultados.

## Decisão e entrega

Diga qual grupo de operações merece a próxima ablação, ou por que não há base. Se justificar ORT-CPU, proponha mudar **apenas** o nível de otimização inicialmente, sem combinar threads/precisão. Se a cabeça ficar abaixo de 12% do run observável, mantenha baixa prioridade. NPU só volta como hipótese se o perfil sustentar ganho líquido depois de abertura, ponte e sufixo; não exportar editor HTP nesta rodada. Sem F01, CPU-2F, A8, Vulkan ou E8/E9. Sem janela, faça apenas o preparo e registre diagnóstico ARM64 não executado.

**Relatório obrigatório:** `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R48-RELATORIO.md`. Em `evidencias/E7-R48/`, entregue identidades/SHAs, registro do portão e do preparo, perfis/recibos se medidos, diagnóstico, JSON schema v3 + `FormatChecker` e manifesto com JSON na primeira linha de hashes e Markdown coberto.
