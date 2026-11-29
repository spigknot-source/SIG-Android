# Granite Lab — E7 R67: protótipo P1 (cauda T200 primeiro) no PC + testes JVM + build candidato

Primeiro crie `todo_write`: inspecionar estado da árvore do Lab, implementar P1 opt-in, validar com testes JVM de traço/cancelamento, compilar APK candidato e selar o pacote. **F10 · tentativa `E7-R67-20261126` · só PC, zero ADB, sem instalação, sem execução no aparelho e sem pedido de janela.** Base: [plano E7 estendido §4](<../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L52-L76>) e [análise independente §3 e §10](<../PROMPT-DESENVOLVIMENTO-EDITOR-GRANITE-20261126.txt>). Preserve os pacotes selados R43–R66, o controle `e6r23/12` (`f4bc3435…`), F01, Whisper e o SIG de produção.

## Escopo único (delta exclusivo P1)

1. **Higiene da árvore de desenvolvimento (`D:/Projetos/granite-lab/`):** antes de editar, confira `git status` / delta atual da árvore de trabalho em `granite-core` e `app`. Registre explicitamente se há resíduo de rodadas anteriores (ex.: CPU-2F/CTC) e garanta que o build candidato de P1 **não mistura** outros deltas experimentais com o controle H1 política A. Nunca edite snapshots selados em `build/E6-R23-resultados-20261121/`.
2. **Seam puro `GraniteTailFirstPlan` (Kotlin JVM, sem Android):**
   - `fun plano(chunks: List<Chunk>, bucketPrevisto: (Chunk) -> Int, habilitado: Boolean): Plano` e `data class Plano(val caudaAntecipada: Int?)`.
   - Regra estrita: retorna o índice do último trecho com `frames > 0` **somente** se `habilitado == true`, houver `>= 2` trechos com `frames > 0`, o bucket previsto desse último trecho for **estritamente menor** que o do primeiro trecho com `frames > 0`, e **nenhum outro trecho** usar o bucket da cauda. Em qualquer outro caso, retorna `Plano(null)` (no-op idêntico ao H1).
   - Previsão de bucket pela mesma fórmula do frontend (`frames = floor(inputSize / (2 * 160))` + `GraniteNarBuckets.escolhe(frames, instalados)`). Em execução, **assertar** `bucketCalculado == bucketPrevisto`: divergência lança exceção explícita em modo estrito (nunca reordenação silenciosa).
3. **Divisão limpa em `GraniteNarEngine.kt` (localizar por símbolo):**
   - Extrair `prepararEntradaEditor(...) -> EntradaEditor` (bucket, `GraniteEditorSwap.fechaAntesDoEncoder`, `garantirBucket`/`encoderPara`/`projectorPara`, `enc.run`, CTC do encoder + emissão em `spansSessao`, ponte, `proj.run`, montagem de `inputs_embeds`/`position_ids`) e `executarEditor(entrada: EntradaEditor, ...) -> String` (abertura tardia `llmPara`, `createTensor`, `llm.run`, getter, colapso, `close`, decode).
   - **Regra obrigatória de memória:** `EntradaEditor` só pode conter arrays Kotlin próprios (`embeds: FloatArray` já escalado por `/12`, `positions: LongArray`, metadados escalares). Proibido reter `OnnxTensor`, `OrtSession.Result`, `FloatBuffer` nativo ou qualquer view do ORT.
   - **Armadilha conferida na auditoria:** `prepararEntradaEditor` **não pode** disparar abertura ansiosa do editor (`llmEager`), inclusive no WAV frio quando `debugEditorTardio == false` e `fechaEditorNaTroca == false`. A abertura do editor ocorre somente em `executarEditor` (`llmPara`).
   - Em `transcribeFileInner`: quando `plano.caudaAntecipada != null`, rodar frontend + `prepararEntradaEditor` do trecho da cauda com `onProgress = {}` (sem avançar `lastProgress` fora de ordem); no laço `0..N-1`, executar `executarEditor(antecipada)` na vez da cauda e manter `texts`, `spansPorTrecho[idx]`, `ladosCtc`, `onChunk` e `chunk_end` estritamente em ordem de índice. Auditar e registrar se existe qualquer outro estado compartilhado entre trechos.
   - Sem plano (`caudaAntecipada == null`), o fluxo deve ser funcionalmente idêntico ao controle H1.
4. **Opt-in no Lab e contrato do recibo:**
   - Expor `tail_first_acoustic` (default `false`) na rota/plano do Lab; nunca alterar `GraniteEncoderTuning.kt`.
   - Gravar no recibo/log: `tail_first_acoustic`, `ordem_execucao` (ex.: `"a6,0,1,2,3,4,5,e6"`), `editor_opens_por_wav` e `bucket_previsto_vs_calculado`.
   - Relógios monotônicos disjuntos (referência R58) e `cancelaSePedido` preservados em todas as fronteiras (acústica antecipada, troca de bucket, trecho 0, editor da cauda); cancelamento durante a acústica antecipada não emite `onChunk` nem `chunk_end` e limpa sessões no `finally`.
5. **Suíte JVM obrigatória (`GraniteTailFirstPlanTest` + teste de traço com dublês):**
   - Cobrir: `6×T400 + T200` → `caudaAntecipada = 6`; 1 trecho (áudio ≤8 s) → `null`; todos `T400` → `null`; `T200` no meio → `null`; trecho com `frames = 0` no fim → aplica ao último com `frames > 0`; `habilitado = false` → `null`; divergência `bucketPrevisto != bucketCalculado` → falha explícita.
   - Traço com dublês (`encoderPara`/`projectorPara`/`llmPara`/`run`/`close`) em `runs = 2` (frio + quente): (a) `tail_first_acoustic = false` reproduz traço idêntico ao H1 (2 `open llm` no 2º WAV); (b) `tail_first_acoustic = true` produz **exatamente 1 `open llm` por WAV** (frio e quente), **2 `open encoder` por WAV**, **zero `open encoder` enquanto `llm` está aberto**, `onChunk` em ordem `0..6` e progresso monotônico; (c) cancelamento em cada fronteira sem callback tardio; (d) áudio de 1 trecho com traço idêntico (no-op).
   - Incluir testes negativos de falso verde no leitor/contrato do recibo (ex.: `editor_opens_por_wav` ausente, ordem divergente, `VmHWM` negativo).
6. **Build local verificável (sem ADB):**
   - Rodar os testes unitários JVM (`granite-core` e `app`) e compilar o APK candidato do Lab em `D:/Projetos/granite-lab/build/E7-R67-resultados-20261126/`.
   - Registrar comando real, exit code real, tamanho em bytes e SHA-256 do APK candidato. **Não instalar, não chamar `adb`, não tocar no OnePlus 15.**

## Entregáveis e selos

- Relatório obrigatório: `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R67-RELATORIO.md` (incluir tabela de decisão, diff conceitual das assinaturas, traço esperado A vs P1, auditoria de estados entre trechos, resultados reais de testes e SHA-256 do APK candidato).
- Evidências: `D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R67/` (contrato do recibo P1, saída dos testes JVM, traço A×P1, `E7-R67-report.json`, validação com `Draft202012Validator` + `FormatChecker` incluindo caso negativo, log/exit code reais e manifesto `E7-R67-SHA256.txt` com JSON na 1ª linha e Markdown coberto).
- Brutos e APK: `D:/Projetos/granite-lab/build/E7-R67-resultados-20261126/`.
- **Compilado ≠ testado com dublês ≠ medido no Android.** Não declarar ganho de tempo ou memória a partir de testes JVM. Qualquer campo futuro exige aprovação explícita do SHA-256 deste APK e janela exclusiva.
