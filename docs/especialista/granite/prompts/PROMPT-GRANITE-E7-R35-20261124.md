# Granite Lab — E7 R35: modo nativo e controle de RC (última rodada de PC antes da decisão)

Você é o executor Granite STT. **Antes de começar, crie a lista nativa do Harness (`todo_write`)** com uma tarefa por item abaixo mais a entrega, e atualize-a ao avançar. Rodada **curta e fechada**: não abra frentes novas.

**F10 · tentativa `E7-R35-20261124`.** Leia o [parecer R34](<D:/Projetos/SIG/docs/especialista/granite/pareceres/PARECER-E7-R34-20261124.md>). Trabalhe em cópia nova do candidato R34 em `D:/Projetos/granite-lab/build/E7-R35-resultados-20261124/host-rc/`.

**Restrições:**
- **Só PC. Zero ADB real, inclusive localizar ou resolver o binário. Zero aparelho, zero trava física, zero campo.**
- Não peça autorização, não assine ato e não toque H1, APK, F01, C86, F2, SIG ou publicação.
- Preserve R14–R34 com as exceções históricas R17, R25 e R33; não ressele snapshots.

## 1. Modo nativo do `SpawnPinado`

- Acrescente um modo explícito em que `argv[0]` é o **próprio executável pinado** e nenhum runtime é prefixado. O modo vem da instalação confiável, nunca da solicitação. O modo "script + runtime" continua para o stub.
- Teste o modo nativo com um executável local já existente e inerte, pinado por caminho absoluto e SHA de fixture gravado antes da execução. Uma opção é o próprio `python.exe` como executável nativo, com argumentos fechados.
- Cubra:
  - pin divergente (0 `Popen`);
  - troca após a abertura (0 `Popen`);
  - nominal;
  - timeout;
  - RC≠0 com stdout plausível.

  Não use nenhuma ferramenta de dispositivo, nem como nome.

## 2. Controle de propagação de RC

- Acrescente ao catálogo de leitura um ID somente leitura, `controle_rc`, executado como **primeiro passo** da sessão: um comando de shell sem efeito que termina com um código conhecido diferente de zero (por exemplo, `exit 3`), cujo RC esperado é exatamente esse.
- Se o RC observado for diferente, a sessão aborta com `rc_nao_propagado` antes de qualquer outra leitura, e com zero efeito novo.
- No dublê, prove três casos: propagação correta (segue), RC sempre 0 (aborta) e RC ausente (aborta).
- Atualize o dossiê: explique que esse passo existe porque o PC não prova a semântica de RC do transporte real.

## 3. Dossiê e regressão

- No dossiê, acrescente:
  - TOCTOU entre o hash e a criação do processo, sob o modelo de processos cooperantes;
  - o recibo por PID só é gravado no fim (uma queda deixa apenas a intenção no journal) e o que fazer nesse caso no procedimento humano;
  - o modo nativo exigido para a ferramenta real e a necessidade de o pin dela ser fornecido pelo Gustavo **na ordem**, nunca descoberto pelo executor.
- Rode o ensaio de ponta a ponta R34 nos dois modos e as focais herdadas de posse A1/A2/B, consumo e reentrada do mesmo ato, falha de `fsync` do retorno e prazo no commit. Não repita a matriz.

## 4. Custódia e entrega

- Ordem: Markdown final → JSON → manifesto → verificador. Sem autodeclaração do JSON, com schema v3 + `FormatChecker`, JSON primeiro, caminhos únicos, negativos e segundo selo sem ciclo.
- Sele o código ativo, os testes, os brutos por caso, os recibos por PID, os journals e o dossiê atualizado.

**Relatório obrigatório, mesmo em bloqueio:** `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R35-RELATORIO.md`. Abra com:
- o modo nativo;
- o controle de RC;
- o resultado das focais;
- **zero ADB/aparelho/trava física**.

Registre também: F10.01/.02 parciais; F10.03–.08 não executadas; fonte→build parcial; `config_id` não congelado; F01 fora (886 forwards projetados, 202 revisões pendentes).

Evidências em `D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R35/`. `prompts/` e `relatorios/` ficam sem subpastas. **PC verde não autoriza campo**: a leitura depende de ordem escrita nova e exclusiva do Gustavo; a sonda neural, de outra.
