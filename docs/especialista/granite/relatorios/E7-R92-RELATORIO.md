# E7 R92 — corrigir ativação de P4 sem cauda T200 (`caudaAntecipada == null`) no PC

**28/11/2026 · F10 · tentativa `E7-R92-20261128` · exclusivamente PC, zero ADB, sem instalação, sem execução no aparelho. UTF-8 estrito.**
Base: [parecer R91](../pareceres/PARECER-E7-R91-20261128.md), [ordem R92](../prompts/PROMPT-GRANITE-E7-R92-20261128.md), [plano E7 §4.1](../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L63).
Preservados intactos: árvore isolada R90 (`D:/Projetos/granite-lab/build/E7-R90-resultados-20261128/lab-isolado/`, copiada em leitura — 103 arquivos byte a byte idênticos fora `build/`, `.gradle/`, `.kotlin/`), diretórios R84–R91, SIG de produção, `GraniteEncoderTuning.kt`, `GranitePipelineTermination.kt`, `GraniteTailFirstPlan.kt`, `GraniteT400PipelinePlan.kt`, `GraniteE6R1Bench.kt`, testes R67–R90, pesos/janelas/buckets/`PRESERVE`, QNN, `.so` ORT/JNI, contrato do **portão A** homologado na R88, admissão B (`portao_b_explicito`), catálogo fechado `NOOP_LEGITIMO_ESTRUTURAL`, `awaitFutureComPrazo` e a contagem pura `acCountPassagem`.
**Nenhum `adb` (nem `adb devices`), nenhuma instalação, trava, aparelho, OnePlus 15 ou Whisper.**

> **Resultado:** a única condição de ativação que derrubou a célula 01 da R91 está corrigida no caminho que o motor realmente executa, com o MESMO decisor em produção e testes (sem laço paralelo sintético):
> (1) `pipelineAtivo` deixou de exigir `caudaAntecipada != null` — ativa com `debugPipelineT400 == true` e **≥ 2 trechos não-cauda**, por `GraniteT400PipelineGate.deveAtivarPipelineT400(...)`, com `naoCaudaParaP4(...)` calculando os trechos do laço principal (sem cauda, **todos**);
> (2) a etapa final de cauda virou **opcional** (`caudaIdxPipe: Int?` + `if (caudaIdxPipe != null)`, sem `!!`), e o `pipeline_resumo` passou a ser emitido sempre no caminho ativo, agora com `pipeline_cauda` e `pipeline_nao_cauda_chunks`;
> (3) áudio curto (`< 2` trechos não-cauda) ganhou no-op **estrutural explícito** (`pipeline_drain` + `pipeline_resumo pipeline_t400:false`, motivo `trechos_insuficientes_p4` do catálogo fechado), distinguindo áudio curto de falha de ativação — e `p1ElegivelParaP4(...)` impede que a ausência de cauda vire `p1_inelegivel`;
> RED **8/8 na base R90 intacta** e GREEN **8/8 no caminho real**; APK candidato `E7-R92-candidato.apk` compilado e auditado (ORT/JNI byte a byte vs pins R85; heap só build-id vs R90); pacote seco B reemitido e validado (RC 0, negativa 14/14), sem disparar.
> **Nenhuma variante promovida. Nenhuma restauração executada. Portão B continua bloqueado para campo.**
> Compilado ≠ testado com dublês ≠ medido no Android.

## A. Tabela de decisão

| Item | Portão | Resultado |
|---|---|---|
| Ativação do P4 | `deveAtivarPipelineT400(debugPipelineT400, naoCaudaCount)` = `debug && count >= 2`, **independente de cauda T200** | **PASSA** (5 trechos T400 com `cauda=null` ativa; 1 trecho não ativa; `pipeline_t400=false` nunca ativa) |
| Trechos do laço principal | `naoCaudaParaP4(indicesOrdenados, caudaAntecipada)`: sem cauda ⇒ todos; com cauda ⇒ todos menos a cauda | **PASSA** (`de_de_1512`: 5; `de_de_1520`: 4 + cauda; partição sem perda nem duplicação em 4 casos) |
| Cauda opcional | bloco de cauda só com `caudaIdxPipe != null`; zero `!!` estrutural | **PASSA** (sem cauda não executa etapa e não há NPE; com cauda mantém comportamento P1+P4) |
| No-op estrutural | `< 2` trechos não-cauda ⇒ `pipeline_drain motivo=trechos_insuficientes_p4` + `pipeline_resumo pipeline_t400:false` | **PASSA** (`classificarPassagemP4` devolve o motivo; `decideP4Passagem` = `NoOpLegitimo`, nunca `Falha`) |
| P1 compatível | `p1ElegivelParaP4(cauda, count)` = `cauda != null \|\| count >= 2` | **PASSA** (sem cauda o prefetch não é drenado como `p1_inelegivel`; demais válvulas do gate seguem valendo: `htp_nao_estrito`, `sessoes_nao_abertas`, `troca_de_bucket`, `sem_proximo`) |
| JVM granite-core | 345 testes | **344 PASSAM**; 1 falha pré-existente H0 (fixtures, idêntica R68–R90) |
| JVM app | 72 testes | **72 PASSAM** (`app/src` sem nenhuma alteração nesta rodada) |
| RED contra a base R90 | 8 testes descartáveis | **8/8 FALHAM** (RC 1), sem tocar em produção |
| Build `assembleDebug` | zero ADB | **SUCCESSFUL** (RC 0) |
| APK candidato | `E7-R92-candidato.apk` 11296987 B, SHA-256 `ce0063d6fef19d35ccd8e3e4c719239babaaedf572e09d1062dc0a23180e5ee2` | **SELADO, sem instalar** |
| Auditoria 3 `.so` | presença + pins | **3/3 conferem** (RC 0; ORT/JNI byte a byte vs R85; heap 5272 B, 20 B só no build-id 736–755 vs R90) |
| Plano seco B | `e7r92-b01-portao-B.json` (`portao_b_explicito: true`, sem `portao_a_explicito`, `pipeline_t400=true`, `pipeline_projector_intra_op=1`, `exigir_purga_release=true`, WAVs 1512/1520, nonce seco) | **ADMITIDO seco** (rotas idênticas, 2 jobs `runs=1`; verificador RC 0; B bloqueado) |
| Verificador offline | fonte única `pins-R92.json`, rejeita `portao_a_explicito` no plano B, chaves duplicadas, pin divergente, grafias A/B da errata R83, campo bloqueado | **PASSA** (RC 0, 0 erros, 0 avisos, `campo_habilitado=False`; negativa **14/14**) |
| Custódia física | SHA-256 completo + bytes; errata acc0 R83 | **PASSA** (9 artefatos; truncado/mesmo-prefixo RC≠0; grafias A/B rejeitadas por valor/comprimento) |
| Escopo do diff | só motor, gate e teste R92 | **PASSA** (`app/src` 0 alterações; `EncoderTuning`/`Termination`/`TailFirst`/`T400Plan`/bench com 0 byte alterado) |

## B. Base, isolamento e pins

- `lab-isolado` copiado de `E7-R90` para `E7-R92` sem reciclar saídas/caches (`build/`, `.gradle/`, `.kotlin/`, `.cxx/` excluídos; `local.properties` com `sdk.dir` preservado); conferência de cópia por SHA-256 arquivo a arquivo: **103/103 idênticos**, nenhuma divergência fora das pastas de build. A origem R90 não sofreu escrita (mtime do relatório R90 intacto).
- Inventário fonte em [E7-R92-DIFF.txt](../evidencias/E7-R92/E7-R92-DIFF.txt) (`app/src` + `granite-core/src`):
  **+1 teste GREEN R92** (`GraniteE7R92PipelineTest.kt`);
  M `GraniteNarEngine.kt` (`C9CCEB71` → `1C9ED96C`), M `GraniteT400PipelineGate.kt` (`D56A0EDA` → `C5FC456D`);
  RED descartável `GraniteE7R92RedTest.kt` removido após a evidência (XML preservado em `red-green/` e em `evidencias/E7-R92/`).
- Pins R92 (fonte única `host/pins-R92.json`, 64 hex completos, conferidos fisicamente):
  `libonnxruntime.so` `f1caf544…7a32c` ✓; `libonnxruntime4j_jni.so` `2483a05b…0c6e` ✓;
  `libgranite_lab_heap.so` 5272 B `2b41c2ce…424025` (20 B só em 736–755, build-id, vs R90 `da08e5df…ac42fc`);
  WAVs `de_de_1512.wav` 896684 B `b62e125c…468de4` ✓; `de_de_1520.wav` 875564 B `6cfefe38…51de64` ✓;
  grafo `acc4` 2227877 B `68669a57…085c68` ✓; `.data` `9e7102e306fc91026ffd180c13e2a0bc027cfec1870a6cfb00c0dc1427090ce2` (1657409536 B);
  controle `f4bc3435…391f4` (11195563 B); acc0 `6bbefb7b…9ec60` (2221414 B);
  candidato R92 11296987 B `ce0063d6…0e5ee2`.

## C. O que mudou no motor (`GraniteNarEngine.kt`)

Antes (R90:2736) — a ativação dependia da cauda, e `de_de_1512` (5 trechos, todos T400) caía no braço sequencial sem um único prefetch:

```kotlin
val pipelineAtivo = debugPipelineT400 && planoP1.caudaAntecipada != null
```

Depois (R92) — plano calculado antes da decisão e ativação pela função pura:

```kotlin
val ordenadosPipe = timeline.chunks.sortedBy { it.index }
val porIndicePipe = ordenadosPipe.associateBy { it.index }
val caudaIdxPipe: Int? = planoP1.caudaAntecipada
val naoCaudaPipe = GraniteT400PipelineGate
    .naoCaudaParaP4(ordenadosPipe.map { it.index }, caudaIdxPipe)
    .mapNotNull { porIndicePipe[it] }
val pipelineAtivo = GraniteT400PipelineGate.deveAtivarPipelineT400(
    debugPipelineT400,
    naoCaudaPipe.size,
)
```

- O laço principal continua idêntico (primeiro trecho na principal, `submeterAcustica` na abertura do editor, `awaitFutureComPrazo` + overlap puro por chunk).
- O bloco final da cauda (`R90:3239–3284`) virou `if (caudaIdxPipe != null) { … }` — sem cauda ele simplesmente não roda; não existe mais `caudaAntecipada!!`.
- `pipeline_resumo` passou a ser emitido **sempre** no caminho ativo, com dois campos novos de auditoria: `"pipeline_cauda":${caudaIdxPipe ?: -1}` e `"pipeline_nao_cauda_chunks":${naoCaudaPipe.size}`. Assim a célula 01 da janela futura prova no recibo se P4 rodou com 5 trechos e sem cauda.
- O antigo aborto `"P4 pipeline sem trecho T400 (só cauda)"` virou `check(naoCaudaPipe.size >= 2)`: invariante defensiva da ativação, não caminho de áudio curto.
- Novo ramo `else if (debugPipelineT400)`: `pipeline_drain` com `motivo=trechos_insuficientes_p4` + `pipeline_nao_cauda_chunks` + `cauda`, seguido de `pipeline_resumo pipeline_t400:false` com o mesmo motivo. **Áudio curto ≠ falha de ativação**, e a bancada lê exatamente esses dois eventos.
- `submeterAcustica` passou a usar `p1Elegivel = GraniteT400PipelineGate.p1ElegivelParaP4(caudaIdxPipe, naoCaudaPipe.size)`; as demais válvulas (`requested`, `t400` atual/previsto, `htpEstrito`, `editorCpu`, `projetorCpu`, `sessoesAbertas`, `framesProximo`, `troca_de_bucket`) e a compatibilidade com `GraniteT400PipelinePlan.devePrefetch` ficaram **byte a byte iguais**.
- `pipeline_t400=false` continua caindo no braço sequencial P1/H1 sem qualquer alteração (critério do portão A).

## D. O que mudou no gate (`GraniteT400PipelineGate.kt`)

Três funções puras novas, consumidas pelo motor **e** pelos testes (nenhum predicado copiado):

| Função | Regra | Por que existe |
|---|---|---|
| `naoCaudaParaP4(indicesOrdenados, caudaAntecipada)` | sem cauda ⇒ todos os índices; com cauda ⇒ todos menos a cauda | um único cálculo dos trechos do laço principal, usado no `pipelineAtivo`, no `p1Elegivel` e no `pipeline_resumo` |
| `deveAtivarPipelineT400(debugPipelineT400, naoCaudaCount)` | `debug && count >= 2` | ativação desacoplada da cauda T200 (o defeito da R91), com mínimo explícito para áudio curto |
| `p1ElegivelParaP4(caudaAntecipada, naoCaudaCount)` | `cauda != null \|\| count >= 2` | sem cauda não há antecipação a conflitar: o prefetch não pode ser drenado como `p1_inelegivel`; com cauda o contrato R88–R91 é preservado |

`NOOP_LEGITIMO_ESTRUTURAL`, `classificarPassagemP4`, `decideP4Passagem`, `decidePrefetch`, `decideOverlapComChunk`, `sobreposicaoPuraMs` e `decideRelease` **não foram alterados** — `trechos_insuficientes_p4` já pertencia ao catálogo fechado da R90, e foi reutilizado sem expandir o catálogo.

## E. Provas JVM (mesmos objetos da produção)

- **RED (base R90 intacta)** — `GraniteE7R92RedTest.kt`, descartável, 8 testes, **8 falham** (RC 1), XML 36429 B preservado. Duas linhas de prova independentes: (i) a regra de R90:2736, reproduzida literalmente no teste, devolve `false` para `(debug=true, cauda=null)`; (ii) a base R90 não tem `deveAtivarPipelineT400`/`naoCaudaParaP4`/`p1ElegivelParaP4` (busca reflexiva — o teste compila nas duas bases e falha só por comportamento/ausência).
- **GREEN (caminho R92)** — `GraniteE7R92PipelineTest.kt`, 8 testes, **0 falhas**:
  - `cincoTrechosT400SemCauda_ativaP4ETodosNoLacoPrincipal` — caso `de_de_1512` (5 trechos, `cauda=-1`);
  - `cincoTrechosComCaudaT200_mantemNaoCaudaComQuatro` — caso `de_de_1520` (4 no laço + cauda fora);
  - `particaoDeTrechos_naoPerdeNemDuplica` — 4 partições (`null`, `0`, `2`, `4`) sobre 5 trechos;
  - `audioCurtoUmTrecho_naoAtivaComMotivoEstrutural` — `trechos_insuficientes_p4` ⇒ `NoOpLegitimo`, nunca `Falha`;
  - `fronteiraDoisTrechosSemCauda_ativa` — mínimo de 2 (e `0`/`1` não ativam);
  - `debugPipelineT400False_naoAtiva` — portão A intocado (`p4_nao_solicitado`);
  - `p1CompativelSemCauda_naoDrenaComoP1Inelegivel` — `PrefetchAsk` com 5 trechos sem cauda é `Elegivel`;
  - `p1InelegivelComCaudaAusenteAindaRespeitaSessoesEBucket` — `htp_nao_estrito`, `sessoes_nao_abertas`, `troca_de_bucket`, `sem_proximo` continuam valendo (nada de atalho).
- Suites completas: core **345** (344 passam; 1 falha pré-existente H0 `E2R13EditorBridgeTest`, fixtures `host/capturas-e5` ausentes, idêntica a R68/R79/R80/R81/R83/R84/R89/R90 — **nenhuma falha nova**); app **72/72** (RC 0), com R81/R83/R84/R89/R90 preservados. Suíte core **não** é marcada verde.

## F. Build, APK e auditoria física

- `:app:assembleDebug` RC 0 (`BUILD SUCCESSFUL`); `E7-R92-candidato.apk` **11296987 B** `ce0063d6fef19d35ccd8e3e4c719239babaaedf572e09d1062dc0a23180e5ee2`, selado em `D:/Projetos/granite-lab/build/E7-R92-resultados-20261128/`. **Não instalado.**
- Auditoria no ZIP do próprio APK ([E7-R92-AUDITORIA-SO.txt](../evidencias/E7-R92/E7-R92-AUDITORIA-SO.txt), script [auditar-so-r92.py](../evidencias/E7-R92/auditar-so-r92.py), RC 0):
  - `libonnxruntime.so` 23990744 B `f1caf544…7a32c` = **pin R85**;
  - `libonnxruntime4j_jni.so` 111504 B `2483a05b…0c6e` = **pin R85**;
  - `libgranite_lab_heap.so` 5272 B `2b41c2ce…424025`, **20 B divergentes em 736–755 (build-id)** vs R90 — nenhuma divergência de código.
- O heap é recompilado a cada build limpo do lab e o build-id muda; por isso o pin é só a comparação por faixa, exatamente como nas R89/R90.

## G. Custódia e pacote operacional B

- Plano seco B [e7r92-b01-portao-B.json](../evidencias/E7-R92/e7r92-b01-portao-B.json): `portao_b_explicito: true`, **sem** `portao_a_explicito`, 2 `job`s `runs=1` com rotas canonicamente idênticas (`canon(route)`), `pipeline_t400=true`, `pipeline_projector_intra_op=1`, `exigir_purga_release=true`, `strict`/`qnn`/`llm_cpu`/`projector_cpu`/`tail_first_acoustic` verdadeiros, `join_policy=PRESERVE`, `editor_cpu_intra_op=6`, `editor_cpu_arena=false`, WAVs 1512/1520 por SHA-256 completo e nonce seco `E7-R92-20261128-e7r92-b01-dry`.
- Verificador [verificar-plano-R92.py](../evidencias/E7-R92/verificar-plano-R92.py): **RC 0**, `erros=0`, `avisos=0`, `campo_habilitado=False`. Prova no offline: pins 64 hex; plano B rejeitando `portao_a_explicito`; brutos por SHA-256 completo + tamanho; `.so` ORT/JNI lidas de dentro do APK; runbook sem nenhuma linha de `adb` executável (`PC incapaz de disparar`); custódia declarada como **não comprovada** (trava presente nunca prova posse/exclusividade/liberação); restituição apenas documentada.
- Suíte negativa **14/14 PASS** ([e7r92-suite-negativa.log](../evidencias/E7-R92/e7r92-suite-negativa.log)): chave JSON duplicada, `portao_a_explicito` no plano B, `intra` fora de `{1,2}`, pin físico divergente (1 byte), pin truncado em 8, mesmo-prefixo-conteúdo-divergente, `campo_habilitado=False`, errata A com 63 hex, errata B com 64 hex, ambas divergentes do pin correto, A≠B, A/B estrangeiras ao conjunto R92, A/B ausentes do runbook.
- Runbook [runbook-portao-B-R92.ps1](../evidencias/E7-R92/runbook-portao-B-R92.ps1): pinos completos na fonte única, errata R83 A/B, trava exclusiva, `BATTERY_PLUGGED_AC` e limite de **36,0 °C**, restituição por SHA, e a expectativa de recibo da próxima janela (célula 01 com `pipeline_cauda=-1`/5 trechos/prefetch≥1; célula 02 com `pipeline_cauda=4` e `e4` no fim).
- Rastreio do defeito da R91 até o fechamento: `tail_first_plan cauda=-1 chunks=5` + `pipeline_plan pipeline_t400=true cauda=-1` → `pipelineAtivo=false` → zero `pipeline_prefetch` → `p4_gate_cold:noop_nao_estrutural:sem_prefetch`. Em R92 a primeira condição deixou de existir por código e por teste; **a prova em campo é a próxima ordem**.

## H. Manifesto e selo

- `E7-R92-report.json` (schema `sig-granite-phase-report/v3`) validado com `Draft202012Validator` + `FormatChecker`: **0 erros** no positivo; negativo `status=bloqueada_para_campo` **rejeitado com 1 erro**. Log em [E7-R92-schema-check.log](../evidencias/E7-R92/E7-R92-schema-check.log).
- `E7-R92-SHA256.txt`: **JSON na primeira linha** e **este Markdown incluído explicitamente** como `relatorios/E7-R92-RELATORIO.md` — a ressalva apontada pelo parecer R91 (manifesto da R91 omitiu a linha do seu relatório) está fechada nesta rodada.
- Nenhum arquivo da pasta `evidencias/E7-R92/` fica fora do manifesto (exceto o próprio manifesto, que não pode conter o seu hash); todos os hashes foram reconferidos depois da última regeneração.

## I. Limitações e decisão

- **Compilado ≠ testado com dublês ≠ medido no Android.** Nenhum ganho de tempo, memória ou paridade ARM64 é declarado a partir de JVM. A expectativa de recibo da célula 01 é **inferência de código**, não medição.
- A falha pré-existente `E2R13 H0` (fixtures ausentes) segue fora de escopo e **impede** marcar a suíte core como verde.
- Custódia: autorização da janela, posse/liberação da trava, exclusividade, AC efetiva e hashes pós-restauração seguem **não comprovados** nos registros locais; nenhuma restauração foi executada e nenhuma prova retrospectiva foi inventada.
- E8/E9 fora; P7 arquivada; **Portão B segue bloqueado para campo** até aprovação do SHA-256 do `E7-R92-candidato.apk`, revisão do parecer e nova autorização escrita com janela exclusiva no OnePlus 15.
- Nenhuma variante promovida; nenhum APK instalado; nenhum arquivo de R84–R91 reescrito.
