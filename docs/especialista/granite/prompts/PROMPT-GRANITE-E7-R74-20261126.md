# Granite Lab — E7 R74: piloto de campo P1+acc0 × P1+acc4 (editor W8 completo) no OnePlus 15

> **PRÉ-REQUISITO OBRIGATÓRIO:** só execute esta ordem após aprovação explícita de Gustavo dos artefatos exatos — APK `E7-R68-candidato.apk` (`SHA-256 f6f3d4b880df782dd6461860b83ace066a145ca8c50aa31eaebc0cda4afdc251`, `11.215.119 B`) e grafo `editor-int8b-blk128-acc4.onnx` (`SHA-256 68669a578d4c8f35c37f2c7638beb432eb94a11094f76a6f5b7594de40085c68`, `2.227.877 B`) — e confirmação de janela exclusiva no OnePlus 15 CPH2747 (`100.108.27.64:5555`). Nunca toque no PJA110 do Whisper.

Primeiro crie `todo_write`: validar pinos/trava/ambiente, fazer backup do `base.apk` e do `.onnx` original no aparelho, selar plano AB/BA com nonces, executar os 2 pares (`P1+acc0` × `P1+acc4`) com portão de memória por célula e troca custodiada do `.onnx`, restaurar `.onnx` original + controle `e6r23/12`, auditar tempos/qualidade/vencedores e selar o pacote. **F10 · tentativa `E7-R74-20261126` · piloto de campo P1+acc0 × P1+acc4 (delta único: `accuracy_level=4` nos 281 `MatMulNBits` do editor; UTF-8 em todos os `.md`/`.json`/`.csv`).** Base: [parecer R73](<../pareceres/PARECER-E7-R73-20261126.md>) e [plano E7 §4.1](<../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L56-L67>).

## 1. Pinos, custódia dupla (`base.apk` + `.onnx`) e pré-checagens

- **Aparelho:** OnePlus 15 CPH2747 (`100.108.27.64:5555`), trava exclusiva `D:/Projetos/granite-lab/build/.travas-e7/aparelho-100_108_27_64_5555.lock`.
- **Custódia do APK (proibido recompilar):** fazer backup + `sha256sum` do `base.apk` atual; instalar `E7-R68-candidato.apk` (`f6f3d4b880df782dd6461860b83ace066a145ca8c50aa31eaebc0cda4afdc251`) e conferir no aparelho; ao final (inclusive em erro/aborto), reinstalar o controle `e6r23/12` (`f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4`) e reconferir no aparelho.
- **Custódia do `.onnx` (não tocar no `.data`):**
  - Antes de qualquer troca, conferir no aparelho `granite-4.1-nar-llm-int8b-blk128.onnx` (`2.221.414 B`, SHA `6bbefb7bf8c7b1ee018f4f1bde69c0c86efd4b61bb1b729a25e5ae567ed9ec60`) e `.data` (`1.657.409.536 B`, SHA `9e7102e306fc91026ffd180c13e2a0bc027cfec1870a6cfb00c0dc1427090ce2`), puxando backup do `.onnx` original para `D:/Projetos/granite-lab/build/E7-R74-resultados-20261126/host/backup/`.
  - Em cada troca para `acc4`, fechar o app (`am force-stop`), substituir **somente** `granite-4.1-nar-llm-int8b-blk128.onnx` por `D:/Projetos/granite-lab/build/E7-R73-resultados-20261126/editor-acc4/editor-int8b-blk128-acc4.onnx` e confirmar SHA `68669a578d4c8f35c37f2c7638beb432eb94a11094f76a6f5b7594de40085c68` no aparelho. Ao voltar para `acc0` e ao final da rodada, restaurar o `.onnx` original e confirmar SHA `6bbefb7b…` + `.data` `9e7102e3…`.
  - Se o app bloquear a abertura por validação de tamanho do `.onnx` (ex.: `packageComplete`), registrar o erro exato e abortar honestamente sem hackear nem recompilar.
- **Recorte pinado (40 s, 6×T400 + 1×T200):** WAV SHA `2da798ea97963cfbea8b8734a244bb2bbf0a8300eb3c78cc0ecd3498a6699abc`.
- **Condições ambientais:** AC ligado, Lab em foco, bateria ≤36 °C antes de cada célula, Δ<2 °C intra-par; registrar temperatura e bateria antes e depois.

## 2. Matriz experimental (plano selado antes do 1º disparo)

- Gerar e selar por SHA-256 `E7-R74-plano.json` antes do 1º disparo, com nonces únicos persistidos antes de cada célula, sem retry nem aquecimento ocultos:
  - **Par 1 (AB):** `r74-p1-acc0` (`P1 + acc0`) → `r74-p1-acc4` (`P1 + acc4`).
  - **Par 2 (BA):** `r74-p2-acc4` (`P1 + acc4`) → `r74-p2-acc0` (`P1 + acc0`).
- **Em cada célula:** PID fresco (`am force-stop`), `runs = 2` (frio + quente no mesmo PID), **mesma rota P1** (`tail_first_acoustic: true`, H1 política A, `HTP` estrito T200/T400, projetor CPU, editor W8 `int8b-blk128` 6T `BASIC_OPT`, 8 s/2 s, `PRESERVE`, `PURGE_CLOSE_EDITOR`, `bucket_swap_close_both_first=true`), mudando **exclusivamente** o arquivo `.onnx` (`acc0` vs `acc4`).
- **Portão de memória após CADA célula:** ler `VmHWM` efetivo do PID e `PSS` pontual. Se faltar prova de `VmHWM` ou `VmHWM > 3.145.728 KiB` (3 GiB), **abortar imediatamente**, gravar recibo terminal e restaurar `.onnx` + controle `e6r23/12`.

## 3. Critérios de verificação e go/no-go (plano E7 §4.1)

- **Invariantes P1 obrigatórios nas 8 passagens:** `tail_first_acoustic=true`, `ordem_execucao=a6,0,1,2,3,4,5,e6`, `editor_opens_por_wav=1`, `chunk_count=7`, `progress_monotonic=true`, `todos_ok=true`, zero abertura de encoder com editor vivo; e em `P1+acc0` (4 runs), texto exato SHA `e268a466c78d3466346ec81290aeff59330973765db53b782c788ac05fb6643b`.
- **Decomposição obrigatória do editor (frio e quente):** reportar separadamente **`llm.open` (ms)**, **`llm.run` somado dos 7 trechos (ms)**, **tempo total do WAV (ms)** e **`first_text_ms`** para `P1+acc0` vs `P1+acc4`.
- **Go técnico do piloto P2 no editor completo (para avançar à bateria de qualidade dev/F01 202 pares):**
  1. Queda de **`llm.run` ≥ 20%** na mediana dos 2 pares (quente), mesma direção nos dois pares;
  2. `VmHWM ≤ 2.935.808 KiB` (triagem) em todo o ciclo;
  3. `llm.open` não anula o ganho de `llm.run` (tempo total quente de `P1+acc4` significativamente menor que `P1+acc0`).
- **Inspeção obrigatória de texto e vencedores (`P1+acc4` vs `P1+acc0`):**
  - Como `acc4` altera a numérica (INT8 vs FP16), **não** exigir paridade bit a bit de texto — em vez disso, reportar explicitamente: (a) se o texto dos 4 runs `P1+acc4` é determinístico entre si (mesmo SHA), (b) diff palavra-a-palavra e caractere-a-caractere entre `P1+acc4` e `P1+acc0` (538 chars de referência), e (c) quantos dos 7 trechos tiveram texto idêntico vs divergente (e listar literalmente cada diferença para inspeção humana).
  - **Nunca** declarar qualidade aprovada pelo recorte de 40 s: aprovação de qualidade exige F01 (202 pares, IC95 ≤ +0,5 pp).

## 4. Entregáveis e selos

- Relatório obrigatório (UTF-8): `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R74-RELATORIO.md` (tabela de decisão, tabela completa das 4 células frio/quente com `total_ms`, `llm.open`, `llm.run`, `first_text_ms`, `VmHWM`, `PSS`, `editor_opens`, deltas P2 vs P1, diff literal do texto `acc4` vs `acc0`, custódia dupla `.apk` + `.onnx` + `.data` antes/durante/depois e classificação clara).
- Evidências (UTF-8): `D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R74/` (`E7-R74-plano.json`, `E7-R74-TEMPOS.csv`, `E7-R74-TEXTO-DIFF.md`, recibos/logs brutos, `E7-R74-report.json`, validação `Draft202012Validator` + `FormatChecker` com positivo e negativo `bloqueada_para_campo`, e manifesto `E7-R74-SHA256.txt` com `evidencias/E7-R74/E7-R74-report.json` na 1ª linha e Markdown coberto).
- Brutos: `D:/Projetos/granite-lab/build/E7-R74-resultados-20261126/`.
- Não abrir E8/E9, não promover variante sem parecer e F01, não tocar em F01/Whisper/SIG de produção.
