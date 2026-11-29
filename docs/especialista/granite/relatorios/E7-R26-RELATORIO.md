# Granite E7 R26 — caminho somente leitura fechado no PC; campo ainda não medido

**23/11/2026 · F10 · revisão `20261123.10` · tentativa `E7-R26-20261123` · status: parcial para revisão.** Rodada **offline**: **zero ADB real, zero aparelho, zero trava física, zero campo**. O que existe é código novo, teste permanente, ensaio no dublê e selo.

## Os quatro P0 do parecer R25

| P0 | Defeito na R25 | RED reproduzido | Correção na R26 | GREEN |
|---|---|---|---|---|
| 1 | allowlist só verificava prefixo: sufixo inerte aceito | [red-r25-reproducao](<D:/Projetos/granite-lab/build/E7-R26-resultados-20261123/host-rc/saidas/logs/red-r25-reproducao.txt>) — 5/5 sufixos aceitos (`; cat`, `&& reboot`, `\ncat`) | catálogo de **IDs fechados** + argv canônico comparado byte a byte; modo `leitura` recusa TEXTO | `test_e7r26_transporte` + `test_e7r26_red` |
| 2 | ACQ falso: 1 par/0 s e epoch NaN terminavam `rc=0`; janela curta era aviso | `test_e7r26_red2` (`test_um_par_de_zero_segundo_termina_rc0`, `test_epoch_nan_termina_rc0`, `test_janela_curta_vira_apenas_aviso`) | par **bracketado** boot>epoch>uptime>epoch>boot; mínimo 5 amostras e janela real ≥ 20 s; NaN/inf/RC/boot ilegível recusam | `test_e7r26_leitura` + ensaio `02`–`07` |
| 3 | `shell()` devolvia stdout cru; `fsync` comia o prazo e o filho recebia o saldo velho | `test_e7r26_red` (RC 7 virava `"123"`) e `RED03` | **resultado estruturado** (rc, stdout, stderr, timeout, enquadramento, identidade) + deadline absoluto e saldo recalculado **depois** do `fsync` | `test_e7r26_transporte` |
| 4 | ato não governava a sessão (subset/limites ignorados, sem `finally`) | `test_e7r26_red2` (`test_cli_amostras_sobrescreve_o_ato`) | `e7r26_ato`: catálogo restrito, limites finitos, revalidação antes/depois de cada operação, identidade do adaptador efetivo, trava local liberada em `finally` | `test_e7r26_ato` |

## RED observado (antes de qualquer correção)

- `pytest tests/test_e7r26_red.py tests/test_e7r26_red2.py` → **11 passed** *no candidato R25*: cada teste desses FALHA se o defeito desaparecer, então 11 verdes = 11 defeitos reproduzidos.
- Classificador R25, modo `leitura`: **5/5** sufixos inertes aceitos (`ls_framed`), incluindo `; am force-stop p`.
- `shell()` R25 com rc=7 e stdout `123`: devolveu `"123"` (texto), sem rc, sem enquadramento e sem identidade.
- ACQ R25: `rc=0` com **1 par/0 s**, `rc=0` com epoch **NaN**, e janela de **21 s** sob ato de 25 s apenas com `aviso`.

## GREEN observado (candidato R26)

- Suítes R26: **239 passed / 0 failed** (herdadas_focais=152, red_cardinal=11, r26_transporte=18, r26_ato=21, r26_leitura=23, r26_regressao=8, r26_selagem=6) — nenhuma falha.
- Suítes herdadas focais (R19/R24/R25): **152 passed**, sem regressão.
- Ensaio de leitura no dublê: **10/10 casos verdes** — nominal com 8 amostras válidas, janela real **24.0 s**, offset 1795298440000.0 ms, ambiente apto=True, medição completa=True.
- Bordas de 180 s: **4/4 seladas**, e as quatro têm **SHA idêntico ao da R25** (179_999=979ed26f02bd, 180_0=725260b76d69, 180_0004=2a6e3b208754, 180_001=2bd6e3cf8b82).
- Matriz herdada (A/D/G/N1/N2/Q2/reentrada/journal): **veredito=True**, {"cenarios": 30, "verdes": 30, "vermelhos": 0, "selos": 27, "brutos_selados": 1027}.

## Alcance testado e limites declarados

- Testado no PC: catálogo/argv, adaptador (stub local em `tempfile` + dublê em memória), ato/janela/lease/token/identidade, ACQ bracketado, RC/timeout, orçamento, ensaio de leitura (10 casos) e selagem.
- **Não** testado: aparelho, janela/trava físicas, `adb` real, campo, execução neural, custo real, deriva física, equivalência com BOOTTIME.
- Os quatro P0 do parecer foram **reproduzidos (RED) e fechados (GREEN)**; fechar no PC **não** abre o campo: a execução segue proibida sem ordem escrita nova e exclusiva.
- `presenca`/`pidof`/`listagem` com falha ficam **indeterminados**: ausência por falha nunca é afirmada.
- A medição coletada **não** é ambiente apto; o relatório separa os dois.
- Suite **integral** fora do gate: {'failed': 15, 'passed': 335, 'skipped': 1} em `pytest tests` — 15 falhas são `destino de limite/raiz já existe (preservado)` porque a matriz já criou essas raízes, e 1 é o fixture R7 ausente de `test_e7r9` (mesmo comportamento na R25). O gate usa as suítes focais + R26.

## Selagem (correção do achado R25)

- Ordem: **Markdown final → JSON → manifesto → verificador → segundo selo**.
- O JSON declara exatamente o SHA do Markdown no disco; o verificador recusa **JSON vs selo** divergente mesmo com arquivos e linhas do manifesto conferindo (`test_e7r26_selagem`).
- Seis negativos executados: hash divergente, caminho duplicado, obrigatório ausente, caminho relativo, JSON não primeiro e **JSON vs selo**.

## Estado das fases

- **F10.01/.02 parciais** (caminho de leitura no PC; nada em campo).
- **F10.03–F10.08 não executadas**.
- **Fonte→build parcial**: `config_id` confirmatório **não congelado**.
- **F01 fora de escopo** (886 forwards projetados, 202 revisões pendentes).
- **Publicação/promoção de APK ou pacote nativo: não executada**.

## Proposta (não executada)

- [E7-R26-PROPOSTA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R26/E7-R26-PROPOSTA.json>): catálogo exato com argv fechados, limites, critérios de aborto e o que ela **não** conclui.
- [E7-R26-AUTORIZACAO.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R26/E7-R26-AUTORIZACAO.json>): **modelo não assinado** do ato de leitura.
- Execução exigiria **ordem escrita nova e exclusiva** do Gustavo, distinta da sonda neural. PC verde não autoriza campo.

## Evidências

- [E7-R26-report.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R26/E7-R26-report.json>) · [E7-R26-report-validation.txt](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R26/E7-R26-report-validation.txt>) · [E7-R26-GATES.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R26/E7-R26-GATES.json>) · [E7-R26-MAPA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R26/E7-R26-MAPA.json>) · [E7-R26-MEDICAO.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R26/E7-R26-MEDICAO.json>) · [E7-R26-ENSAIO-LEITURA.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R26/E7-R26-ENSAIO-LEITURA.json>) · [E7-R26-SHA256.txt](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R26/E7-R26-SHA256.txt>) · [E7-R26-verificador.json](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R26/E7-R26-verificador.json>) · [E7-R26-SHA256-verificador.txt](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R26/E7-R26-SHA256-verificador.txt>)

Devolvido para parecer.
