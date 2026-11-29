# Granite E7 R37 — leitura bloqueada no portão: a ordem escrita não existe

**24/11/2026 · F10 · revisão `20261124.21` · tentativa `E7-R37-20261124` · status: bloqueado** (no schema v3: `bloqueada_em_recurso`). A rodada abriu e fechou no **portão da seção 0**: o arquivo `ORDEM-LEITURA-E7-R37.md` não existe. Portanto **zero preparação, zero sessão, zero ADB, zero aparelho, zero trava, zero amostra**. Nada foi pedido, criado, completado ou deduzido; o binário da ferramenta de transporte **não foi procurado**.

- **Portão:** `D:/Projetos/SIG/docs/especialista/granite/ordens/ORDEM-LEITURA-E7-R37.md` **ausente**. A pasta `ordens` **existe** e contém **apenas** `MODELO-ORDEM-LEITURA-E7.md` (1.492 bytes, `62562b320ee93b1b87b899f218d88f2d31d7a46b62cb6fc8c72ee326d775a9a1`) — o prompt é explícito: o modelo **não é ordem e nunca a substitui**, e campo vazio ou com marcador `<...>` conta como item ausente. A varredura por nome nas duas raízes (`docs/especialista/granite` e `D:/Projetos/granite-lab`) achou **0 ocorrências** de `ORDEM-LEITURA-E7-R37`. Sem essa ordem, os **cinco itens obrigatórios** estão todos ausentes — inclusive a janela, sem a qual não há contra o que conferir o relógio.
- **Nada executado:** 0 cópia do candidato, 0 bootstrap da instalação, 0 conferência de pin, 0 inspeção ou aquisição da trava compartilhada, 0 sessão de leitura, 0 amostra de ACQ.
- **Trabalho de PC permitido nesta rodada:** ler o [parecer R35](<docs/especialista/granite/pareceres/PARECER-E7-R35-20261124.md>), o [parecer R36](<docs/especialista/granite/pareceres/PARECER-E7-R36-20261124.md>) e o [dossiê R35](<docs/especialista/granite/evidencias/E7-R35/E7-R35-DOSSIE-LEITURA.md>), conferir o portão, verificar a custódia R14–R36 e selar este relatório — nada disso toca aparelho, transporte ou trava.

## 1. O portão, item por item

| Item exigido pela ordem | Estado | Prova |
|---|---|---|
| 1. autorização de **uma** sessão somente leitura no CPH2747 `adb:100.108.27.64:5555`, com início e fim da janela (data/hora com fuso) | **ausente** | ordem inexistente |
| 2. caminho absoluto e SHA-256 da ferramenta nativa de transporte | **ausente** | ordem inexistente |
| 3. regra da trava compartilhada `…/build/.travas-e7/aparelho-100_108_27_64_5555.lock` | **ausente** | ordem inexistente |
| 4. caminhos definitivos da instalação (raízes de domínio, trava, resultados e recibos) | **ausente** | ordem inexistente |
| 5. nome do responsável | **ausente** | ordem inexistente |

`itens_obrigatorios=5`, `itens_declarados=0`, `itens_ausentes=5`. A janela da ordem fica `inicio=null`, `fim=null`, `dentro_da_janela=null`: sem janela declarada, **não existe** condição de horário a avaliar — o relógio do host no fechamento do portão foi `2026-11-24T16:50:31-03:00` (`2026-11-24T19:50:31Z`, fuso America/Sao_Paulo, offset fixo −03:00). O **hash da ordem fica `null`** porque não há arquivo a medir; não há "instalação", "journals de entrada/retorno/testemunha", "recibos por PID" nem "medição" a selar nesta rodada. [PORTAO](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R37/E7-R37-PORTAO.json>)

**A trava não foi tocada.** O caminho dela consta do prompt e é o mesmo que a ordem deve governar; nesta rodada ele não foi inspecionado, adquirido nem liberado (`acao_executada=nenhuma`, `inspecionada=False`, `adquirida=False`, `liberada=False`). Quando a ordem existir, a coordenação com a trava legada do CPH2747 é o item que o executável **não** pode decidir sozinho — é exatamente a lacuna que o parecer R35 apontou (a trava do candidato tem outro nome, derivado do digest do recurso, e não exclui a legada).

**Diferença material em relação ao R36:** o R36 bloqueou porque a pasta `ordens` **não existia**. Agora ela existe e traz o modelo deixado pelo parecer R36 — o portão continua fechado, porque o modelo não declara nenhum dos cinco itens e o próprio prompt o exclui como substituto. Um arquivo com o **nome exato** e os **cinco itens preenchidos** é a única coisa que abre a R37.

## 2. O que não aconteceu (negativas desta rodada)

| Ação proibida sem ordem | Executada |
|---|---|
| cópia do candidato R35 para `host-rc` | **0** |
| bootstrap da instalação real (modo `nativo`, pin, ato) | **0** |
| conferência de pin (caminho + SHA) | **0** |
| inspeção, aquisição ou liberação da trava compartilhada | **0** |
| sessão pelo launcher operacional (com `controle_rc` primeiro) | **0** |
| amostra de ACQ | **0** |
| chamada ADB de qualquer tipo | **0** |
| `am`, `pm`, `push`, `pull`, `rm`, `setprop`, `settings`, `run-as`, `force-stop`, `reboot`, launch, forward, verify, retry, recuperação | **0** |
| segunda sessão | **0** |
| procura, descoberta ou resolução do binário de transporte | **0** |

Não houve estado `incerto` nem aborto de execução: **não houve execução**. O procedimento humano do dossiê (preservar, não limpar, escalonar) permanece intacto e não foi acionado.

## 3. Observado nesta sessão (somente host)

- **Identidade do prompt:** a cópia do workspace `prompts/PROMPT-GRANITE-E7-R37-20261124.md` é **byte a byte idêntica** ao anexo recebido — 4.310 bytes, `40c72602cd851b8fee87669147ad077ff82b51d051ffd0dbe00cf9ee5ecbffd0` nos dois lados.
- **Referências lidas:** parecer R35 `0f05b74aca5cbb4f6493f58ecd26a728b219640eb4ff937b527639c728bad793`, parecer R36 `6483b8dec13936cb5109bfabae7e09a4efb9739015317e1cf620cf24b54ca3ab` e dossiê R35 `40a152ab6c280ba78a377d4112fc9913c14a4985551dc63255daaaa2e5501348` — lidos integralmente e não alterados.
- **Portão:** ordem ausente, pasta `ordens` presente só com o modelo, 0 ocorrências na varredura por nome.
- **Custódia:** 23/23 selos e 23/23 relatórios de R14 a R36 presentes, todos com `mtime` anterior ao início desta rodada; o manifesto `E7-R36-SHA256.txt` se re-verifica em **5/5 linhas**, 0 divergentes, 0 ausentes. `prompts/` e `relatorios/` seguem **sem subpastas**.
- **Ambiente coletado:** nenhum. Bateria, temperatura, `loadavg`, `MemAvailable`, `pins`, `presenca`, `pidof`, `boot_id`, `epoch` e `uptime` **não foram lidos** — são comandos no aparelho e exigem ordem.

## 4. Não concluído — e o que continua fora

**Não medido nesta sessão (nenhum destes valores é limite verificado):**

| Grandeza | Valor | Motivo |
|---|---|---|
| RC remoto propagado (via `controle_rc`) | **não medido** | nenhuma sessão existiu |
| `boot_id` do aparelho | **não medido** | nada foi lido do aparelho |
| offset `epoch_ms − uptime_s×1000` e largura do ACQ | **não medidos** | idem |
| custo por chamada e por amostra | **não medidos** | idem |
| presença do pacote (`presenca`, `pidof`, `listagem`) | **não observada** | idem |

**Não concluído — e que uma única sessão de leitura também não concluiria:** deriva, equivalência BOOTTIME, **aptidão para a sonda neural**, `config_id` e F01. A sonda neural exige **outra ordem, posterior ao parecer desta rodada**; PC verde não autoriza campo, e aqui nem PC verde houve.

## 5. Custódia e preservação

R14–R36 foram **preservados**: nenhum selo reescrito, nenhum snapshot resselado, nenhum relatório anterior tocado. A prova é dupla: (a) `mtime` de todos os **46 arquivos** (selo + relatório por rodada) anterior ao início da rodada; (b) re-verificação integral do manifesto R36, linha a linha, sem divergência. As exceções históricas declaradas no R35 (R17, R25 e R33) continuam como estavam — não foram reabertas. [CUSTODIA](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R37/E7-R37-CUSTODIA.json>)

A árvore do SIG já estava **suja antes** desta rodada — **148 entradas** não commitadas, sendo **29 modificadas** (`MODULE-MAP.md`, `activity_whisper.xml`, o conjunto `Whisper*`/`Live*`/`SttOutput*` e `docs/especialista/whisper/npu/planos/PLANO-WHISPER-NPU.md`) e **119 sem rastreio**, quase todas sob `docs/especialista/` (R18–R36 nunca foram adicionados ao índice); `HEAD=4bf079e1060b1c0e49fba5853d0bb0e275731186` em `main`. O executor **não tocou** em nenhum arquivo alheio: esta rodada acrescentou exatamente **duas entradas novas** — `relatorios/E7-R37-RELATORIO.md` e o diretório `evidencias/E7-R37/` — e nada fora de `docs/especialista/granite/`.

## 6. Selagem

Ordem executada: **Markdown → JSON → manifesto → verificador**. O JSON foi validado contra `SCHEMA-RELATORIO-FASE-v3.json` com `Draft202012Validator` + `FormatChecker` **antes** de entrar no manifesto (`erros=0`, `veredito=APTO`), com o JSON listado **primeiro** no manifesto e o Markdown por último.

- **No manifesto (5 linhas):** `E7-R37-report.json` (primeiro), `E7-R37-PORTAO.json`, `E7-R37-CUSTODIA.json`, `_verificador/r37-selo.py` e `E7-R37-RELATORIO.md`.
- **No segundo selo (4 linhas):** `E7-R37-SHA256.txt`, `E7-R37-report-validation.txt`, `E7-R37-verificador.json` e `_verificador/r37-selo.py` (o código aparece nas duas listas porque ele não pode selar a si mesmo dentro do próprio manifesto).
- **Negativos:** **7/7 rejeitados** — duplicado, hash divergente, JSON não primeiro, obrigatório ausente, caminho relativo, **autodeclaração** (`json_autodeclaracao`) e relatório × selo falso. O negativo de autodeclaração declara o **próprio caminho**, de modo que o detector é de fato exercitado.
- **Sem autodeclaração por desenho:** o `artifacts` do relatório não contém o relatório; o verificador confere que o caminho do JSON aparece só como primeira linha do manifesto.
- **Segunda passada** somente leitura e **segundo selo**: hashes estáveis antes/depois, sem ciclo; os quatro arquivos do segundo selo são selados em `E7-R37-SHA256-verificador.txt`.
- **Duas ressalvas de forma do parecer R36, corrigidas nesta rodada:** (a) o JSON do relatório chama-se **`E7-R37-report.json`**, como o prompt manda (o R36 usou `E7-R36-RELATORIO.json`); (b) a composição do manifesto e do segundo selo está declarada explicitamente acima e no verificador, em vez de o texto afirmar que o código do selo fica fora do manifesto — ele está nas duas listas, por desenho.

[VALIDACAO](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R37/E7-R37-report-validation.txt>) · [VERIFICADOR](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R37/E7-R37-verificador.json>) · [MANIFESTO](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R37/E7-R37-SHA256.txt>)

## 7. Estado das fases e decisão

- **F10.01/.02 adiadas** nesta rodada (nada reexecutado; o modo nativo e o controle de RC herdados do R35 não foram usados porque não houve sessão). **F10.03–.08 não executadas.**
- **Fonte→build parcial**; `config_id` confirmatório **não congelado**; **F01 fora**.
- **Bloqueio:** falta a **ordem escrita nova e exclusiva do Gustavo**, com os cinco itens, no caminho exato `ordens/ORDEM-LEITURA-E7-R37.md`. O modelo deixado na pasta **não conta**. O executor não pede, não cria, não completa e não deduz esse documento.
- **Recomendação:** preencher a ordem (sessão única com janela datada e fuso, pin caminho+SHA da ferramenta nativa, regra da trava compartilhada, caminhos definitivos da instalação, responsável) e só então autorizar nova tentativa; a leitura continua sendo o único caminho para o RC remoto, o ACQ e o ambiente. A sonda neural exige **outra ordem**, posterior ao parecer desta rodada.

## 8. Evidências

[E7-R37-PORTAO.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R37\E7-R37-PORTAO.json>) · [E7-R37-CUSTODIA.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R37\E7-R37-CUSTODIA.json>) · [E7-R37-report.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R37\E7-R37-report.json>) · [E7-R37-report-validation.txt](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R37\E7-R37-report-validation.txt>) · [E7-R37-SHA256.txt](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R37\E7-R37-SHA256.txt>) · [E7-R37-verificador.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R37\E7-R37-verificador.json>) · [E7-R37-SHA256-verificador.txt](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R37\E7-R37-SHA256-verificador.txt>) · [r37-selo.py](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R37\_verificador\r37-selo.py>)

Devolvido para parecer.
