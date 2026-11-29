# Granite Lab — E7 R34: candidato operacional único de leitura (só PC)

Você é o executor Granite STT. **Antes de começar, crie a lista nativa do Harness (`todo_write`)**, com uma tarefa por trilha mais a entrega. Atualize a lista ao avançar e grave checkpoints. Esta é uma rodada de **consolidação**: o objetivo é deixar um candidato operacional único e congelado, pronto para o Gustavo decidir sobre uma futura leitura. Não é para abrir novas frentes.

**F10 · tentativa `E7-R34-20261124`.** Leia o [parecer R33](<D:/Projetos/SIG/docs/especialista/granite/pareceres/PARECER-E7-R33-20261124.md>). Trabalhe em cópia nova em `D:/Projetos/granite-lab/build/E7-R34-resultados-20261124/host-rc/`.

**Restrições:**
- **Só PC. Zero ADB real, inclusive localizar ou resolver o binário. Zero aparelho, zero trava física, zero campo.**
- Não peça autorização, não assine ato real, não rode verify, launch, forward, contenção ou retirada reais, não faça rebuild nem troca de APK, e não toque H1, F01, C86, F2, SIG ou publicação.
- Preserve R14–R33 com as exceções históricas R17 e R25; não ressele snapshots.

## 1. Spawn operacional pinado (P0)

- Crie **um módulo operacional** de spawn, fora de `tests/` e fora dos módulos de ensaio, que seja o único caminho de criação de processo da leitura. Ele deve:
  - **receber o pin** (caminho absoluto + SHA esperados) da instalação confiável;
  - **conferir o pin dentro do próprio spawn**, imediatamente antes do `Popen`;
  - encerrar pelo **próprio handle**, com prazos explícitos, classificando o término como `confirmado` ou `incerto`;
  - gravar um recibo por PID.

  Não deve haver `RUNTIME` global mutável nem helper por nome.
- Ligue esse módulo à entrada operacional pelo launcher confiável. `espiao_spawn` fica só para testes; uma execução operacional sem o módulo pinado é recusada.
- Torne inalcançáveis, a partir do launcher de leitura, `_matar_arvore`/`taskkill` e qualquer `spawn_subprocesso` herdado. Prove isso por grafo de imports/chamadas do candidato, não por busca textual.
- **RED/GREEN:**
  - com pin adulterado *na instalação*, o próprio spawn recusa: 0 `Popen`, nenhum recibo de criação;
  - executável trocado depois da abertura da sessão é recusado na guarda pré-spawn.

  Defina o pin esperado do runtime/stub de teste como **constante de fixture gravada antes da execução**, não como hash do executável calculado no mesmo processo que o usa.
- Auxiliares: o caminho de leitura não cria nenhum. Se algum aparecer, isso é falha do caso, e não "recusa" registrada depois da criação.

## 2. Candidato congelado e ensaio de ponta a ponta

- Congele `host-rc` com fecho de dependências (módulos ativos, caminho e SHA) a partir do launcher de leitura. Rode **um ensaio nominal de ponta a ponta** com stub Python inerte pelo caminho operacional, passando por:
  1. instalação pinada;
  2. trava por recurso e posse por aquisição;
  3. consumo do ato;
  4. guarda pós-journal;
  5. spawn pinado;
  6. retorno com testemunha;
  7. ACQ bracketado (≥5 pares, ≥20 s conforme ato, ≤5 s/amostra, ≤60 s/sessão).
- Rode também focais curtos: timeout, RC≠0 com stdout plausível, prazo vencido no commit, falha de `fsync` da autoridade do retorno, reentrada do mesmo ato em processo novo e B bloqueada por A.
- Separe **reexecutado nesta rodada**, **herdado com hash** e **não medido**. Não repita a matriz integral.

## 3. Dossiê de decisão para o Gustavo

Entregue um documento curto, `E7-R34-DOSSIE-LEITURA.md`, com:
- o catálogo exato de comandos de leitura;
- os limites e critérios de aborto;
- o que a leitura mediria e o que **nunca** concluiria;
- as lacunas que o PC não fecha: autoridade real, instalação/ACL e conta de serviço, continuidade após perda indistinguível, `fsync` de diretório no Windows, provisionamento no aparelho e `config_id`;
- o procedimento humano para estado `incerto` ou órfão;
- o modelo de ato **não assinado**.

Diga explicitamente que a leitura só pode acontecer por ordem escrita nova e exclusiva do Gustavo, após parecer, e que a sonda neural exige outra ordem.

## 4. Custódia

- Sele código e dependências ativas, testes, brutos por caso, recibos por PID, journals de entrada, retorno e testemunha, e o dossiê.
- Ordem: Markdown final → JSON → manifesto → verificador.
- O JSON **não declara o próprio SHA**: ele é coberto pelo manifesto. O verificador deve rejeitar autodeclaração e qualquer divergência entre declaração e selo.
- Valide com schema v3 + `FormatChecker`, JSON primeiro, caminhos únicos, negativos e segundo selo sem ciclo.

**Relatório obrigatório, mesmo em bloqueio:** `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R34-RELATORIO.md`. Abra com:
- o RED/GREEN do pin dentro do spawn;
- a prova de inalcançabilidade do `taskkill`;
- o ensaio de ponta a ponta;
- **zero ADB/aparelho/trava física**.

Registre também: F10.01/.02 parciais; F10.03–.08 não executadas; fonte→build parcial; `config_id` não congelado; F01 fora (886 forwards projetados, 202 revisões pendentes).

Evidências em `D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R34/`. `prompts/` e `relatorios/` ficam sem subpastas. **PC verde não autoriza campo.**
