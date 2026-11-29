# Granite E7 R35 — modo nativo e controle de RC (PC)

**24/11/2026 · F10 · revisão `20261124.19` · tentativa `E7-R35-20261124` · status: parcial para revisão.** Rodada **somente PC**: **zero ADB real** (nem localizar/resolver o binário de dispositivo), **zero aparelho**, **zero trava física**, **zero campo**. Nenhum ato real assinado, nenhum verify/launch/forward, nenhum rebuild/troca de APK, nada tocado em H1/F01/C86/F2/SIG/publicação.

- **Modo nativo:** implementado e medido. O `SpawnPinado` tem modo explícito (`script`/`nativo`) que vem da **instalação confiável** (`pin.modo`), nunca da solicitação. No modo `nativo` o `argv[0]` é o **próprio executável pinado** e **nenhum runtime é prefixado** (`argv_efetivo == argv`; o runtime declarado não é usado nem medido).
- **Controle de RC:** `controle_rc` (`/system/bin/sh -c 'exit 3'`, RC aceito **só `[3]`**) é o **primeiro passo da sessão**. RC `0`, RC **ausente**, timeout ou retorno não confirmado abortam com **`rc_nao_propagado`**, com **zero leitura nova** (1 spawn, o do controle).
- **Focais:** 21/21 casos verdes nos dois modos + dublê — 7 etapas da R34 em `script` e em `nativo`, RED/GREEN do pin nos dois modos, timeout, RC≠0 com stdout plausível, prazo no commit, fsync do retorno, **posse A1/A2**, **posse B**, **consumo** e **reentrada** do mesmo ato, e os três casos de RC no dublê.
- **Zero ADB/aparelho/trava física:** varredura AST sem violação; o executável do modo nativo é o `python.exe` local (argumentos fechados) e um stub nativo **inerte** compilado no passo de fixture. Nenhum binário de dispositivo foi localizado, procurado ou resolvido.

## Modo nativo do `SpawnPinado`

O modo é declarado no documento de instalação (`pin.modo`), validado na abertura (`script`/`nativo`) e propagado ao spawn pelo launcher. `spawn(..., modo=...)`, `runtime=` e `pin=` vindos pelo **contexto de chamada** são recusados com `modo_nao_vem_da_solicitacao` (0 `Popen`); a solicitação de medição não tem campo de modo. No modo `nativo` o `Popen` recebe exatamente o `argv` (sem `[runtime] +`), e o resumo publica `runtime_prefixado=False`, `runtime_usado=False` e `argv_efetivo_conforme_o_modo=True`.

**Focais do modo nativo:** nominal com `python.exe` e argumentos fechados (1 `Popen`, stdout conferido); pin divergente (pin_divergente_no_spawn); troca do pin **depois da abertura** (0 processo); timeout com término confirmado pelo handle; RC≠0 com stdout plausível não consumível; e `modo` injetado por contexto recusado (0 `Popen`).

**Forma da execução real:** a ferramenta nativa exige este modo, porque `python.exe <ferramenta>` não é a ferramenta. O **pin dela** (caminho absoluto + SHA-256) tem de ser fornecido pelo **Gustavo, na ordem escrita** de leitura; o executor não descobre, não procura e não resolve esse binário. [NATIVO-RED](<docs/especialista/granite/evidencias/E7-R35/E7-R35-NATIVO-RED.json>) · [NATIVO-GREEN](<docs/especialista/granite/evidencias/E7-R35/E7-R35-NATIVO-GREEN.json>)

## Controle de propagação de RC

O catálogo ganhou o ID somente leitura `controle_rc`: comando sem efeito que termina com o código conhecido `3`, RC esperado **exatamente 3**. A medição o executa **antes de qualquer outro comando**; o primeiro comando registrado nos dois nominais é `controle_rc` com RC `3`. Se o RC observado for diferente, **ausente**, vier de timeout ou de retorno não confirmado, a sessão **aborta com `rc_nao_propagado`** e **zero efeito novo**.

| Caso (dublê) | Transporte | Resultado exigido | Medido |
|---|---|---|---|
| `controle-rc-propaga` | RC 3 | segue e conclui | 8 amostras válidas |
| `controle-rc-zero` | RC sempre 0 | aborta `rc_nao_propagado`, 1 spawn, 0 leitura | `rc_nao_propagado` |
| `controle-rc-ausente` | RC ausente | aborta `rc_nao_propagado`, 1 spawn, 0 leitura | `rc_nao_propagado` |

**Por que o passo existe:** o PC não prova a semântica de RC do transporte real. Se o transporte não propagar o código de saída remoto, uma falha chega ao leitor como **leitura válida** — pareamento, testemunha e releitura provam o commit local, não o RC remoto. O controle é a única barreira que falha antes da primeira leitura. [CONTROLE-RC](<docs/especialista/granite/evidencias/E7-R35/E7-R35-CONTROLE-RC.json>)

## Ensaio de ponta a ponta (7 etapas) nos dois modos

Mesmo caminho operacional (launcher confiável → sessão R31 → `SpawnPinado`). **script**: 52 `Popen`, 52 recibos por PID, **25.1 s** de janela, 8 amostras válidas. **nativo**: 52 `Popen`, 52 recibos, **22.9 s** de janela, 8 amostras — `argv_efetivo[0]` é o executável pinado, sem runtime.

| Etapa | script | nativo |
|---|---|---|
| 1. instalação pinada | verde | verde |
| 2. trava por recurso e posse por aquisição | verde | verde |
| 3. consumo do ato | verde | verde |
| 4. guarda pós-journal | verde | verde |
| 5. spawn pinado | verde | verde |
| 6. retorno com testemunha | verde | verde |
| 7. ACQ bracketado | verde | verde |

## Focais herdadas e focais do pin

| Caso | O que prova | Resultado |
|---|---|---|
| `pin-red` | pin adulterado: o próprio spawn recusa | 0 `Popen` |
| `pin-green-swap` | troca após a abertura: recusa pré-spawn | 0 `Popen` |
| `focal-timeout` | stdout plausível não salva o timeout | verde |
| `focal-rc7` | RC≠0 com stdout plausível não é consumível | verde |
| `focal-prazo` | prazo vencido no commit: 0 spawns | verde |
| `focal-fsync` | fsync da autoridade falha: retorno não confirmado | verde |
| `focal-posse-a1a2` | mesma credencial não adquire posse; A1 mantém | verde |
| `focal-posse-b` | B bloqueada por A; depois A libera e B passa | verde |
| `focal-consumo` | segundo uso do mesmo ato: `ato_ja_consumido`, 0 spawn | verde |
| `focal-reentrada` | mesmo ato em processo novo: recusado | verde |

## TOCTOU, recibo por PID e procedimento humano

O dossiê declara três pontos novos, todos exigidos pelo parecer R34: **(a)** o TOCTOU entre o hash e a criação do processo é aceito sob o **modelo de processos cooperantes** — o candidato garante 0 processo com pin divergente, não execução atômica "hash = bytes executados"; **(b)** o recibo por PID é gravado **só no fim**, então uma queda no meio deixa apenas a **intenção** no journal — e o procedimento humano é preservar, ler a intenção, **não declarar órfão sem recibo** e escalonar; **(c)** o modo nativo é o **exigido** pela ferramenta real e o pin dela vem do Gustavo **na ordem**, nunca descoberto pelo executor. [DOSSIE](<docs/especialista/granite/evidencias/E7-R35/E7-R35-DOSSIE-LEITURA.md>)

## Zero ADB / aparelho / trava física

Varredura AST (docstrings removidas) dos módulos da rodada: **sem violação** — nenhum `adb`, `taskkill`, `killpg`, `cmd[.exe]`, `/T` ou `ComSpec` no código executável novo. O `e7r26_transporte` (legado) contém `taskkill`/`killpg` em `_matar_arvore`/`_encerrar` e fica **declarado**: o grafo prova que esses nós **não são alcançáveis**. Zero ADB real: nenhum binário de dispositivo foi localizado, procurado ou resolvido. Os executáveis usados são inertes e locais: `python.exe` (argumentos fechados) e um stub nativo compilado no passo de fixture. [VARREDURA](<docs/especialista/granite/evidencias/E7-R35/E7-R35-VARREDURA-OFFLINE.json>)

## Tabela de prontidão

| Item | Estado | Próxima condição |
|---|---|---|
| modo nativo do spawn | medido nesta rodada | pin da ferramenta real, fornecido pelo Gustavo na ordem |
| controle de RC como primeiro passo | medido nesta rodada (dublê + stubs) | provar o RC remoto do transporte real na 1ª leitura |
| spawn operacional pinado (pin dentro do spawn) | medido nos dois modos | nenhuma (fechado no PC para o escopo do stub) |
| inalcançabilidade de taskkill/spawn_subprocesso | provado por grafo | nenhuma no PC |
| ensaio de ponta a ponta (7 etapas) nos dois modos | medido nesta rodada | nenhuma no PC |
| instalacao real e autoridade real | nao medido (aberto) | ordem escrita nova e exclusiva do Gustavo + emissor real verificavel |
| ACL / conta de servico do PC | nao medido (aberto) | provisionamento de conta de servico + revisao de ACL |
| continuidade apos perda indistinguivel | nao medido (bloqueado por desenho) | mecanismo de testemunha externa ao dominio |
| fsync de diretorio no Windows | limitacao de plataforma (declarada) | aceitar a limitacao ou trocar o mecanismo |
| provisionamento no aparelho e config_id | nao congelado | ordem escrita nova e exclusiva do Gustavo |

Condições H1 são de uma **futura leitura** e **não foram tocadas**: `reaberta_nesta_rodada=False`. `config_id` confirmatório **não congelado**. Proposta **não executável** e modelo **não assinado**.

## Gates, custódia e selagem

- **Suítes do gate:** 280 passed, 0 failed, 0 skipped em 11 suítes; vacinas formais novas `test_e7r35_spawn_nativo.py` e `test_e7r35_controle_rc.py`.
- **Correção do negativo de autodeclaração:** na R34 o JSON falso do negativo declarava o caminho do JSON **real** e caía em `json_nao_primeiro` — o detector de autodeclaração nunca era exercitado (`negativos_ok=False` no verificador da R34). Aqui o JSON falso declara **o próprio caminho** e o negativo exercita `json_autodeclaracao` de fato. [VERIFICADOR](<docs/especialista/granite/evidencias/E7-R35/E7-R35-verificador.json>)
- **Sensibilidade de tempo (declarada):** o ACQ é medido no **relógio real do host** e cada amostra tem teto de **5 s** para 5 chamadas. Sob carga concorrente (outra suíte rodando em paralelo na mesma máquina) o custo por chamada sobe e a amostra estoura o teto: a sessão recusa com `amostra_invalida`/`timeout` e o caso fica **vermelho de forma visível** — nunca verde falso. O ensaio é executado **sozinho** (as suítes rodam antes, em sequência).
- **Custódia:** R14–R34 com selos presentes = `True`; exceção histórica R17 (41 linhas), divergência declarativa do R25 e autodeclaração da R33 preservadas; **nenhum snapshot resselado**.
- **Fecho congelado:** 22 módulos ativos/testes/fixtures com caminho e SHA-256 (`2f7997e62297bcc6`); 151 módulos do candidato ficaram fora do fecho.
- **Cobertura de selagem:** 396 brutos por caso (inclui recibos por PID e journals de entrada/retorno/testemunha) + 22 arquivos de código/teste; manifesto com **437 linhas**, verificado por positivo + **7 negativos** (inclui `json_autodeclaracao`), segunda passada somente leitura e segundo selo sem ciclo.
- **Alcance das suítes:** as 11 suítes do gate somam 280 testes verdes. Fora do gate, reexecutadas verdes nesta rodada: `test_e7r25_*` (contraexemplos/duplo/transporte), `test_e7r26_red`/`regressao`/`selagem`/`transporte`, `test_e7r24_unidades` (55), `test_e7r30_subprocesso` (7), `test_e7r10` (45) e `test_e7r19_coleta`+`test_e7r9` (78 verdes, **1 falha legada**). A falha é `test_e7r9::TestVerdeBytesR8`, que procura o artefato `runs/e7r7-verify/coleta-post-parada/e6r1-bench-start.json` — diretório de execuções antigas que **não existe em nenhuma cópia** do candidato (e não é produzido por esta rodada): falha **ambiental/pré-existente**, não regressão do R35. **Não reexecutada:** `test_e7r24_limites`, que **trava também na cópia R34** (verificado nesta rodada), comportamento pré-existente e fora do gate.

## Estado das fases e decisão

- **F10.01/.02 parciais** (modo nativo com pin dentro do spawn, controle de RC no primeiro passo e inalcançabilidade provada no PC). **F10.03–.08 não executadas.**
- **Fonte→build parcial**; `config_id` confirmatório **não congelado**; **F01 fora** (886 forwards projetados, 202 revisões pendentes).
- Lacunas reais: autoridade real, instalação/ACL e conta de serviço, continuidade após perda indistinguível, `fsync` de diretório no Windows, TOCTOU declarado, RC remoto do transporte real e o pin da ferramenta nativa.
- A leitura só pode acontecer por **ordem escrita nova e exclusiva do Gustavo, após parecer**. A sonda neural exige **outra ordem**. **PC verde não autoriza campo** — e o **pin da ferramenta real vem nessa ordem**.

## Evidências

[E7-R35-report.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R35/E7-R35-report.json>) · [E7-R35-report-validation.txt](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R35/E7-R35-report-validation.txt>) · [E7-R35-GATES.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R35/E7-R35-GATES.json>) · [E7-R35-SHA256.txt](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R35/E7-R35-SHA256.txt>) · [E7-R35-GRAFO.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R35/E7-R35-GRAFO.json>) · [E7-R35-FECHO.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R35/E7-R35-FECHO.json>) · [E7-R35-DOSSIE-LEITURA.md](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R35/E7-R35-DOSSIE-LEITURA.md>)

Devolvido para parecer.
