# E7 R90 — corrigir admissão do portão B e fechar falso verde de no-op no PC

**28/11/2026 · F10 · tentativa `E7-R90-20261128` · exclusivamente PC, zero ADB, sem instalação, sem execução no aparelho. UTF-8 estrito.**
Base: [parecer R89](../pareceres/PARECER-E7-R89-20261128.md), [ordem R90](../prompts/PROMPT-GRANITE-E7-R90-20261128.md), [plano E7 §4.1](../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L63).
Preservados intactos: árvore isolada R89 (`D:/Projetos/granite-lab/build/E7-R89-resultados-20261128/lab-isolado/`), diretórios R84–R89, SIG de produção, `GraniteEncoderTuning.kt`, pesos/janelas/buckets/`PRESERVE`, QNN, threads padrão, `.so` ORT/JNI, contrato do portão A homologado na R88, motor P4 aceito na R89 (`awaitFutureComPrazo`, `pipelineEnc/ProjIntervalos`, `sobreposicaoPuraMs`). **Nenhum `adb` (nem `adb devices`), nenhuma instalação, trava, aparelho, OnePlus 15 ou Whisper.**
Portão A homologado na R88 e inalterado; esta rodada fecha no PC os três bloqueios do parecer R89 e prepara o candidato do **portão B (P4 ativo)**. **Portão B continua bloqueado para campo.**

> **Resultado:** os três bloqueios do parecer R89 foram fechados no caminho efetivamente chamado pelo motor e pela bancada, com o MESMO decisor em produção e testes (sem laço paralelo sintético):
> (1) admissão explícita e separada do portão B (`portao_b_explicito: true`, mutuamente exclusiva com `portao_a_explicito: true`, P4 on `pipeline_t400=true` + `pipeline_projector_intra_op ∈ {1,2}`, mesma disciplina fail-closed da admissão A), com `p4_gate.ok == false` falhando a célula/lote inclusive na última;
> (2) catálogo fechado de no-op legítimo estrutural (`NOOP_LEGITIMO_ESTRUTURAL`, 13 motivos do motor) — `sem_prefetch`, `pipeline_nao_efetivo`, motivo ausente ou qualquer motivo fora do catálogo com `pipelineRequested=true` agora é `Falha` (fecha o falso verde da R89), com `classificarPassagemP4(...)` pura e compartilhada entre bancada e testes;
> (3) contagem pura `acCountPassagem(enc, proj)` sem o envelope legado (`pipeline_acoustic_interval` fica só como diagnóstico no recibo) + testes na entrada real (`admiteLoteR90B` com o JSON real, rejeição A+B/intra/flag, P4 false abortando 1ª/2ª célula).
> APK candidato `E7-R90-candidato.apk` compilado e auditado (ORT/JNI byte a byte vs pins-R85; heap só build-id vs R89). Plano seco B, pins-R90 e verificador validados secos, sem disparar; B bloqueado para campo.
> **Nenhuma variante promovida. Nenhuma restauração executada.**
> Compilado ≠ testado com dublês ≠ medido no Android.

## A. Tabela de decisão

| Item | Portão | Resultado |
|---|---|---|
| Admissão separada B | `portao_b_explicito: true` estrito, sem `portao_a_explicito`, sem duplicar flags na rota, 2 `job`s `runs=1`, IDs/batch/nonce `[A-Za-z0-9_.-]+`, PID/starttime válidos, rotas efetivas idênticas, 2 WAVs por SHA, `exigir_purga_release`/`tail_first_acoustic`/`strict`/`PRESERVE`/`editor_cpu_intra_op=6`, `pipeline_t400=true` + intra `∈ {1,2}` | **PASSA** (admissão real positiva + JSON real `e7r90-b01-portao-B.json`; rejeita A+B, tipo inválido, flag duplicada, intra fora/nulo/texto; modo A idêntico rejeitando P4) |
| Veredito P4 no laço | `p4_gate.ok == false` falha a célula/lote inclusive na última (`loopPortaoA` + campo `p4GateOk` no resultado) | **PASSA** (2ª célula P4 false aborta; 1ª P4 false sem 2º load; positivo B conclui) |
| Catálogo fechado no-op | `requested=true` + `!eligible` só é `NoOpLegitimo` com motivo estrutural do catálogo (13); `sem_prefetch`/`pipeline_nao_efetivo`/ausente/outros ⇒ `Falha("noop_nao_estrutural:…"/"noop_sem_motivo")`; `classificarPassagemP4` pura compartilhada | **PASSA** (falso verde vira Falha; 13 estruturais no-op; `!requested` no-op; elegível sem overlap/ac falha) |
| Contagem pura | `acCountPassagem = maxOf(enc, proj)` (sem `pipelineAcIv`); envelope legado só diagnóstico | **PASSA** (`(0,0)=0`, `(2,0)=2`, `(0,3)=3`; envelope não mascara) |
| JVM granite-core | 337 testes | **336 PASSAM**; 1 falha pré-existente H0 (fixtures, idêntica R68–R89) |
| JVM app | 72 testes | **72 PASSAM** (14 R90 + 6 R89 + 15 R84 + 15 R83 + 8 R81 + 7 E6R23Bridge + 3 CacheChecks + 4 CancelRetry) |
| Build `assembleDebug` | zero ADB | **SUCCESSFUL** (RC 0) |
| APK candidato | `E7-R90-candidato.apk` 11295911 B, SHA-256 `3ca8fe38f8a28ace101bfc686b4095abce363cd4284bb8b92c52fcd2a644e156` | **SELADO, sem instalar** |
| Auditoria 3 `.so` | presença + pins | **3/3 conferem** (RC 0; ORT/JNI byte a byte vs R85; heap 5272 B, 20 B só no build-id 736–755 vs R89) |
| Plano seco B | `e7r90-b01-portao-B.json` (`portao_b_explicito: true`, sem `portao_a_explicito`, `pipeline_t400=true`, `pipeline_projector_intra_op=1`, `exigir_purga_release=true`, WAVs 1512/1520, nonce seco) | **ADMITIDO seco** (admissão real no teste; verificador RC 0; B bloqueado) |
| Verificador offline | fonte única `pins-R90.json`, rejeita `portao_a_explicito` no plano B, chaves duplicadas, pins divergentes, grafias A/B da errata R83, estrutura ok, campo bloqueado, PC incapaz de disparar | **PASSA** (RC 0, `campo_habilitado=False`; negativa 14/14) |
| Custódia física | SHA-256 completo + bytes; errata acc0 R83 | **PASSA** (9 artefatos; truncado/mesmo-prefixo RC≠0; grafias A/B rejeitadas por valor/comprimento) |

## B. Base, isolamento e pins

- `lab-isolado` copiado em leitura de `E7-R89` para `E7-R90` (sem reciclar saídas/caches: `build/`, `.gradle/`, `.kotlin/` removidos antes do build; `local.properties` com `sdk.dir` preservado; primeira tentativa de `assembleDebug` com caches reciclados falhou em `mergeLibDexDebug` por raiz R89 — evidência no `E7-R90-ASSEMBLE.log` da limpeza; rebuild limpo `BUILD SUCCESSFUL`).
- Inventário fonte em [E7-R90-DIFF.txt](../evidencias/E7-R90/E7-R90-DIFF.txt) (`app/src` + `granite-core/src`):
  **+2 testes GREEN R90** (`GraniteE7R90PipelineTest.kt`, `GraniteE7R90BenchTest.kt`);
  M `GraniteT400PipelineGate.kt` (0320BD56 → D56A0EDA), M `GraniteE6R1Bench.kt` (60A629D2 → 1AE73F67).
  RED descartáveis `GraniteE7R90RedTest.kt` + `GraniteE7R90BenchRedTest.kt` removidos após evidência (XMLs em `red-green/` e `evidencias/E7-R90/`).
- Intactos: `GraniteEncoderTuning.kt`, `GraniteNarEngine.kt` (motor P4 R89), `GranitePipelineTermination.kt`, pesos/janelas/buckets/`PRESERVE`/prepack/threads do editor, `app/build.gradle`, motor/JNI fora de P4, P1+acc4 base, P7 arquivada; sem P6/E8/E9.
  P4 segue opt-in (`pipeline_t400=false` idêntico ao P1 no plano A; `true` só no plano seco B com admissão B).
- Pins R90 (fonte única `host/pins-R90.json`, 64 hex completos, conferidos fisicamente):
  `libonnxruntime.so` `f1caf544…7a32c` ✓; `libonnxruntime4j_jni.so` `2483a05b…0c6e` ✓;
  `libgranite_lab_heap.so` 5272 B (`da08e5df…`, 20 B só em 736–755, build-id, vs R89 `22c3bb15…`);
  WAVs `de_de_1512.wav` 896684 B `b62e125c…468de4` ✓; `de_de_1520.wav` 875564 B `6cfefe38…51de64` ✓;
  grafo `acc4` 2227877 B `68669a57…085c68` ✓; `.data` `9e7102e306fc91026ffd180c13e2a0bc027cfec1870a6cfb00c0dc1427090ce2` (1657409536 B);
  controle `f4bc3435…391f4` (11195563 B); acc0 `6bbefb7b…9ec60` (2221414 B);
  candidato R90 11295911 B `3ca8fe38…e156`.
- Brutos R84–R89 preservados sem misturar com a correção PC; sem reprocessar áudio.

## C. O que mudou no gate (mesmo decisor, sem novo desenho fora de P4)

- `GraniteT400PipelineGate.NOOP_LEGITIMO_ESTRUTURAL` (novo, 13 motivos do motor):
  `sem_proximo`, `frames_zero`, `cauda_antecipada`, `bucket_previsto_nulo`, `p1_inelegivel`,
  `nao_t400`, `troca_de_bucket`, `htp_nao_estrito`, `backend_nao_cpu`, `sessoes_nao_abertas`,
  `base_r79_inelegivel`, `trechos_insuficientes_p4`, `audio_curto_sem_par_t400`.
- `decideP4Passagem`: `!requested` ⇒ `NoOpLegitimo(p4_nao_solicitado)` (inalterado);
  `!eligible` + motivo do catálogo ⇒ `NoOpLegitimo(motivo)`;
  `!eligible` sem motivo ⇒ `Falha(noop_sem_motivo)`;
  `!eligible` com `sem_prefetch`/`pipeline_nao_efetivo`/qualquer motivo fora do catálogo + `requested=true` ⇒ `Falha(noop_nao_estrutural:<motivo>)` (fecha o falso verde);
  `eligible` exige `overlap>0 && llm>0 && ac>0 && intersecao>0` (inalterado).
  Testes R89 existentes passam: `sem_proximo`/`frames_zero` estão no catálogo; blank falha como antes.
- `classificarPassagemP4(requested, efetivo, prefetchCount, drainsCount, motivoBruto)` (nova, pura):
  motivo canônico (`bruto` / `pipeline_nao_solicitado` / `pipeline_nao_efetivo` / `sem_prefetch` / `""`) +
  `elegivel = efetivo && drains==0 && motivo==""`. Mesmo cálculo da bancada e dos testes (sem copiar predicado).

## D. O que mudou na bancada (mesma entrada/despacho em produção e testes)

- `CHAVE_PORTAO_B_EXPLICITO = "portao_b_explicito"` (nova); `ResultadoCelula` ganha `p4GateOk: Boolean? = null` + `p4Motivo: String = ""` (nulo = não avaliado/sem load; `false` aborta o lote).
- `validaRotaR83` passa a rejeitar também a flag B na rota (`flag_duplicada_na_rota`); `admiteLoteR84` rejeita plano com flag B (`plano_a_conflito_portao_b`). Modo A idêntico para planos A válidos (nenhum teste R83/R84 quebrou).
- `validaRotaR90B` (nova): sem nenhuma flag na rota; P4 on (`pipeline_t400=true`, intra `∈ {1,2}`); `exigir_purga_release`/`tail_first_acoustic`/`strict`/`projector_cpu`/`qnn`/`llm_cpu` true; `htp`/`BASIC`/`PRESERVE`/`arena=false`/`editor_intra=6`; tipos inválidos nunca viram fallback.
- `admiteLoteR90B` (nova): global B estrito; qualquer presença de `portao_a_explicito` bloqueia (`plano_b_conflito_portao_a`); 2 `job`s `runs=1` inteiro, IDs/batch/nonce `[A-Za-z0-9_.-]+`, PID/starttime válidos, rotas B idênticas no efetivo, 2 WAVs com pins em ordem; zero `load` parcial. Espelha `admiteLoteR84`.
- `acCountPassagem(enc, proj) = maxOf(enc, proj)` (nova, pura): envelope legado (`pipeline_acoustic_interval`) sai da conta e fica só como diagnóstico no recibo; `ACIvTotal` continua informativo.
- Classificação por passagem delega a `classificarPassagemP4` (sintaxe `when` antiga removida; comportamento de motivo/elegibilidade idêntico, agora compartilhado).
- `executarCelula(..., portaoB = false)` + `falhaSemLoad(..., portaoB)` + `preChecagemPortaoB` (nova, espelha A com validação R90): recibo carrega a flag do lote; `p4GateOk`/`p4Motivo` retornados no resultado.
- `loopPortaoA` reutilizado pelo lote B (mesma trava + veredito P4 por célula, inclusive na última; `null` = sem avaliação).
- Despachante: lê A e B com tipo estrito (`plano_a/b_flag_invalida`); `A && B` ⇒ `plano_ab_conflito`; sondagem de rotas rejeita ambas as flags (`flag_duplicada_na_rota`, `rota_tipo_invalido`); caminho B via `admiteLoteR90B` + `loopPortaoA(portaoB=true)`; legado inalterado quando nenhuma flag.

## E. Provas JVM (mesmos objetos da produção)

- RED descartáveis (removidos; XMLs em `red-green/` e `evidencias/E7-R90/`):
  **8/8 falharam** no caminho R89 (RC 1), provando admissão B inexistente, falso verde `sem_prefetch`/`pipeline_nao_efetivo`/não-estrutural na bancada e no gate, ausência de `classificarPassagemP4` e envelope mascarando puros zerados.
- `GraniteE7R90PipelineTest` (13 testes, 0 falhas): catálogo fechado (3 falsos verdes + ausente ⇒ Falha; 13 estruturais ⇒ NoOp; não-solicitado ⇒ NoOp; elegível sem overlap/ac ⇒ Falha) + `classificarPassagemP4` (5 testes, incluindo gate aplicado).
- `GraniteE7R90BenchTest` (14 testes, 0 falhas): admissão B programática + JSON real do plano seco; rejeição A+B/tipo/falsa/flag-duplicada/intra; modo A idêntico; gate via bancada; contagem pura; laço P4 (2ª célula false aborta, 1ª false sem 2º load, positivo conclui).
- `GraniteE7R81GateTest` (13) + `GraniteE7R81BatchTest` (8) + `GraniteE7R83BatchTest` (15) + `GraniteE7R84BatchTest` (15) + `GraniteE7R89*` (18+6) + demais suites preservados verdes.
- Totais: core 337 (336 ✓ + H0 fixture ausente, idêntica R68–R89 — suite NÃO marcada verde; nenhuma falha nova); app 72/72 ✓. Logs+XMLs em `evidencias/E7-R90/`.

## F. Build, APK e auditoria física

- `:granite-core:testDebugUnitTest` RC 1 (só H0); `:app:testDebugUnitTest` RC 0;
  `:app:assembleDebug` RC 0 (`BUILD SUCCESSFUL`) após limpeza de `build/`+`.gradle/`+`.kotlin/` reciclados da R89.
- `E7-R90-candidato.apk`: **11295911 B**,
  SHA-256 `3ca8fe38f8a28ace101bfc686b4095abce363cd4284bb8b92c52fcd2a644e156`
  (brutos+APK em `granite-lab/build/E7-R90-resultados-20261128/`). Sem instalar, zero ADB.
- ZIP físico RC 0, exatamente 3 `.so` em `lib/arm64-v8a/`: heap 5272 B
  (`da08e5df…`), ORT 23990744 B (pin ✓), JNI 111504 B (pin ✓).
  Heap vs R89: 20 B só no build-id (736–755); sem divergência de código.
- Comandos executados (RC): RED core/app → RC 1 (8 falhas, esperado);
  GREEN pipeline/bench → RC 0; `:granite-core:testDebugUnitTest` → RC 1 (H0);
  `:app:testDebugUnitTest` (tudo) → RC 0; `:app:assembleDebug` → RC 0;
  `verificar-plano-R90.py` → RC 0; schema v3 positivo 0 erros / negativo `bloqueada_para_campo` 1 erro.

## G. Custódia (somente registros locais, sem prova retrospectiva; sem reescrever selo)

- TXT recebido e brutos anteriores preservados sem alterações.
- Conferência física (SHA-256 completo + bytes, RC 0):
  controle e6r23/12 APK 11195563 B `f4bc3435…391f4` ✓;
  grafo original `acc0` 2221414 B `6bbefb7b…9ec60` ✓;
  WAVs/acc4/`.data`/candidato/so acima ✓ (9 artefatos em `pins-R90.json`).
  Truncado (8) e mesmo-prefixo-conteúdo-divergente rejeitados (RC≠0, suíte negativa 14/14).
- **Errata R83 (sem reescrever evidência selada):** grafia A `6bbefb7b…1e7159…` (63, comprimento inválido) e grafia B `6bbefb7b…1ee7159…` (64, valor divergente)
  são estrangeiras ao conjunto R90; verificador R90 rejeita qualquer hex de 64 não pinado; runbook B sem as grafias erradas.
- Busca passiva por autorização da janela, hashes exatos, posse/liberação da trava
  `.../build/.travas-e7/aparelho-100_108_27_64_5555.lock`, alimentação AC efetiva e
  hashes pós-restauração: **não comprovado**.
  `campo_habilitado=False` é trava de escopo desta rodada, não custódia;
  arquivo de lock presente nunca prova posse, exclusividade ou liberação.
  Status `force-stop` não equivale a restauração; tamanho remoto não substitui SHA.
- Verificador offline `host/verificar-plano-R90.py` RC 0 (fonte única de pins; plano B com `portao_b` global, sem `portao_a`, 2 jobs
  idênticos com P4 ativo; brutos SHA+tamanho; APK/so no ZIP; runbook sem `adb` ativo, com pins completos, trava/AC/restauração;
  `campo_habilitado=False`; negativa 14/14). PC incapaz de disparar comandos.
- Restituição **não executada** (só documentação offline): se APK e grafo remotos conferirem,
  apenas arquivar a prova; se divergência conhecida e autorizada, substituir só o artefato
  divergente, preservando dados e brutos do Lab, e conferir os dois SHAs finais;
  estado estranho ou prova insuficiente, abortar sem forçar limpeza, reinício ou instalação.
  Sem launch, WAV ou inferência nessa janela.

## H. Plano seco B (planejado, NÃO executado)

Ver `granite-lab/build/E7-R90-resultados-20261128/host/planos/e7r90-b01-portao-B.json`
(admitido seco na entrada real via `admiteLoteR90B`, sem disparar; global `portao_b_explicito: true`, sem `portao_a_explicito`, rotas idênticas sem flags, 2 jobs `runs=1`, WAVs/acc4/`.data` de `pins-R90.json`):
dois jobs, 1 WAV em cada, **P4 ativo** (`pipeline_t400=true`, `pipeline_projector_intra_op=1` explícito conforme §4.1 do plano E7),
`exigir_purga_release=true`, nonce seco `E7-R90-20261128-e7r90-b01-dry`, **sem terceiro WAV**.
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
- **Decisão: pacote R90 selado no PC como candidato do portão B (admissão B separada, catálogo fechado no-op, contagem pura, gate P4 no laço); APK NÃO liberado para campo; campo (B) só com revisão, nova ordem e nova autorização específica; restituição só com ordem e aprovações próprias.**
  Relatado mesmo em bloqueio (campo `bloqueada_para_campo` no verificador offline).
