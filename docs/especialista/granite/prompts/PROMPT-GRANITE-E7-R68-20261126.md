# Granite Lab — E7 R68: build limpo e isolado do candidato P1 (com `libgranite_lab_heap.so` + telemetria da cauda)

Primeiro crie `todo_write`: criar cópia isolada do controle E6-R23, portar delta exclusivo P1 com correção da telemetria da cauda, validar JVM + 3 `.so` no APK e selar o pacote. **F10 · tentativa `E7-R68-20261126` · só PC, zero ADB, sem instalação, sem execução no aparelho e sem pedido de janela.** Base: [parecer R67](<../pareceres/PARECER-E7-R67-20261126.md>) e [plano E7 §4](<../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L52-L76>). Preserve os pacotes selados R43–R67, o controle `e6r23/12` (`f4bc3435…`), F01, Whisper e o SIG de produção.

## Escopo único (correção do build candidato P1)

1. **Árvore limpa e isolada a partir do controle `E6-R23`:**
   - Copie `D:/Projetos/granite-lab/build/E6-R23-resultados-20261121/lab/` (somente leitura na origem!) para `D:/Projetos/granite-lab/build/E7-R68-resultados-20261126/lab-isolado/`.
   - Confirme antes de editar que `app/build.gradle` mantém `externalNativeBuild` (`src/main/cpp/CMakeLists.txt` + `heap_purge.c`), que `GraniteEncoderTuning.kt` está intacto e que **não existe nenhum arquivo residual** de CPU-2F/R62 (`GraniteCpu2fOrchestrator.kt`, `GraniteCpu2fPlano.kt`, `GraniteE6R1Cpu2fH1.kt`, `GraniteE7R62Diag.kt`).
2. **Portar exclusivamente o delta P1 da R67 (zero mistura):**
   - Portar `GraniteTailFirstPlan.kt`, `GraniteTailFirstReceipt.kt`, `GraniteTailFirstPlanTest.kt`, `GraniteTailFirstTraceTest.kt` e apenas o diff P1 de `GraniteNarEngine.kt` e `GraniteE6R1Bench.kt`.
   - Gerar e salvar o inventário de diff (arquivos adicionados/alterados/removidos entre `lab-isolado` e `E6-R23-resultados-20261121/lab`) provando que **apenas** os arquivos de P1 diferem do controle `E6-R23`.
3. **Corrigir telemetria da cauda antecipada em `GraniteNarEngine.kt`:**
   - Na antecipação de `tailChunk` (antes do laço principal), emitir os mesmos eventos de captura do caminho H1 com `chunk = tailChunk.index`: `CAPTURE` de `chunk_begin`, `timeline` (incluindo `pause_*` quando presente) e `stage_ms` de `frontend` (medindo `fe.compute(wavTail)` com `elapsedRealtime`).
   - Garantir que `montarChunks` e `stages_ms` no `GraniteE6R1Bench` recebam todos os 7 trechos (incluindo o trecho 6 da cauda) com `timeline` e `frontend` completos, sem duplicar eventos quando o laço principal executar `executarEditor(antecipada)`.
   - Adicionar teste JVM cobrindo que os 7 trechos em P1 emitem `chunk_begin`, `timeline`, `stage_ms(frontend)` e `chunk_end` exatamente 1 vez por trecho.
4. **Compilar e auditar fisicamente o APK candidato (sem ADB):**
   - Rodar `:granite-core:testDebugUnitTest`, `:app:testDebugUnitTest` e `:app:assembleDebug` em `lab-isolado/`.
   - Copiar o APK para `D:/Projetos/granite-lab/build/E7-R68-resultados-20261126/E7-R68-candidato.apk` e registrar tamanho em bytes e SHA-256.
   - **Verificação física obrigatória do APK (script real com log e exit code):** listar todos os `.so` dentro de `E7-R68-candidato.apk` e assertar presença exata das **3 bibliotecas** do controle `e6r23/12`: `lib/arm64-v8a/libgranite_lab_heap.so`, `lib/arm64-v8a/libonnxruntime.so` e `lib/arm64-v8a/libonnxruntime4j_jni.so` (conferindo também que `libonnxruntime.so` mantém o SHA-256 pinado `f1caf5448b86fb5ab6584f26c219786dc3c807d20b2bc02667782c2dd3c7a32c`).
   - **Não instalar, não chamar `adb`, não tocar no OnePlus 15.**

## Entregáveis e selos

- Relatório obrigatório: `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R68-RELATORIO.md` (links relativos válidos usando `../evidencias/E7-R68/...`, tabela de decisão, diff limpo vs `E6-R23`, prova das 3 `.so` no APK, resultados JVM e SHA-256 do APK candidato).
- Evidências: `D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R68/` (diff vs E6-R23, auditoria `.so` do APK, logs/exit codes reais, `E7-R68-report.json`, validação `Draft202012Validator` + `FormatChecker` com positivo e negativo `bloqueada_para_campo`, e manifesto `E7-R68-SHA256.txt` no formato padrão `<sha256>  <caminho relativo a docs/especialista/granite>` com `evidencias/E7-R68/E7-R68-report.json` na **1ª linha**, sem linha de cabeçalho JSON, cobrindo o relatório Markdown).
- **Compilado ≠ testado com dublês ≠ medido no Android.** Não declarar ganho de tempo/memória. Campo futuro depende de aprovação explícita do SHA-256 de `E7-R68-candidato.apk` e janela exclusiva.
