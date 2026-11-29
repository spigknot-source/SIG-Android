# Granite Lab — E7 R75: diligência PC de P3 (prepack externo `acc4`/`acc0`) + preparo da bateria `dev` 82 clipes (zero ADB)

Primeiro crie `todo_write`: auditar P3 (`save_external_prepacked_constant_initializers` e `disable_prepacking`) no ORT host sobre micrografos e editor `acc4`/`acc0`, verificar o corpus `dev` (82 clipes) e o runner do APK P1 (`E7-R68`), montar o plano selável da bateria `dev` (para a R76) e selar o pacote. **F10 · tentativa `E7-R75-20261126` · só PC, zero ADB, sem build Android, sem instalação e sem pedido de janela.** Base: [parecer R74](<../pareceres/PARECER-E7-R74-20261126.md>) e [plano E7 §3 e §4.1](<../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L49-L63>). Preserve R43–R74, controle `e6r23/12`, F01, Whisper e SIG de produção. Gravar todos os `.md`/`.json`/`.csv` em **UTF-8**.

## 1. Frente A — Diligência P3 no PC (`MatMulNBits` `acc4` e `acc0`)

Contexto: na R74, `P1+acc4` cortou `llm.run` em **−49,7%** (`~14,0 → 7,0 s`), mas `llm.open` subiu para **~6,9–7,4 s** (quente) e `VmHWM` subiu ~230–310 MiB. No plano E7 §4.1, P3 testa se o ORT 1.29.0 evita prepack repetido sem residência em RAM (`CreateSessionWithPrepackedWeightsContainer` segue **vedado**).

1. **Teste de serialização (`session.save_external_prepacked_constant_initializers`):**
   - Rodar primeiro em um micrografo R70 (`q_proj` e `down_proj`, `acc0` e `acc4`, `CPUExecutionProvider`, `BASIC_OPT`, log `VERBOSE`) e depois, se suportado, no grafo completo `editor-int8b-blk128-acc4.onnx` (`68669a57…` + cópia local do `.data` `9e7102e3…`, sem tocar no original).
   - Responder com prova direta (logs `VERBOSE`, arquivos gerados, bytes, tempos de `open` + `1º run` e paridade bit a bit de saída nos micrografos):
     - O ORT host aceita `session.save_external_prepacked_constant_initializers`? Gera arquivo/peso pré-empacotado para `MatMulNBits` ou ignora/rejeita?
     - Se gerar, qual o tamanho em disco (comparado aos 1,66 GB do `.data`) e qual o efeito em `open` + `1º run`?
2. **Teste de `session.disable_prepacking` (valor `1`):**
   - Medir nos mesmos micrografos (`acc0` e `acc4`) o efeito em `open`, `1º run`, `run` estável (mediana de 5) e paridade bit a bit de saída. Responder se `disable_prepacking=1` acelera `open` à custa de perder o kernel rápido no `run`, ou se preserva o kernel.
3. **Verificação estática no binário ARM64 pinado (`libonnxruntime.so` `f1caf544…` / AAR `cc4cfd72…`):**
   - Confirmar quais chaves exatas de `SessionOptions.addConfigEntry` existem nos headers Java/C++ e strings da `.so` ARM64 (para saber se o teste do host é transferível para o ORT 1.29.0 ARM64 na R76/R77, sem extrapolar tempos do x86).

## 2. Frente B — Preparo da bateria de qualidade `dev` (82 clipes) para `P1+acc4` (sem rodar ADB)

Conforme [plano E7 §3](<../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L49>), mudança numérica (`acc4`) passa primeiro pelo conjunto de desenvolvimento (**82 clipes**, `desenvolvimento_calibracao`, FLEURS) antes de consumir ~2 h no F01 confirmação (202 pares).

1. **Inventário do corpus `dev` congelado:** localizar os 82 WAVs e suas referências em `F01-corpus-manifest.json` / `F01-REFERENCIA-v2.csv` (ou manifesto `dev` congelado), verificar existência e integridade (SHA-256) dos 82 WAVs no PC e conferir o comando exato de avaliação com `F01-evaltool-20261109.py` (`norm-v1`, bootstrap pareado 10.000, semente `20261107`).
2. **Verificação do runner no APK P1 (`E7-R68-candidato.apk`, `f6f3d4b8…`):** auditar `GraniteE6R1Bench.kt` na árvore `E7-R68` para confirmar se ele já executa um lote de 82 WAVs em sequência com a rota P1 (mesmo procedimento de troca custodiada do `.onnx` da R74, sem recompilar o APK), como grava o texto por clipe, e qual o fatiamento seguro por lote (ex.: lotes de 15–20 clipes com checagem de `VmHWM ≤ 2.935.808 KiB` e pausa térmica ≤ 36 °C).
3. **Estimativa realista de tempo de campo (R76):** calcular, a partir da duração total dos 82 clipes (19,0 min) e das taxas medidas na R74, o tempo estimado para rodar `dev 82` (`P1+acc0` vs `P1+acc4`, ou só `P1+acc4` se já existir baseline `P1/H1` congelado para os 82 clipes — verificar se já temos transcrições congeladas de `H1`/`acc0` no split `dev` para evitar repetir trabalho desnecessário!).

## 3. Entregáveis e selos

- Relatório obrigatório (UTF-8): `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R75-RELATORIO.md` (tabela de decisão com veredito GO/NO-GO de P3 para campo, tabela P3 `default` vs `save_external_prepacked` vs `disable_prepacking` nos micrografos `acc0`/`acc4`, inventário `dev 82` + se existe baseline congelado + roteiro exato de execução e estimativa de janela para a R76).
- Evidências (UTF-8): `D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R75/` (`E7-R75-P3-HOST.csv`, `E7-R75-DEV82-INVENTARIO.csv`, logs `VERBOSE` e saídas reais com exit codes, `E7-R75-report.json`, validação `Draft202012Validator` + `FormatChecker` com positivo e negativo `bloqueada_para_campo`, e manifesto `E7-R75-SHA256.txt` com `evidencias/E7-R75/E7-R75-report.json` na 1ª linha e Markdown coberto).
- Brutos: `D:/Projetos/granite-lab/build/E7-R75-resultados-20261126/`.
- Não chamar `adb`, não compilar APK, não instalar, não abrir E8/E9.
