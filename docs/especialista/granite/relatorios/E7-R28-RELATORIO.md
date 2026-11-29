# Granite E7 R28 — retorno verificável e ato consumido fora da saída

**24/11/2026 · F10 · revisão `20261124.12` · tentativa `E7-R28-20261124` · status: parcial para revisão.** Rodada **offline**: **zero ADB real, zero aparelho, zero trava física, zero campo**. Nem o executável foi procurado/resolvido contra aparelho: o único `spawn` é o dublê injetado.

## Os dois RED/GREEN decisivos

| # | RED reproduzido no candidato R27 | Correção na R28 | GREEN |
|---|---|---|---|
| 1 | `OSError` no `os.fsync` REAL do arquivo de retornos, após o `flush`: execução diz `retorno_confirmado=False`/`consumivel=False`, mas a releitura dos mesmos bytes diz `confiavel=True`, `todos_confirmados=True`, `entrega_geral=completa` (defeito `True`) | protocolo de **testemunha escrita depois do fsync** da autoridade, ligada aos bytes exatos/`seq`/op/sessão/nonce/identidade; ausência ou divergência => **indeterminado**; releitura passa a ser **gate**, `recusada` nunca é sucesso | `test_e7r28_releitura` + ensaio `17-retorno-fsync-falha` |
| 2 | mesmos bytes de ato/janela, mesmo token e trava; **só a trilha muda de caminho** e a segunda sessão entrega outra consulta (2 no total; defeito `True`) | consumo durável de ID/nonce sob `O_EXCL`+`fsync` numa **raiz de controle confiável independente de saída/token/trilha**; chave derivada de campos canonizados (não dos bytes crus); sem apagar/devolver vaga | `test_e7r28_consumo` + `e7r28_red_reproducao.py` (`red-2`) |

## Efeitos cumulativos após a saída alternativa

- O RED-1 permanece **indeterminado** mesmo quando os bytes do retorno estão íntegros e com `stdout` plausível: a testemunha posterior é a única prova aceita; `recusada` prova recusa, nunca leitura bem-sucedida.
- O RED-2 permanece **queimado** após saída alternativa: mudar outdir, caminho da trilha ou token não devolve a vaga; raiz de controle divergente é domínio distinto, não reabertura do mesmo ato.
- Estado duplo e primeiro erro são expostos na releitura; nenhum `stdout` plausível de retorno indurável pode influir no veredito.

## Total de entradas vs spawns (medido, não inferido)

- Ensaio completo: **224 intenções duráveis** contra **222 spawns** no dublê. Cada caso tem os três fluxos gravados separadamente: intenção (`LEITURA.jsonl`), spawn (contador do dublê) e retorno (`LEITURA.jsonl.retornos.jsonl` + testemunhas).
- Nominal: **24.0 s** de janela real e **51 chamadas** — preservando o número da R27; a guarda e o consumo não introduziram consulta nem custo.
- Casos de recusa: **0 spawn** afirmado por concordância entre contador do dublê e ausência/`spawn=0` no retorno — nunca por exceção genérica.

## Auditoria de retorno, releitura e unicidade

- **Testemunha pós-fsync:** o registro de autoridade é gravado com `retorno_confirmado="pendente"`; só depois do `fsync` bem-sucedido é que a testemunha é escrita e `retorno_confirmado=True` atribuído na execução. Não alegamos provar o `fsync` do último registro pelos bytes nem recuperação contra queda de energia.
- **Releitura verificável:** exige framing íntegro, trilha confiável, RC/interpretação válidos por operação, entrada/retorno pareados e prova posterior do commit. Testemunha faltante, truncada, duplicada, de outra sessão, com digest/seq trocados => indeterminado.
- **Gate consome a releitura:** sem resultado utilizável na execução e releitura verificável, a amostra é recusada; a releitura não é anotação ignorada.
- **Ato de sessão única:** domínio = raiz de controle do recurso pinado, independente de saída, token e trilha; consumo antes da primeira consulta; falha anterior ao consumo não queima, consumo confirmado queima, estado ilegível/indeterminado bloqueia. Leitura passiva não cria registro.
- **Bracket preservado:** boot→epoch→uptime→epoch→boot, mesmos BOOT/RCs, NaN/inf recusados, ≥5 amostras e ≥20 s, amostra ≤5 s, sessão ≤60 s, quantização/largura/deriva separadas — deriva **não medida**.

## RED observado (antes de qualquer correção)

- `python e7r28_red_reproducao.py` no **candidato R27 congelado**: RED-1 com injeção real no `fsync` do retorno (execução indeterminada vs releitura completa); RED-2 com duas consultas ao trocar só a trilha.
- Os dois defeitos são verificados por predicado explícito em [E7-R28-RED.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R28/E7-R28-RED.json>) (`casos.*.parecer.defeito_reproduzido`), não por inspeção manual.

## GREEN observado (candidato R28)

- Suítes: **303 passed / 0 failed** (r28_consumo=12, r28_releitura=13, herdadas_focais=152, r27_regressao=40, r26_transporte=18, r26_ato=21, r26_leitura=23, r26_regressao=7, r26_selagem=6, r26_red_cardinal=11).
- Ensaio de leitura no dublê: **16/16 casos verdes** — nominal com 8 amostras válidas, janela **24.0 s**, offset 1795298440000.0 ms, ambiente apto=True.
- Matriz herdada referenciada: veredito=True (referência histórica selada, não reexecutada).
- Custódia: R14–R27 com selos presentes=True; anomalia R17 (40/41) preservada=True; divergência declarativa do Markdown R25 preservada=True.

## O que foi corrigido, por achado do parecer R27

1. **Testemunha posterior.** `registrar_retorno28` separa autoridade de prova: o `fsync` da autoridade precede a testemunha, que vincula os bytes exatos; `retorno_confirmado=True` só vale após os dois commits.
2. **Releitura como gate.** `reler_amostra` passa a exigir testemunha íntegra e coerente, rejeita `recusada`, expõe estado duplo/primeiro erro e é consumida por `medir` como condição de aceite.
3. **Consumo no domínio da bancada.** `e7r28_consumo` grava sob exclusão uma vaga durável numa raiz de controle explícita; a chave vem de campos canonizados, não dos bytes do ato nem da trilha.
4. **Sem segunda vaga por saída alternativa.** Outro outdir/trilha/token não gera nova consulta; raiz divergente é domínio distinto; registro truncado ou sem testemunha bloqueia.
5. **R27 preservado.** Guarda na borda, janela comparada, sem overrides, modelo não assinado bloqueia, ciclo da trava transacional e rollback da própria trava permanecem intactos.

## Alcance testado e limites declarados

- Testado no PC: catálogo/argv, adaptador com stub em `tempfile` e dublê em memória, testemunha pós-fsync, releitura verificável, consumo `O_EXCL`, concorrência, reabertura, selagem.
- **Não** testado: aparelho, janela/trava físicas, `adb` real, campo, execução neural, custo real, deriva física, equivalência com BOOTTIME, recuperação contra queda de energia.
- `assinatura` é fixture sintética; a autoridade do Gustavo e os bytes exatos do ato precisam ser verificados **fora dos dados fornecidos pelo chamador** em futura medição. `ambiente.apto` não significa 'apto' sem limites explícitos: aqui é evidência coletada.
- `presenca`/`pidof`/`listagem` com falha ficam indeterminados; medição coletada ≠ aptidão de campo. Nada no PC mede clocks/custos físicos.
- Suíte **integral** fora do gate: {'failed': 15, 'passed': 399, 'skipped': 2} (falhas de raiz já existente e fixture ausente, comportamento histórico).

## Estado das fases

- **F10.01/.02 parciais** (caminho de leitura no PC; nada em campo).
- **F10.03–F10.08 não executadas**.
- **Fonte→build parcial**: `config_id` confirmatório **não congelado**.
- **F01 fora de escopo** (886 forwards projetados, 202 revisões pendentes).
- **Publicação/promoção de APK ou pacote nativo: não executada.**
- **Rota H1 não reaberta, pins não trocados:** OnePlus 15 CPH2747/SM8850/arm64-v8a; APK `e6r23`/12, ORT 1.29.0/QAIRT v81, H1-8 `pt_br_1550` dev, T400→T400→T200, frames 400/400/129 e pad 0/0/71, QNN HTP estrito sem fallback, projetor CPU/editor `int8b-blk128` CPU/6, `PRESERVE`, 3 reparos desligados, 6 escopos CTC, uma vaga e até 3 forwards em futura ordem neural separada.

## Proposta (não executável nesta sessão)

- [E7-R28-PROPOSTA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R28/E7-R28-PROPOSTA.json>): catálogo/limites exatos, abortos e ato modelo não assinado.
- [E7-R28-AUTORIZACAO.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R28/E7-R28-AUTORIZACAO.json>): **modelo não assinado** do ato de leitura.
- Se passar no PC, devolver para parecer antes de qualquer ordem escrita nova e exclusiva de leitura. Neural sempre posterior e separada. **PC verde não autoriza campo.**

## Evidências

- [E7-R28-report.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R28/E7-R28-report.json>) · [E7-R28-report-validation.txt](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R28/E7-R28-report-validation.txt>) · [E7-R28-GATES.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R28/E7-R28-GATES.json>) · [E7-R28-MAPA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R28/E7-R28-MAPA.json>) · [E7-R28-MEDICAO.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R28/E7-R28-MEDICAO.json>) · [E7-R28-ENSAIO-LEITURA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R28/E7-R28-ENSAIO-LEITURA.json>) · [E7-R28-RED.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R28/E7-R28-RED.json>) · [E7-R28-PROPOSTA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R28/E7-R28-PROPOSTA.json>) · [E7-R28-AUTORIZACAO.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R28/E7-R28-AUTORIZACAO.json>) · [E7-R28-COBERTURA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R28/E7-R28-COBERTURA.json>) · [E7-R28-SHA256.txt](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R28/E7-R28-SHA256.txt>) · [E7-R28-verificador.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R28/E7-R28-verificador.json>) · [E7-R28-SHA256-verificador.txt](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R28/E7-R28-SHA256-verificador.txt>)

Devolvido para parecer.
