# E7 R84 — validar o contrato do portão A e preparar a devolução do controle (selagem)

**28/11/2026 · F10 · tentativa `E7-R84-20261127` · exclusivamente PC, zero ADB, sem instalação, sem execução no aparelho. UTF-8 estrito.**
Base: [parecer R83](../pareceres/PARECER-E7-R83-20261127.md), [parecer R82](../pareceres/PARECER-E7-R82-20261127.md),
[ordem R84](../prompts/PROMPT-GRANITE-E7-R84-20261127.md), [ordem R82](../prompts/PROMPT-GRANITE-E7-R82-20261127.md).
Preservados intactos e sem alterações: [TXT R82](../relatorios/E7-R82-MATRIZ-A-RELATORIO.txt) (SHA `97bf0dcfbe7090633d9d0570940e60e2bd2441bb5518cd070aae09e5bc01fd46`),
brutos `D:/Projetos/granite-lab/build/E7-R82-matriz-A-20261128/`, snapshots selados, controle
`e6r23/12`, F01, Whisper e SIG de produção. **Nenhum `adb devices`, `adb shell`, restauração ou instalação por esta ordem.**
Não instalado `56fdff34…6e79` (R83) nem qualquer candidato. `P1+acc4` é a base do Lab; P4/B, F01, Whisper, E8/E9 fora.

> **Resultado:** os dois pontos que bloqueavam campo na R83 foram fechados no caminho efetivamente
> chamado pelo motor e pela bancada, com o MESMO decisor em produção e testes (sem copiar laço/predicado):
> (1) admissão única e estrita na entrada (`admiteLoteR84`: global booleano `true` sem duplicar na rota;
> exatamente dois objetos `type` string `job`, `runs` inteiro `1` sem coerção; batch/nonce/IDs `[A-Za-z0-9_.-]+`
> distintos; PID/starttime válidos; lote + 2 WAVs validados antes da primeira carga com par de rotas
> **idêntico no efetivo** e pins 1512/1520 em ordem; terceiro malformado trava com zero `load`; legado preservado
> quando não solicitado); (2) identidade por despacho no laço real (`confereResultadoLoteR84` compara
> batch/nonce/célula/PID/starttime/token retornados **e o token observado no `release`** aos esperados;
> booleano `identidadeOk=true` sozinho não basta; prova ausente/divergente aborta na primeira (zero segundo
> `load`) e na última (zero `done`); recibo estrito sem fallback ao token esperado).
> RED 10/10 contra o caminho R83; GREEN 15/15 R84 com R81/R83 preservados. APK candidato compilado
> e auditado (pins ORT+JNI conferem; heap só build-id vs R83). Custódia conferida por SHA+tamanho com
> **errata do acc0 R83**; matriz/plano A reemitidos de fonte única e validados secos, sem disparar; B bloqueado.
> **Nenhuma variante promovida. Nenhuma restauração executada.**
> Compilado ≠ testado com dublês ≠ medido no Android.

## A. Tabela de decisão

| Item | Portão | Resultado |
|---|---|---|
| Admissão única estrita (R84 §1) | global `true` estrito propagado; rotas sem duplicar flag e idênticas no efetivo; `type` string `job`; `runs` inteiro `1`; batch/nonce/IDs não ambíguos; lote+WAVs antes do 1o `load`; AC explícito | **PASSA** (15 testes `BatchR84` + validador offline RC 0) |
| Identidade por despacho incl. última (R84 §1) | cruza resultado+`release` observado com identidade do lote; prova ausente/divergente `aborted`; `done` só 2/2 | **PASSA** (outro despacho/token divergente/prova ausente 1a/última → zero `done`, zero 2o `load` se falha a 1a) |
| Recibo estrito (R84 §1) | `confereIdentidadeRecibo` sem fallback ao token; sem prova observada não confere | **PASSA** (sem `release_token` → false; com prova → compara) |
| Rota efetiva única (R84 §1) | `rotaCanonR84` ordenado com tipos; divergência fora do subconjunto R83 trava | **PASSA** (`left_context_ms` extra → `rotas_divergentes`) |
| AC/bateria (R83 preservado) | `BATTERY_PLUGGED_AC=1` true; USB=2/wireless=4/0/desconhecido false; null/-1 sem prova | **PASSA** (seam `interpretaBateria`) |
| Trava entre células (R81 preservada) | `OK`+identidade+prova+purga+mem+ambiente; `aborted` sem `done` | **PASSA** (8 testes `BatchR81` preservados) |
| Parse/fronteira/plano A (R81 preservado) | `VmHWM` estrito; triagem `2935808`, teto `3145728`; `t400=false/null` | **PASSA** (13 testes `GateR81` preservados) |
| PID terminal (R81 preservada) | barreira real; sem close/purga com worker vivo; sem reset | **PASSA** (4 testes `EngineR81` preservados) |
| JVM granite-core | 306 testes | **305 PASSAM**; 1 falha pré-existente H0 (fixtures, idêntica R68/R79/R80/R81/R83) |
| JVM app | 52 testes | **52 PASSAM** (15 R84 + 15 R83 + 8 R81 + 7 E6R23Bridge + 3 CacheChecks + 4 CancelRetry) |
| Build `assembleDebug` | zero ADB | **SUCCESSFUL** (RC 0) |
| APK candidato | `E7-R84-candidato.apk` 11284967 B, SHA-256 `d2d83758a80dfbe9d7f5fdb4ebb0367770565994366c703d2ae8f7a7658932a7` | **SELADO, sem instalar** |
| Auditoria 3 `.so` | presença + pins | **3/3 conferem** (RC 0; ORT/JNI pins R82; heap só build-id vs R83) |
| Matriz/plano A | portão A R84, validado seco, sem disparar; B bloqueado | **PLANEJADOS** (nova revisão+janela exigidas) |
| Verificador offline | fonte única `pins-R84.json`; estrutura ok; campo bloqueado; PC incapaz de disparar | **PASSA** (RC 0, `campo_habilitado=False` como escopo) |
| Custódia física | SHA-256 completo + bytes; errata acc0 | **PASSA** (6/6 artefatos; truncado/mesmo-prefixo RC≠0) |

## B. Base, isolamento e pins

- `lab-isolado` copiado em leitura de `E7-R83` para `E7-R84` (sem reciclar
  saídas/caches: `build/`, `.gradle/`, `.kotlin/`, `.git/`, `.cxx/`, `.idea/` removidos).
- Inventário fonte em [E7-R84-DIFF.txt](../evidencias/E7-R84/E7-R84-DIFF.txt):
  **96 → 97 arquivos**: +`GraniteE7R84BatchTest.kt`;
  M `GraniteE6R1Bench.kt` (107568 B `01c7f165` → 116401 B `aa29cea7`),
  M `GraniteE7R81BatchTest.kt` + M `GraniteE7R83BatchTest.kt` (helpers com `releaseTokenObs`).
  RED descartável `GraniteE7R84RedTest.kt` removido após evidência (XML em `jvm-app-xml/RED-*.xml`).
- Intactos: `GraniteEncoderTuning.kt`, pesos/janelas/bucket/`PRESERVE`/prepack/threads
  do editor/`accuracy_level`, `app/build.gradle` (`externalNativeBuild`), motor/JNI.
  P4 segue opt-in (`pipeline_t400=false` idêntico ao P1 no plano A). P7 arquivada; sem P6/E8/E9.
- Brutos R82/R83 preservados sem misturar com a correção PC; sem reprocessar áudio.
- Pins R84 (fonte única `host/pins-R84.json`, 64 hex completos):
  `libonnxruntime.so` `f1caf544…7a32c` ✓; `libonnxruntime4j_jni.so` `2483a05b…0c6e` ✓;
  `libgranite_lab_heap.so` 5272 B `6bddd6d6…80827` (deltas de 20 B só em 736–755, build-id, vs R83 `b6032c51…`).
- WAVs: `de_de_1512.wav` 896684 B `b62e125c…468de4` ✓;
  `de_de_1520.wav` 875564 B `6cfefe38…51de64` ✓.
  Grafo `acc4` 2227877 B `68669a57…085c68` ✓;
  `.data` `9e7102e306fc91026ffd180c13e2a0bc027cfec1870a6cfb00c0dc1427090ce2`
  (1657409536 B).

## C. O que mudou no motor (defesa preservada, sem novo desenho)

- Guarda de PID terminal do motor preservada (recusa `load` antes de mutar,
  nenhum `catch` fecha com worker vivo, sem reset no mesmo PID).
- Sem mudar JNI, sem refatorar P4, sem reabrir desenhos do motor.

## D. O que mudou na bancada (mesma entrada/despacho em produção e testes)

- Entrada única `admiteLoteR84(plan, dir, pid, proc)` usada pelo despacho e pelos testes:
  global `portao_a_explicito` booleano estrito (`ausente/nulo/não-booleano/false` → `plano_a_flag_invalida`);
  `tasks` exatamente 2 objetos (não-objeto → `lote_malformado`); cada job com `id` string
  `[A-Za-z0-9_.-]+` distinto, `type` string `job` (ausente/não-string/não-job → `batch_explicito_so_jobs`),
  `runs` inteiro `1` (`Int`/`Long` 1; `String`/`Double`/`Boolean`/ausente → `plano_a_runs_deve_ser_1`);
  batch/nonce mesmo padrão (→ `*_ausente`/`*_invalido`); PID>0, `proc_starttime` numérico>0;
  rotas R83 válidas e **canonicamente idênticas** (`rotaCanonR84`; → `rotas_divergentes`);
  WAV com `wav`/`wav_sha256` strings, arquivo existe, `sha==físico` e `==pin` em ordem.
  Parcialmente inválido => zero `load`. Fluxo legado intacto quando global não solicitado.
- Despacho A chama `admiteLoteR84` com o plano bruto (sem filtrar/descartar); usa
  `batchA/nonceA` admitidos no `executar`/laço/progresso.
- Célula: `ResultadoCelula.releaseTokenObs` (observado no `release`; `null` em `falhaSemLoad`/exceção).
  Modo propaga decisão (sem reler flag); PID/proc conferem; token efetivo é o esperado pelo despacho.
- Laço: após cada `executar`, `confereResultadoLoteR84` compara batch/nonce/célula/PID/proc/token
  retornados e prova observada aos esperados (`prova_release_ausente` se blank;
  `identidade_invalida` se diverge mesmo com `identidadeOk=true`; `release_heap_herdado` se herdado).
  Falha na primeira => zero segundo `load`; falha na última => `aborted` sem `done`.
  `decideAvancoR81`/`decideVereditoFinalR83` conservados após a identidade; teto duro explícito.
- `confereIdentidadeRecibo` estrito: sem `release_token` observado retorna `false`
  (token esperado nunca substitui prova ausente; sem chamadas ativas afetadas).
- AC: só `BATTERY_PLUGGED_AC=1` é `true`; fronteira antes de cada `load`; teto duro explícito.

## E. Provas JVM (mesmos objetos da produção)

- RED descartável `GraniteE7R84RedTest` (removido; XML em `jvm-app-xml/RED-*.xml`):
  **10/10 falharam** no caminho R83 (RC 1), provando runs string/fracionário, type ausente,
  nonce/ID ambíguos, rotas divergentes fora do subconjunto, terceiro descartado,
  outro despacho/token divergente com `identidadeOk=true`, e fallback sem prova.
- `GraniteE7R84BatchTest` (15 testes, 0 falhas): admissão positiva 2 jobs; flag global
  ausente/false/texto; flag duplicada; runs `"1"`/`1.5`/`2`; type ausente/`verify`;
  nonce/batch/ID ambíguos; IDs duplicados; rotas divergentes; terceiro malformado/vazio;
  despacho 2/2 único positivo; outro despacho/token divergente/prova ausente 1a e última;
  recibo estrito; `c1` inválida e `c1 OK→c2` inválida preservadas.
- `GraniteE7R81GateTest` (13) + `GraniteE7R81BatchTest` (8) + `GraniteE7R81EngineTest` (4) +
  `GraniteE7R83BatchTest` (15) + demais suites preservados verdes (helpers com `releaseTokenObs=token`).
- Totais: core 306 (305 ✓ + H0 fixtures, idêntica R68/R79/R80/R81/R83 — suite NÃO marcada
  verde; nenhuma falha nova); app 52/52 ✓. Logs+XMLs em `evidencias/E7-R84/`.

## F. Build, APK e auditoria física

- `:granite-core:testDebugUnitTest` RC 1 (só H0); `:app:testDebugUnitTest` RC 0;
  `:app:assembleDebug` RC 0 (`BUILD SUCCESSFUL`).
- `E7-R84-candidato.apk`: **11284967 B**,
  SHA-256 `d2d83758a80dfbe9d7f5fdb4ebb0367770565994366c703d2ae8f7a7658932a7`
  (brutos+APK em `granite-lab/build/E7-R84-resultados-20261127/`). Sem instalar, zero ADB.
- ZIP físico RC 0, exatamente 3 `.so` em `lib/arm64-v8a/`: heap 5272 B
  (`6bddd6d6…`), ORT 23990744 B (pin ✓), JNI 111504 B (pin ✓).
  Heap vs R83: 20 B só no build-id (736–755); sem divergência de código.
- Comandos executados (RC): RED `testDebugUnitTest --tests ...R84RedTest` → RC 1 (10 falhas, esperado);
  GREEN `testDebugUnitTest --tests ...R84...R83...R81` → RC 0; `:granite-core:testDebugUnitTest` → RC 1 (H0);
  `:app:testDebugUnitTest` (tudo) → RC 0; `:app:assembleDebug` → RC 0;
  `verificar-plano-R84.py` → RC 0; schema v3 positivo 0 erros / negativo `bloqueada_para_campo` 1 erro.

## G. Custódia (somente registros locais, sem prova retrospectiva; errata sem reescrever selo)

- TXT recebido e brutos anteriores preservados sem alterações.
- Conferência física (SHA-256 completo + bytes, RC 0):
  controle e6r23/12 APK 11195563 B `f4bc3435…391f4` ✓;
  grafo original `acc0` 2221414 B `6bbefb7b…9ec60` ✓;
  WAVs/acc4/`.data` acima ✓.
  Truncado (8) e mesmo-prefixo-conteúdo-divergente rejeitados (RC≠0).
- **Errata R83 (sem reescrever evidência selada):** o pin `6bbefb7b…9ec60`-grafia-errada em
  `E7-R83-RELATORIO.md:129`, `E7-R83-MATRIZ-A.md:49`, `runbook-portao-A-R83.ps1:8–15`,
  `verificar-plano-R83.py:28` e `e7r83-validacao-plano.json:17` **não confere** com o físico;
  o pin correto é `6bbefb7bf8c7b1ee018f4f1bde69c0c86efd4b61bb1b729a25e5ae567ed9ec60`
  (fonte única `host/pins-R84.json`, campo `errata_R83`; runbook R84 sem o pin errado).
- Busca passiva por autorização da janela, hashes exatos, posse/liberação da trava
  `.../build/.travas-e7/aparelho-100_108_27_64_5555.lock`, alimentação AC efetiva e
  hashes pós-restauração: **não comprovado**.
  `campo_habilitado=False` é trava de escopo desta rodada, não custódia;
  arquivo de lock presente nunca prova posse, exclusividade ou liberação.
  Status `force-stop` não equivale a restauração; tamanho remoto não substitui SHA.
- Verificador offline `host/verificar-plano-R84.py` RC 0 (fonte única de pins; plano 2 jobs
  idênticos; brutos SHA+tamanho; runbook sem `adb` ativo, com pins completos, trava/AC/restauração;
  `campo_habilitado=False`). PC incapaz de disparar comandos.
- Restituição **não executada** (só documentação offline): se APK e grafo remotos conferirem,
  apenas arquivar a prova; se divergência conhecida e autorizada, substituir só o artefato
  divergente, preservando dados e brutos do Lab, e conferir os dois SHAs finais;
  estado estranho ou prova insuficiente, abortar sem forçar limpeza, reinício ou instalação.
  Sem launch, WAV ou inferência nessa janela. Restaurar somente sob futura autorização
  explícita de Gustavo para esses hashes, pacote `br.gov.sp.pcsp.granitelab.e2r17` e
  janela exclusiva no CPH2747.

## H. Matriz/plano A (planejados, NÃO executados)

Ver [E7-R84-MATRIZ-A.md](../evidencias/E7-R84/E7-R84-MATRIZ-A.md) e
`granite-lab/build/E7-R84-resultados-20261127/host/planos/e7r84-a01-portao-A.json`
(validado seco, sem disparo; global `true`, rotas idênticas sem flag, 2 jobs `runs=1`,
WAVs/acc4/`.data` de `pins-R84.json`): dois jobs, 1 WAV em cada, P4 off, **sem terceiro WAV**.
Para eventual campo, exigir prova SHA remota ou registro anterior válido de
custódia inalterada antes de qualquer aceite; sem isso, reportar incompleto.
Método de conferir AC, exclusividade, trava e identidade da janela no plano/verificador/runbook.
**Portão B bloqueado.** Campo exige nova revisão, nova ordem, aprovação explícita
dos SHAs exatos e janela exclusiva no OnePlus 15. A e restituição são ordens distintas;
nenhuma autorizada aqui.

## I. Limitações e decisão

- Compilado ≠ testado com dublês ≠ medido no Android. Sem paridade ARM64, sem
  memória recuperada por ter chamado o JNI, sem tempo ganho, sem promoção de P4.
- H0 segue bloqueado por fixture ausente (fora do escopo); E8/E9 fora; P7 arquivada.
- Gates de fronteira não garantem ausência de pico futuro durante a inferência.
- **Decisão: pacote R84 selado no PC como validação do contrato do portão A e preparação
  da devolução do controle; APK NÃO liberado para campo; campo (A ou B) só com revisão,
  nova ordem e nova autorização específica; restituição só com ordem e aprovações próprias.**
  Relatado mesmo em bloqueio (campo `bloqueada_para_campo` no verificador offline).
