# E7 R25 — candidato congelado, adaptador de produção e pacote de prontidão

**23/11/2026 · F10 · revisão `20261123.9` · tentativa `E7-R25-20261123`.** Rodada **só PC**: zero ADB real, zero resolução do binário `adb`, nenhuma janela/trava/forward. O candidato é o código final da R24 **congelado** em `host-rc/` (fecho de dependências por AST) com os módulos novos `e7r25_*`.

## Estado por trilha

| Trilha | Estado | Prova |
|---|---|---|
| 1 — candidato congelado + matriz | verde (PC) | 30 cenarios, 1027 brutos, determinismo=True |
| 2 — adaptador de producao | verde (stub/duble) | 28 testes; fiacao A/D/G com trilha tri-estado identica |
| 3 — medicao somente leitura | ensaiada no duble | proposta + modelo nao assinado; nada lido no aparelho |
| 4 — pacote operacional | escrito | runbook + procedimento humano do orfao |
| 5 — revisao adversarial | 12 contraexemplos; 12 corrigidos com teste permanente | 12 contraexemplos corrigidos; vacina em tests/test_e7r25_contraexemplos.py |

## Matriz integral selada

`30` cenários, **30 verdes**, `0` vermelhos; `27` selos com 1027 brutos. O caso de comparações locais (`limites`) fica **fora** da integração, como a ordem exige; as bordas de 180 s entram pela suíte que atravessa o `main`.

| Cenário | ok | `am start` | `force-stop` | push | publicação | `rm` (`rm` de retirada) |
|---|---|---|---|---|---|---|
| A | True | 1 | 0 | 2 | 2 | 5 (3) |
| B | True | 0 | 0 | 0 | 0 | 0 (0) |
| C | True | 0 | 0 | 0 | 0 | 0 (0) |
| D | True | 1 | 1 | 2 | 2 | 3 (1) |
| E | True | 1 | 1 | 2 | 2 | 3 (1) |
| F | True | 1 | 0 | 2 | 2 | 3 (1) |
| G | True | 1 | 1 | 2 | 2 | 3 (1) |
| H | True | 2 | 0 | 4 | 4 | 6 (2) |
| I | True | 0 | 0 | 0 | 0 | 0 (0) |
| J | True | 0 | 0 | 0 | 0 | 0 (0) |
| K | True | 0 | 0 | 0 | 0 | 0 (0) |
| L | True | 1 | 0 | 2 | 2 | 5 (3) |
| M | True | 1 | 0 | 2 | 2 | 3 (1) |
| N | True | 0 | 0 | 2 | 2 | 3 (1) |
| N2 | True | 1 | 0 | 2 | 2 | 3 (1) |
| O | True | 1 | 0 | 2 | 2 | 3 (1) |
| P | True | 1 | 1 | 2 | 2 | 3 (1) |
| Q | True | 1 | 0 | 2 | 2 | 5 (3) |
| Q2 | True | 1 | 0 | 2 | 2 | 5 (3) |
| R | True | 1 | 0 | 2 | 2 | 5 (3) |
| R25-fsync-autoridade | True | 1 | 0 | 2 | 2 | 5 (3) |
| R25-confirmacao-antes | True | 1 | 0 | 2 | 2 | 5 (3) |
| R25-confirmacao-depois | True | 1 | 0 | 2 | 2 | 5 (3) |
| R25-nominal-nova-cell | True | 1 | 0 | 2 | 2 | 5 (3) |
| R25-queda-host-h1 | True | 1 | 0 | 2 | 2 | 3 (1) |
| S | True | 0 | 0 | 1 | 1 | 2 (1) |
| T | True | 1 | 1 | 2 | 2 | 3 (1) |

Checkpoints (comando, resultado, primeira falha, próximo passo) em `host-rc/saidas/CHECKPOINTS.jsonl`.

## Duplo estado: execução × releitura

`closure` só vale com as **duas** leituras fechando. Os quatro desfechos medidos nesta rodada:

| Caso | `closure_execucao` | `fecho_reaberto` | estado | `closure` | `rc` | próxima `cell` |
|---|---|---|---|---|---|---|
| R25-fsync-autoridade-nova-cell | False | indeterminado | nao_fechado_consistente | False | 1 | True |
| R25-fsync-confirmacao-antes | True | indeterminado | divergente_execucao_fecha_releitura_nao | False | 1 | True |
| R25-fsync-confirmacao-depois | True | persistido | convergente_fechado | True | 0 | False |
| R25-queda-host-h1 | False | pendente | sem_transacao | False | 1 | True |

Semântica do `rc`: **0** aceito (as duas leituras fecham), **1** não fechado (pendente/indeterminado/ilegível/conflito/divergente — nada é promovido), **2** recusado antes de qualquer efeito.

## Adaptador de transporte (com o stub, sem aparelho)

- executável só por **caminho absoluto pinado**; `shutil.which` nunca é chamado e o nome `adb` nunca é resolvido (teste dedicado);
- **entrada durável** (append + `flush` + `fsync`) antes do processo filho; `fsync` falho aborta **sem** criar filho;
- `seq` contíguo, `tipo`, `operação`, `nonce`, `tentativa`, `lote` e `sessão`, com **cabeçalho de sessão** que distingue arquivo novo de truncado;
- **timeout pelo saldo real, sem piso**, com encerramento do filho **e da árvore** (`taskkill /F /T`), senão um neto órfão segura o pipe;
- `rc`, `stdout` e `stderr` **enquadrados** e o retorno em arquivo **separado**, unidos por `seq`; entrada sem retorno = entrega **indeterminada**;
- **allowlist por modo**: `leitura` só admite o catálogo da Trilha 3; `celula` admite o conjunto atual (73 comandos distintos do despacho, 0 fora da lista); recusa **antes** do registro e **antes** do filho.

Fiação ao `main` por injeção (contrato do dublê **inalterado**): `A`, `D` e `G` produzem a MESMA trilha tri-estado (`estado=entrada_observada`, `confiavel=True`); veredito `True`.

Limites declarados: `force-stop` é **por pacote**; a trava só exclui processos **cooperantes**; **não existe atomicidade** entre a entrada durável e o efeito.

## Medição somente leitura proposta (NÃO executada)

Comando por comando em `PROPOSTA-LEITURA.json`. Resumo:

| id | comando | custo esperado | rc por operação |
|---|---|---|---|
| `epoch` | `date +%s%3N` | 0.06 s | 0 esperado; qualquer rc!=0 aborta (sem epoca nao existe offset) |
| `uptime` | `cat /proc/uptime` | 0.06 s | 0 esperado; rc!=0 aborta |
| `boot_id` | `cat /proc/sys/kernel/random/boot_id` | 0.06 s | 0 esperado; rc!=0 => sem prova de mesmo boot, aborta |
| `pins` | `getprop ro.product.model; getprop ro.soc.model; getprop ro.product.cpu.abi` | 0.09 s | rc do ultimo getprop; chave vazia nao e falha de rc (registrada como vazia) |
| `bateria` | `dumpsys battery | grep -E 'level|temperature|AC powered|status'` | 0.25 s | 0 com 3+ linhas; rc!=0 aborta (ambiente nao provado) |
| `loadavg` | `cat /proc/loadavg` | 0.06 s | 0 esperado; rc!=0 aborta |
| `meminfo` | `grep MemAvailable /proc/meminfo` | 0.06 s | 0 esperado; rc!=0 aborta |
| `presenca` | `dumpsys package br.gov.sp.pcsp.granitelab.e2r17 | grep -E 'versionName|versionCode|Unable to find package'` | 0.35 s | rc=1 e AMBIGUO (pacote ausente x dumpsys falhou): presenca sai como `indeterminada`, nunca `ausente` |
| `pidof` | `pidof br.gov.sp.pcsp.granitelab.e2r17` | 0.06 s | 0 com PID; rc=1 = nao encontrado (pode ser morto ou restricao) |
| `listagem` | `OUT=$(ls -1 … 2>/dev/null); RC=$?; echo "@@LS"; echo "$OUT"; echo "@@LSRC"; echo "rc=$RC"` | 0.12 s | 0 com listagem; rc=2 = diretorio ausente (tri-estado, nunca 'vazio') |

Orçamento: alvo **≤ 60 s**, amostra **≤ 5 s**, custo esperado **2.97 s**, **≥ 5** amostras e janela ACQ **≥ 20 s** no mesmo boot. Quantização: epoch 1 ms + uptime 10 ms = **11 ms** por par.

Ensaio no dublê: concluida=True, 8 amostras, boot unico=['16576d2b-b90c-433d-8816-d9782d0d79eb'], offset=1795298439995.5 ms, interseccao=[1795298439990.0, 1795298440001.0] ms (largura 11.0 ms), efeitos de borda todos zero.

## Zero operações reais e zero resolução de `adb` real

Varredura de código: **nenhuma construção de `adb`/relógio/coletor real**. Transporte/relógio/coletor são os do dublê; o único executável criado é um `.cmd` de **stub** em temporário.

## Revisão adversarial (segunda passada, somente leitura)

Um segundo agente revisou em modo somente leitura com cinco focos: comandos fora da allowlist, caminhos para `adb` real, releitura que aceite trilha truncada, divergência entre execução e releitura e matriz verde sem bruto. Foram 12 contraexemplos, **12 corrigidos** com teste permanente em `tests/test_e7r25_contraexemplos.py`; quatro focos terminaram sem achado.

| id | foco | severidade | defeito | correção |
|---|---|---|---|---|
| `CX-01` | allowlist | media | `classificar` devolvia o nome da operacao para `pull`/`push` ANTES de olhar o texto: qualquer conteudo passava em modo `celula` e ia inteiro para a trilha como aprovado. | `validar_args_transporte` valida CADA argumento (metacaracteres de shell, vazio) e recusa antes do registro e do filho; os argumentos passam a constar da entrada. |
| `CX-02` | trilha_truncada | media | Cabecalho de sessao perdido com a trilha tambem perdida virava `sem_sessao` confiavel ('a sessao nunca foi aberta'), mesmo apos `am force-stop` emitido. | `sem_sessao` deixou de ser confiavel (`confiavel=False`, `entrada_observada=None`) e qualquer vestigio de atividade (trilha ou `.retornos.jsonl` nao vazios) forca `ambigua`. |
| `CX-03` | trilha_truncada | media | `.retornos.jsonl` cortado devolvia `ilegivel` com `entregas={}` e `retornos_ausentes=[]`, e `efeitos()` lia esses campos: N emissoes viravam 0 publicacoes/`force_stop`. | Retornos ilegiveis marcam TODAS as entradas como indeterminadas, listam todos os `seq` em `retornos_ausentes`, definem `entrega_geral=indeterminada` e mantem as entradas no documento. |
| `CX-04` | trilha_truncada | media | Ausencia do `.jsonl` era tratada como 'arquivo novo' mesmo com `.retornos.jsonl` nao vazio ao lado. | Vestigio no irmao de retornos (ou na trilha) => `ambigua`; 'arquivo novo' so com cabecalho duravel e sem nenhum vestigio. |
| `CX-05` | trilha_truncada | media | 1 retorno para 5 emissoes saia como `entrada_observada` confiavel sem campo que declarasse a parcialidade. | `entrega_geral` explicita (`completa`/`parcial`/`indeterminada`/`sem_entrada`), `retornos_ausentes` sempre preenchido e retorno orfao => `ambigua` (`retornos_orfaos`). |
| `CX-06` | duplo | media | `divergir` dava `convergente_fechado` (closure=True, rc=0, proxima cell livre) com `persistido` SEM `tx_id`. | `convergente_fechado` exige `tx_id`; `persistido` anonimo vira `sem_transacao` com divergencia e `closure=False`. |
| `CX-07` | duplo | baixa | A 'releitura' da medicao era espelho da flag `concluida`, nao leitura dos bytes da trilha. | `terminar()` rele a trilha do adaptador (`transporte.ler()`), expoe `trilha_reaberta` (estado, entradas, `retornos_ausentes`, `entrega_geral`) e decide o duplo estado a partir dela; sem leitura => `indeterminado`. |
| `CX-08` | matriz | media | `veredito` nao exigia bordas H1 nem sondas R23->R24 quando executado com `--so`/`--sem-*`. | `veredito` exige cenarios verdes E bordas H1 E sondas verdes E fecho OK; `execucao_parcial` e `criterio_veredito` declaram que recorte nunca e veredito. |
| `CX-09` | matriz | baixa | Corte de 400 brutos era silencioso e o `selo.json` nao era coberto pelo proprio selo. | `brutos_truncado`/`brutos_total`/`limite` declarados por cenario; todo `selo.json` entra no MAPA e, por consequencia, no manifesto `E7-R25-SHA256.txt`. |
| `CX-10` | matriz | baixa | `resultado.json` so era gravado em `criados[0]`; cenarios com dois diretorios (H1+H2, C1+C2, I1+I2) deixavam o segundo sem resultado. | `resultado.json` e gravado em TODOS os diretorios do cenario. |
| `CX-11` | matriz | baixa | Cenario que morria antes de criar diretorio ficava indistinguivel de um cenario sem efeito. | Flag `sem_brutos_do_cenario` marcada quando o diretorio veio do caminho de excecao. |
| `CX-12` | matriz | baixa | O passo das bordas H1 rodava `pytest` sem `PYTHONPATH` do candidato. | `PYTHONPATH` e `PYTHONDONTWRITEBYTECODE` passados ao `pytest` das bordas. |

Contraexemplos de gravidade efetiva: `push`/`pull` sem validação de argumento (auditoria falsa), cabeçalho de sessão perdido virando “sem sessão”, `.retornos.jsonl` cortado zerando efeitos, `persistido` sem `tx_id` fechando a célula e veredito da matriz aceitando recorte. Todos têm teste que falha se voltarem.

## O que fica em aberto

- Zero ADB real: nenhum comando, leitura, janela, trava ou forward foi emitido ao aparelho; o binario `adb` nunca foi resolvido (nem por PATH).
- `persistido` e verificacao POS-REINICIO: os bytes provam que a confirmacao foi escrita depois do `fsync` da autoridade, mas o `fsync` do ULTIMO registro nao e provavel por bytes. Nao ha garantia contra queda de energia ou reorder.
- A confirmacao visivel com `fsync` falho ainda deixa a releitura `persistido` (a autoridade era duravel); a confirmacao NAO gravada deixa `indeterminado`. Os dois casos foram medidos e o `rc` e 1 no caso divergente.
- `force-stop` e por PACOTE; a trava so exclui processos COOPERANTES; nao existe atomicidade entre a entrada duravel e o efeito (entrega pode ficar indeterminada).
- A medicao de leitura foi ENSAIADA no duble; nada foi lido no aparelho. Custos reais, deriva do relogio e quantizacao no CPH2747 seguem NAO medidos.
- F10.01/.02 parciais (so PC); F10.03-F10.08 nao executadas; fonte->build parcial; `config_id` confirmatorio NAO congelado; F01 fora de escopo (886 forwards projetados, 202 revisoes humanas pendentes).
- O candidato congelado preserva a identidade interna `E7-R24-20261123` dos artefatos da celula (nonce/plano/lote); a rodada R25 e identificada pelo attempt_id e pela arvore nova. Nenhum artefato R24 foi tocado.

## Custódia

- schema v3 + `FormatChecker`: **OK** (280 artefatos);
- selos R14–R24 preservados: R14-R24 preservados (R17 40/41, R23 347/347, R24 integral);
- fecho de dependências: **OK** (67 módulos ativos, 184 arquivos, 44 da cópia R23 preservada);
- verificador com cinco negativos: **pendente**.

**PC verde não autoriza campo.** A proposta de leitura só roda com ordem escrita nova; a sonda neural exige **outra** ordem, distinta da de leitura.
