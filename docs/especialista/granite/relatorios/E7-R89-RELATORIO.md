# E7 R89 — fechar bloqueios de código do portão B (P4) no PC

**28/11/2026 · F10 · tentativa `E7-R89-20261128` · exclusivamente PC, zero ADB, sem instalação, sem execução no aparelho. UTF-8 estrito.**
Base: [parecer R88](../pareceres/PARECER-E7-R88-20261128.md), [parecer R80 § Portão B](../pareceres/PARECER-E7-R80-20261127.md#L16-L19),
[ordem R89](../prompts/PROMPT-GRANITE-E7-R89-20261128.md), [plano E7 §4.1](../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L63).
Preservados intactos: árvore isolada R84 (`D:/Projetos/granite-lab/build/E7-R84-resultados-20261127/lab-isolado/`), diretórios R84/R85/R86/R87/R88, SIG de produção, `GraniteEncoderTuning.kt`, pesos/janelas/buckets/`PRESERVE`, QNN, threads padrão, `.so` ORT/JNI, contrato do portão A. **Nenhum `adb` (nem `adb devices`), nenhuma instalação, trava, aparelho, OnePlus 15 ou Whisper.**
Portão A homologado na R88; esta rodada prepara no PC o candidato para o **portão B (P4 ativo: pipeline encoder HTP ‖ editor CPU sobre `P1+acc4`)**, sem alterar o contrato A. **Portão B continua bloqueado para campo.**

> **Resultado:** os quatro bloqueios P4 do parecer R80 foram fechados no caminho efetivamente chamado pelo motor e pela bancada, com o MESMO decisor em produção e testes (sem laço paralelo sintético):
> (1) `Future.get()` com prazo e fail-closed no `finally` (`awaitFutureComPrazo`, 30 s): timeout/falha alcança a barreira de 30 s, propaga cancelamento/interrupção e marca terminal sem fechar sessões com worker ativo;
> (2) telemetria pura nos runs nativos (`enc.run`/`proj.run` vs `llm.run`, sem CTC/cópias/envelope), chunk real publicado (não só bucket), gate por passagem cold/warm independentes (nunca somando);
> (3) contrato explícito de no-op curto (`pipeline_eligible=false` + `pipeline_noop_reason` explícito) distinguindo no-op legítimo de falha em áudio elegível, com cancelamento determinístico por fase (prefetch, editor+worker, cauda);
> (4) regressões no despacho real (RED 10/10 na base R84, GREEN 18+6 R89, 100 % R84 verdes).
> APK candidato `E7-R89-candidato.apk` compilado e auditado (ORT/JNI byte a byte vs pins-R85; heap só build-id vs R84). Plano seco B, pins-R89 e verificador validados secos, sem disparar; B bloqueado para campo.
> **Nenhuma variante promovida. Nenhuma restauração executada.**
> Compilado ≠ testado com dublês ≠ medido no Android.

## A. Tabela de decisão

| Item | Portão | Resultado |
|---|---|---|
| `Future.get()` com prazo + fail-closed | `awaitFutureComPrazo(30 s)` nas 2 esperas P4, barreira 30 s no `finally`, terminal sem fechar com worker vivo | **PASSA** (4 testes `awaitFutureComPrazo`: sucesso, timeout<2 s com cancel, causa original, cancel identificado) |
| Telemetria pura enc/proj vs llm | `enc.run`/`proj.run` puros por chunk real, sem CTC/cópias/envelope; `sobreposicaoPuraMs=(enc∩llm)+(proj∩llm)`; contraexemplo R80 0 vs envelope 30 | **PASSA** (puro 0, envelope 30; enc∩llm 50 ms; chunk trocado reprova; mapas puros por chunk) |
| Chunk real + gate por passagem | `decideOverlapComChunk` (llm=k anterior, ac=k atual) + `decideP4Passagem` cold/warm independentes, nunca somando | **PASSA** (frio passa + quente falha => overall falha; quente não herda verde) |
| No-op curto explícito | `pipeline_eligible=false` + `pipeline_noop_reason` não-blank = no-op legítimo (ok); `eligible=true` sem overlap = falha; `decideP4Passagem` mesmo decisor bancada/testes | **PASSA** (sem motivo falha; com motivo no-op; não-solicitado no-op; elegível sem overlap falha) |
| Cancelamento por fase | prefetch (gate Elegivel + worker cancelado), editor ativo com worker, cauda (cauda_antecipada no-op) via despacho real | **PASSA** (3 fases determinísticas com gate/barreira reais) |
| JVM granite-core | 324 testes | **323 PASSAM**; 1 falha pré-existente H0 (fixtures, idêntica R68/R79/R80/R81/R83/R84) |
| JVM app | 58 testes | **58 PASSAM** (6 R89 + 15 R84 + 15 R83 + 8 R81 + 7 E6R23Bridge + 3 CacheChecks + 4 CancelRetry) |
| Build `assembleDebug` | zero ADB | **SUCCESSFUL** (RC 0) |
| APK candidato | `E7-R89-candidato.apk` 11290551 B, SHA-256 `7a0eeb12b17df7be9612d0f810cfc467c65930f442748ae3038d05ee37196c79` | **SELADO, sem instalar** |
| Auditoria 3 `.so` | presença + pins | **3/3 conferem** (RC 0; ORT/JNI byte a byte vs R85; heap só build-id 736–755 vs R84) |
| Plano seco B | `e7r89-b01-portao-B.json` (`pipeline_t400=true`, `pipeline_projector_intra_op=1`, `exigir_purga_release=true`, WAVs 1512/1520, nonce seco) | **PLANEJADO** (validado seco, sem disparar; B bloqueado) |
| Verificador offline | fonte única `pins-R89.json`, estrutura ok, campo bloqueado, PC incapaz de disparar | **PASSA** (RC 0, `campo_habilitado=False`; negativa 12/12) |
| Custódia física | SHA-256 completo + bytes; errata acc0 R83 | **PASSA** (9 artefatos; truncado/mesmo-prefixo RC≠0; grafias A/B rejeitadas por valor/comprimento) |

## B. Base, isolamento e pins

- `lab-isolado` copiado em leitura de `E7-R84` para `E7-R89` (sem reciclar saídas/caches: `build/`, `.gradle/`, `.kotlin/`, `.git/`, `.cxx/`, `.idea/` removidos; `local.properties` restaurado só para build).
- Inventário fonte em [E7-R89-DIFF.txt](../evidencias/E7-R89/E7-R89-DIFF.txt):
  **98 → 100 arquivos**: +`GraniteE7R89PipelineTest.kt`, +`GraniteE7R89BenchTest.kt`;
  M `GraniteE6R1Bench.kt` (AA29CEA7 → 60A629D2), M `GraniteNarEngine.kt` (40582E37 → C9CCEB71),
  M `GranitePipelineTermination.kt` (FA69A110 → EC33E956), M `GraniteT400PipelineGate.kt` (181D40C2 → 0320BD56).
  RED descartáveis `GraniteE7R89RedTest.kt` + `GraniteE7R89BenchRedTest.kt` removidos após evidência (XMLs em `red-green/` e `evidencias/E7-R89/`).
- Intactos: `GraniteEncoderTuning.kt`, pesos/janelas/buckets/`PRESERVE`/prepack/threads do editor/`accuracy_level`, `app/build.gradle`, motor/JNI fora de P4, P1+acc4 base, P7 arquivada; sem P6/E8/E9.
  P4 segue opt-in (`pipeline_t400=false` idêntico ao P1 no plano A; `true` só no plano seco B).
- Pins R89 (fonte única `host/pins-R89.json`, 64 hex completos, conferidos fisicamente):
  `libonnxruntime.so` `f1caf544…7a32c` ✓; `libonnxruntime4j_jni.so` `2483a05b…0c6e` ✓;
  `libgranite_lab_heap.so` 5272 B (`22c3bb15…`, 20 B só em 736–755, build-id, vs R84 `6bddd6d6…`);
  WAVs `de_de_1512.wav` 896684 B `b62e125c…468de4` ✓; `de_de_1520.wav` 875564 B `6cfefe38…51de64` ✓;
  grafo `acc4` 2227877 B `68669a57…085c68` ✓; `.data` `9e7102e306fc91026ffd180c13e2a0bc027cfec1870a6cfb00c0dc1427090ce2` (1657409536 B);
  controle `f4bc3435…391f4` (11195563 B); acc0 `6bbefb7b…9ec60` (2221414 B);
  candidato R89 11290551 B `7a0eeb12…96c79`.
- Brutos R84–R88 preservados sem misturar com a correção PC; sem reprocessar áudio.

## C. O que mudou no motor (mesmo decisor, sem novo desenho fora de P4)

- `GranitePipelineTermination.awaitFutureComPrazo(future, 30 s, etapa)` (novo, mesmo caminho do motor e dos testes):
  `TimeoutException` → `cancel(true)` + `CancelamentoDeBancada(etapa:timeout)`; `ExecutionException` desembrulha (Cancelamento propaga, senão causa);
  `InterruptedException` preserva flag + `CancelamentoDeBancada(etapa)`; `CancellationException` → `CancelamentoDeBancada`.
  As duas esperas P4 (`tarefaAtual` consumo + `pend` dreno residual) usam o helper; timeout/falha alcança o `finally` com barreira `encerrarComInterrupcao(30 s)`;
  `TimeoutTerminal` marca `pipelineEstadoTerminal` sem fechar/reusar sessões com worker vivo, sem nova célula no PID.
- `pipelineEncIntervalos` + `pipelineProjIntervalos` (novos, `ConcurrentHashMap<Int, Intervalo>`, limpos no `load` com os legados):
  `enc.run` e `proj.run` cronometrados puros por chunk real (`elapsedRealtime` antes/depois de cada `run`), sem CTC/cópias/envelope;
  capturas `pipeline_enc_interval` + `pipeline_proj_interval` com `chunk`, `inicio_ms`, `fim_ms`, `pid`, sessão.
  Envelope legado `pipeline_acoustic_interval` mantido só para diagnóstico; o gate usa os puros.
  `llm.run` puro já existia (`pipeline_llm_interval` com chunk); mantido.
- Overlap no consumo usa `sobreposicaoPuraMs(enc, proj, llm)=(enc∩llm)+(proj∩llm)` + `decideOverlapComChunk(llmChunk=k anterior, acChunk=k atual)`:
  chunks corretos + interseção pura >0 ⇒ `Sobreposto`; senão `NaoSobreposto` (`interseccao_zero`/`eventos_trocados`/`eventos_ausentes`).
  Log `pipeline_overlap` agora carrega `llm_chunk/enc_chunk/proj_chunk` + inícios/fins puros (não só bucket).
- Guarda de PID terminal preservada (recusa `load` antes de mutar, nenhum `catch` fecha com worker vivo, sem reset no mesmo PID).

## D. O que mudou na bancada (mesma entrada/despacho em produção e testes)

- `GraniteT400PipelineGate.sobreposicaoPuraMs` + `IntervaloNativo(chunk)` + `decideOverlapComChunk` + `decideP4Passagem(requested, eligible, noopReason, overlap, llm, ac)`:
  `!requested` ⇒ `NoOpLegitimo(p4_nao_solicitado)`; `!eligible` + motivo não-blank ⇒ `NoOpLegitimo(motivo)` (ok);
  `!eligible` sem motivo ⇒ `Falha(noop_sem_motivo)`; `eligible` exige `overlap>0 && llm>0 && ac>0 && intersecao>0` senão `Falha(p4_gate_sem_sobreposicao_medida)`.
  Mesmo decisor do motor, da bancada e dos testes (sem copiar predicado).
- `GraniteE6R1Bench.decideP4Passagem(...)` delega ao gate (mesmo decisor).
  Por passagem (bloco cold/warm): lê `pipeline_enc_interval` + `pipeline_proj_interval` além do envelope;
  `pipeline_eligible` explícito (`efetivo && drains==0 && noop==""`) e `pipeline_noop_reason` nunca blank quando inelegível
  (`drain[0]` / `pipeline_nao_solicitado` / `pipeline_nao_efetivo` / `sem_prefetch`);
  `acCount=max(ac, enc, proj)`; `p4_passagem_ok/motivo` gravados no bloco com `pipeline_enc/proj_intervals`.
- Gate final por passagem (nunca somando): `cold_ok/motivo` + `warm_ok/motivo` do bloco;
  `p4_gate.ok = !requested || (cold_ok && warm_ok)`; totais (`overlap/llm/ac/enc/proj`) só informativos.
  `motivoFinal`: `p4_gate_cold:<motivo>` ou `p4_gate_warm:<motivo>` (não genérico).
  Campos legados (`pipeline_overlap_count`, `acoustic_intervals`, `p4_gate.overlap`) preservados para compat.

## E. Provas JVM (mesmos objetos da produção)

- RED descartáveis (removidos; XMLs em `red-green/` e `evidencias/E7-R89/`):
  **10/10 falharam** no caminho R84 (RC 1), provando `get()` sem prazo (2 s bloqueado), envelope inflado (30 vs 0),
  chunk trocado aprovado, soma cold+warm herdando verde, no-op legítimo falhando, prefetch genérico, envelope sem enc/proj puros,
  sem `decideP4Passagem`/`awaitFutureComPrazo`.
- `GraniteE7R89PipelineTest` (18 testes, 0 falhas): prazo (sucesso, timeout<2 s com cancel, causa original, cancel identificado);
  pura (0 vs 30, 50 ms enc∩llm, trocado reprova, correto passa, mapas por chunk);
  passagem (não-solicitado no-op, inelegível com/sem motivo, elegível com/sem overlap, frio/warm independentes);
  cancelamento prefetch/editor+worker/cauda via gate/barreira reais.
- `GraniteE7R89BenchTest` (6 testes, 0 falhas): bancada cold/warm via `decideP4Passagem` real (frio passa + quente falha ⇒ overall falha;
  frio passa + quente no-op ⇒ overall ok; sem motivo falha; não-solicitado no-op; elegível sem overlap falha; helper com prazo 30 s).
- `GraniteE7R81GateTest` (13) + `GraniteE7R81BatchTest` (8) + `GraniteE7R83BatchTest` (15) + `GraniteE7R84BatchTest` (15) + demais suites preservados verdes.
- Totais: core 324 (323 ✓ + H0 fixture ausente, idêntica R68/R79/R80/R81/R83/R84 — suite NÃO marcada verde; nenhuma falha nova); app 58/58 ✓. Logs+XMLs em `evidencias/E7-R89/`.

## F. Build, APK e auditoria física

- `:granite-core:testDebugUnitTest` RC 1 (só H0); `:app:testDebugUnitTest` RC 0;
  `:app:assembleDebug` RC 0 (`BUILD SUCCESSFUL`).
- `E7-R89-candidato.apk`: **11290551 B**,
  SHA-256 `7a0eeb12b17df7be9612d0f810cfc467c65930f442748ae3038d05ee37196c79`
  (brutos+APK em `granite-lab/build/E7-R89-resultados-20261128/`). Sem instalar, zero ADB.
- ZIP físico RC 0, exatamente 3 `.so` em `lib/arm64-v8a/`: heap 5272 B
  (`22c3bb15…`), ORT 23990744 B (pin ✓), JNI 111504 B (pin ✓).
  Heap vs R84: 20 B só no build-id (736–755); sem divergência de código.
- Comandos executados (RC): RED core/app → RC 1 (10 falhas, esperado);
  GREEN pipeline/bench → RC 0; `:granite-core:testDebugUnitTest` → RC 1 (H0);
  `:app:testDebugUnitTest` (tudo) → RC 0; `:app:assembleDebug` → RC 0;
  `verificar-plano-R89.py` → RC 0; schema v3 positivo 0 erros / negativo `bloqueada_para_campo` 1 erro.

## G. Custódia (somente registros locais, sem prova retrospectiva; sem reescrever selo)

- TXT recebido e brutos anteriores preservados sem alterações.
- Conferência física (SHA-256 completo + bytes, RC 0):
  controle e6r23/12 APK 11195563 B `f4bc3435…391f4` ✓;
  grafo original `acc0` 2221414 B `6bbefb7b…9ec60` ✓;
  WAVs/acc4/`.data`/candidato/so acima ✓ (9 artefatos em `pins-R89.json`).
  Truncado (8) e mesmo-prefixo-conteúdo-divergente rejeitados (RC≠0, suíte negativa 12/12).
- **Errata R83 (sem reescrever evidência selada):** grafia A `6bbefb7b…1e7159…` (63, comprimento inválido) e grafia B `6bbefb7b…1ee7159…` (64, valor divergente)
  são estrangeiras ao conjunto R89; verificador R89 rejeita qualquer hex de 64 não pinado; runbook B sem as grafias erradas.
- Busca passiva por autorização da janela, hashes exatos, posse/liberação da trava
  `.../build/.travas-e7/aparelho-100_108_27_64_5555.lock`, alimentação AC efetiva e
  hashes pós-restauração: **não comprovado**.
  `campo_habilitado=False` é trava de escopo desta rodada, não custódia;
  arquivo de lock presente nunca prova posse, exclusividade ou liberação.
  Status `force-stop` não equivale a restauração; tamanho remoto não substitui SHA.
- Verificador offline `host/verificar-plano-R89.py` RC 0 (fonte única de pins; plano B 2 jobs
  idênticos com P4 ativo; brutos SHA+tamanho; APK/so conferidos no ZIP; runbook sem `adb` ativo, com pins completos, trava/AC/restauração;
  `campo_habilitado=False`; negativa 12/12). PC incapaz de disparar comandos.
- Restituição **não executada** (só documentação offline): se APK e grafo remotos conferirem,
  apenas arquivar a prova; se divergência conhecida e autorizada, substituir só o artefato
  divergente, preservando dados e brutos do Lab, e conferir os dois SHAs finais;
  estado estranho ou prova insuficiente, abortar sem forçar limpeza, reinício ou instalação.
  Sem launch, WAV ou inferência nessa janela.

## H. Plano seco B (planejado, NÃO executado)

Ver `granite-lab/build/E7-R89-resultados-20261128/host/planos/e7r89-b01-portao-B.json`
(validado seco, sem disparo; global `true`, rotas idênticas sem flag, 2 jobs `runs=1`, WAVs/acc4/`.data` de `pins-R89.json`):
dois jobs, 1 WAV em cada, **P4 ativo** (`pipeline_t400=true`, `pipeline_projector_intra_op=1` explícito conforme §4.1 do plano E7),
`exigir_purga_release=true`, nonce seco `E7-R89-20261128-e7r89-b01-dry`, **sem terceiro WAV**.
Para eventual campo, exigir prova SHA remota ou registro anterior válido de
custódia inalterada antes de qualquer aceite; sem isso, reportar incompleto.
Método de conferir AC, exclusividade, trava e identidade da janela no plano/verificador/runbook.
**Portão B bloqueado para campo.** Campo exige nova revisão, nova ordem, aprovação explícita
dos SHAs exatos e janela exclusiva no OnePlus 15. A e restituição são ordens distintas;
nenhuma autorizada aqui.

## I. Limitações e decisão

- Compilado ≠ testado com dublês ≠ medido no Android. Sem paridade ARM64, sem
  memória recuperada por ter chamado o JNI, sem tempo ganho, sem promoção de P4.
- H0 segue bloqueado por fixture ausente (fora do escopo); E8/E9 fora; P7 arquivada.
- Gates de fronteira não garantem ausência de pico futuro durante a inferência.
- **Decisão: pacote R89 selado no PC como candidato do portão B (código fechado, telemetria pura, gate por passagem, no-op explícito); APK NÃO liberado para campo; campo (B) só com revisão, nova ordem e nova autorização específica; restituição só com ordem e aprovações próprias.**
  Relatado mesmo em bloqueio (campo `bloqueada_para_campo` no verificador offline).
