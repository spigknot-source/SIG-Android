# Granite Lab — E7 R43: prova focal de residência do editor no WAV de 40 s

**F10 · tentativa `E7-R43-20261125`.** Primeiro crie `todo_write`: validação offline do plano; portão; coleta focal; parecer dos braços e entrega. Leia o [parecer R42](<../pareceres/PARECER-E7-R42-20261125.md>). A R42 **não mediu** o candidato no WAV de 40 s: ambos os B falharam no primeiro WAV. Não repetir curto, F01 ou corte HTP. Preserve R39–R42.

## 1. Pré-validação obrigatória no PC

Use o APK já pinado da R42 (`e6r23/12`, SHA `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4`); sem rebuild, reinstalação ou troca de pesos. Mantenha H1, encoder HTP estrito T200/T400 sem fallback, projetor CPU, editor W8 CPU seis threads, 8 s/2 s e `PRESERVE`. Única entrada: [recorte selado de 40 s](<../evidencias/E7-R40/insumos/E7-R40-RECORTE-40S.json>), SHA `2da798ea97963cfbea8b8734a244bb2bbf0a8300eb3c78cc0ecd3498a6699abc`.

Compare três políticas, preservando o fechamento de encoder/projetor anteriores:

| Braço | T200 heap | Fechamento editor na descida | T400 heap |
|---|---|---|---|
| A — referência | `PURGE_ALL` | ligado | `PURGE_CLOSE_EDITOR` |
| B0 — controle sem sonda/purge T200 | chave omitida | ligado | `PURGE_CLOSE_EDITOR` |
| B1 — candidato residente | chave omitida | desligado | `PURGE_KEEP_EDITOR` |

Confirme no snapshot usado pelo APK que a omissão chega a `null` no caminho da célula `jobs`, e que `PURGE_KEEP_EDITOR` mantém purge T400 sem requerer fechamento. Se o contrato divergir, bloqueie antes de qualquer despacho. `CONTROL` em T200 **não** contorna a guarda. B0−A separa remoção da sonda/purge T200; B1−B0 mede a política de residência nas duas direções com o mesmo purge. Não remova a guarda, não mantenha dois encoders, não mude outra política para melhorar números.

**Trava de orçamento antes de qualquer ADB:** gere e valide a lista fechada de seis lançamentos (ordens **A→B0→B1** e **B1→B0→A**), raiz nova, IDs únicos, **uma célula `runs=2` por lançamento**, hashes, configuração exata e total planejado de **12 WAVs**. Validador deve rejeitar `runs=1`, múltiplas células, braço errado e excesso. Reserve dois WAVs por lançamento antes de iniciar; lançamentos falhos não devolvem crédito. Sem retries ou lançamentos extras. Liste planejados, reservados, iniciados, concluídos e falhos separadamente. Não simule tempo/picos offline.

## 2. Campo condicional e limites

**Nenhum acesso ao OnePlus antes de nova janela explicitamente confirmada pelo Gustavo.** Com janela: CPH2747 `100.108.27.64:5555`, AC, exclusividade, APK/insumos conferidos e trava cooperativa própria. Bateria ≤36 °C antes de cada bloco, diferença inicial máxima de 2 °C para braços comparados, resfriamento até 10 min; sem condições, não lance. Não feche apps do usuário. Registre bateria e `thermalservice` separadamente, carga, memória disponível e foco. Pare ao perder AC/exclusividade, em forte pressão de memória, ou ao observar candidato fora de 3 GiB; preserve o bruto, libere só sua trava.

Prove nos recibos as trocas T400→T200 e T200→T400 e a identidade da sessão do **editor** por trecho e WAV; mesmo PID não basta. Registre contadores de abertura/reuso/fechamento e a presença/ausência dos purges esperados. Exija paridade de entrada/embeddings quando disponíveis, CTC, IDs e texto final no primeiro e segundo WAV. Diferencie resultado ausente de texto vazio. Registre WAV→texto, primeiro texto, tempo de abertura e `run` separadamente por WAV, ciclo dos dois incluindo carga/liberação, `VmHWM` e PSS pontual. Não use o pico de execução interrompida como prova do teto.

## 3. Decisão e entrega

Compare B1 com A para ganho líquido e com B0 para atribuição. Para avançar, mantenha a triagem R42: mediana dos ganhos pareados B1 × A **≥20% no segundo WAV**, mesma direção nos dois pares elegíveis, sem penalidade no ciclo pareado dos dois WAVs, **RSS ≤3 GiB** e paridade. Não equipare triagem à meta de 10 s. Publique também B1 × B0 e B0 × A; menos de dois pares válidos deixa a triagem inconclusiva, não reprova o desempenho. Se o residente não passar por memória ou não der ganho, encerre esta hipótese e devolva o perfil/medição disponível para decidir a próxima otimização; não abra o HTP do editor, 4-bit, Vulkan, E8 ou E9.

**Relatório obrigatório mesmo em bloqueio:** `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R43-RELATORIO.md`. Entregue plano validado, ledger de orçamento, configuração/SHAs, recibos, tempos, memória e paridade quando medidos em `evidencias/E7-R43/`, com JSON schema v3 + `FormatChecker` e manifesto com o JSON na primeira linha de hashes. Sem janela, conclua apenas preflight offline e reporte o bloqueio, sem acessar o aparelho.
