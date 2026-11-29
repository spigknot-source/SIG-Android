# Granite E7 R31 — exclusão por recurso e subprocesso isolado

**24/11/2026 · F10 · revisão `20261124.15` · tentativa `E7-R31-20261124` · status: parcial para revisão.** Rodada **somente PC**: **zero ADB real** (nem buscar/resolver o executável), **zero aparelho**, **zero trava física**, **zero campo**. Nenhum ato real assinado, nenhum campo habilitado, nenhum verify/launch/forward, nenhum rebuild/troca de APK/CPU REF/F01/C86/E6 R26/F2/SIG/publicação.

## Abertura — a trava protege o recurso, não o token nem o ato

No candidato R30 congelado, a trava era derivada do **token** (`e7r30_confianca.py:567-568`): com dois atos válidos do **mesmo recurso** e tokens diferentes, A e B comprovaram **posse simultânea** e fizeram **uma consulta cada ao dublê com RC 0**, sem liberar a primeira trava. Travas distintas (`trava_diretorio / (prefixo + token + '.lock')`), mesmo diretório, mesmo recurso. Não é duplicação do mesmo ato: cada ato consome a própria vaga. [RED: E7-R31-RED.json]

Na R31, o **objeto de exclusão é único e derivado da identidade canônica/pinada do recurso** (`modelo/serial/endpoint/pacote`), nunca de `token`, `id_ato`, revisão, operador ou diretório de saída. O token é **credencial de posse gerada no lado confiável** (digest registrado por ato), nunca componente do pathname; caminho de trava em solicitação é recusado. A saída é confinada ao diretório de resultados declarado na instalação, validado antes de gravar, sem alias/reparse não comprovado.

**GREEN decisivo:** A segura a trava; B com **outro ato válido** e outra credencial é recusada com **0 chamadas extras** e **não perde a vaga**; após saída limpa de A, B começa e consome a própria vaga. Totais: `2` chamadas, `2` consumos, trava liberada ao fim. [Ensaio: E7-R31-EXCLUSAO.json]

## Reentrada no mesmo processo × em processo novo

- **Mesmo processo, mesma credencial:** reentrada detectada (`trava_reentrada`), **1 chamada**, **1 consumo** — não são duas posses. [g9]
- **Processos Python novos:** A e B rodam em dois `Process(spawn)` com PIDs distintos (`58736, 61444`), instalacao **já provisionada** e **pinada pelo fixture**, sincronizados por `multiprocessing.Event` de prontidão e `wait(timeout=30s)` — sem `sleep` arbitrário. A permanece viva enquanto B tenta: B é recusada com `trava_do_recurso_ocupada`; na ordem sucessiva B entra e consome a própria vaga. Variáveis de ambiente e `cwd` do solicitante não redirecionam o launcher (o objeto deriva da instalação pinada). **A independência é atribuída ao processo observado**, não à reabertura de um objeto Python. [g10/g11]

## Subprocesso isolado — contagem e escopo declarados

Stub `.cmd` **inerte**, sem descendentes externos, com caminho absoluto e identidade fixada fora de `PATH`, `COMSPEC` e cwd fornecidos pelo solicitante. **Nenhuma tentativa de buscar ou resolver ADB existe na fixture R31**, inclusive negativos. Helper de encerramento por PID absoluto (não por nome). Contadores **separados e declarados**: `pedidos` (chamadas ao spawn injetado), `filhos_diretos` (linhas escritas pelo próprio stub), `auxiliares_internos` (**0 por construção**), `árvore` (diretos + auxiliares). **Não se substitui contagem de processos por contagem de marcadores do stub.** Totais: `{"pedidos": 5, "filhos_diretos": 5, "auxiliares_internos": 0, "arvore": 5, "intencoes": 6, "retornos": 6}`. Casos: nominal, RC não zero com stdout plausível, framing sem LF, timeout, incerteza/limpeza do filho, **0 filhos no vencimento do commit da intencao** e **0 consultas na releitura**. [E7-R31-SUBPROCESSO.json]

## Cobertura, limites e custódia

- **Suítes do gate:** `363 passed / 0 failed / 2 skipped`, incluindo a vacina formal `test_e7r31_exclusao.py` (12 testes).
- **Ensaio de exclusão:** `11/11` casos verdes, incluindo saída alternativa, mesmo ato repetido, atualização sem mudar o recurso, rollback na abertura, posse perdida, trava de terceiro e queda do titular.
- **Trilha de subprocesso:** `6/6` casos verdes.
- **Relógio do dublê não mede custo físico, latência, aptidão ou equivalência BOOTTIME.** Stub inerte prova framing/RC/timeout, não sonda de aparelho.
- **Perda/rollback indistinguível** continua não detectável; não há verificador de **autoridade real**; em Windows não há `fsync` de diretório.
- **Custódia:** R14–R30 com selos presentes = `True`; exceção histórica R17 (41 linhas) preservada; divergência declarativa do Markdown R25 preservada; nenhum snapshot resselado. Matriz, se mencionada, é herdada de cópia selada e **não reexecutada**. Separação: comprovado (PC), herdado (matriz/R14–R30), não testado (campo/autoridade real).
- **Varredura estática:** `sem violação`; zero ADB/aparelho/trava física.
- **Segunda passada somente leitura:** reconfere **todos os hashes do manifesto** (12/12 linhas), o verificador (positivo + 6 negativos), a cobertura por caso (RED, 11/11 exclusão, 6/6 subprocesso), o schema v3 e a cadeia do segundo selo — todos conferem. [E7-R31-SEGUNDA-PASSADA.json]

## Estado das fases e decisão

- **F10.01/.02 parciais** (caminho de leitura e exclusão no PC). **F10.03–.08 não executadas.**
- **Fonte→build parcial**; `config_id` confirmatório **não congelado**; F01 fora (886 forwards projetados, 202 revisões pendentes).
- Proposta de leitura **não executável nesta rodada** e modelo **não assinado** preservados. Lacunas reais: instalação/autoridade reais, ACL/conta de serviço do PC, continuidade após perda indistinguível e provisionamento no aparelho. **Nenhuma credencial, domínio ou trava real criada.**
- Uma futura medição exige **parecer e ordem escrita nova e exclusiva do Gustavo**; sonda neural só depois e com outra ordem. **Devolvido para parecer. PC verde não autoriza campo.**

## Evidências

[E7-R31-report.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R31/E7-R31-report.json>) · [E7-R31-report-validation.txt](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R31/E7-R31-report-validation.txt>) · [E7-R31-GATES.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R31/E7-R31-GATES.json>) · [E7-R31-SHA256.txt](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R31/E7-R31-SHA256.txt>) · [E7-R31-MAPA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R31/E7-R31-MAPA.json>) · [E7-R31-PROPOSTA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R31/E7-R31-PROPOSTA.json>) · [E7-R31-AUTORIZACAO.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R31/E7-R31-AUTORIZACAO.json>)

Devolvido para parecer.
