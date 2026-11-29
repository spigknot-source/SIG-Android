# Granite Lab — E7 R77: bateria de qualidade `dev` 82 clipes (`P1+acc0` × `P1+acc4`) com 1 WAV por PID fresco no OnePlus 15

> **PRÉ-REQUISITO OBRIGATÓRIO:** só execute esta ordem após aprovação explícita de Gustavo dos artefatos exatos — APK `E7-R68-candidato.apk` (`SHA-256 f6f3d4b880df782dd6461860b83ace066a145ca8c50aa31eaebc0cda4afdc251`, `11.215.119 B`) e grafo `editor-int8b-blk128-acc4.onnx` (`SHA-256 68669a578d4c8f35c37f2c7638beb432eb94a11094f76a6f5b7594de40085c68`, `2.227.877 B`) — e confirmação de **janela exclusiva no OnePlus 15 CPH2747 (`100.108.27.64:5555`)** no carregador (AC, estimativa ~75–95 min incluindo cooldowns). Nunca toque no PJA110 do Whisper.

Primeiro crie `todo_write`: validar pinos/trava/ambiente, fazer backup do `base.apk` e do `.onnx` original, selar o plano dos 5 lotes (82 clipes, **1 WAV por PID fresco**), executar os 5 lotes alternados AB/BA com checagem de `VmHWM` e temperatura por clipe, restaurar `.onnx` original + controle `e6r23/12`, rodar `F01-evaltool-20261109.py` (`norm-v1`, bootstrap 10.000 / semente `20261107`) e selar o pacote. **F10 · tentativa `E7-R77-20261127` · triagem de qualidade `dev` 82 clipes (UTF-8 em todos os `.md`/`.json`/`.csv`).** Base: [parecer R76](<../pareceres/PARECER-E7-R76-20261127.md>) e [plano E7 §3 e §4.1](<../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L49-L63>).

## 1. Correção de contorno em relação à R76 (sem recompilar o APK)

- Na R76, rodar 17 WAVs no mesmo PID estourou `VmHWM` na `cel 02` (`3.252.144 KiB`) porque `GraniteNarEngine.release()` fecha o LLM sem `M_PURGE`, deixando ~1,8 GB no cache do Scudo para a abertura do encoder seguinte.
- **Regra obrigatória da R77:** executar **exatamente 1 WAV por PID fresco** (`am force-stop` antes de cada plano de 1 task `type: job`, `runs = 1`), eliminando o resíduo entre WAVs sem recompilar o APK.
- **Suporte a retomada limpa:** persistir cada recibo individual em disco no PC (`runs/<lote>/<braco>/<clip_id>/`) assim que o clipe terminar, permitindo pausas de cooldown entre quaisquer dois clipes sem perder progresso nem repetir clipes já concluídos.

## 2. Pinos, custódia dupla e portões por clipe

- **Aparelho:** OnePlus 15 CPH2747 (`100.108.27.64:5555`), trava exclusiva `D:/Projetos/granite-lab/build/.travas-e7/aparelho-100_108_27_64_5555.lock`.
- **Custódia do APK (proibido recompilar):** backup + `sha256sum` do `base.apk` atual; instalar `E7-R68-candidato.apk` (`f6f3d4b880df782dd6461860b83ace066a145ca8c50aa31eaebc0cda4afdc251`) e conferir no aparelho; ao final (inclusive em erro/aborto), reinstalar o controle `e6r23/12` (`f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4`) e reconferir.
- **Custódia do `.onnx` (não tocar no `.data`):**
  - Conferir no aparelho `granite-4.1-nar-llm-int8b-blk128.onnx` (`2.221.414 B`, `6bbefb7b…`) e `.data` (`1.657.409.536 B`, `9e7102e3…`), com backup do `.onnx` original no PC.
  - A cada troca entre `acc0` e `acc4` (1 troca por meio-lote, 10 trocas no total): `am force-stop`, `push` somente do `.onnx`, `sha256sum` + `stat` no aparelho (`68669a57…` para `acc4`; `6bbefb7b…` para `acc0`). Ao final (ou aborto), restaurar `.onnx` original (`6bbefb7b…`) e reconferir `.data` (`9e7102e3…`).
- **Portão após CADA clipe (obrigatório):**
  - Ler `VmHWM` efetivo do recibo do PID fresco: triagem **`≤ 2.935.808 KiB`**; se faltar prova ou **`> 3.145.728 KiB`**, **abortar imediatamente** e restaurar `.onnx` + controle.
  - Ler temperatura da bateria (`dumpsys battery`): se **`> 36,0 °C`**, pausar em cooldown com tela apagada até **`≤ 34,0 °C`** (registrando no log) antes de disparar o próximo clipe; manter AC ligado.

## 3. Matriz dos 82 clipes `dev` (plano selado antes do 1º disparo)

- **Corpus congelado:** exatamente os **82 clipes** de `E7-R75-DEV82-INVENTARIO.csv` (`desenvolvimento_calibracao`, 1.139,54 s, SHA-256 conferido; pode reaproveitar/reconferir o staging já presente no aparelho).
- **5 lotes alternados AB/BA** (L1–L2 com 17 clipes, L3–L5 com 16 clipes), selados em `E7-R77-plano.json` por SHA-256 antes do 1º disparo:
  - L1: `acc0` → `acc4` · L2: `acc4` → `acc0` · L3: `acc0` → `acc4` · L4: `acc4` → `acc0` · L5: `acc0` → `acc4`.
  - Em cada clipe: PID fresco (`am force-stop`), `runs = 1`, **mesma rota P1 da R74**, variando **exclusivamente** o `.onnx` (`acc0` vs `acc4`).

## 4. Avaliação de qualidade e tempos no PC (`F01-evaltool-20261109.py`)

- Montar `dev82_control.json` (`P1+acc0`), `dev82_candidate.json` (`P1+acc4`) e `dev82_paired.json` com as referências congeladas de `F01-corpus-manifest.json` (`desenvolvimento_calibracao`).
- Rodar `F01-evaltool-20261109.py`: `score-set` em `norm-v1` (WER, CER, S/D/I totais e por idioma) + `bootstrap --metric wer --reps 10000 --seed 20261107` e `bootstrap --metric cer --reps 10000 --seed 20261107`.
- **Inspeção qualitativa obrigatória (`E7-R77-DIVERGENCIAS.md`):** listar todos os clipes em que `P1+acc4` divergiu de `P1+acc0` (quantos dos 82 foram idênticos vs divergentes), destacando explicitamente qualquer divergência em **números, negações ou nomes próprios**.
- **Resumo de desempenho nos 82 clipes:** reportar soma e mediana por clipe de `job_total_ms`, `llm.run` e `llm.open` (`P1+acc4` vs `P1+acc0`) e `VmHWM` máximo observado.
- **Critério de avanço para F01 confirmação (202 pares):**
  1. 82/82 pares válidos, `VmHWM ≤ 2.935.808 KiB` em todos os clipes;
  2. Sem regressão relevante em WER/CER no split `dev` (referência de corte: **IC95 superior ≤ +0,5 pp** em WER e CER, e sem regressão sistemática em números/negações).
  - **Nunca** declarar qualidade aprovada pelo split `dev`: aprovação final exige **F01 confirmação (202 pares)**.

## 5. Entregáveis e selos

- Relatório obrigatório (UTF-8): `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R77-RELATORIO.md`.
- Evidências (UTF-8): `D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R77/` (`E7-R77-plano.json`, `E7-R77-DEV82-RESULTADOS.csv`, `E7-R77-DIVERGENCIAS.md`, saídas JSON do `F01-evaltool-20261109.py`, recibos/logs, `E7-R77-report.json`, validação `Draft202012Validator` + `FormatChecker` com positivo e negativo `bloqueada_para_campo`, e manifesto `E7-R77-SHA256.txt` com `evidencias/E7-R77/E7-R77-report.json` na 1ª linha e Markdown coberto).
- Brutos: `D:/Projetos/granite-lab/build/E7-R77-resultados-20261127/`.
- Não abrir E8/E9, não promover variante sem F01 202 pares, não tocar em F01/Whisper/SIG de produção.
