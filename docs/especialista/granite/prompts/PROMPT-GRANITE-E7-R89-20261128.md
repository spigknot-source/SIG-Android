# Granite Lab — E7 R89: fechar bloqueios de código do portão B (P4) no PC

Primeiro crie `todo_write`: inspecionar a árvore R84 e os bloqueios de P4; escrever testes RED focais; implementar correções no motor e na bancada; rodar suítes JVM e build do candidato R89; preparar e validar pacote operacional do portão B no PC; selar. **F10 · tentativa `E7-R89-20261128` · SOMENTE PC, ZERO ADB.** Nenhum comando `adb` (nem `adb devices`), nenhuma instalação, nenhuma trava de aparelho, nenhum acesso ao OnePlus 15 ou ao Whisper. Leia o [parecer R88](<../pareceres/PARECER-E7-R88-20261128.md>) e o [parecer R80 § Portão B](<../pareceres/PARECER-E7-R80-20261127.md#L16-L19>).

Com o **portão A homologado no Android** na R88 e o OnePlus restituído ao controle (`e6r23/12` + `acc0`), esta rodada prepara exclusivamente no PC o candidato para o **portão B (P4 ativo: pipeline encoder HTP ‖ editor CPU sobre `P1+acc4`)**, preservando integralmente o contrato do portão A.

## 1. Base e preservação

- Partir da árvore isolada aceita na R84 (`D:/Projetos/granite-lab/build/E7-R84-resultados-20261127/lab-isolado/`), copiando para novo diretório de trabalho em `D:/Projetos/granite-lab/build/E7-R89-resultados-20261128/lab-isolado/` **sem modificar** os diretórios R84/R85/R86/R87/R88 nem o SIG de produção.
- **Não** alterar `GraniteEncoderTuning.kt`, pesos, janelas, buckets, `PRESERVE`, QNN, threads padrão, `.so` nativas (`libonnxruntime.so` `f1caf544…a32c`, `libonnxruntime4j_jni.so` `2483a05b…0c6e`) ou o contrato já homologado do portão A.
- **Portão B continua bloqueado para campo** nesta rodada (sem campo, sem F01, sem E8/E9).

## 2. Bloqueios obrigatórios a fechar (TDD: RED → GREEN)

1. **`Future.get()` com prazo e fechamento fail-closed no `finally`:** eliminar o `Future.get()` sem prazo na espera do worker acústico de P4 (`GraniteNarEngine.kt`), garantindo que timeout ou falha sempre alcance a barreira de 30 s no `finally`, propague cancelamento/interrupção e marque estado terminal quando o worker não encerrar no prazo (sem fechar sessões com worker ativo).
2. **Telemetria real de sobreposição nos runs nativos (sem envelope inflado e sem soma entre passagens):**
   - Medir intervalos de sobreposição diretamente nos trechos nativos (`enc.run` e `proj.run` vs `llm.run`), sem incluir CTC, cópias de tensores ou instrumentação de envelope;
   - Publicar o índice real do `chunk` (não apenas o bucket) nos intervalos acústicos e do editor;
   - No gate de P4 da bancada (`GraniteE6R1Bench.kt`), avaliar **cada passagem separadamente** (`cold` e `warm` independentes, nunca somando contagens entre passagens) para impedir que uma passagem quente sem sobreposição herde verde da fria.
3. **Contrato explícito de no-op curto e testes de cancelamento por fase:**
   - Definir contrato explícito no recibo e no gate para áudios curtos ou não elegíveis a P4 (`pipeline_eligible=false`, `pipeline_noop_reason` explícito), distinguindo no-op legítimo de falha de sobreposição em áudio elegível;
   - Escrever testes determinísticos de cancelamento cobrindo separadamente: (a) fase de prefetch, (b) editor ativo com worker acústico em execução e (c) cauda.
4. **Regressões no despacho real:** cobrir os itens 1–3 com testes RED contra a base R84 (provando que falham antes da correção) e GREEN após a correção, exercendo o despacho real da bancada e do motor (sem laço paralelo sintético) e mantendo 100 % dos testes da R84 verdes (exceto a fixture histórica ausente de H0, se aplicável).

## 3. Build, pacote operacional B (só PC) e verificador

- Gerar o APK candidato `E7-R89-candidato.apk` em `D:/Projetos/granite-lab/build/E7-R89-resultados-20261128/`, conferindo bytes, SHA-256 completo e igualdade byte a byte das `.so` ORT/JNI contra os pins de [pins-R85.json](<../evidencias/E7-R85/pins-R85.json>). **Não instalar.**
- Preparar no PC o plano seco do portão B (`e7r89-b01-portao-B.json`, `pipeline_t400=true`, `pipeline_projector_intra_op` explícito conforme a [seção 4.1 do plano E7](<../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L63>), `exigir_purga_release=true`, mesmo par de WAVs `de_de_1512`/`de_de_1520`, nonce seco), o `pins-R89.json` (incluindo o novo APK candidato e os 7 pins originais conferidos fisicamente) e o verificador `verificar-plano-R89.py` com suíte negativa executada e logada (chaves JSON duplicadas, pin físico divergente, `campo_habilitado=False`, rejeição explícita das duas grafias erradas A e B da errata R83 por valor e comprimento).

## 4. Entrega

- Brutos em `D:/Projetos/granite-lab/build/E7-R89-resultados-20261128/` (árvore isolada, diff de fontes, XMLs RED e GREEN, `E7-R89-candidato.apk`, `host/` com plano, pins, verificador e log negativo);
- Relatório em `docs/especialista/granite/relatorios/E7-R89-RELATORIO.md`;
- Evidências em `docs/especialista/granite/evidencias/E7-R89/`: diff consolidado, resumo dos XMLs RED/GREEN, cópias seladas do pacote operacional (`pins-R89.json`, `e7r89-b01-portao-B.json`, `verificar-plano-R89.py`, log da suíte negativa), `E7-R89-report.json` (schema v3 + `FormatChecker`, positivo e negativo `bloqueada_para_campo`) e manifesto `E7-R89-SHA256.txt` com hash do JSON na primeira linha e Markdown + pacote operacional cobertos.

UTF-8 estrito. **Compilado ≠ testado com dublês ≠ medido no Android.** Esta rodada não autoriza instalação nem campo para o portão B.
