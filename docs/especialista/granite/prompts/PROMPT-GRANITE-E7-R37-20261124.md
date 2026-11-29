# Granite Lab — E7 R37: leitura somente leitura única (CONDICIONADA a ordem escrita)

Você é o executor Granite STT. **Antes de começar, crie a lista nativa do Harness (`todo_write`)** com as etapas abaixo e atualize-a ao avançar.

**F10 · tentativa `E7-R37-20261124`.** Leia o [parecer R35](<D:/Projetos/SIG/docs/especialista/granite/pareceres/PARECER-E7-R35-20261124.md>), o [parecer R36](<D:/Projetos/SIG/docs/especialista/granite/pareceres/PARECER-E7-R36-20261124.md>) e o [dossiê R35](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R35/E7-R35-DOSSIE-LEITURA.md>).

## 0. Portão: sem ordem, nada acontece

Esta rodada **só existe** se houver o arquivo `D:/Projetos/SIG/docs/especialista/granite/ordens/ORDEM-LEITURA-E7-R37.md`, escrito pelo Gustavo. O arquivo `MODELO-ORDEM-LEITURA-E7.md` **não é ordem** e nunca a substitui. Campo vazio ou com marcador `<...>` conta como item ausente. A ordem precisa conter **todos** os itens abaixo:
1. autorização explícita de **uma** sessão de leitura somente leitura no CPH2747 `adb:100.108.27.64:5555`, com início e fim da janela (data/hora com fuso);
2. o **caminho absoluto e o SHA-256** da ferramenta nativa de transporte;
3. a regra para a **trava compartilhada** `D:/Projetos/granite-lab/build/.travas-e7/aparelho-100_108_27_64_5555.lock`: adquiri-la junto da trava do candidato, ou declarar que nada mais usa o aparelho durante a janela;
4. os caminhos definitivos da instalação (raízes de domínio, trava, resultados e recibos);
5. o nome do responsável.

**Se o arquivo não existir, ou faltar qualquer item, ou a hora atual estiver fora da janela, faça só isto:** não toque em nada e escreva o relatório obrigatório com status `bloqueado` e o motivo. Não peça a ordem, não a crie, não a complete, não deduza nenhum dado e não procure o binário. Sem ordem válida, valem todas as proibições das rodadas de PC.

## 1. Com ordem válida: preparar sem tocar no aparelho

- Copie o candidato R35 (fecho congelado) para `D:/Projetos/granite-lab/build/E7-R37-resultados-20261124/host-rc/` e confira os SHAs do fecho.
- Faça o bootstrap explícito, **uma única vez**, da instalação real com os caminhos da ordem: modo `nativo`, pin = caminho+SHA da ordem e ato registrado. Confira o pin **antes** de qualquer chamada.
- Coordene a trava compartilhada exatamente como a ordem manda. Se ela estiver ocupada ou em estado incerto, aborte sem remover nada.

## 2. Uma sessão, e nada mais

- Uma única sessão pelo launcher operacional, com o catálogo fechado R35 e **`controle_rc` como primeiro passo**. Se o resultado for `rc_nao_propagado`, a sessão termina ali.
- Limites: ≥5 pares e ≥20 s de ACQ, ≤5 s por amostra e ≤60 s por sessão.
- **Proibido:** escrita no aparelho, `am`, `pm`, `push`, `pull`, `rm`, `setprop`, `settings`, `run-as`, `force-stop`, `reboot`, launch, forward, verify, retry, recuperação, segunda sessão e qualquer comando fora do catálogo.
- Diante de qualquer aborto ou estado `incerto`, aplique o procedimento humano do dossiê: preservar, não limpar, escalonar.
- Libere apenas as próprias travas.

## 3. Relatório

Separe:
- **observado nesta sessão:** RC remoto propagado ou não, `boot_id`, offset e largura do ACQ, custo por chamada e por amostra, ambiente coletado (sem conclusão de limiar), presença do pacote;
- **não concluído:** deriva, equivalência BOOTTIME, aptidão para a sonda neural, `config_id` e F01.

Sele o código ativo, a ordem (hash), a instalação, os journals de entrada/retorno/testemunha, os recibos por PID e a medição, na ordem Markdown → JSON → manifesto → verificador. Valide com schema v3 + `FormatChecker`, JSON primeiro, sem autodeclaração, com negativos e segundo selo. Preserve R14–R36. O JSON do relatório se chama `E7-R37-report.json`.

**Relatório obrigatório, inclusive no caso bloqueado:** `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R37-RELATORIO.md`. Evidências em `D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R37/`. `prompts/` e `relatorios/` ficam sem subpastas.

Registre também: F10.03–.08 não executadas, salvo o que a leitura cobrir; fonte→build parcial; F01 fora. **A sonda neural exige outra ordem, posterior a este parecer.**
