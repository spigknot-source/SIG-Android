# Granite E7 R27 — autorização no ponto de consulta e fechamento da medição

**24/11/2026 · F10 · revisão `20261124.11` · tentativa `E7-R27-20261124` · status: parcial para revisão.** Rodada **offline**: **zero ADB real, zero aparelho, zero trava física, zero campo**. Nem o executável foi procurado/resolvido contra aparelho: o único `spawn` é o dublê injetado.

## Os três RED/GREEN decisivos

| # | RED reproduzido no candidato R26 | Correção na R27 | GREEN |
|---|---|---|---|
| 1 | janela com serial/endpoint/tentativa **alheios** terminava com **51 chamadas** (defeito `{'ok': True, 'janela_usada': {'serial': '100.108.27.99:5555', 'endpoint': 'adb:100.108.27.99:5555', 'tentativa': 'E7-R26-ALHEIA-20260101'}, 'spawns': 51, 'recusa': None}`) | `ContextoCongelado` derivado de documentos **relidos do disco** + `entrada_operacional` que exige ato **e** janela explícitos e compara o contexto inteiro, não "campo presente" | `test_e7r27_ato::ContextoCongelado` + ensaio `02-janela-alheia` |
| 2 | ato vencendo **durante o `fsync`** da intenção de `pins` atravessava a chamada antes da recusa `depois:pins` (defeito `{'ok': True, 'spawns': 1, 'spawns_tipos': ['pins'], 'intencoes': 1, 'retornos': 1, 'erro': {'tipo': 'AtoInvalido', 'motivo': 'autorizacao nao revalida (depois:pins): autorizacao fora da validade'}}`) | guarda movida para **depois do `flush/fsync` e antes do spawn**; recusa registra a intenção consumida com **0 spawn** e não entrega indeterminada | `test_e7r27_ato::GuardaNaBorda` + ensaio `03-ato-vence-no-fsync` |
| 3 | falha na abertura da trilha **deixava a trava local para trás** (defeito `{'ok': True, 'erro': {'tipo': 'TrilhaInduravel', 'motivo': 'cabecalho de sessao ja existe (preservado): D:\\Projetos\\granite-lab\\build\\E7-R27-resultados-20261124\\host-rc\\saidas\\red-r27\\04-trilha-falha\\LEITURA.jsonl.sessao.json'}, 'spawns': 0, 'trava_local_restante': True, 'trava_conteudo': '{"token": "tok-ensaio", "pid": "simulado"}'}`) | `GestorDeContexto` transacional: qualquer falha entre adquirir e devolver a sessão libera **somente a própria trava** | `test_e7r27_ato::GestorTransacional` + ensaio `04-trilha-falha` |

## Total de entradas vs spawns (medido, não inferido)

- Ensaio completo: **213 intenções duráveis** contra **211 spawns** no dublê. Cada caso tem os três fluxos gravados separadamente: intenção (`LEITURA.jsonl`), spawn (contador do dublê) e retorno (`LEITURA.jsonl.retornos.jsonl`, agora com `spawn` e `intencao_persistida`).
- Nominal: **24.0 s** de janela real e **51 chamadas** — o mesmo número da R26, provando que a guarda não introduziu consulta nem custo.
- Casos de recusa na borda: **0 spawn** afirmado por concordância entre contador do dublê e ausência/`spawn=0` no retorno — nunca por exceção genérica.

## Auditoria de deadlines e de retorno

- **Deadline por amostra:** cada passo recebe o **menor deadline absoluto** entre sessão, amostra completa (`t_ini + 5 s`) e limites da guarda, recalculado **depois** do `fsync`. O ensaio `16-prazo-por-amostra` mostra passos individualmente baratos cuja soma vence antes do último boot: o `boot_id` de fechamento **não chega ao dublê** (14 chamadas, última `epoch`).
- **Sem saldo devolvido:** `prazo_efetivo` deriva cada fonte uma única vez a partir do prazo absoluto; nenhum passo recebe de volta o saldo gasto por passos anteriores, I/O local ou `fsync` (`test_prazo_efetivo_nao_soma_saldo_gasto`).
- **Retorno durável:** falha REAL no commit (antes da escrita e depois do `flush`) vira `retorno_confirmado=False`, `entrega=indeterminada` e `consumivel=False`; `erro_retorno` nunca é escondido ao interpretar stdout. A releitura do mesmo material recusa entrada/retorno ausente, truncado ou com seq/argv/identidade divergentes.
- **Bracket preservado:** boot→epoch→uptime→epoch→boot, mesmos BOOT/RCs, NaN/inf recusados, ≥5 amostras e ≥20 s, quantização/largura/deriva separadas — e a deriva continua **não medida**.

## RED observado (antes de qualquer correção)

- `python e7r27_red_reproducao.py` no **candidato R26 congelado**: nominal 24 s/51 chamadas; janela alheia **51 chamadas**; ato vencendo no `fsync` com **1 spawn** de `pins` antes da recusa; abertura de trilha com **0 spawn e a trava local remanescente**.
- Os quatro defeitos são verificados por predicado explícito em [E7-R27-RED.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R27/E7-R27-RED.json>) (`defeitos.*.ok`), não por inspeção manual.

## GREEN observado (candidato R27)

- Suítes: **278 passed / 0 failed** (r27_ato=40, herdadas_focais=152, r26_transporte=18, r26_ato=21, r26_leitura=23, r26_regressao=7, r26_selagem=6, r26_red_cardinal=11).
- Ensaio de leitura no dublê: **15/15 casos verdes** — nominal com 8 amostras válidas, janela **24.0 s**, offset 1795298440000.0 ms, ambiente apto=True.
- Matriz herdada reexecutada em raiz nova: **veredito=True**, {"cenarios": 30, "verdes": 30, "vermelhos": 0, "selos": 27, "brutos_selados": 1027}.
- Custódia: R14–R26 com selos presentes=True; anomalia R17 (40/41) preservada=True; divergência declarativa do Markdown R25 preservada=True.

## O que foi corrigido, por achado do parecer R26

1. **Guarda na fronteira certa.** `TransporteGovernado.executar_op_guardado` persiste a intenção, chama a guarda (`apos_fsync:antes_spawn:<id>`) e só então cria o filho. Recusa posterior ao registro grava retorno `entrega=recusada` com `spawn=0`.
2. **Janela comparada com a sessão.** `conferir_contexto_da_janela` compara tentativa/serial/endpoint com o contexto congelado e recusa janela que declare `ato_sha256`/`limites_sha256` de outro ato; revogação (`revogada_em`) é tratada como estado observável, relido do disco.
3. **Sem janela sintetizada nem overrides.** `entrada_operacional` exige `ato_path`/`janela_path` explícitos, `espiao_spawn` injetado e `digest_esperado`; não há default que fabrique janela e o adaptador não aceita nonce/lote/tentativa divergentes do documento.
4. **Modelo não assinado bloqueia.** `exigir_assinatura` recusa ato sem `assinatura`; o modelo entregue é declaradamente **não assinado**.
5. **Ciclo da trava fechado.** `GestorDeContexto` libera a própria trava em qualquer falha após a aquisição (identidade, janela, contexto, abertura/durabilidade da trilha, coleta/retorno, exceção na saída) e distingue `lock ocupado`, `posse perdida` e `falha ao liberar`.
6. **Repetição não reutiliza ato consumido.** Reabrir a mesma raiz recusa (`TrilhaInduravel`) e a trava liberada é a própria — o token de terceiro permanece intacto.

## Alcance testado e limites declarados

- Testado no PC: catálogo/argv, adaptador com stub em `tempfile` e dublê em memória, contexto congelado, janela/revogação, trava transacional, deadline por amostra, prova de retorno durável e selagem.
- **Não** testado: aparelho, janela/trava físicas, `adb` real, campo, execução neural, custo real, deriva física, equivalência com BOOTTIME.
- Não prometo atomicidade contra não cooperantes nem resultado físico a partir do retorno do filho: a homologação depende da borda observada.
- `presenca`/`pidof`/`listagem` com falha ficam **indeterminados**: ausência por falha nunca é afirmada; medição coletada ≠ ambiente apto.
- Suíte **integral** fora do gate: {'failed': 15, 'passed': 374, 'skipped': 2} (falhas de raiz já existente após a matriz + fixture R7 ausente, mesmo comportamento da R25/R26).

## Estado das fases

- **F10.01/.02 parciais** (caminho de leitura no PC; nada em campo).
- **F10.03–F10.08 não executadas**.
- **Fonte→build parcial**: `config_id` confirmatório **não congelado**.
- **F01 fora de escopo** (886 forwards projetados, 202 revisões pendentes).
- **Publicação/promoção de APK ou pacote nativo: não executada.**
- **Rota H1 não reaberta, pins não trocados:** OnePlus 15 CPH2747/SM8850/arm64-v8a; APK `e6r23`/12, ORT 1.29.0/QAIRT v81, H1-8 `pt_br_1550` dev, T400→T400→T200, frames 400/400/129 e pad 0/0/71, QNN HTP estrito sem fallback, projetor CPU/editor `int8b-blk128` CPU/6, `PRESERVE`, 3 reparos desligados, 6 escopos CTC, uma vaga e até 3 forwards em futura ordem neural separada.

## Proposta (não executável nesta sessão)

- [E7-R27-PROPOSTA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R27/E7-R27-PROPOSTA.json>): catálogo pinado, teto, critérios de aborto, limitações e o que ela **não** conclui.
- [E7-R27-AUTORIZACAO.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R27/E7-R27-AUTORIZACAO.json>): **modelo não assinado** do ato de leitura.
- Uma sessão no aparelho depende de **ordem escrita nova e exclusiva** do Gustavo. Sonda neural exige outra ordem e parecer posterior à medição real.

## Evidências

- [E7-R27-report.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R27/E7-R27-report.json>) · [E7-R27-report-validation.txt](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R27/E7-R27-report-validation.txt>) · [E7-R27-GATES.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R27/E7-R27-GATES.json>) · [E7-R27-MAPA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R27/E7-R27-MAPA.json>) · [E7-R27-MEDICAO.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R27/E7-R27-MEDICAO.json>) · [E7-R27-ENSAIO-LEITURA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R27/E7-R27-ENSAIO-LEITURA.json>) · [E7-R27-RED.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R27/E7-R27-RED.json>) · [E7-R27-PROPOSTA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R27/E7-R27-PROPOSTA.json>) · [E7-R27-AUTORIZACAO.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R27/E7-R27-AUTORIZACAO.json>) · [E7-R27-SHA256.txt](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R27/E7-R27-SHA256.txt>) · [E7-R27-verificador.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R27/E7-R27-verificador.json>) · [E7-R27-SHA256-verificador.txt](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R27/E7-R27-SHA256-verificador.txt>)

Devolvido para parecer.
