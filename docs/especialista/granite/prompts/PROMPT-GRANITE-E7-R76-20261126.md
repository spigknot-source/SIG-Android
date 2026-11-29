# Granite Lab — E7 R76: bateria de qualidade `dev` 82 clipes (`P1+acc0` × `P1+acc4`) no OnePlus 15

> **PRÉ-REQUISITO OBRIGATÓRIO:** só execute esta ordem após aprovação explícita de Gustavo dos artefatos exatos — APK `E7-R68-candidato.apk` (`SHA-256 f6f3d4b880df782dd6461860b83ace066a145ca8c50aa31eaebc0cda4afdc251`, `11.215.119 B`) e grafo `editor-int8b-blk128-acc4.onnx` (`SHA-256 68669a578d4c8f35c37f2c7638beb432eb94a11094f76a6f5b7594de40085c68`, `2.227.877 B`) — e confirmação de **janela exclusiva de 60–80 min no OnePlus 15 CPH2747 (`100.108.27.64:5555`)** no carregador (AC). Nunca toque no PJA110 do Whisper.

Primeiro crie `todo_write`: validar pinos/trava/ambiente, fazer backup do `base.apk` e do `.onnx` original, selar o plano dos 5 lotes (`dev` 82 clipes pareados `P1+acc0` × `P1+acc4`), executar os lotes com portão de memória e térmica após cada lote, restaurar `.onnx` original + controle `e6r23/12`, rodar `F01-evaltool-20261109.py` (`norm-v1`, bootstrap 10.000 / semente `20261107`) e selar o pacote. **F10 · tentativa `E7-R76-20261126` · triagem de qualidade `dev` 82 clipes (UTF-8 em todos os `.md`/`.json`/`.csv`).** Base: [parecer R75](<../pareceres/PARECER-E7-R75-20261126.md>) e [plano E7 §3 e §4.1](<../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L49-L63>).

## 1. Pinos, custódia dupla e condições de campo

- **Aparelho:** OnePlus 15 CPH2747 (`100.108.27.64:5555`), trava exclusiva `D:/Projetos/granite-lab/build/.travas-e7/aparelho-100_108_27_64_5555.lock`.
- **Custódia do APK (proibido recompilar):** backup + `sha256sum` do `base.apk` atual; instalar `E7-R68-candidato.apk` (`f6f3d4b880df782dd6461860b83ace066a145ca8c50aa31eaebc0cda4afdc251`) e conferir no aparelho; ao final (inclusive em erro/aborto), reinstalar o controle `e6r23/12` (`f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4`) e reconferir.
- **Custódia do `.onnx` (não tocar no `.data`):**
  - Conferir no aparelho `granite-4.1-nar-llm-int8b-blk128.onnx` (`2.221.414 B`, `6bbefb7b…`) e `.data` (`1.657.409.536 B`, `9e7102e3…`), com backup do `.onnx` original no PC.
  - A cada troca entre `acc0` e `acc4`: `am force-stop`, `push` somente do `.onnx`, `sha256sum` + `stat` no aparelho (`68669a57…` para `acc4`; `6bbefb7b…` para `acc0`). Ao final (ou aborto), restaurar `.onnx` original (`6bbefb7b…`) e reconferir `.data` (`9e7102e3…`).
- **Ambiente:** AC ligado, bateria ≤ 36 °C antes de cada lote (se passar de 36,0 °C, pausar em cooldown com tela apagada até ≤ 34,0 °C e registrar no log), Lab em foco durante a execução.

## 2. Execução dos 82 clipes `dev` em 5 lotes pareados (plano selado antes do 1º disparo)

- **Corpus congelado:** exatamente os **82 clipes** de `E7-R75-DEV82-INVENTARIO.csv` (`desenvolvimento_calibracao`, 1.139,54 s, SHA-256 conferido).
- **Fatiamento determinístico:** dividir os 82 clipes (ordenados por `clip_id`) em **5 lotes** (L1–L2 com 17 clipes, L3–L5 com 16 clipes) e selar `E7-R76-plano.json` por SHA-256 antes do 1º disparo.
- **Alternância pareada AB/BA por lote:**
  - L1: `acc0` → `acc4` · L2: `acc4` → `acc0` · L3: `acc0` → `acc4` · L4: `acc4` → `acc0` · L5: `acc0` → `acc4`.
  - Em cada meio-lote: PID fresco (`am force-stop`), 1 task `type: job` por WAV, `runs = 1`, **mesma rota P1 da R74** (`tail_first_acoustic: true`, H1 política A, `HTP` estrito T200/T400, projetor CPU, editor W8 `int8b-blk128` 6T `BASIC_OPT`, 8 s/2 s, `PRESERVE`, `PURGE_CLOSE_EDITOR`, `bucket_swap_close_both_first=true`), variando **exclusivamente** o `.onnx` (`acc0` vs `acc4`).
- **Portão após CADA meio-lote (obrigatório):**
  - Verificar `VmHWM` efetivo do PID (`≤ 2.935.808 KiB` triagem; se faltar prova ou `> 3.145.728 KiB`, **abortar imediatamente** e restaurar `.onnx` + controle).
  - Verificar temperatura (`≤ 36,0 °C` antes do próximo meio-lote; cooldown se necessário) e completude (`todos_ok=true`, 0 falhas silenciosas).

## 3. Avaliação de qualidade e tempos no PC (`F01-evaltool-20261109.py`)

- Montar `dev82_control.json` (`P1+acc0`), `dev82_candidate.json` (`P1+acc4`) e `dev82_paired.json` usando as referências congeladas de `F01-corpus-manifest.json` (`desenvolvimento_calibracao`).
- Rodar exatamente:
  - `score-set` em `norm-v1` para `P1+acc0` e `P1+acc4` (WER, CER, S/D/I totais e por idioma).
  - `bootstrap --metric wer --reps 10000 --seed 20261107` e `bootstrap --metric cer --reps 10000 --seed 20261107`.
- **Inspeção qualitativa obrigatória:** listar em `E7-R76-DIVERGENCIAS.md` **todos os clipes em que `P1+acc4` divergiu de `P1+acc0`** (quantos dos 82 foram idênticos vs divergentes), destacando explicitamente qualquer divergência em **números, negações ou nomes próprios**.
- **Resumo de desempenho nos 82 clipes:** reportar soma e mediana por clipe de `total_ms`, `llm.run` e `llm.open` (`P1+acc4` vs `P1+acc0`), mais `VmHWM` máximo observado.
- **Critério de avanço para F01 confirmação (202 pares):**
  1. 82/82 pares válidos, `VmHWM ≤ 2.935.808 KiB` em todos os lotes;
  2. Sem regressão relevante em WER/CER no split `dev` (referência de corte: **IC95 superior ≤ +0,5 pp** em WER e CER, e sem regressão sistemática em números/negações).
  - **Nunca** declarar qualidade aprovada pelo split `dev`: aprovação final exige **F01 confirmação (202 pares)**.

## 4. Entregáveis e selos

- Relatório obrigatório (UTF-8): `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R76-RELATORIO.md` (tabela de decisão, WER/CER global e por idioma + bootstrap IC95, resumo das divergências literais, tempos agregados dos 82 clipes + `VmHWM` por lote, custódia dupla `.apk` + `.onnx` + `.data` e recomendação clara sobre avançar para F01 202 pares).
- Evidências (UTF-8): `D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R76/` (`E7-R76-plano.json`, `E7-R76-DEV82-RESULTADOS.csv`, `E7-R76-DIVERGENCIAS.md`, saídas JSON do `F01-evaltool-20261109.py`, recibos/logs por lote, `E7-R76-report.json`, validação `Draft202012Validator` + `FormatChecker` com positivo e negativo `bloqueada_para_campo`, e manifesto `E7-R76-SHA256.txt` com `evidencias/E7-R76/E7-R76-report.json` na 1ª linha e Markdown coberto).
- Brutos: `D:/Projetos/granite-lab/build/E7-R76-resultados-20261126/`.
- Não abrir E8/E9, não promover variante sem F01 202 pares, não tocar em F01/Whisper/SIG de produção.
