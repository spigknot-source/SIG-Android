# Granite Lab — E7 R79: bugfix `release()` + `M_PURGE`, protótipo P4 (pipeline HTP ‖ CPU opt-in) + diagnóstico P7 no PC

Primeiro crie `todo_write`: criar cópia isolada limpa a partir de `E7-R68/lab-isolado/`, corrigir `GraniteNarEngine.release()` com `M_PURGE` (bug R76), implementar o seam puro e o braço opt-in de **P4** (pipeline encoder HTP ‖ editor CPU na fase T400 sobre P1), validar testes JVM de traço/concorrência/cancelamento e falsos verdes, compilar e auditar fisicamente as 3 `.so` do APK candidato `E7-R79-candidato.apk`, realizar o diagnóstico offline **P7** (aberturas do encoder nos logs/código existentes), e selar o pacote. **F10 · tentativa `E7-R79-20261127` · só PC, zero ADB, sem instalação, sem execução no aparelho e sem pedido de janela · UTF-8 estrito em todos os `.md`/`.json`/`.csv`.** Base: [parecer R78](<../pareceres/PARECER-E7-R78-20261127.md>) (consolidação de `P1+acc4` aprovada por Gustavo), [parecer R76](<../pareceres/PARECER-E7-R76-20261127.md>) (bug `release()` sem `M_PURGE`), [plano E7 §4.1](<../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L56-L67>) e [análise independente §6 e §7 (P4/P7)](<../PROMPT-DESENVOLVIMENTO-EDITOR-GRANITE-20261126.txt#L155-L181>). Preserve intactos os snapshots selados (`E6-R23`, `E7-R68`..`E7-R78`), o controle `e6r23/12` (`f4bc3435…`), F01, Whisper e o SIG de produção.

## 1. Base limpa isolada (zero mistura de resíduos antigos)

- Copie `D:/Projetos/granite-lab/build/E7-R68-resultados-20261126/lab-isolado/` (**somente leitura na origem!**) para `D:/Projetos/granite-lab/build/E7-R79-resultados-20261127/lab-isolado/`.
- Confirme antes de editar que não há arquivos residuais de CPU-2F/R62, que `app/build.gradle` preserva `externalNativeBuild` (`libgranite_lab_heap.so`), e que `GraniteEncoderTuning.kt` está intacto (proibido alterá-lo).
- Ao final, gerar e arquivar o inventário de diff completo entre `E7-R79/lab-isolado` e `E7-R68/lab-isolado` provando que **apenas** os arquivos de `release()+M_PURGE` e `P4` foram tocados.

## 2. Correção obrigatória do bug da R76: `GraniteNarEngine.release()` com `M_PURGE`

- Em `GraniteNarEngine.release()` (após `closeSessions()` e `editorArena.fechar()`), chamar `purgeUnusedNativePages()` (via hook interno injetável para testes JVM, preservando a chamada real ao `libgranite_lab_heap.so` no Android; nunca engolir erro silenciosamente quando a lib nativa estiver carregada).
- Emitir telemetria `CAPTURE {"stage":"release_heap","applied":<bool|null>,"ms":<double>}` (e `memMarker` antes/depois quando `logSink != null`) para provar a execução do `M_PURGE` na fronteira de `release()`.
- **Teste JVM obrigatório:** garantir que `release()` invoca a purga **estritamente após** o fechamento de todas as sessões (`encoder`, `projector`, `llm` e `editorArena`), inclusive quando alguma sessão falhar no fechamento.

## 3. Protótipo P4 — pipeline encoder HTP ‖ editor CPU na fase T400 (opt-in, default `false`)

### 3.1 Seam puro `GraniteT400PipelinePlan` (Kotlin JVM, sem Android)
- Definir regra estrita de elegibilidade para pré-busca do trecho `k+1`:
  - Só elegível quando `pipelineHabilitado == true`, existe próximo trecho `k+1` com `frames > 0`, `k+1` **não** é `caudaAntecipada`, e `bucketPrevisto(k+1) == bucketAtual`.
  - Se houver mudança de bucket ou condição não atendida, drena qualquer tarefa pendente e executa sequencialmente — **nunca** executa troca de bucket em thread secundária.

### 3.2 Regras obrigatórias de concorrência, memória e paridade em `GraniteNarEngine.kt`
- **Flags opt-in (default desligado, caminho `pipeline_t400=false` funcionalmente idêntico à base P1):**
  - `pipeline_t400: Boolean = false` na rota/plano do `GraniteE6R1Bench` e motor.
  - `pipeline_projector_intra_op: Int? = null` — aplicável **somente** quando `pipeline_t400 == true` (suportando `1` ou `2` em `projectorPara`, sem alterar `GraniteEncoderTuning.kt` nem `pipeline_t400=false`).
- **Capacidade 1 e zero abertura/fechamento na thread acústica:**
  - Usar executor single-thread dedicado (`granite-p4-acoustic`) com **fila de capacidade 1** (no máximo 1 `EntradaEditor` em voo além do trecho no editor).
  - Na fase T400 (após a cauda T200 antecipada de P1): o trecho `0` executa `prepararEntradaEditor(0)` na thread principal (concluindo a subida `T200→T400`); a primeira pré-busca (`trecho 1`) só é disparada **depois** que `llmPara` já abriu o editor (ex.: imediatamente antes de `llm.run` do trecho 0), garantindo que **todas as 3 sessões (`encoder T400`, `projector T400`, `llm`) já estejam abertas** e que a thread acústica **nunca** abra ou feche sessões nem compita com o prepack de `llm.open`.
  - Os trechos `1..N-2` (T400) sobrepõem `prepararEntradaEditor(k+1)` na thread acústica com `executarEditor(k)` na thread principal; a cauda antecipada roda em `executarEditor(antecipadaP1)` sem pré-busca.
- **Isolamento de estado (zero race condition):**
  - `EntradaEditor` deve carregar apenas arrays Kotlin próprios (`embeds`, `positions`, metadados escalares e `ctcSpans` próprios do trecho — **sem mapa mutável compartilhado** `spansPorTrecho` sendo escrito pela thread acústica enquanto a principal lê).
  - Thread acústica roda com `onProgress = {}` (nunca avança `lastProgress` fora de ordem); `onChunk`, `texts`, `ladosCtc` e `chunk_end` permanecem estritamente em ordem de índice na thread principal.
  - Envolver `onLog`/`logSink` com sincronização thread-safe e verificar que o agregador de recibos de `GraniteE6R1Bench` suporta eventos `CAPTURE` intercalados de chunks `k` e `k+1` sem corromper `stages_ms`, `chunks` ou somar relógios sobrepostos no `job_total_ms`.
- **Cancelamento e desligamento determinístico:**
  - Sinal compartilhado (`AtomicBoolean`) verificado antes/depois de `enc.run` e `proj.run` na thread acústica.
  - No `finally` de `transcribeFileInner`: **obrigatório aguardar o término completo da thread acústica** (`shutdownNow` + `awaitTermination` / espera determinística do `Future`) **antes** de qualquer `closeSessions()`, troca de bucket ou `release()`. Fechar sessão em uso por outra thread é estritamente proibido.
- **Telemetria no recibo (`GraniteE6R1Bench`):** registrar `pipeline_t400`, `pipeline_projector_intra_op`, `pipeline_prefetched_chunks`, `pipeline_overlap_count` e `release_heap`.

### 3.3 Suíte JVM obrigatória
- `GraniteT400PipelinePlanTest`: elegibilidade em `6×T400+T200`, 1 trecho (no-op), `pipeline=false` (no-op), troca de bucket no meio (drena e cai para sequencial), `frames=0`.
- `GraniteT400PipelineTraceTest` (dublês com latências artificiais): provar (a) **sobreposição real** entre `encoder/projector(k+1)` e `llm.run(k)` nos trechos T400 (`1..5`); (b) **zero `open` e zero `close` na thread acústica** e **zero `close` concorrente com `run` ativo**; (c) `onChunk`/`texts`/`ladosCtc` e progresso estritamente monotônicos em ordem `0..6`; (d) `pipeline_t400=false` preserva traço idêntico ao P1; (e) cancelamento em todas as fronteiras (durante pré-busca, durante `llm.run`, antes da cauda) com espera limpa da thread acústica antes do `close`; (f) `release()` chamando purga estritamente após `closeSessions()`; (g) testes negativos de falso verde no leitor do recibo (ex.: `pipeline_t400=true` com `overlap_count=0`, `release_heap` ausente, `VmHWM` negativo).

## 4. Build local e auditoria física do APK candidato (zero ADB)

- Rodar `:granite-core:testDebugUnitTest`, `:app:testDebugUnitTest` e `:app:assembleDebug` em `E7-R79/lab-isolado/`.
- Copiar o APK para `D:/Projetos/granite-lab/build/E7-R79-resultados-20261127/E7-R79-candidato.apk` e registrar tamanho em bytes e SHA-256.
- **Auditoria física obrigatória das 3 `.so` dentro do APK (script real + log + exit code):** confirmar presença exata de `lib/arm64-v8a/libgranite_lab_heap.so`, `lib/arm64-v8a/libonnxruntime.so` (SHA-256 pinado `f1caf5448b86fb5ab6584f26c219786dc3c807d20b2bc02667782c2dd3c7a32c`) e `lib/arm64-v8a/libonnxruntime4j_jni.so` (SHA-256 pinado `2483a05bd68484eb6f68cca5e4ff505184d0fb94cc576ef59592cfe072bc0c6e`).
- **Não instalar, não chamar `adb`, não tocar no OnePlus 15.**

## 5. Diagnóstico offline P7 — aberturas do encoder (~4,5 s/WAV, somente leitura)

- Inspecionar `encoderPara`, `criarSessao`, `garantirBucket` e `sha256File` em `GraniteNarEngine.kt` + os logs selados de `E7-R43`, `E7-R69` e `E7-R74` (`e6r1-bench-log.txt` / recibos) para decompor onde estão os ~4,5 s/WAV das duas aberturas do encoder (`T200` + `T400`):
  - Quantificar separadamente: validação de hash/integridade em disco (há re-hash de arquivo grande a cada abertura no mesmo processo?), preparação/I/O, e tempo dentro de `OrtEnvironment.createSession` (importação de contexto QNN).
- Entregar `evidencias/E7-R79/E7-R79-P7-DIAGNOSTICO.md` + `E7-R79-p7-diagnostico.json` com conclusão objetiva: existe redundância mensurável que justifique uma rodada isolada futura (sem remover verificação de integridade), ou o custo é essencialmente importação QNN e P7 deve encerrar no papel? **Não alterar `GraniteEncoderTuning.kt` nem implementar mudança de encoder nesta rodada.**

## 6. Entregáveis e selos

- Relatório obrigatório (UTF-8): `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R79-RELATORIO.md` (tabela de decisão, diff limpo vs `E7-R68`, provas JVM de `release()+M_PURGE` e P4, auditoria das 3 `.so`, SHA-256 de `E7-R79-candidato.apk`, resumo factual do diagnóstico P7 e lembrete honesto da aritmética de `§4.2`).
- Evidências (UTF-8): `D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R79/` (diff vs `E7-R68`, auditoria `.so`, logs/XMLs de testes JVM, `E7-R79-P7-DIAGNOSTICO.md`, `E7-R79-p7-diagnostico.json`, `E7-R79-report.json`, validação `Draft202012Validator` + `FormatChecker` positivo e negativo `bloqueada_para_campo`, e manifesto `E7-R79-SHA256.txt` com `evidencias/E7-R79/E7-R79-report.json` na 1ª linha e Markdown coberto).
- Brutos e APK: `D:/Projetos/granite-lab/build/E7-R79-resultados-20261127/`.
- **Compilado ≠ testado com dublês ≠ medido no Android.** Não declarar ganho de tempo, memória ou paridade ARM64 do projetor a partir de testes JVM. E8/E9 seguem fora; qualquer campo futuro (R80) exigirá aprovação explícita do SHA-256 de `E7-R79-candidato.apk` e janela exclusiva no OnePlus 15.
