# E7 R79 — bugfix `release()` + `M_PURGE`, protótipo P4 (pipeline HTP ‖ CPU opt-in) + diagnóstico P7 no PC

**27/11/2026 · F10 · tentativa `E7-R79-20261127` · só PC, zero ADB, sem instalação, sem execução no aparelho. UTF-8 estrito.**
Base: [parecer R78](../pareceres/PARECER-E7-R78-20261127.md) (consolidação `P1+acc4`),
[parecer R76](../pareceres/PARECER-E7-R76-20261127.md) (bug `release()` sem `M_PURGE`),
[plano E7 §4.1](../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L56-L67).
Preservados intactos: snapshots selados (`E6-R23`, `E7-R68`..`E7-R78`), controle
`e6r23/12`, F01, Whisper e SIG de produção.

> **Resultado:** `release()` agora purga (`M_PURGE`) estritamente após fechar as
> 3 sessões + arena, com telemetria; protótipo P4 implementado opt-in
> (`pipeline_t400=false` idêntico ao P1) com 20 testes JVM verdes; APK candidato
> compilado e auditado; P7 decomposto e **encerrado no papel**. **Nenhuma
> variante promovida; E8/E9 fora.** Compilado ≠ testado com dublês ≠ medido no
> Android — nenhum ganho de tempo, memória ou paridade ARM64 é declarado.

## 1. Tabela de decisão

| Item | Portão | Resultado |
|---|---|---|
| `release()+M_PURGE` (bug R76) | purga após `closeSessions()` + arena, mesmo com falha; `CAPTURE release_heap`; nunca engolir erro com lib carregada | **PASSA** (2 testes JVM ordem/falha) |
| P4 seam `GraniteT400PipelinePlan` | elegibilidade estrita (6×T400+T200, no-ops, troca de bucket, frames=0) | **PASSA** (7 testes) |
| P4 traço/concorrência/cancelamento | overlap real, zero open/close na acústica, ordem 0..6, `false`≡P1, 3 fronteiras, falsos verdes | **PASSA** (13 testes dublados) |
| JVM granite-core | 267 testes | **266 PASSAM**; 1 falha pré-existente E2R13 H0 (fixtures ausentes, idêntica na R68) |
| JVM app | 14 testes | **14 PASSAM** |
| Build `assembleDebug` | zero ADB | **SUCCESSFUL** (56 tasks) |
| APK candidato | `E7-R79-candidato.apk` 11.238.923 bytes, SHA-256 `06442490198434d0ad4b6268d41743ca637e50e2da4693d1843f20674cf01cd1` | **SELADO, sem instalar** |
| Auditoria 3 `.so` | presença + pins | **2/3 pins conferem; 1 divergência documentada** (ver §4) |
| P7 offline | decompor ~4,5 s/WAV das duas aberturas | **ENCERRA no papel** (importação QNN; sem redundância) |

## 2. Diff limpo vs `E7-R68` (prova de um-delta-por-rodada)

Inventário completo em [E7-R79-DIFF.txt](../evidencias/E7-R79/E7-R79-DIFF.txt)
(exclui `build/`, `.gradle/`, `.kotlin/`, `.git/`, `.cxx/`):

- **Adicionados (3):** `GraniteT400PipelinePlan.kt` (seam puro),
  `GraniteT400PipelinePlanTest.kt`, `GraniteT400PipelineTraceTest.kt`.
- **Modificados (2):** `GraniteNarEngine.kt` (flags `debugPipelineT400` /
  `debugPipelineProjectorIntraOp`, hooks `purgeHookRelease` /
  `observadorRelease` / `falharFechamentoEm`, `release()` com `M_PURGE`,
  `projectorPara` com `intra_op` 1–2 só no pipeline, guardas anti-abertura na
  thread `granite-p4-acoustic`, laço pipeline capacidade 1 com desligamento
  determinístico, `EntradaEditor.ctcSpans` sem mapa compartilhado);
  `GraniteE6R1Bench.kt` (chaves `pipeline_t400` /
  `pipeline_projector_intra_op`, recibo `pipeline_*` + `release_heap`,
  `Track`/`registrarLog` sincronizados).
- **Intactos:** `GraniteEncoderTuning.kt` (proibido tocá-lo),
  `app/build.gradle` (`externalNativeBuild` preservado), sem resíduos
  CPU-2F/R62. `pipeline_t400=false` é funcionalmente idêntico à base P1.

## 3. Provas JVM de `release()+M_PURGE` e P4

Logs: [E7-R79-JVM-CORE.txt](../evidencias/E7-R79/E7-R79-JVM-CORE.txt) (267 testes),
[E7-R79-JVM-APP.txt](../evidencias/E7-R79/E7-R79-JVM-APP.txt) (14 testes);
XMLs em `evidencias/E7-R79/jvm-*-xml/`.

- `release()` emite `memMarker` antes/depois (quando `logSink != null`) e
  `CAPTURE {"stage":"release_heap","applied":<bool|null>,"ms":<double>}`; via
  hook injetável nos testes, real `purgeUnusedNativePages()` no Android.
  Ordem provada `close:encoder → close:projector → close:llm → editorArena →
  purge`, inclusive com `falharFechamentoEm={"projector"}`.
- P4: `devePrefetch` só com pipeline ligado, próximo com `frames>0`, não-cauda
  e `bucketPrevisto==bucketAtual`; troca de bucket drena para sequencial —
  nunca na secundária. Dublês com latências (enc 80 + proj 40 ‖ llm 100 ms):
  5/5 pré-buscados sobrepostos, zero `open`/`close` na acústica, zero `close`
  concorrente, `onChunk` 0..6 monotônico, `pipeline=false` ≡ P1, cancelamento
  nas 3 fronteiras com `awaitTermination` antes do `close`, e 4 negativos de
  falso verde (`overlap=0`, `release_heap` ausente, `VmHWM` negativo).

## 4. Auditoria física das 3 `.so` (script real + log + exit code)

[E7-R79-AUDITORIA-SO.txt](../evidencias/E7-R79/E7-R79-AUDITORIA-SO.txt)
(`exit_code=1`, honesto — ver abaixo):

- `lib/arm64-v8a/libgranite_lab_heap.so` presente (5.272 B,
  `6da6e169…80700`).
- `lib/arm64-v8a/libonnxruntime.so` presente (23.990.744 B) com pin
  `f1caf544…7a32c` — **confere**.
- `lib/arm64-v8a/libonnxruntime4j_jni.so` presente (111.504 B) com SHA
  `2483a05b…ef59` vs pin do prompt `…ff59` (1 nibble) — **diverge do prompt,
  mas é byte a byte idêntico ao APK R68 selado** (mesmo tamanho e SHA).
  Conclusão: provável erro de transcrição no prompt, não regressão do build.
  **Nenhuma promoção sem decisão explícita.**

## 5. Diagnóstico P7 (offline, somente leitura)

Relatório: [E7-R79-P7-DIAGNOSTICO.md](../evidencias/E7-R79/E7-R79-P7-DIAGNOSTICO.md)
+ [E7-R79-p7-diagnostico.json](../evidencias/E7-R79/E7-R79-p7-diagnostico.json).

- Duas aberturas do encoder por WAV: frio 2.382–4.015 ms, quente 3.439–4.518 ms
  (R43/R69/R74; ex. R69 p1-a frio T400 2020 + T200 1684 = 3.704 ms).
- Por abertura: validação de hash **0 ms** (`sha256File` fora do caminho quente),
  preparação/I-O **≤ ~25 ms** (limitada pelo open do projector CPU, 12–28 ms),
  `OrtEnvironment.createSession` (importação QNN) **~2 s** — quente às vezes mais
  lento que frio, típico de importação de contexto.
- **Sem redundância mensurável; P7 encerra no papel.** Sem remover verificação
  de integridade; T400 forçado e 2 encoders residentes seguem vedados.

## 6. Lembrete honesto da aritmética de §4.2

Partindo da política A no 2º WAV (~41,4 s), mesmo empilhando P1 (−5,6–5,9 s),
P3 (0 a −5 s), P2 (0 a −4,5 s) e P4 (abaixo do teto teórico de −6 s), o total
otimista fica na casa de **~20 s**, ainda longe da meta de **≤10 s**. Os ganhos
não se somam linearmente; atingir ≤10 s exige múltiplo no cálculo do editor
(P2 INT8 eficiente e/ou P8) somado a cortes no lado acústico. **Nenhum relatório
declara vitória por soma de componentes.**

## 7. Custódia e próximos passos

- Brutos + APK: `D:/Projetos/granite-lab/build/E7-R79-resultados-20261127/`
  (`E7-R79-candidato.apk`, `E7-R79-JVM-*.txt`, `E7-R79-BUILD-LOG.txt`,
  `E7-R79-AUDITORIA-SO-LOG.txt`, `auditar_so.py`, `lab-isolado/`).
- Evidências: `docs/especialista/granite/evidencias/E7-R79/` (**41/41** hashes
  conferem, `E7-R79-report.json` na 1ª linha do manifesto; validação
  `Draft202012Validator + FormatChecker` 0 erros + negativo
  `bloqueada_para_campo` rejeitado).
- Snapshots selados, controle `e6r23/12`, F01, Whisper e SIG preservados;
  OnePlus 15 intocado (zero ADB).
- Próximo passo (requer aprovação explícita do SHA-256
  `06442490…01cd1` + janela exclusiva): R80 de campo no OnePlus 15; E8/E9 fora.
