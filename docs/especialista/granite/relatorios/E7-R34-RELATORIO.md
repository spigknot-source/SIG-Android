# Granite E7 R34 — candidato operacional único de leitura (PC)

**24/11/2026 · F10 · revisão `20261124.18` · tentativa `E7-R34-20261124` · status: parcial para revisão.** Rodada **somente PC**: **zero ADB real** (nem localizar/resolver o binário), **zero aparelho**, **zero trava física**, **zero campo**. Nenhum ato real assinado, nenhum verify/launch/forward, nenhum rebuild/troca de APK, nada tocado em H1/F01/C86/F2/SIG/publicação.

## RED/GREEN do pin dentro do spawn

**RED** (pin adulterado): `SpawnPinado.spawn` confere o pin **dentro do próprio spawn**, imediatamente antes do `Popen`. Com o pin divergente o módulo levanta `PinRecusado` com **0 `Popen`** e **nenhum recibo de criação** — `pedidos=1`, `popen_criados=0`, `recibos=[]`, diretório de recibos inexistente. **GREEN** (executável trocado depois da abertura): a troca acontece no instante entre a guarda pós-journal e o `Popen`; a conferência do spawn recusa e **0 processo** é criado. O pin esperado do runtime vem de **constante de fixture gravada antes da execução** por processo separado (`e7r34_fixture.py`), nunca de hash recalculado pelo processo que usa o executável. [PIN-RED](<docs/especialista/granite/evidencias/E7-R34/E7-R34-PIN-RED.json>) · [PIN-GREEN](<docs/especialista/granite/evidencias/E7-R34/E7-R34-PIN-GREEN.json>)

## Prova de inalcançabilidade do `taskkill`

O grafo é de **imports/chamadas**, não busca textual: parte do launcher de leitura, resolve chamadas por nome, alias de import, `self.metodo`, `super().__init__` e nome global único, e calcula o fecho. **60 nós** alcançáveis; **0 de 6** alvos (`taskkill`/`_encerrar`/`_matar_arvore`/`spawn_subprocesso` nas cópias R25 e R26) são alcançáveis. O **controle positivo** prova que o analisador não é cego: partindo de `spawn_subprocesso` ele alcança `_encerrar` e `_matar_arvore`. O único criador de processo no fecho é `e7r34_spawn:SpawnPinado.spawn`. A referência remanescente é o default de expressão `spawn or spawn_subprocesso`; toda injeção alcançável passa spawn não-`None`, a entrada operacional recusa `espiao_spawn is None` e o ensaio confirma em runtime que `adapter.spawn` é o `SpawnPinado`. [GRAFO](<docs/especialista/granite/evidencias/E7-R34/E7-R34-GRAFO.json>)

## Ensaio de ponta a ponta (7 etapas)

Caminho **operacional** (launcher confiável → sessão R31 → `SpawnPinado`), com stub Python **inerte** local. **9/9 casos verdes.** [ENSAIO](<docs/especialista/granite/evidencias/E7-R34/E7-R34-ENSAIO.json>)

| Etapa | Estado | Evidência |
|---|---|---|
| 1. instalacao pinada | verde | `E7-R34-ENSAIO.json` |
| 2. trava por recurso e posse por aquisicao | verde | `E7-R34-ENSAIO.json` |
| 3. consumo do ato | verde | `E7-R34-ENSAIO.json` |
| 4. guarda pos-journal | verde | `E7-R34-ENSAIO.json` |
| 5. spawn pinado | verde | `E7-R34-ENSAIO.json` |
| 6. retorno com testemunha | verde | `E7-R34-ENSAIO.json` |
| 7. ACQ bracketado | verde | `E7-R34-ENSAIO.json` |

Números do nominal: **51 `Popen`**, **51 recibos por PID**, **0 auxiliares**, janela ACQ de **23.1 s**, **8 amostras válidas**, `amostra_max_s=5.0`, `orcamento_s=60.0`.

| Caso | O que prova | Resultado |
|---|---|---|
| `ensaio-nominal` | 7 etapas pelo caminho operacional | verde |
| `pin-red` | pin adulterado: o próprio spawn recusa, 0 Popen | verde |
| `pin-green-swap` | troca após a abertura: recusa pré-spawn, 0 Popen | verde |
| `focal-timeout` | stdout plausível não salva o timeout; término confirmado | verde |
| `focal-rc7` | RC≠0 com stdout plausível não é consumível | verde |
| `focal-prazo` | prazo vencido no commit: 0 spawns | verde |
| `focal-fsync` | fsync da autoridade falha: retorno não confirmado | verde |
| `focal-reentrada` | mesmo ato em processo novo: recusado | verde |
| `focal-b-bloqueada` | B bloqueada por A; depois A libera e B passa | verde |

## Zero ADB / aparelho / trava física

Varredura AST (docstrings removidas) dos módulos novos: **sem violação** — nenhum comando de dispositivo, nenhum `taskkill`, `killpg`, `/T` ou `ComSpec` no código executável. Zero ADB real: o binário não foi localizado nem resolvido. [VARREDURA](<docs/especialista/granite/evidencias/E7-R34/E7-R34-VARREDURA-OFFLINE.json>)

## Tabela de prontidão

| Item | Estado | Próxima condição |
|---|---|---|
| spawn operacional pinado (pin dentro do spawn) | medido nesta rodada | nenhuma (fechado no PC para o escopo do stub) |
| inalcancabilidade de taskkill/spawn_subprocesso | provado por grafo | nenhuma no PC |
| ensaio de ponta a ponta (7 etapas) | medido nesta rodada | nenhuma no PC |
| instalacao real e autoridade real | nao medido (aberto) | ordem escrita nova e exclusiva do Gustavo + emissor real verificavel |
| ACL / conta de servico do PC | nao medido (aberto) | provisionamento de conta de servico + revisao de ACL |
| continuidade apos perda indistinguivel | nao medido (bloqueado por desenho) | mecanismo de testemunha externa ao dominio (nao existe nesta fase) |
| fsync de diretorio no Windows | limitacao de plataforma (declarada) | aceitar a limitacao ou trocar o mecanismo |
| provisionamento no aparelho e config_id | nao congelado | ordem escrita nova e exclusiva do Gustavo |

Condições H1 são de uma **futura leitura** e **não foram tocadas**: `reaberta_nesta_rodada=False`. `config_id` confirmatório **não congelado**. Proposta **não executável** e modelo **não assinado**.

## Gates, custódia e selagem

- **Suítes do gate:** 52 passed / 0 failed / 0 skipped em 4 suítes; vacina formal `test_e7r34_spawn.py` com 13 testes.
- **Custódia:** R14–R33 com selos presentes = `True`; exceção histórica R17 (41 linhas) e divergência declarativa do R25 preservadas; nenhum snapshot resselado.
- **Fecho congelado:** 22 módulos ativos/testes/fixtures com caminho e SHA-256 (`7c5ba3cee416445f`); 142 módulos do candidato ficaram fora do fecho.
- **Cobertura de selagem:** 218 brutos por caso (inclui recibos por PID e journals de entrada/retorno/testemunha) + 22 arquivos de código/teste; manifesto com **256 linhas**, verificado por positivo + **7 negativos** (inclui `json_autodeclaracao`), segunda passada somente leitura e segundo selo sem ciclo.

## Estado das fases e decisão

- **F10.01/.02 parciais** (spawn pinado com pin dentro do spawn e inalcançabilidade provada no PC). **F10.03–.08 não executadas.**
- **Fonte→build parcial**; `config_id` confirmatório **não congelado**; **F01 fora**.
- Lacunas reais: autoridade real, instalação/ACL e conta de serviço, continuidade após perda indistinguível, `fsync` de diretório no Windows, provisionamento no aparelho e `config_id`.
- A leitura só pode acontecer por **ordem escrita nova e exclusiva do Gustavo, após parecer**. A sonda neural exige **outra ordem**. **PC verde não autoriza campo.**

## Evidências

[E7-R34-report.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R34/E7-R34-report.json>) · [E7-R34-report-validation.txt](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R34/E7-R34-report-validation.txt>) · [E7-R34-GATES.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R34/E7-R34-GATES.json>) · [E7-R34-SHA256.txt](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R34/E7-R34-SHA256.txt>) · [E7-R34-GRAFO.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R34/E7-R34-GRAFO.json>) · [E7-R34-FECHO.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R34/E7-R34-FECHO.json>) · [E7-R34-DOSSIE-LEITURA.md](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R34/E7-R34-DOSSIE-LEITURA.md>)

Devolvido para parecer.
