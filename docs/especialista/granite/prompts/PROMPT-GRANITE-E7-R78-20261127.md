# Granite Lab — E7 R78: confirmação oficial de qualidade F01 (202 pares, `P1+acc4` × H1 original congelado) no OnePlus 15

> **PRÉ-REQUISITO OBRIGATÓRIO:** só execute esta ordem após aprovação explícita de Gustavo dos artefatos exatos — APK `E7-R68-candidato.apk` (`SHA-256 f6f3d4b880df782dd6461860b83ace066a145ca8c50aa31eaebc0cda4afdc251`, `11.215.119 B`) e grafo `editor-int8b-blk128-acc4.onnx` (`SHA-256 68669a578d4c8f35c37f2c7638beb432eb94a11094f76a6f5b7594de40085c68`, `2.227.877 B`) — e confirmação de **janela exclusiva no OnePlus 15 CPH2747 (`100.108.27.64:5555`)** no carregador (AC, estimativa ~85–115 min incluindo cooldowns, com retomada limpa por clipe). Nunca toque no PJA110 do Whisper.

Primeiro crie `todo_write`: validar pinos/trava/ambiente e backup do controle + `.onnx` original, conferir staging dos 202 WAVs F01, selar o plano (`5` sentinelas `P1+acc0` + `202` clipes `P1+acc4`, **1 WAV por PID fresco**), executar as 5 sentinelas de reprodutibilidade contra o `texto_h1` congelado da `E7-R39`, trocar uma única vez para `acc4` e executar os 202 clipes F01 com portão de `VmHWM` e temperatura por clipe, restaurar `.onnx` original + controle `e6r23/12`, rodar `F01-evaltool-20261109.py` (`norm-v1`, bootstrap `10.000`/`20261107`) contra `F01-REFERENCIA-v2.csv` + auditoria de erros críticos por ocorrência/tipo, e selar o pacote. **F10 · tentativa `E7-R78-20261127` · confirmação oficial F01 202 pares (UTF-8 em todos os `.md`/`.json`/`.csv`).** Base: [parecer R77](<../pareceres/PARECER-E7-R77-20261127.md>) e [plano E7 §3 e §4.1](<../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L48-L63>).

## 1. Estratégia enxuta e sem rebuild

- **Sem recompilar o APK:** usar exatamente o `E7-R68-candidato.apk` (`f6f3d4b8…`) e o grafo `editor-int8b-blk128-acc4.onnx` (`68669a57…`) aprovados na R74/R77.
- **Reuso legítimo do controle congelado (`E7-R39`):** os 202 textos do controle **H1 original (`e6r23/12`)** já estão selados em `docs/especialista/granite/evidencias/E7-R39/E7-R39-QUALIDADE.csv` (`texto_h1`) e `E7-R39/logs/recibos-h1.jsonl`.
- **Prova de reprodutibilidade antes de `acc4` (5 sentinelas `P1+acc0`):** rodar 5 clipes (1 por idioma: `de_de`, `en_us`, `es_419`, `fr_fr`, `pt_br`) com `.onnx` original (`6bbefb7b…`) e confirmar **5/5 idênticos** ao `texto_h1` congelado da `E7-R39`. Se qualquer sentinela divergir, **abortar** antes de trocar para `acc4`.
- **Apenas 1 troca para `acc4`:** após 5/5 sentinelas OK, aplicar `acc4` (`68669a57…`) uma única vez e executar os **202 clipes F01** em **1 WAV por PID fresco** (`am force-stop`, `runs = 1`, mesma rota P1 da R74/R77), persistindo cada recibo em `runs/<fase>/<clip_id>/` para retomada limpa em caso de cooldown ou queda de AC.

## 2. Pinos, custódia dupla e portões por clipe

- **Aparelho:** OnePlus 15 CPH2747 (`100.108.27.64:5555`), trava exclusiva `D:/Projetos/granite-lab/build/.travas-e7/aparelho-100_108_27_64_5555.lock`.
- **Custódia do APK:** backup + `sha256sum` do `base.apk` atual; instalar `E7-R68-candidato.apk` (`f6f3d4b880df782dd6461860b83ace066a145ca8c50aa31eaebc0cda4afdc251`) e conferir no aparelho; ao final (inclusive em erro/aborto), reinstalar o controle `e6r23/12` (`f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4`) e reconferir.
- **Custódia do `.onnx` (não tocar no `.data`):**
  - Conferir no aparelho `granite-4.1-nar-llm-int8b-blk128.onnx` (`2.221.414 B`, `6bbefb7b…`) e `.data` (`1.657.409.536 B`, `9e7102e3…`), com backup do `.onnx` original no PC.
  - Na troca única para `acc4`: `am force-stop`, `push` somente do `.onnx`, `sha256sum` + `stat` (`68669a57…`, `2.227.877 B`). Ao final (ou aborto), restaurar `.onnx` original (`6bbefb7b…`) e reconferir `.data` (`9e7102e3…`).
- **Portão após CADA clipe (obrigatório):**
  - `VmHWM` efetivo do recibo do PID fresco: triagem **`≤ 2.935.808 KiB`**; se faltar prova ou **`> 3.145.728 KiB`**, **abortar imediatamente** e restaurar `.onnx` + controle. (Se ficar entre `2.935.808` e `3.145.728 KiB`, registrar alerta explícito para o parecer sem interromper, mas nunca ultrapassar `3.145.728 KiB`.)
  - Temperatura da bateria (`dumpsys battery`): se **`> 36,0 °C`**, pausar em cooldown com tela apagada até **`≤ 34,0 °C`** (registrando no log); monitorar AC ligado (em queda de AC, restaurar e permitir retomada limpa).

## 3. Corpus congelado F01 (202 clipes) e plano selado

- **Corpus:** exatamente os **202 clipes** de `docs/especialista/granite/evidencias/F01/F01-REFERENCIA-v2.csv` (e `F01-corpus-manifest.json`), conferindo SHA-256 de 202/202 WAVs no destino antes do 1º disparo.
- **Plano selado:** gravar `E7-R78-plano.json` + SHA-256 antes do 1º disparo contendo as 5 sentinelas `P1+acc0` e os 202 clipes `P1+acc4`.

## 4. Avaliação oficial F01 no PC (`F01-evaltool-20261109.py` + críticos por ocorrência e tipo)

- **Referência oficial:** `docs/especialista/granite/evidencias/F01/F01-REFERENCIA-v2.csv` (`referencia_v2_norm`, 202 clipes).
- **Controle pareado:** `texto_h1` congelado de `docs/especialista/granite/evidencias/E7-R39/E7-R39-QUALIDADE.csv` (202 clipes).
- **Métricas obrigatórias (`norm-v1`):**
  1. `score-set` para H1 original (`E7-R39`) e `P1+acc4` (`E7-R78`), global e por idioma (WER, CER, S/D/I);
  2. `bootstrap --metric wer --reps 10000 --seed 20261107` e `bootstrap --metric cer --reps 10000 --seed 20261107` nos **202 pares**;
  3. Repetir `score-set` + `bootstrap` no subconjunto dos **134 prioritários** (contido nos 202, sem rodar áudio extra).
- **Auditoria obrigatória de erros críticos (`E7-R78-CRITICOS.csv` + `E7-R78-DIVERGENCIAS.md`):**
  - Listar todos os clipes em que `P1+acc4` divergiu do `texto_h1` congelado da `E7-R39` (idênticos vs divergentes).
  - Contar erros críticos **por ocorrência e por tipo** (**números**, **negações**, **nomes próprios/entidades**) em `P1+acc4` vs `H1 original` (usando como base comparável a metodologia de `E7-R40-REVISAO-CRITICA.csv`), destacando cada ganho e cada perda literal para adjudicação do especialista/Gustavo.
- **Resumo de desempenho:** soma e mediana por clipe de `job_total_ms`, `llm.open`, `llm.run` e `VmHWM` min/máx nos 202 clipes `P1+acc4`.
- **Critério formal de aprovação F01 (decisão final é do especialista + Gustavo):**
  1. 5/5 sentinelas `P1+acc0` idênticas ao H1 congelado da R39; 202/202 clipes `P1+acc4` válidos; `VmHWM ≤ 3.145.728 KiB` (triagem `≤ 2.935.808 KiB`);
  2. **IC95 superior ≤ +0,5 pp** em **WER** e **CER** nos 202 pares (e verificado nos 134 prioritários);
  3. **Sem aumento de erros críticos por ocorrência e por tipo** frente ao H1 original.

## 5. Entregáveis e selos

- Relatório obrigatório (UTF-8): `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R78-RELATORIO.md`.
- Evidências (UTF-8): `D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R78/` (`E7-R78-plano.json`, `E7-R78-F01-202-RESULTADOS.csv`, `E7-R78-CRITICOS.csv`, `E7-R78-DIVERGENCIAS.md`, saídas JSON do `F01-evaltool-20261109.py` para 202 e 134, recibos/logs, `E7-R78-report.json`, validação `Draft202012Validator` + `FormatChecker` com positivo e negativo `bloqueada_para_campo`, e manifesto `E7-R78-SHA256.txt` com `evidencias/E7-R78/E7-R78-report.json` na 1ª linha e Markdown coberto).
- Brutos: `D:/Projetos/granite-lab/build/E7-R78-resultados-20261127/`.
- Não abrir E8/E9, não promover variante automaticamente, não tocar em F01/Whisper/SIG de produção. Remover trava exclusiva ao fim do selo.
