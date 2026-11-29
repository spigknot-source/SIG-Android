# Granite E7 R67 — protótipo P1 (cauda T200 primeiro) no PC + testes JVM + APK candidato

**26/11/2026 · F10 · tentativa `E7-R67-20261126` · status: concluída para revisão
(só PC, zero ADB, sem instalação, sem execução no aparelho, sem pedido de janela).**
Ordem: [PROMPT-GRANITE-E7-R67-20261126.md](../prompts/PROMPT-GRANITE-E7-R67-20261126.md) ·
Base: [plano E7 estendido §4](../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L52-L76) e
[análise independente §3 e §10](../PROMPT-DESENVOLVIMENTO-EDITOR-GRANITE-20261126.txt).
Preservados pacotes selados R43–R66, controle `e6r23/12` (`f4bc3435…`), F01, Whisper e SIG de produção.
`GraniteEncoderTuning.kt` não alterado. Nenhum snapshot selado editado.

## 0. Tabela de decisão

| Pergunta da rodada | Resposta | Base |
|---|---|---|
| Árvore do Lab higienizada, sem misturar deltas com H1? | **sim** — `D:/Projetos/granite-lab` sem `.git`; `build/` preservado; R43–R66 e `E6-R23-resultados-20261121/` só leitura; P1 é delta exclusivo opt-in | [logs](E7-R67-LOGS.txt) |
| Seam puro `GraniteTailFirstPlan` implementado (JVM, sem Android)? | **sim** — `plano(chunks, bucketPrevisto, habilitado) → Plano(caudaAntecipada?)`, regra estrita | `granite-core/.../GraniteTailFirstPlan.kt`, [testes](E7-R67-TESTES-JVM.txt) |
| Divisão limpa `prepararEntradaEditor`/`executarEditor` sem `llmEager` na antecipação? | **sim** — `EntradaEditor` só Kotlin puro; abertura só em `executar` (`llmPara`); H1 via `transcribeFeaturesH1` intacto | [traço](E7-R67-TRACO-A-VS-P1.md) |
| Opt-in `tail_first_acoustic` (default `false`) + recibo/log? | **sim** — `route.tail_first_acoustic` estrita; `tail_first_acoustic`, `ordem_execucao`, `editor_opens_por_wav`, `bucket_previsto_vs_calculado` por fase | [contrato](E7-R67-CONTRATO-RECIBO-P1.md) |
| Suíte JVM obrigatória verde (traço + cancelamento + falsos verdes)? | **sim** — 282 testes, 0 falhas; P1 22/22 (11 plano + 11 traço, 4 negativos) | [testes](E7-R67-TESTES-JVM.txt) |
| Build local verificável (sem ADB), APK selado por SHA-256? | **sim** — `:app:assembleDebug` exit 0; `E7-R67-candidato.apk` 11.499.344 B, SHA `5b64c12f…29065b`; sem `adb`, sem instalação, sem OnePlus | [logs](E7-R67-LOGS.txt) |
| Ganho de tempo/memória declarado? | **não** — compilado ≠ testado com dublês ≠ medido no Android; campo exige aprovação do SHA exato + janela exclusiva | §4 |

## 1. Diff conceitual das assinaturas

```kotlin
// Novo (granite-core, puro, sem Android)
object GraniteTailFirstPlan {
  fun framesDe(inputSize: Long): Int // floor(inputSize / 320)
  fun plano(
    chunks: List<GraniteNarLongAudio.Chunk>,
    bucketPrevisto: (GraniteNarLongAudio.Chunk) -> Int,
    habilitado: Boolean,
  ): Plano
  data class Plano(val caudaAntecipada: Int?)
}

// Novo (GraniteNarEngine, privado)
data class EntradaEditor(
  val chunkIndex: Int, val bucket: Int, val frames: Int,
  val S: Int, val validAudio: Int, val textStart: Int,
  val embeds: FloatArray, // S*2048, já /12
  val positions: LongArray, // 0..S-1
)
private fun prepararEntradaEditor(
  features: GraniteFeatures, dir: File, chunkIndex: Int, runStartAt: Long,
  spansSessao: GraniteCtcSpanCollector.Sessao?, bucketPrevisto: Int?,
  onProgress: (Int) -> Unit, onLog: (String) -> Unit,
): EntradaEditor
private fun executarEditor(
  entrada: EntradaEditor, pieces: List<String>, dir: File, runStartAt: Long,
  onProgress: (Int) -> Unit, onLog: (String) -> Unit,
): String
private fun transcribeFeatures(...): String // wrapper → transcribeFeaturesH1 (original intacto)
private fun transcribeFeaturesH1(...): String // corpo original R23, byte a byte (H1)

// Alterado (transcribeFileInner): plano + antecipada (onProgress={}) + laço em ordem
// Alterado (GraniteNarEngine): + @Volatile debugTailFirstAcoustic = false
// Alterado (GraniteE6R1Bench): + CHAVE_CAuda_T200_PRIMEIRO, aplicarRota estrita,
//   recibo topo `tail_first_acoustic_requested`, fase `tail_first_acoustic`,
//   `ordem_execucao`, `editor_opens_por_wav` (conta `session/open llm editor`),
//   `bucket_previsto_vs_calculado{todos_ok}` + helpers `primeiraCaptura`/`contarOpensEditor`
```

Regra `plano`: só `habilitado`, `>= 2` trechos `frames>0`, último `bucket <` primeiro,
nenhum outro usa bucket da cauda ⇒ índice do último `frames>0`; senão `null`.
`bucketPrevisto` = `floor(inputSize/320)` + `GraniteNarBuckets.escolhe`; divergência
`calculado != previsto` ⇒ `IllegalStateException` (nunca reordenação silenciosa).
`preparar` nunca abre editor (sem `llmEager` em nenhum config, inclusive
`tardio=false` + `sem troca`); `executar` abre só via `llmPara` (tardio).
H1-A já é tardio (`editor_late_open=true`), então H1 sem plano é funcionalmente
idêntico (e o corpo H1 foi preservado intacto em `transcribeFeaturesH1`).
P1 + `e7r62*`/`rota E2R13`/`keep_t400` ⇒ exceção explícita (fora do escopo H1-A).

## 2. Traço esperado A vs P1 (recorte 40 s, 6×T400 + T200)

Detalhe completo em [traço A×P1](E7-R67-TRACO-A-VS-P1.md). Resumo:

| | A (H1, `false`) | P1 (`true`) |
|---|---|---|
| Plano | `cauda = -1` | `cauda = 6` |
| Ordem | `0,1,2,3,4,5,6` (acústica+editor por trecho) | `a6,0,1,2,3,4,5,e6` (acústica 6 antes, editor 6 na vez) |
| `editor_opens`/WAV (frio e quente) | 2 (T400 + T200) | **1** |
| `encoder_opens`/WAV | 2 | 2 |
| `open encoder` com `llm` aberto | 0 (H1-A já separa; B1 reprovada por violar) | **0** (toda abertura com editor fechado) |
| `onChunk` | `0..6` | `0..6` (antecipação sem callback) |
| Progresso | monotônico | monotônico (`preparar` tail com `{}`) |
| 1 trecho (≤8 s) | 1 open, traço base | no-op idêntico (plano `null`) |
| Cancelamento | `encoder_run`/`editor` sem vazar | + `acustica_antecipada/troca/trecho_0/editor_da_cauda` sem callback tardio; `finally` fecha; antecipada é GC |

## 3. Auditoria de estados entre trechos

Além de `texts`, `ladosCtc`, `spansPorTrecho[idx]`, `lastProgress`, `onChunk`
(listados no prompt, todos em ordem de índice em P1): `encoderSession/Bucket`,
`projectorSession/Bucket`, `llmSession/Variante/Seq`, `sessDir/Backend/RequireFull`,
`frontend/vocab/embed`, `coletorSpansCtc/sessaoCtc` (emissão por índice),
flags `GraniteEncoderTuning.*` + `debug*`, `e7r62*`, `debugEditorRoute`,
relógios `elapsedRealtime` disjuntos (R58) e `cancelaSePedido("encoder_run"/"editor")`.
Nenhum outro estado cruza trechos: `EntradaEditor` só `FloatArray`/`LongArray` +
escalares; `OnnxTensor`/`Result`/`FloatBuffer` nativo fecham na fronteira
(`cancelaSePedido` limpa). `preparar` da cauda não avança `lastProgress`.

## 4. Resultados reais (PC, zero ADB)

- `GraniteTailFirstPlanTest`: 11 testes, 0 falhas — `6×T400+T200→6`; 1 trecho→`null`;
  todos `T400`→`null`; `T200` no meio→`null`; `frames=0` no fim→último `frames>0`;
  `habilitado=false`→`null`; outro trecho com bucket da cauda→`null`;
  `framesDe` = frontend; divergência prevista≠calculada nunca reordena.
- `GraniteTailFirstTraceTest`: 11 testes, 0 falhas — (a) H1 `2 open llm` no 2º WAV;
  (b) P1 `1 open llm`/WAV, `2 open enc`/WAV, zero `open enc` com `llm` vivo,
  `onChunk 0..6`, progresso monotônico; (c) cancelamento em 6 fronteiras sem
  callback tardio; (d) 1 trecho idêntico; + 4 negativos de falso verde
  (`editor_opens` ausente, ordem divergente, `VmHWM -1`, `VmHWM` acima do teto).
- Full `granite-core:testDebugUnitTest`: **282 testes, 0 falhas/erros**.
  `app:testDebugUnitTest`: BUILD SUCCESSFUL (sem testes no app).
- Comandos e exit codes reais em [logs](E7-R67-LOGS.txt); saída consolidada em
  [testes JVM](E7-R67-TESTES-JVM.txt).
- APK candidato: `D:/Projetos/granite-lab/build/E7-R67-resultados-20261126/E7-R67-candidato.apk`
  — comando `:app:assembleDebug` exit 0, **11.499.344 bytes**,
  **SHA-256 `5b64c12f28e641824af4793604f1a8b84da9cf34e25575fc0e23c67f3e29065b`**.
  Sem `adb`, sem instalação, sem execução, sem janela.

## 5. Custódia e limites

- **Compilado ≠ testado com dublês ≠ medido no Android.** Nenhum ganho de tempo
  ou memória declarado a partir de JVM. P1 no aparelho exige aprovação explícita
  deste SHA-256 e janela exclusiva no OnePlus 15; `VmHWM ≤ 2.935.808 KiB` (triagem),
  teto `3.145.728 KiB`; paridade exata texto/CTC; `editor_opens=1`/WAV;
  primeiro texto do 40 s reportado como trade-off (+2,5–3,5 s) para decisão.
- Vedados mantidos: JIT HTP, prefixos 4/8 blocos, residência B1, 2 encoders,
  T400 forçado, KV-cache, mistura de trechos, `PRESERVE`/chunks, W4/W2,
  Vulkan/MNN, EXTENDED/ALL/8T resgate, fallback silencioso, E8/E9.
- Próximo passo após revisão: aprovação do APK exato + piloto A×P1 espelhado
  AB/BA ×2 (P2 micro-kernels + P3 prepack + P8(a) em trilhas PC independentes).

## 6. Evidências

[Contrato recibo P1](E7-R67-CONTRATO-RECIBO-P1.md) ·
[Traço A×P1](E7-R67-TRACO-A-VS-P1.md) ·
[Testes JVM](E7-R67-TESTES-JVM.txt) ·
[Logs/exit codes](E7-R67-LOGS.txt) ·
[JSON relatório](E7-R67-report.json) ·
[Validação](E7-R67-report-validation.txt) ·
[Log do validador](E7-R67-schema-check.log) ·
[Manifesto](E7-R67-SHA256.txt) ·
Brutos e APK: `D:/Projetos/granite-lab/build/E7-R67-resultados-20261126/`
