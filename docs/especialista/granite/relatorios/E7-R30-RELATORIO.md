# Granite E7 R30 — instalação confiável na entrada operacional

**24/11/2026 · F10 · revisão `20261124.14` · tentativa `E7-R30-20261124` · status: parcial para revisão.** Rodada **somente PC**: **zero ADB real** (nem procurar/resolver o binário), **zero aparelho**, **zero trava física**, **zero campo**. O único processo executado é um stub `.cmd` inerte da fixture, com `PATH` vazio.

## RED/GREEN da segunda instalação já provisionada

| # | RED no candidato R29 | Correção na R30 | GREEN |
|---|---|---|---|
| 1 | mesmos bytes de ato/janela e recurso; um **segundo domínio já provisionado** escolhido pela entrada (`config_path`) entregou outra consulta: **2 chamadas cumulativas, mesma chave `95d0c3e1cfcbb427…`** e dois domínios `provisionado` | a entrada recebe uma **`Instalacao` aberta no lado confiável**; a solicitação de medição só carrega `id_ato`, `saida` e `token` — configuração, raiz, autoridade, pin, trava física e perfis alternativos **não são parâmetros** (presença = recusa) | **1 chamada total**, mesma chave, recusa `ato_ja_consumido`; a 2ª raiz provisionada não recebe consumo |

**Controles do RED (não são o RED):** copiar o diretório de controle → recusa `identidade_diretorio_divergente` (1 chamada total); pasta não provisionada → recusa `nao_provisionado` e a raiz **não é criada** (1 chamada); saída nova com a mesma configuração → recusa `ato_ja_consumido` (1 chamada). Predicados em [E7-R30-RED.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-RED.json>).

## Efeitos cumulativos (medidos)

- **Caso 03 (GREEN decisivo):** instalado o domínio B (`provisionado`) e a instalação B **ativa na revisão 1**, a sessão seguinte abre pela instalação pinada A e recusa `ato_ja_consumido`; **1 chamada(s)** no dublê, **1 registro(s)** de consumo — o domínio B não recebeu nenhuma vaga.
- **Ambiente e cwd adversariais:** `E7R30_CONFIG`/`E7R30_INSTALACAO` apontando para B e `cwd` em B não têm efeito (o launcher não lê `os.environ`); 1 chamada total.
- **Nominal preservado:** **51 chamadas** ao dublê, **24.0 s** de janela, **8** amostras válidas; `campos_coletados=True`, `limiares_verificados=False` (nenhum `apto` publicado).
- **Subprocesso real (stub inerte):** intenções **6**, chamadas de callback **5**, processos filhos **5**, retornos **6** — contadores separados; o vencimento no commit da intenção deu **0 processos** e o saldo consumido **não voltou** (`ato_ja_consumido` na segunda tentativa).
- **`PATH` vazio no filho:** em `s6-sem-path` o projeto envia `where adb`/`adb version` ao stub INERTE; como `PATH` está vazio, o shell não encontra nem o `where` — nada foi resolvido por nome, e nenhum `adb` existe no projeto (a palavra aparece só como texto de teste).
- **Segunda passada somente leitura:** `e7r30_segunda_passada.py` reabre o manifesto e reconfere todas as hashes, o verificador (positivo + 6 negativos), a cobertura por caso, o schema v3 e a cadeia do segundo selo — todos conferem.

## Escopo de confiança (declarado, não prometido)

- **Fronteira:** instalador/operador confiável (documento de instalação) × solicitação de medição (três campos). APIs de bootstrap/injeção (`instalar`, `atualizar`, `revogar`) ficam num módulo separado e **não são alcançáveis** pela entrada de medição.
- **Isto NÃO é segurança contra administrador da máquina nem contra execução arbitrária de Python na conta confiável.** Um processo que escreva na pasta da instalação pode produzir outra instalação sintética.
- **O que é verificado:** configuração por caminho + digest + identidade (`st_dev`/`st_ino`), raiz de controle canônica, pin do executável, diretório da trava, registro de atos (`id_ato` → digest de ato e janela), revisão e estado (`ativa`/`revogada`), e o histórico de revisões contra rollback coerente do ponteiro (`instalacao_retrocedida`).
- **Instalação medida nesta rodada:** `bancada-ficticia/e7r30/entrada-ato-r30-a` revisão **1**, estado `ativa`, configuração `c25f039c01fb8ece…`, pin `0e8c53058ed56f86…`.
- **Atualização/revogação autorizada:** nova revisão; atualização aceita apenas atos, autoridade e trava — trocar configuração/raiz/pin exige **nova instalação**; revogação não apaga domínio nem devolve vaga.
- **Continuidade do consumo após interrupção:** a vaga é lida do disco (`O_EXCL` + testemunha); interrupção não devolve vaga e a próxima sessão recusa `ato_ja_consumido`/`consumo_indeterminado`.
- **Plano offline completo** em [E7-R30-PLANO-OFFLINE.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-PLANO-OFFLINE.json>): instalação, função da autoridade, controle de acesso local, revogação, rotação e continuidade, com o que depende de autorização humana e o que o PC não prova.

## Alcance testado e limites declarados

- **Suítes do gate:** **435 passed / 0 failed** (r30_confianca=16, r30_ato=27, r30_subprocesso=7, r29_identidade=20, r29_dominio=23, r29_consumo=24, r29_ato=15, r28_consumo=12, r28_releitura=13, herdadas_focais=152, r27_regressao=40, r26_transporte=18, r26_ato=21, r26_leitura=23, r26_regressao=7, r26_selagem=6, r26_red_cardinal=11).
- **Ensaio no dublê:** **17/17 verificações verdes** (16 casos + indicador de ambiente); **59** intenções, **58** spawns de callback, **0** processos filhos nessa trilha.
- **Trilha de subprocesso:** s1-nominal=True, s2-prazo-no-commit=True, s3-rc-nao-zero=True, s4-timeout=True, s5-enquadramento=True, s6-sem-path=True.
- **Focais R26–R29 reaplicadas** (identidade, domínio, consumo, ato, regressão R27, transporte/ato/leitura/regressão/selagem/red R26, focais R19/R24/R25): sem falha.
- **Limites:** custo e relógio do dublê **não medem** latência, aptidão, deriva ou equivalência BOOTTIME física; 51 chamadas provam cardinalidade, não ausência de custo; o stub inerte prova framing/RC/timeout, **não** sonda de aparelho.
- **Perda/rollback indistinguível do domínio** continua não detectável (campo bloqueado); não há verificador de **autoridade real**; no Windows não há `fsync` de diretório, logo a persistência do NOME não tem garantia contra queda de energia — nada aqui afirma resistência a queda de energia.
- **Matriz herdada** (cópia do R29, origem na cópia selada do R28): veredito=True; **não reexecutada**; hashes da cópia conferem=True.
- **Suíte integral fora do gate:** {'failed': 15, 'passed': 531, 'skipped': 2} — falhas históricas de `test_e7r24_limites` (raiz de limite já existente) e `test_e7r9` (fixture ausente); nenhuma falha nas suítes do gate.
- **Custódia:** R14–R29 com selos presentes=True; exceção histórica R17 (41 linhas/`13b39d12…`) preservada=True; divergência declarativa do Markdown R25 preservada=True; nenhum snapshot resselado.

## O que mudou, por achado do parecer R29

1. **Fonte de confiança externa.** `e7r30_confianca` publica o documento de instalação pinado; a entrada consome `Instalacao` já aberta.
2. **Solicitação mínima.** `entrada_operacional30` aceita `id_ato`, `saida` e `token`; qualquer campo de confiança recusa com 0 efeito.
3. **Vínculos congelados e revalidados.** recurso, instalação, domínio, autoridade, pin e caminho da trava são congelados na abertura e reconferidos na guarda pré-spawn; o caminho da leitura não faz bootstrap nem se recupera em outra raiz.
4. **Deadline pós-I/O.** o prazo efetivo é calculado **uma vez**, depois do I/O da guarda, e desce absoluto; o saldo consumido pelo `fsync` não é devolvido.
5. **Protocolo de consumo intacto.** chave `namespace+id_ato+recurso`, `O_EXCL`, testemunha, catálogo fechado, bracket ACQ ≥5 pares/≥20 s, ≤5 s/amostra e ≤60 s/sessão preservados.

## Estado das fases

- **F10.01/.02 parciais** (caminho de leitura no PC; nada em campo).
- **F10.03–F10.08 não executadas.**
- **Fonte→build parcial**: `config_id` confirmatório **não congelado**.
- **F01 fora de escopo** (886 forwards projetados, 202 revisões pendentes).
- **Publicação/promoção de APK ou pacote nativo: não executada.**
- **Rota H1 não reaberta, pins não trocados.**

## Proposta (não executável nesta sessão)

- [E7-R30-PROPOSTA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-PROPOSTA.json>): catálogo fechado, orçamento, abortos, identidade/instalação e ato modelo não assinado.
- [E7-R30-AUTORIZACAO.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-AUTORIZACAO.json>): **modelo não assinado** do ato de leitura.
- **Lacunas reais remanescentes:** instalação/autoridade reais (verificador de assinatura), provisionamento do domínio no aparelho, ACL/conta de serviço do PC e confirmação do `config_id`.
- **Nenhuma leitura** sem nova ordem escrita e exclusiva do Gustavo depois de parecer; **neural só após a medição**, com nova ordem separada.
- **PC verde não autoriza campo.**

## Evidências

- [E7-R30-report.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-report.json>) · [E7-R30-report-validation.txt](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-report-validation.txt>) · [E7-R30-GATES.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-GATES.json>) · [E7-R30-MAPA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-MAPA.json>) · [E7-R30-COLETA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-COLETA.json>) · [E7-R30-ENSAIO-LEITURA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-ENSAIO-LEITURA.json>) · [E7-R30-RED.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-RED.json>) · [E7-R30-CONFIANCA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-CONFIANCA.json>) · [E7-R30-SUBPROCESSO.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-SUBPROCESSO.json>) · [E7-R30-PLANO-OFFLINE.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-PLANO-OFFLINE.json>) · [E7-R30-CUSTODIA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-CUSTODIA.json>) · [E7-R30-ROTA-H1.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-ROTA-H1.json>) · [E7-R30-MATRIZ-HERDADA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-MATRIZ-HERDADA.json>) · [E7-R30-VARREDURA-OFFLINE.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-VARREDURA-OFFLINE.json>) · [E7-R30-PROPOSTA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-PROPOSTA.json>) · [E7-R30-AUTORIZACAO.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-AUTORIZACAO.json>) · [E7-R30-SUITE-INTEGRAL.txt](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-SUITE-INTEGRAL.txt>) · [E7-R30-SHA256.txt](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-SHA256.txt>) · [E7-R30-verificador.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-verificador.json>) · [E7-R30-COBERTURA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-COBERTURA.json>) · [E7-R30-SHA256-verificador.txt](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R30/E7-R30-SHA256-verificador.txt>)

Devolvido para parecer.
