# Granite E7 R29 — ato único por identidade estável e domínio fixo

**24/11/2026 · F10 · revisão `20261124.13` · tentativa `E7-R29-20261124` · status: parcial para revisão.** Rodada **offline**: **zero ADB real, zero aparelho, zero trava física, zero campo**. Nem o executável foi procurado/resolvido contra aparelho: o único `spawn` é o dublê injetado.

## Os dois RED/GREEN decisivos

| # | RED reproduzido no candidato R28 | Correção na R29 | GREEN |
|---|---|---|---|
| 1 | mesmos bytes de ato/janela, mesmo token; **só a raiz de controle muda** e a sessão entrega outra consulta (2 no total; defeito `True`); com a MESMA raiz e só a trilha diferente, 0 extra | `id_ato`/`namespace`/recurso vêm do registro de autoridade externo; a raiz de controle vem da configuração confiável da bancada, é **verificada** (marcador + testemunha + identidade do diretório) e **nunca criada** na abertura; raiz alternativa é domínio divergente, não vaga nova | `tests/test_e7r29_consumo.py` (`test_raiz_alternativa_nao_da_segunda_vaga`) + ensaio `18-raiz-alternativa-reentrada` |
| 2 | mesmos bytes de ato, **só um horário da janela muda** dentro da validade e a trilha nova gera outra chave → outra consulta (2 no total; defeito `True`) | a chave de exclusão é só `namespace + id_ato + recurso canônico`; `aberta_em`/`expira_em`, tentativa/lote, emissor, digest do executável, saída, token e trilha **não participam** da chave; divergência nesses dados é validada/recusada | `tests/test_e7r29_identidade.py` + `test_e7r29_consumo.py` (`test_janela_renovada...`) + ensaio `19-janela-alterada-mesma-vaga` |

## Efeitos cumulativos (medidos no dublê)

- Nominal: **51 chamadas** ao dublê e **24.0 s** de janela real — exatamente o número da R27/R28; o consumo não introduziu consulta nem custo.
- Reentrada com raiz alternativa: **1 chamada** no total; a segunda entrada é recusada (`identidade_diretorio_divergente`) antes de qualquer consulta.
- Janela alterada (válida): **1 chamada** no total; a chave é a MESMA (`95d0c3e1cfcbb427…`) e a recusa é `ato_ja_consumido`.
- Segunda autorização **legítima** (`id_ato` novo): **2 chamadas**, 2 registros — a segunda vaga só existe com ato novo emitido pela autoridade, nunca por janela/saída/token.
- Documento alterado, emissor alheio, atestação ausente e executável divergente: **0 chamada** e **nenhuma vaga nova** (validar, não abrir).
- Registro truncado, registro sem testemunha ou testemunha sem registro: **bloqueia** (`consumo_indeterminado`), nunca “livre”.
- Corrida entre instâncias: o perdedor aguarda o commit do vencedor por até 0,5 s (registro parcial/sem testemunha são estados TRANSITÓRIOS) e recusa `ato_ja_consumido`; se o commit não terminar (processo caiu), a recusa é `consumo_indeterminado` — segura, com 0 chamada.

## Unidade de consumo: identidade ≠ autorização ≠ auditoria

- **Identidade (a chave):** `namespace` + `id_ato` emitido pela autoridade para um recurso canônico + `modelo`/`serial`/`endpoint`/`pacote`. SHA-256 do JSON canônico **só** desses campos — nada de digest bruto do ato.
- **Autorização (validada, não vira vaga):** registro de autoridade externo fixa emissor sintético, tentativa/lote e o digest do núcleo semântico do documento; `assinatura` presente no documento **não autentica bytes**.
- **Auditoria (não participa da chave):** janela, saída, token e trilha são gravados no registro de consumo para leitura posterior.
- **Sobrevive à reabertura sem memória:** o estado é lido do disco (`tests/test_e7r29_consumo.py::test_reabertura_de_instancia_sem_memoria` e a corrida entre **dois processos**), nunca de objeto em memória.

## Domínio: o que prova raiz provisionada e limites de perda

- **Prova:** marcador `provimento-*.json` com namespace/recurso/caminho canônico e `st_dev`/`st_ino` do ato do provimento, **mais** a testemunha lateral com o digest dos bytes e o resultado do `fsync` do diretório.
- **Não autoprovisiona:** a abertura de sessão recusa raiz ausente/sem marcador; o bootstrap é explícito, separado e só em bancada fictícia.
- **Estados de perda:** raiz ausente, sem marcador, ambígua, sem testemunha, truncada, digest divergente, identidade de diretório errada, I/O falho, raiz dentro da saída e alias/reparse => **recusa**.
- **Limites declarados:** garantias para processos **cooperantes** e dados de controle íntegros; sem promessa contra administrador, nem contra apagamento/restauração **indistinguível**; no Windows o `fsync` de diretório não é suportado, então a persistência do NOME não tem garantia contra queda de energia (só o commit do arquivo). Perda total indistinguível => campo bloqueado.
- Estados exercitados por `tests/test_e7r29_dominio.py` (ver tabela completa em [E7-R29-IDENTIDADE-DOMINIO.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R29/E7-R29-IDENTIDADE-DOMINIO.json>)).

## Ganhos R28 preservados e custódia

- **Retorno:** a falha real de `fsync` do arquivo de retornos continua derrubando a amostra (`17-retorno-fsync-falha`, indeterminado, sem testemunha) e o caso nominal é aceito **com** testemunha; `recusada` nunca conta como leitura bem-sucedida.
- **Bracket ACQ preservado:** boot→epoch→uptime→epoch→boot, ≥5 amostras e ≥20 s, amostra ≤5 s, sessão ≤60 s, quantização/largura/deriva separadas — deriva **não medida**.
- **Catálogo fechado, rota H1 e pins herdados, não reabertos:** catálogo/pacote/diretórios vêm do código herdado e estão em [E7-R29-ROTA-H1.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R29/E7-R29-ROTA-H1.json>); APK `e6r23`/12, ORT 1.29.0/QAIRT v81, H1-8 `pt_br_1550` dev, T400→T400→T200, frames 400/400/129 e pad 0/0/71, QNN HTP estrito sem fallback, projetor CPU/editor `int8b-blk128` CPU/6, `PRESERVE`, 3 reparos desligados e 6 escopos CTC são **referência declarada do R28**, não remedidos nesta rodada.
- **`ambiente.apto` corrigido:** a R28 publicava `apto=True` apenas com campos coletados; a R29 remove `apto` e publica `campos_coletados=true` + `limiares_verificados=false` com motivo.
- **Custódia:** R14–R28 com selos presentes=True; anomalia R17 (40/41) preservada=True; divergência declarativa do Markdown R25 preservada=True; nenhum snapshot resselado.

## RED observado (antes de qualquer correção)

- `python e7r29_red_reproducao.py` no **candidato R28 congelado**: RED-1 (raiz alternativa → 2 consultas para o mesmo ato, com o controle negativo de mesma raiz em 0 extra) e RED-2 (só `expira_em` alterado → outra chave e 2 consultas).
- Predicado explícito em [E7-R29-RED.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R29/E7-R29-RED.json>) (`casos.*.parecer.defeito_reproduzido`), não por inspeção manual.

## GREEN observado (candidato R29)

- Suítes: **385 passed / 0 failed** (r29_identidade=20, r29_dominio=23, r29_consumo=24, r29_ato=15, r28_consumo=12, r28_releitura=13, herdadas_focais=152, r27_regressao=40, r26_transporte=18, r26_ato=21, r26_leitura=23, r26_regressao=7, r26_selagem=6, r26_red_cardinal=11).
- Ensaio no dublê: **33/33 verificações verdes** (32 casos — 6 recusados antes do journal — + 1 checagem do indicador); nominal com 8 amostras válidas, janela **24.0 s**, offset 1795298440000.0 ms; `campos_coletados=True`, `limiares_verificados=False`.
- **Total medido:** 239 intenções duráveis contra 237 spawns no dublê (as intenções incluem as trilhas A/B/C de cada caso); 32 casos com diretório `saida/` (6 sem journal por recusa antes da trilha) + 1 checagem do indicador (33 itens no veredito).
- Matriz herdada **referenciada** (cópia selada, não reexecutada): veredito=True; **não há digest do agregado** nos selos R27/R28 e esta rodada não afirma esse selo.
- Domínio medido: estado `provisionado`, identidade do diretório observável=True.

## O que foi corrigido, por achado do parecer R28

1. **Identidade estável.** `e7r29_identidade` deriva a chave de `namespace + id_ato + recurso canônico`; horários da janela e a re-serialização não mudam a chave (testado).
2. **Autoridade externa.** `e7r29_config` fixa emissor sintético, tentativa/lote e digest do núcleo; documento alterado/atestacão ausente/emissor desconhecido => 0 chamada, sem vaga nova.
3. **Domínio fixo.** `e7r29_dominio` pina a raiz na configuração, verifica marcador+testemunha+identidade e não cria raiz na abertura.
4. **Sem segunda vaga por janela/saída/token.** `e7r29_consumo` grava sob `O_EXCL` no domínio; rollback e reabertura não devolvem a vaga.
5. **Falhas separadas por etapa.** `consumo_nao_persistido` (nada queimado) ≠ `consumo_indeterminado` (arquivo criado, commit não confirmado: bloqueia).
6. **R28 preservado.** Testemunha pós-`fsync` do retorno, releitura como gate, guarda depois do journal e antes do spawn, prazo por amostra, trava transacional e catálogo fechado continuam intactos.

## Alcance testado e limites declarados

- Testado no PC: chave/atestação, domínio (provisão, perda, ambiguidade, alias/reparse), consumo `O_EXCL` com concorrência **entre processos**, falhas antes/depois da persistência, reentradas por raiz/janela/ato/pin, segunda autorização legítima, ensaio de leitura completo e selagem.
- O `spawn` de todo o ensaio é **callback em memória** (`fake_leitura_r27`), não processo real: nenhum comando foi ao aparelho e nenhum `adb` foi procurado/resolvido.
- **Não** testado: aparelho, janela/trava físicas, `adb` real, campo, execução neural, custo real, deriva física, equivalência com BOOTTIME, recuperação contra queda de energia ou contra restauração indistinguível.
- `assinatura` segue sendo **fixture sintética**: a fonte de confiança é o registro de autoridade, e a atestação é inequivocamente sintética. Nada aqui valida assinatura do Gustavo nem credencial real.
- `campos_coletados` ≠ `limiares_verificados`: a R29 **não** declara aptidão física do ambiente.
- Suíte **integral** fora do gate: {'failed': 15, 'passed': 481, 'skipped': 2}. As falhas são históricas e localizadas: `test_e7r24_limites` recusa raiz de limite já existente (nada é apagado) e `test_e7r9` exige a fixture `runs/e7r7-verify` ausente nesta cópia. Nenhuma falha nas suítes do gate (R26/R27/R28/R29).

## Estado das fases

- **F10.01/.02 parciais** (caminho de leitura no PC; nada em campo).
- **F10.03–F10.08 não executadas**.
- **Fonte→build parcial**: `config_id` confirmatório **não congelado**.
- **F01 fora de escopo** (886 forwards projetados, 202 revisões pendentes).
- **Publicação/promoção de APK ou pacote nativo: não executada.**
- **Rota H1 não reaberta, pins não trocados** (ver seção de custódia).

## Proposta (não executável nesta sessão)

- [E7-R29-PROPOSTA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R29/E7-R29-PROPOSTA.json>): catálogo/limites exatos, abortos, requisitos de identidade/domínio e ato modelo não assinado.
- [E7-R29-AUTORIZACAO.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R29/E7-R29-AUTORIZACAO.json>): **modelo não assinado** do ato de leitura da R29.
- Lacunas verificadas antes de recomendar campo: instalação/provisionamento do domínio no aparelho, continuidade do registro após queda e autoridade de campo do Gustavo. Requer **ordem escrita nova e exclusiva** e parecer; neural exige outra ordem, depois da medição.
- **PC verde não autoriza campo.**

## Evidências

- [E7-R29-report.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R29/E7-R29-report.json>) · [E7-R29-report-validation.txt](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R29/E7-R29-report-validation.txt>) · [E7-R29-GATES.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R29/E7-R29-GATES.json>) · [E7-R29-MAPA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R29/E7-R29-MAPA.json>) · [E7-R29-MEDICAO.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R29/E7-R29-MEDICAO.json>) · [E7-R29-ENSAIO-LEITURA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R29/E7-R29-ENSAIO-LEITURA.json>) · [E7-R29-RED.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R29/E7-R29-RED.json>) · [E7-R29-IDENTIDADE-DOMINIO.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R29/E7-R29-IDENTIDADE-DOMINIO.json>) · [E7-R29-ROTA-H1.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R29/E7-R29-ROTA-H1.json>) · [E7-R29-VARREDURA-OFFLINE.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R29/E7-R29-VARREDURA-OFFLINE.json>) · [E7-R29-PROPOSTA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R29/E7-R29-PROPOSTA.json>) · [E7-R29-AUTORIZACAO.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R29/E7-R29-AUTORIZACAO.json>) · [E7-R29-COBERTURA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R29/E7-R29-COBERTURA.json>) · [E7-R29-SUITE-INTEGRAL.txt](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R29/E7-R29-SUITE-INTEGRAL.txt>) · [E7-R29-SHA256.txt](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R29/E7-R29-SHA256.txt>) · [E7-R29-verificador.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R29/E7-R29-verificador.json>) · [E7-R29-SHA256-verificador.txt](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R29/E7-R29-SHA256-verificador.txt>)

Devolvido para parecer.
