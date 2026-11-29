# E7 R83 — retomar a correção do portão A sem o aparelho (selagem)

**27/11/2026 · F10 · tentativa `E7-R83-20261127` · exclusivamente PC, zero ADB, sem instalação, sem execução no aparelho. UTF-8 estrito.**
Base: [parecer R82](../pareceres/PARECER-E7-R82-20261127.md), [ordem R82](../prompts/PROMPT-GRANITE-E7-R82-20261127.md),
[ordem R83](../prompts/PROMPT-GRANITE-E7-R83-20261127.md), [parecer R81](../pareceres/PARECER-E7-R81-20261127.md).
Preservados intactos e sem alterações: [TXT R82](../relatorios/E7-R82-MATRIZ-A-RELATORIO.txt) (SHA `97bf0dcfbe7090633d9d0570940e60e2bd2441bb5518cd070aae09e5bc01fd46`),
brutos `D:/Projetos/granite-lab/build/E7-R82-matriz-A-20261128/`, snapshots selados, controle
`e6r23/12`, F01, Whisper e SIG de produção. **Nenhum `adb devices`, `adb shell`, restauração ou instalação por esta ordem.**
`P1+acc4` é a base do Lab; P4/B, F01, Whisper, E8/E9 fora.

> **Resultado:** as três lacunas da R81 foram corrigidas no caminho efetivamente
> chamado pelo motor e pela bancada, com o MESMO validador/laco em produção
> e testes (sem copiar laço/predicado): (1) decisão única de admissão propagada
> aos dois jobs, sem fallback legado em flag ausente/contraditória; lote + 2 WAVs
> validados antes da primeira carga (IDs únicos, runs=1, P4 off, purga exigida,
> P1 on, HTP estrita, pins 1512/1520 em ordem), AC explícito `BATTERY_PLUGGED_AC`;
> (2) veredito único por célula, inclusive a última (resultado + prova de `release`
> contra identidade do lote; qualquer inválido/ausente/não gravado/triagem/teto/
> sem purga/sem ambiente/terminal => `aborted`; `done` só 2/2; teto duro explícito);
> (3) verificador offline trava campo sem autorização/trava/exclusividade/AC/
> restauração por SHA; PC incapaz de disparar comandos.
> 15 testes JVM novos verdes (RED R81 reprovado, GREEN R83). APK candidato compilado
> e auditado (pins ORT+JNI conferem; heap só build-id). Matriz/plano A corrigidos
> e validados secos, sem disparar; B bloqueado. **Nenhuma variante promovida.**
> Compilado ≠ testado com dublês ≠ medido no Android.

## A. Tabela de decisão

| Item | Portão | Resultado |
|---|---|---|
| Admissão única (R83 §2) | global `true` propagado; rotas sem duplicar flag; lote+WAVs antes do 1o `load`; AC explícito | **PASSA** (15 testes `BatchR83` + validador offline RC 0) |
| Veredito por célula incl. última (R83 §2) | cruza resultado+`release` com identidade do lote; `aborted` em qualquer falha; `done` só 2/2; teto duro | **PASSA** (`c1` inválida zero 2o `load`; `c1 OK→c2` inválida zero `done`) |
| AC/bateria (R83 §2) | `BATTERY_PLUGGED_AC=1` true; USB=2/wireless=4/0/desconhecido false; null/-1 sem prova | **PASSA** (seam `interpretaBateria`) |
| Trava entre células (R81 preservada) | `OK`+identidade+purga+mem+ambiente; `aborted` sem `done` | **PASSA** (8 testes `BatchR81` preservados) |
| Parse/fronteira/plano A (R81 preservado) | `VmHWM` estrito; triagem `2935808`, teto `3145728`; `t400=false/null` | **PASSA** (13 testes `GateR81` preservados) |
| PID terminal (R81 preservada) | barreira real; sem close/purga com worker vivo; sem reset | **PASSA** (4 testes `EngineR81` preservados) |
| JVM granite-core | 306 testes | **305 PASSAM**; 1 falha pré-existente H0 (fixtures, idêntica R68/R79/R80/R81) |
| JVM app | 37 testes | **37 PASSAM** (15 R83 + 22 R81) |
| Build `assembleDebug` | zero ADB | **SUCCESSFUL** |
| APK candidato | `E7-R83-candidato.apk` 11280339 B, SHA-256 `56fdff3438d723c1268c95eb24eeaa3b26f0208477679c133edb6d5bd8ed6e79` | **SELADO, sem instalar** |
| Auditoria 3 `.so` | presença + pins | **3/3 conferem** (RC 0; heap só build-id) |
| Matriz/plano A | portão A corrigido, validado seco, sem disparar; B bloqueado | **PLANEJADOS** (nova revisão+janela exigidas) |
| Verificador offline | estrutura ok, campo bloqueado, PC incapaz de disparar | **PASSA** (RC 0, `campo_habilitado=False`) |

## B. Base, isolamento e pins

- `lab-isolado` copiado em leitura de `E7-R81` para `E7-R83` (sem reciclar
  saídas/caches: `build/`, `.gradle/`, `.kotlin/`, `.git/`, `.cxx/` removidos).
- Inventário fonte em [E7-R83-DIFF.txt](../evidencias/E7-R83/E7-R83-DIFF.txt):
  **97 → 98 arquivos**: +`GraniteE7R83BatchTest.kt`;
  M `GraniteE6R1Bench.kt` (93740 B `a829b135` → 107568 B `01c7f165`).
- Intactos: `GraniteEncoderTuning.kt`, pesos/janelas/bucket/`PRESERVE`/prepack/threads
  do editor/`accuracy_level`, `app/build.gradle` (`externalNativeBuild`). P4 segue
  opt-in (`pipeline_t400=false` idêntico ao P1 no plano A). P7 arquivada; sem P6/E8/E9.
- Brutos R82 preservados sem misturar com a correção PC; hashes auditados
  reaproveitados (13/13 do manifesto local); sem reprocessar áudio.
- Pins nesta rodada: `libonnxruntime.so` `f1caf544…7a32c` ✓;
  `libonnxruntime4j_jni.so` `2483a05b…0c6e` ✓;
  `libgranite_lab_heap.so` 5272 B, deltas de 20 B só em 736–755 (build-id) vs R81.
- WAVs: `de_de_1512.wav` 896684 B `b62e125c…468de4` ✓;
  `de_de_1520.wav` 875564 B `6cfefe38…51de64` ✓.
  Grafo `acc4` 2227877 B `68669a57…085c68` ✓;
  `.data` pin `9e7102e306fc91026ffd180c13e2a0bc027cfec1870a6cfb00c0dc1427090ce2`
  (1657409536 B; **correção do pin da matriz R81**).

## C. O que mudou no motor (defesa preservada, sem novo desenho)

- Guarda de PID terminal do motor preservada (recusa `load` antes de mutar,
  nenhum `catch` fecha com worker vivo, sem reset no mesmo PID).
- Sem mudar JNI, sem refatorar P4, sem reabrir desenhos do motor.

## D. O que mudou na bancada (mesmo validador/laco)

- Entrada: decisão única global `portao_a_explicito=true` (leitura estrita;
  tipo inválido aborta, sem fallback). Se global falso e alguma rota `true`,
  `contexto_ambiguo`; se global `true` e rota duplica, `flag_duplicada_na_rota`.
  Hot path sem opção inalterado.
- Lote inteiro + 2 WAVs validados antes da primeira carga: batch/nonce, 2 jobs,
  IDs distintos não vazios, `runs=1`, PID>0 e `proc_starttime` numérico>0, rotas
  R83 (P4 off, `intra=null`, `purga=true`, P1 on, HTP estrita, sem flag), WAV
  existência + SHA declarado==físico + pins 1512/1520 em ordem. Parcialmente
  inválido => zero `load`.
- Célula: modo propagado (sem reler flag da rota); rota com flag duplica;
  PID/proc em curso devem conferir com o lote; token efetivo é o esperado pelo
  despacho (nunca o calculado dentro da célula); pré-checagem R83 por célula.
- AC: só `BATTERY_PLUGGED_AC=1` é `true`; USB/wireless/0/desconhecido `false`;
  null/-1 sem prova. Fronteira antes de cada `load`; teto duro explícito.
- Despacho: `loopPortaoA` (mesmo decisor) com veredito final na última célula.
  `failed`/exceção/ausente/gravação/herdado/`VmHWM`/bateria/AC/terminal bloqueiam;
  sem retry; `aborted` com motivo/parou/não-iniciou; `done` só 2/2.

## E. Provas JVM (mesmos objetos da produção)

- `GraniteE7R83BatchTest` (15 testes, 0 falhas): rota válida sem duplicar;
  duplicada/inválida bloqueia; segunda rota inválida antes da 1a carga;
  terceiro malformado; IDs duplicados; PID/proc inválidos; WAV ausente/pin;
  AC USB/wireless/desconhecido; `c1` inválida zero 2o `load`;
  `c1 OK→c2` inválida (failed/null/não gravado/herdado/purga/`VmHWM`/triagem/
  teto/terminal) zero `done`; `c1 OK→c2 OK` único positivo; RED R81 vs GREEN R83;
  identidade e teto explícitos.
- `GraniteE7R81GateTest` (13) + `GraniteE7R81BatchTest` (8) +
  `GraniteE7R81EngineTest` (4) preservados verdes.
- Totais: core 306 (305 ✓ + H0 fixtures, idêntica R68/R79/R80/R81 — suite NÃO marcada
  verde; nenhuma falha nova); app 37/37 ✓. Logs+XMLs em `evidencias/E7-R83/`.

## F. Build, APK e auditoria física

- `:granite-core:testDebugUnitTest` RC 1 (só H0); `:app:testDebugUnitTest` RC 0;
  `:app:assembleDebug` RC 0 (`BUILD SUCCESSFUL`).
- `E7-R83-candidato.apk`: **11280339 B**,
  SHA-256 `56fdff3438d723c1268c95eb24eeaa3b26f0208477679c133edb6d5bd8ed6e79`
  (brutos+APK em `granite-lab/build/E7-R83-resultados-20261127/`). Sem instalar.
- ZIP físico RC 0, exatamente 3 `.so` em `lib/arm64-v8a/`: heap 5272 B
  (`b6032c51…`), ORT 23990744 B (pin ✓), JNI 111504 B (pin ✓).
  Heap vs R81: 20 B só no build-id (736–755); sem divergência de código.

## G. Custódia (somente registros locais, sem prova retrospectiva)

- TXT recebido preservado sem alterações (SHA `97bf…01fd46` confere).
- Brutos `E7-R82-matriz-A-20261128/` presentes (device+host, 13/13 hashes do
  manifesto local conferem na análise do parecer R82).
- Busca passiva por registros de aprovação da janela, hashes exatos,
  posse/liberação da trava `.../build/.travas-e7/aparelho-100_108_27_64_5555.lock`,
  alimentação AC efetiva e hashes pós-restauração: **não comprovado**.
  Status `force-stop` não equivale a restauração; tamanho remoto não substitui SHA.
- Identidades esperadas para eventual ordem separada de restauração (só após
  aprovação explícita de Gustavo e janela exclusiva): controle e6r23/12 APK
  `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4`;
  grafo original `acc0` `6bbefb7bf8c7b018f4b61bb1ee018c0c86efd4b61bb1e7159e5ae567ed9ec60`.
  Sem prova local de restauração; sinalizado como pendência operacional, sem
  resolver por ADB.
- Verificador offline `host/verificar-plano-R83.py` RC 0 (estrutura ok),
  `campo_habilitado=False`: sem autorização vinculada ao APK/grafo, sem trava
  cooperativa/exclusividade, sem prova de temperatura/AC, sem rota de
  restauração/validação por SHA — mesmo se abortar. PC incapaz de disparar
  comandos (nenhum `adb` ativo no runbook).

## H. Matriz/plano A (planejados, NÃO executados)

Ver [E7-R83-MATRIZ-A.md](../evidencias/E7-R83/E7-R83-MATRIZ-A.md) e
`granite-lab/build/E7-R83-resultados-20261127/host/planos/e7r83-a01-portao-A.json`
(validado seco, sem disparo): dois jobs, cada `runs=1`, P4 off, **sem terceiro WAV**;
SHAs dos WAVs, grafo `acc4` e `.data` da ordem PC R82; `.data` pinado no host.
Para eventual campo, exigir prova SHA remota ou registro anterior válido de
custódia inalterada antes de qualquer aceite; sem isso, reportar incompleto.
**Portão B bloqueado.** Campo exige nova revisão, nova ordem, aprovação explícita
dos SHAs exatos e janela exclusiva no OnePlus 15.

## I. Limitações e decisão

- Compilado ≠ testado com dublês ≠ medido no Android. Sem paridade ARM64, sem
  memória recuperada por ter chamado o JNI, sem tempo ganho, sem promoção de P4.
- H0 segue bloqueado por fixture ausente (fora do escopo); E8/E9 fora; P7 arquivada.
- Gates de fronteira não garantem ausência de pico futuro durante a inferência.
- **Decisão: pacote R83 selado no PC como correção do portão A; APK NÃO liberado
  para campo; campo (A ou B) só com revisão, nova ordem e nova autorização
  específica.** Relatado mesmo em bloqueio (campo `bloqueada_para_campo` no
  verificador offline).
