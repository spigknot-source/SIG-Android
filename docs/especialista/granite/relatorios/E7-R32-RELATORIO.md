# Granite E7 R32 — posse vinculada à sessão que adquiriu a trava

**24/11/2026 · F10 · revisão `20261124.16` · tentativa `E7-R32-20261124` · status: parcial para revisão.** Rodada **somente PC**: **zero ADB real** (nem localizar/resolver o binário), **zero aparelho**, **zero trava física**, **zero campo**. Nenhum ato real assinado, nenhum campo habilitado, nenhum verify/launch/forward, nenhum rebuild/troca de APK/CPU REF/F01/C86/E6 R26/F2/SIG/publicação.

## Posse e liberação — A1, A2 e B

No candidato R31 congelado (`congelado_r31/e7r31_ato.py`), `estado()=='minha'` comparava **só a credencial** (`sha256(token)`): A2, com a **mesma credencial** e saída distinta, também comprovava posse e o seu `liberar()` **removia o arquivo**, desfazendo a exclusão de A1. Registrado: posses `A1=True` e `A2=True`, `mesma_credencial=True`, `mesmo_arquivo=True`, `A2.liberar()=True`; **A1 perdeu a posse sem se encerrar** (`posse_A1_apos=False`) e **B foi admitida com A1 viva** (`B_admitida=True`). Não houve queries simultâneas; a prova é a ruptura da exclusão por callback inerte. [E7-R32-RED.json]

**GREEN:** a posse passou a pertencer à **sessão que adquiriu**, identificada por `aquicao_id`/`aquicao_sha256` gerados no lado confiável — nunca derivados da credencial, do `id_ato`, da saída, da revisão ou do ambiente. A credencial autentica o **ato**; a aquisição identifica a **sessão**. Em g1, A2 com a mesma credencial é **recusada com `trava_reentrada` e 0 consulta** (`chamadas_extras=0`), **incapaz de retirar a trava** (A1 mantém posse e a aquisição no arquivo não muda); B, outro ato, é recusada com `trava_do_recurso_ocupada` e **0 consulta extra**, **sem gastar a vaga** (`consumos=1`); após saída limpa de A1, B entra e consome a própria vaga. Totais: `2` chamadas, `2` consumos, trava liberada ao fim. [E7-R32-EXCLUSAO.json]

Casos cobertos em `D:\Projetos\granite-lab\build\E7-R32-resultados-20261124\host-rc\saidas/exclusao-r32` (brutos por caso em `E7-R32-COBERTURA.json`): mesma credencial (g1), **mesma credencial em processo novo** (g2, PIDs distintos, recusa sem adquirir), exceção na abertura com rollback **só da aquisição própria** (g3), liberação repetida (g4), posse perdida/substituição do arquivo (g5), queda do titular (g6) e corrida `O_EXCL` (g7). Falha parcial de criação/commit fica **incerta e bloqueia** sem apagar estado não comprovado.

## Reentrada em processo novo — mesmo ato já consumido

`r1` reapresenta **o mesmo ato já consumido em A** em processo Python novo, com **`cwd` e ambiente realmente apontando para B** e launcher **fixo em A**. O filho abriu a instalação pinada (`abriu_a_instalacao_pinada=true`), foi recusado por `ato_ja_consumido` e **não fez consulta nova**: `consultas_cumulativas=1`. Consumo: **A=1, B=0**; contador por processo `{"pai": 1, "filho": 0}`. [E7-R32-REENCONTRO.json]

Preservado, **sem substituir** o r1, o ensaio A/B concorrentes com atos distintos: A viva recusa B (`trava_do_recurso_ocupada`); na ordem sucessiva, A encerra e B entra, ambos em processos novos com PIDs distintos.

## Subprocesso — instrumentação no ponto real

O `ComSpec` do ambiente **não** é usado: o único runtime de teste é `C:\Users\Gustavo\AppData\Local\Programs\Python\Python311\python.exe` (absoluto, `sha256=bf1b03022cadfc18`), e o stub é um `.py` absoluto com argumentos fechados. **Nenhuma busca por ADB** existe na fixture. A criação é instrumentada em `subprocess.Popen` (PID e horários de criação/encerramento reais); o **marcador do stub prova execução do corpo, nunca criação de processo**. Contadores separados: `pedidos=6`, `processos_criados=5`, `filhos_diretos=0`, `auxiliares=0`, `árvore=5`, `marcadores=5`; o `taskkill` do encerramento é contado **à parte** com o alvo identificado. Casos: nominal, RC não zero com stdout plausível, framing sem LF, timeout com limpeza/incerteza, **falha de criação sem PID**, **0 filhos quando o prazo vence no commit da intenção** e **0 chamadas na releitura**. [E7-R32-SUBPROCESSO.json]

## Cobertura, limites e custódia

- **Suítes do gate:** `304 passed / 0 failed / 2 skipped` em `18` suítes; vacina formal `test_e7r32_posse.py` com 9 testes.
- **Falhas pré-existentes** (medidas na raiz R31, não são regressão): `test_e7r24_limites.py`, `test_e7r9.py`.
- **Ensaio de exclusão:** `7/7` verdes. **Reencontro:** `3/3`. **Subprocesso:** `7/7`.
- **Regressão preservada:** guarda pós-journal, retorno durável com testemunha, reabertura indeterminada, consumo por ato, catálogo fechado e **ACQ bracketado** (`boot>epoch>uptime>epoch>boot`, ≥5 pares, ≥20 s, ≤5 s/amostra, ≤60 s/sessão) verdes; H1/pins sem reabrir a rota.
- **Cobertura de selagem:** `345` brutos por caso + `32` arquivos de código/teste + dependências ativas (`{"python": "3.11.0", "pytest": "9.0.3", "jsonschema": "4.26.0"}`); manifesto com `392` linhas, verificado por positivo + 6 negativos e segundo selo, e **segunda passada somente leitura** reconferindo os `392` hashes, o schema v3 (`FormatChecker`) e a declaração Markdown × selo.
- **Limites declarados:** o relógio do dublê **não** mede custo físico, latência, aptidão ou equivalência BOOTTIME; a liberação **não é atômica** contra alteração externa entre a revalidação e o `unlink` (documentado, sem recuperação automática); em Windows não há `fsync` de diretório; perda/rollback indistinguível continua não detectável.
- **Custódia:** R14–R31 com selos presentes = `True`; exceção histórica R17 (41 linhas) e divergência declarativa do R25 preservadas; nenhum snapshot resselado. Matriz **herdada**, não reexecutada.
- **Varredura estática:** `sem violação`; zero ADB/aparelho/trava física.

## Estado das fases e decisão

- **F10.01/.02 parciais** (posse por aquisição, exclusão por recurso e subprocesso no PC). **F10.03–.08 não executadas.**
- **Fonte→build parcial**; `config_id` confirmatório **não congelado**; F01 fora.
- Proposta de leitura **não executável** e modelo **não assinado** preservados. Lacunas reais: instalação/autoridade reais, ACL/conta de serviço do PC, continuidade após perda indistinguível e provisionamento no aparelho.
- Uma futura medição exige **parecer e ordem escrita nova e exclusiva do Gustavo**; sonda neural só depois e com outra ordem. **Devolvido para parecer. PC verde não autoriza campo.**

## Evidências

[E7-R32-report.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R32/E7-R32-report.json>) · [E7-R32-report-validation.txt](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R32/E7-R32-report-validation.txt>) · [E7-R32-GATES.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R32/E7-R32-GATES.json>) · [E7-R32-SHA256.txt](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R32/E7-R32-SHA256.txt>) · [E7-R32-MAPA.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R32/E7-R32-MAPA.json>) · [E7-R32-COBERTURA.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R32/E7-R32-COBERTURA.json>) · [E7-R32-PROPOSTA.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R32/E7-R32-PROPOSTA.json>)

Devolvido para parecer.
