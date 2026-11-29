# Granite E7 R33 — caminho ativo do stub fechado no PC

**24/11/2026 · F10 · revisão `20261124.17` · tentativa `E7-R33-20261124` · status: parcial para revisão.** Rodada **somente PC**: **zero ADB real** (nem localizar/resolver o binário), **zero aparelho**, **zero trava física**, **zero campo**. Nenhum ato real assinado, nenhum campo habilitado, nenhum verify/launch/forward, nenhum rebuild/troca de APK/CPU REF/F01/C86/E6 R26/F2/SIG/publicação.

## Decisão sobre o timeout

**Decisão:** o caminho ativo do stub **fecha no PC** para o escopo de **um único filho sem descendentes**; a trilha **não** é marcada como bloqueada, e também não se promete limpeza de árvore não instrumentada nem encerramento remoto. **Alvos observados:** `processos_criados=5` com recibo próprio por PID e `pids_nao_encerrados=0`. **Auxiliares observados:** `auxiliares=1` — **medido**, e o único registro é **sintético**, do caso que prova a exigência de caminho absoluto + pin independente; **nenhum auxiliar real foi criado** e nenhum helper de encerramento existe no caminho ativo.

O bruto selado da R32 (`p4-timeout`, digest conferido contra o manifesto R32) mostra um **helper efetivamente criado** com `argv[0]="taskkill"` (nome não absoluto) enquanto o agregado do caso e dos totais diz `auxiliares=0`; o `wait()` instrumentado escrevia em `processos[-1]`, atribuindo ao último alvo; e o caminho ativo encerrava por **escopo de árvore** (`taskkill /F /T`) confirmando pelo RC da ferramenta, não pelo handle do próprio filho. **RED reproduzido** em 3/3 casos, sem repetir a resolução por nome: processo **simulado em memória** e recibos sintéticos, ambos declarados. [RED](<docs/especialista/granite/evidencias/E7-R33/E7-R33-RED.json>)

**GREEN:** o caminho ativo passa a (1) usar **runtime absoluto com pin vindo da configuração do ensaio** — divergência recusa **antes** do spawn; (2) encerrar pelo **próprio handle** (`terminate`/`kill` + `wait`/`poll`) com **prazo de limpeza explícito de 5,0 s**, sem `taskkill`, `killpg`, `/T`, `ComSpec` ou resolução por nome; (3) gravar **recibo por instância/PID** (pedido, criação observada, marcador do corpo, pedido e confirmação de encerramento, RC) — o `wait` escreve no recibo **da própria instância**; (4) **medir** `auxiliares` em vez de constante literal, exigindo caminho absoluto e pin independente, contando a parte; e (5) reconciliar totais (`liberados + não_liberados == processos_criados`). **10/10 casos verdes.** [SUBPROCESSO](<docs/especialista/granite/evidencias/E7-R33/E7-R33-SUBPROCESSO.json>)

| Caso | O que prova | Resultado |
|---|---|---|
| `s1-nominal` (nominal) | 1 pedido, 1 criado, 0 auxiliares, RC 0, consumível | verde |
| `s2-pin-divergente` (pin divergente) | recusa antes do spawn: 0 pedidos, 0 criados | verde |
| `s3-falha-de-criacao` (falha de criação) | spawn falha sem PID, 0 marcador | verde |
| `s4-timeout` (timeout) | não utilizável mesmo com stdout plausível; término confirmado pelo handle | verde |
| `s5-rc-nao-zero` (RC não zero) | stdout plausível não torna consumível | verde |
| `s6-framing-sem-lf` (ausência de LF) | trilha confiável, retorno com LF final | verde |
| `s7-prazo-no-commit` (zero filho (journal)) | prazo vence no commit da intenção: 0 spawns | verde |
| `s8-releitura-sem-chamadas` (zero filho (releitura)) | releitura sem novas chamadas | verde |
| `s9-termino-incerto` (término incerto) | não confirmado ⇒ `incerto`, nunca verde | verde |
| `s10-auxiliar-exigido` (auxiliar exigido) | sem absoluto/pin recusado; contado a parte | verde |

Totais: `pedidos=6`, `processos_criados=5`, `filhos_diretos=0`, `auxiliares=1` (medido; 1 registro **sintético** no caso que prova a exigência de absoluto+pin — **nenhum auxiliar real**), `árvore=6`, `marcadores=5`, `recibos=5`, `pids_encerrados=5`, `pids_nao_encerrados=0`.

Escopo declarado: **um filho, sem descendentes, local**. Não há promessa de limpeza de árvore não instrumentada nem de encerramento remoto. `arvore_instrumentada=False`, `encerramento_remoto=False`, `helper_de_encerramento_criado=0`.

## Regressão focal e o que não foi medido

**Reexecutado nesta cópia:** exclusão A1/A2/B **7/7** (mesma credencial, processo novo, rollback, liberação repetida, posse perdida, queda do titular, corrida `O_EXCL`) e reentrada do mesmo ato em processo novo **3/3** (1 consulta cumulativa; consumo A=1, B=0). Guarda pós-journal, retorno indurável com testemunha e consumo por ato seguem cobertos pelas suítes verdes do gate. Catálogo, ACQ bracketado, limite de amostra e de sessão preservados; **H1/pins não reabertos** e a matriz não foi repetida. [EXCLUSAO](<docs/especialista/granite/evidencias/E7-R33/E7-R33-EXCLUSAO.json>) · [REENCONTRO](<docs/especialista/granite/evidencias/E7-R33/E7-R33-REENCONTRO.json>)

**Evidência herdada, não reexecutada:** matriz selada de cópia anterior. **Não medido:** custo físico, latência, aptidão, equivalência BOOTTIME, instalação real, ACL/conta de serviço, provisionamento no aparelho e continuidade após perda indistinguível.

## Tabela de prontidão

| Item | Estado | Próxima condição |
|---|---|---|
| verificação de host (caminho ativo do stub) | medido nesta rodada | nenhuma (fechado no PC para o escopo de um filho sem descendentes) |
| instalação real e autoridade real | não medido (aberto) | ordem escrita nova e exclusiva do Gustavo + emissor real verificável |
| ACL / conta de serviço do PC | não medido (aberto) | provisionamento de conta de serviço + revisão de ACL |
| continuidade após perda indistinguível | não medido (bloqueado por desenho) | mecanismo de testemunha externa ao domínio (não existe nesta fase) |
| medições ainda necessárias no aparelho | não executadas (F10.03–F10.08) | ordem escrita nova e exclusiva do Gustavo |

Condições H1 são de uma **futura leitura** e **não foram tocadas**: `reaberta_nesta_rodada=False`. `config_id` confirmatório **não congelado**. Proposta **não executável** e modelo **não assinado**.

## Gates, custódia e selagem

- **Suítes do gate:** 311 passed / 0 failed / 2 skipped em 18 suítes; vacina formal `test_e7r33_timeout.py` com 18 testes.
- **Falhas pré-existentes** (medidas na raiz R32, não são regressão): `test_e7r24_limites.py`, `test_e7r9.py`.
- **Custódia:** R14–R32 com selos presentes = `True`; exceção histórica R17 (41 linhas) e divergência declarativa do R25 preservadas; nenhum snapshot resselado.
- **Cobertura de selagem:** 341 brutos por caso + 33 arquivos de código/teste + dependências ativas ({"python": "3.11.0", "pytest": "9.0.3", "jsonschema": "4.26.0", "psutil": "7.2.2"}); manifesto com **390 linhas**, verificado por positivo + 6 negativos, segunda passada somente leitura e segundo selo sem ciclo.
- **Varredura estática:** sem violação; zero ADB/aparelho/trava física.

## Estado das fases e decisão

- **F10.01/.02 parciais** (posse por aquisição, exclusão por recurso e caminho ativo do subprocesso no PC). **F10.03–.08 não executadas.**
- **Fonte→build parcial**; `config_id` confirmatório **não congelado**; **F01 fora**.
- Lacunas reais: instalação/autoridade reais, ACL/conta de serviço do PC, continuidade após perda indistinguível e provisionamento no aparelho.
- Uma futura medição exige **parecer e ordem escrita nova e exclusiva do Gustavo**; sonda neural só depois e com outra ordem. **Devolvido para parecer. PC verde não autoriza campo.**

## Evidências

[E7-R33-report.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R33/E7-R33-report.json>) · [E7-R33-report-validation.txt](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R33/E7-R33-report-validation.txt>) · [E7-R33-GATES.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R33/E7-R33-GATES.json>) · [E7-R33-SHA256.txt](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R33/E7-R33-SHA256.txt>) · [E7-R33-MAPA.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R33/E7-R33-MAPA.json>) · [E7-R33-COBERTURA.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R33/E7-R33-COBERTURA.json>) · [E7-R33-PRONTIDAO.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R33/E7-R33-PRONTIDAO.json>) · [E7-R33-PROPOSTA.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R33/E7-R33-PROPOSTA.json>)

Devolvido para parecer.
