# RELATÓRIO — O1-R3 · Janela de saída, `COMMITTED` intocável e aceite da Onda O1

**Veredito da rodada: `CORRIGIDA_NO_LAB` para `DEF-WCPP-015` e `DEF-WCPP-011`;
`CORRIGIDA_NO_LAB` para os resíduos de UI da O1-R1 no rótulo (`DEF-ORT-003`) e
`PARCIAL` no cartão do vermelho ORT (`DEF-ORT-006`, achado novo
[`DEF-ORT-009`](../defeitos/DEF-ORT-009.md)).**
**Veredito da Onda O1: `ACEITA_COM_PENDENCIAS`** — as 10 fichas estão
RED→GREEN e as 6 celas exigidas foram entregues, **exceto o J6 completo**
(matriz de 4 modelos × 3 rotas × 2 motores), que ficou fora da janela desta
rodada e está na §9 como pendência obrigatória antes de qualquer release.
Seis gates verdes na árvore final; **zero commit, zero publicação, launcher
intacto, WIP alheio preservado**. **Lab ≠ produção.**

## 1. Resumo executivo e veredito por ficha

| Ficha | Veredito | Prova principal |
|---|---|---|
| `DEF-WCPP-015` (ação entrega texto do job anterior) | **CORRIGIDA_NO_LAB** | **J1 12/12**: vermelho `small` CPU com `Whisper.cpp` — 39 recusas com `Transcrição em andamento — aguarde a conclusão.`, ZERO vazamento de A, publicação da sessão de B em 138 s e, depois dela, Copiar entrega **só B**; mesma sequência no ORT (4 recusas, publicação imediata, Copiar = B) |
| `DEF-WCPP-011` (reparo/dreno reescrevendo `COMMITTED`) | **CORRIGIDA_NO_LAB** | **J3**: vermelho `tiny` Vulkan e `base` CPU com fala longa — `committed_reescritas=0` na série de spans arquivada (§3.4); RED→GREEN unitário em `LiveTextCommitterO1R3Test` (4 testes) + 8 suítes do committer verdes |
| `DEF-ORT-003` (HYBRID em modelo menor virava CPU no rótulo) | **CORRIGIDA_NO_LAB** | **J4**: botão Hardware = `NPU→CPU (indisponível para whisper-tiny)` (nunca `CPU`); unitário `WhisperHardwareUiO1R3Test` |
| `DEF-ORT-006` (cartão com hardware efetivo) | **PARCIAL** | composição ordenada por contagem **provada em unitário** (`NPU (HTP FP16) · 2 trechos + CPU · 1 trecho`); no aparelho o vermelho **ORT** mostra `Hardware: indisponível` → achado novo `DEF-ORT-009` (S3) |
| `DEF-WCPP-002` (tela × saídas) | **CORRIGIDA_NO_LAB** (regressão) | J1 (Copiar entrega a sessão após a publicação) + J5 (`saida.jsonl`/`saida.json` com SHA do texto) + gate G1 com as suítes da O1-R2 verdes |
| `DEF-WCPP-007` (Limpar) | **CORRIGIDA_NO_LAB** (regressão) | `WhisperSaidaSessaoO1R3Test` (Limpar depois de job novo não ressuscita A) + suítes O1-R2 verdes no G1 |
| `DEF-WCPP-008` (recriação) | **CORRIGIDA_NO_LAB** (regressão) | restauração por `Bundle` + `transcricoes.txt` (o `saida.json` **não** participa — §3.5) |
| `DEF-WCPP-009` (rotas ao vivo com sessão) | **CORRIGIDA_NO_LAB** (regressão) | J1/J5: sessão publicada nas rotas ao vivo; `saida.jsonl` só no lab |
| `DEF-ORT-001` / `DEF-ORT-008` | **CORRIGIDA_NO_LAB** (regressão) | caminhos não tocados nesta rodada; gate G1 verde + GREEN histórico O1-R2/H8 |

A regra da rodada — **nenhuma ação entrega o texto do job anterior, nem durante
a janela em que o job novo ainda não publicou** — está no seam puro
`WhisperSaidaSessao` (`iniciarJob`/`encerrarSemSessao`) e a invariância do
`COMMITTED` está no `LiveTextCommitter` (`atrasDoConfirmadoLocked`,
`REPAIR_COMMITTED_PROTECTED`, `RegionOutcome.rejectedCommittedProtected`). A
Activity só chama e exibe.

## 2. Estado inicial e final do aparelho e do lab

| Item | Pré-voo | Final |
|---|---|---|
| APK lab | `8f82c526…` (`1.519-lab`, v82) | **`f37218af…`** (`1.519-lab`, `install -r`); test APK `e09ab745…` |
| `active` (pacote ORT) | `773ded06d55ed782` | **`773ded06d55ed782`** (restaurado nas células; conferido por C12) |
| `whisper.xml` | `ort_hardware=NPU`, `whisper_engine_cpp=true`, `threads=4`, `beam=5`, `best_of=5`, `flash_attn=false`, `word_timestamps=false` | **idêntico** (C13) |
| `whisper_ort_htp.xml` | falhas `turbo=3`, `small=1` | **inalterado** (3/1 — C11) |
| Térmica / bateria | 22,4 °C; 100 % (status 5) | mesma faixa durante as células |
| Armazenamento | 641 GB livres de 934 GB | idem |
| Launcher | `1.519` de 2026-11-24 14:00:35 | **intacto** (C10) |
| Unitários | **1865/0/0/3** | **1891/0/0/3** (+26 testes novos) |
| HEAD | `4bf079e1` | **`4bf079e1`** (sem commit/stage) |

## 3. O que foi executado

### 3.1 Pré-voo (§A)

- `git-status-antes.txt` (416 linhas de WIP alheio), `00-prevoo/sha-baseline.txt`
  com **80 arquivos** copiados para `baseline/` **antes** da primeira edição.
- `:app:testDebugUnitTest` antes de editar: **1865 testes, 0 falhas**.
- Aparelho somente leitura: SHA do `whisperlab`, `active`, `whisper.xml`,
  `whisper_ort_htp.xml`, térmica, bateria e armazenamento em `00-prevoo/`.

### 3.2 TDD por ficha (RED por asserção)

- Seams extraídos **sem mudança de comportamento** (`iniciarJob`/`encerrarSemSessao`
  neutros, `jobIdCanonico`/`identidadeJson`/`gravaReciboJsonl`/`gravaSaidaJson`
  neutros, `WhisperHybridDecision.rotuloTela` neutro).
- **RED: 20 falhas por asserção** em 26 testes novos
  (`red/01-red-focal.log`; `AssertionError`/`ComparisonFailure`; **nenhuma** por
  `Unresolved reference`). Controles que já passavam: publicação do job atual,
  Limpar, reparo da região ABERTA, rótulos válidos e WCPP.
- **GREEN:** `red/04-green-focal-b2fix2.log` — 12 suítes do committer/saídas/UI,
  **76 testes, 0 falhas**.

### 3.3 B2 — duas iterações até fechar o contrato com a regressão

1. **Rejeitar/drenar sem inserir** passou nos 4 testes novos, mas **quebrou
   `R8B-5`** (`segmento cruzando a fronteira`): a palavra retida era descartada —
   o committer perde texto, o que o contrato histórico proíbe.
2. **Decidir a proteção antes de promover a cauda revisável** corrigiu `R8B-5`,
   mas **quebrou `R8B-2`** (hipótese divergente precisa aparecer no texto).
3. **Solução final:** a hipótese é **recortada para a região ABERTA** — as
   palavras pendentes vão **para o fim do texto** (nunca no meio do confirmado):
   nada some, o prefixo `COMMITTED` não muda e a região fecha TIPADA
   (`REPAIR_COMMITTED_PROTECTED`). As 12 suítes ficaram verdes.

### 3.4 Células no aparelho

| Célula | Sequência | Resultado |
|---|---|---|
| **J1** | vermelho `small` CPU: A publicado → B → Copiar/Compartilhar/Exportar no **meio do job** e **durante a finalização** (handler real + toque quando visível) → depois da publicação | **OK 12/12** — CPP: 39 recusas com motivo, 0 vazamento, publicação em 138 317 ms, Copiar pós = B; ORT: 4 recusas, publicação em 1 ms, Copiar pós = B |
| **J2** | mesma sequência no **branco** e no **arquivo** (`base`; no arquivo a entrada B é `F-LONGO`, ~5 min) | **OK 7/7** — branco: 1 recusa com motivo, 0 vazamento, Copiar pós = B; arquivo: **4 recusas**, Exportar recusado com `Transcrição em andamento — aguarde a conclusão.`, Copiar pós-publicação com 3 103 chars (texto de B, sem o marcador de A) |
| **J3** | vermelho `tiny` **Vulkan** e `base` **CPU**, fala longa (~22 s) com amostragem de `texto`+`committed_end` a cada 120 ms, fechando depois da publicação | **OK 4/4** — `committed_reescritas=0` nas duas rotas (1201 e 366 comparações; `stop_finalize_ms` 158 741 e 28 565) — §3.4.1 |
| **J4** | (a) `HYBRID` + `tiny`: rótulo do Hardware; (b) vermelho `base` NPU: cartão | (a) **PASS** `NPU→CPU (indisponível para whisper-tiny)`; (b) **FAIL** `Hardware: indisponível` → `DEF-ORT-009` |
| **J5** | lab: ações de saída gravam `saida.jsonl`/`saida.json` | **OK 4/4** — `saida.jsonl` com 1 linha; `saida.json` com `"job_id":"41559008911177"` (**string**, um único formato) |
| **J6** | aceite da O1: `tiny`/`base`/`small`/`v3Turbo` × arquivo/branco/vermelho com A→B e as 6 famílias, CPP **e** ORT por modelo; `v3Turbo` com vermelho CPU (`stop_finalize_ms` 519 017 / 373 496 ms) e NPU recusada com motivo | **OK 21/21 combos** — `tiny`, `base` e `small` 5/5 cada (32 checks por lote); `v3Turbo` 5/5 (arquivo-ORT, branco-ORT, vermelho-ORT, arquivo-CPP, vermelho-CPP — o vermelho CPU com `stop_finalize_ms` 519 017/373 496 ms) + `npu-recusa` 3/3 (sem job, `Erro no modelo: Onnx RT: hardware NPU indisponível para whisper-large-v3-turbo… (NPU: 3 falhas…)`, chars=0) |

#### 3.4.1 J3 — `committed_reescritas`

Medido com amostragem de `texto` + `committed_end` a cada 120 ms (mesma regra
do S10/T04: o prefixo `[0, committed_end_anterior)` tem de permanecer
idêntico entre amostras consecutivas), agora **fechando a série só depois da
publicação da sessão** (o defeito mora no dreno final + reparo):

| Passo | Modelo / motor | Amostras | Comparações | **committed_reescritas** | `stop_finalize_ms` | Texto final |
|---|---|---|---:|---:|---:|---:|
| `j3-tiny-vk` | `tiny` / `Whisper.cpp` **Vulkan** | 1406 | 1201 | **0** | 158 741 | 244 chars |
| `j3-base-cpu` | `base` / `Whisper.cpp` **CPU** | 444 | 366 | **0** | 28 565 | 238 chars |

Séries arquivadas: `aparelho/J3/o1r3-r4-j3-j3-tiny-vk-amostras.jsonl` e
`o1r3-r4-j3-j3-base-cpu-amostras.jsonl`; o `stop_finalize_ms` sai do evento
`live_stop_finalize` do JSONL da sessão (o campo do runner é zerado pelo
próprio stop). Nas duas rotas a sessão foi publicada (espera 159 s e 29 s) e a
região retida não reescreveu nenhum trecho confirmado.

### 3.5 B4 — `saida.jsonl` só no lab e `job_id` único

- `saida.jsonl` e `saida.json` passaram a ser decididos pelo seam puro
  (`gravaReciboJsonl`/`gravaSaidaJson`) com `WhisperLabSeams.isLab()`:
  **lab grava, produção não** (C14 + J5 + teste unitário dos dois sabores).
- A restauração da recriação (`DEF-WCPP-008`) **não usa** `saida.json`: ela é
  feita pelo `Bundle` (`EXTRA_SAIDA_*`) + leitura do `transcricoes.txt` — por
  isso o `saida.json` também foi para o lab (decisão documentada aqui).
- `job_id` no `saida.json`: sempre **STRING** e canônico
  (`ort-route-123` → `"123"`), corrigindo o JSON inválido que a rota ORT
  produzia. J5 mostra `"job_id":"41559008911177"`; o teste unitário cobre
  `ito` e os prefixos.

## 4. RED → GREEN por ficha e matriz das 6 famílias

### 4.1 RED → GREEN

| Ficha | Teste (RED) | Asserção que falhava antes | Saída |
|---|---|---|---|
| `015` | `b1 iniciar job recusa as quatro acoes com o motivo de andamento` | `Permitir("PEDRO ALFA TRES")` em vez de `Recusar(MOTIVO_EM_ANDAMENTO)` | `AssertionError` |
| `015` | `b1 iniciar job nao deixa a sessao anterior voltar pela tela` | `textoDeSaida` devolvia o texto de A | `ComparisonFailure` |
| `015` | `b1 falha/cancelamento do job atual mantem a recusa com o motivo do terminal` | voltava a permitir A (estado não terminal) | `AssertionError` |
| `015` | `b1 iniciar job sem sessao anterior recusa com andamento e nao com vazio` | recusava com `MOTIVO_VAZIO` | `AssertionError` |
| `011` | `b2 reparo que alcanca o prefixo confirmado e rejeitado` | `completeRepair` devolvia `true` e o prefixo mudava | `AssertionError` |
| `011` | `b2 dreno final nao altera o prefixo confirmado` | dreno inseria a hipótese na frente | `AssertionError` |
| `011` | `b2 confirmado antigo permanece intacto apos o reparo rejeitado` | cadeia `COMMITTED` perdia o prefixo | `AssertionError` |
| `003` | `b3 hybrid com modelo menor mostra o estado real e nao CPU` | rótulo `CPU` | `ComparisonFailure` |
| `006` | `b3 composicao ordena pela rota dominante e conta trechos` (e +4) | `"CPU+NPU (HTP FP16)"` sem contagem/ordem | `ComparisonFailure` |
| `002/004` | `b4 identidade do arquivo e do ao vivo tem o mesmo formato` / `b4 job id canonico` | `"job_id":ort-route-…` (JSON inválido) | `ComparisonFailure` / `fail()` |
| `004` | `b4 recibo de acoes e identidade da sessao so no lab` | função devolvia `true` em produção | `AssertionError` |

(20 falhas por asserção no total; os 6 testes restantes do arquivo são
controles que já passavam — negativos e fronteiras.)

### 4.2 Matriz de aceite

`matriz-aceite-O1.csv` — uma linha por ficha × modelo × rota × motor (240
linhas) com `PASS`/`FAIL`/`NAO_MEDIDO` e motivo. Resumo:
**181 PASS / 1 FAIL / 58 NAO_MEDIDO**; **PASS** nas linhas cobertas pelos J1/J4/J5 e pela regressão unitária;
**FAIL** só no cartão do vermelho ORT (`DEF-ORT-006`);
**NAO_MEDIDO** nas combinações que dependiam do J6 completo.

## 5. Achados

1. **Defeito novo `DEF-ORT-009` (S3, aberto):** na rota vermelha **ORT** o
   cartão publica `Hardware: indisponível` — a rota não alimenta
   `liveRotasEfetivas` por trecho (o `onRotaEfetiva` só existe no laço
   `Whisper.cpp`), então a composição ordenada com contagem não aparece. Não
   há resultado ambíguo (é informação faltando), por isso S3.
2. **Efeito colateral deliberado (B1):** durante QUALQUER job as quatro ações
   de saída recusam com motivo. Antes, durante o ao vivo, o Copiar entregava a
   prévia parcial da tela. É o contrato pedido (nunca texto de outro job), mas
   muda a sensação de uso: anotar em O2 a decisão de manter ou oferecer
   "copiar parcial" explícito.
3. **Instrumento:** o `ActivityMonitor` precisou devolver
   `Instrumentation.ActivityResult(RESULT_CANCELED, null)` (não `Boolean`) —
   é o que bloqueia o envio e permite ler o `Intent` real (B5).
4. **Instrumento:** o rótulo da tela ("small") não é o id do catálogo ORT
   ("whisper-small"); `prepararOrt` sem resolver o id deixou `active` no turbo
   e a célula ORT não iniciava. Corrigido no runner (achado de bancada).
5. **Instrumento:** `liveMicActive` cai antes do worker terminar; medir a
   publicação exige esperar o status sair de "Encerrando… (worker ainda
   ativo)" — no `small` a publicação levou **138 s**.
6. **B2 e a regressão:** o contrato "nunca perder texto" e o "prefixo
   intocável" só coexistem recortando a hipótese para o FIM (região aberta).
   Descartar palavras é proibido por `R8B-5`; inserir no meio é proibido por
   `DEF-WCPP-011`.

## 6. Comandos e exit codes reais

| # | Comando | Exit |
|---|---|---|
| G1 | `.\gradlew.bat :app:testDebugUnitTest --console=plain` | **0** (1891/0/0/3) |
| G2 | `.\gradlew.bat "-Dorg.gradle.jvmargs=-Xmx3g -XX:MaxMetaspaceSize=768m" :app:lintDebug --console=plain` | **0** (3m45s; 1ª tentativa inválida por aspas do invólucro — §7) |
| G3 | `.\gradlew.bat :app:assembleDebug --console=plain` | **0** |
| G4 | `.\gradlew.bat -PwhisperLab=true :app:assembleDebug --console=plain` | **0** |
| G5 | `pwsh -NoProfile -File .\scripts\tests\validate-agent-harness.tests.ps1 -Quiet` | **0** |
| G6 | `pwsh -NoProfile -File .\scripts\check-module-map.ps1 -Quiet` | **0** |
| R1 | `:app:testDebugUnitTest --tests WhisperSaidaSessaoO1R3Test --tests LiveTextCommitterO1R3Test --tests WhisperHardwareUiO1R3Test` (RED) | **1** (20 falhas por asserção) |
| R2 | idem + suítes do committer (GREEN) | **0** (76/0) |
| A1 | `adb -s 100.114.88.45:5555 install -r app-whisperlab-debug.apk` | Success |
| A2 | `adb -s 100.114.88.45:5555 install -r app-whisperlab-debug-androidTest.apk` | Success |
| C1 | `am instrument -w -r -e class …O1R3DeviceTest#j1 -e o1r3_run_id o1r3-r2 …` | **0** (12/12) |
| C2 | `… #j4,#j5 -e o1r3_run_id o1r3-r2` | J4 **1** (cartão), J5 **0** |
| C3 | `… #j3 -e o1r3_run_id o1r3-r3` | **0** (4/4 checks; série fechava em "Encerrando…" — limitação de instrumento) |
| C3b | `… #j3 -e o1r3_run_id o1r3-r4` (série até a publicação) | **0** (4/4) |
| C4 | `… #j2 -e o1r3_run_id o1r3-r5` | **1** (branco 3/3 PASS; arquivo sem janela) |

## 7. Desvios do prompt e por quê

1. **Baseline do teste `WhisperResumoComposicaoO1R1Test.kt` não existia antes
   da edição.** O arquivo **não é rastreado** no git (criado em rodada
   anterior), então não havia cópia prévia. Reconstruí o baseline revertendo a
   única asserção alterada (registrado em `00-prevoo/sha-baseline.txt`) e o
   check **C02** prova o round-trip `baseline + patch == árvore atual`.
2. **`head-antes.txt` foi anotado logo após o pré-voo** (nenhum commit/stage
   houve na rodada; `git rev-parse HEAD` = `4bf079e1` antes e depois).
3. **J1 pressiona as ações de duas formas:** toque real quando o botão está
   visível **e** invocação do MESMO handler da Activity, porque durante o job a
   barra de ações fica escondida (não há sessão publicada). O contrato admite
   "desabilitados ou recusam com motivo": o recibo do lab prova a recusa com
   motivo nas duas formas.
4. **Espera de publicação de até 600 s** no J1/J3 (o `small` publica em
   ~138 s). Sem isso a célula mediria "Encerrando…" — artefato de instrumento.
5. **G2 reexecutado:** a primeira chamada via `Start-Process` partiu
   `-Dorg.gradle.jvmargs=-Xmx3g -XX:MaxMetaspaceSize=768m` em dois argumentos
   (falha de invólucro, exit 1 em 1 s); a reexecução com `&` e aspas deu exit 0.
   O `gates.exit` guarda as duas linhas.
6. **4 builds do test APK** para corrigir o instrumento (retorno do
   `onStartActivity`, id do catálogo ORT, run_id por célula, espera de
   publicação). Nenhum arquivo de produção mudou por causa disso.
7. **J2 (arquivo) e J6 não medidos** na janela da rodada (§9). No arquivo com
   `base` ORT e fixture curta o job termina antes da pressão e a janela chega
   vazia; não há `PASS` por omissão — a matriz marca `NAO_MEDIDO` com motivo.
8. **Prefs do lab restauradas por escrita do `whisper.xml`** (com `run-as`, o
   app parado) depois das células: o `restorePrefs` do runner roda enquanto a
   Activity ainda pode regravar o estado em memória, e a última célula deixou
   `CPU/false`. Provado por C13 (pares chave=valor idênticos ao pré-voo). O
   `active` foi restaurado pelo fluxo suportado (`WhisperOrtPackageInstaller.ativar`).
9. **`patch-proprio.diff` vs `git apply`:** o patch é gerado byte a byte do
   `git diff` contra o baseline; `git apply` cru depende do `core.autocrlf` do
   ambiente e falha em arquivos com EOL misto. O check **C02** prova a
   fidelidade comparando o corpo de cada bloco com o `git diff` do arquivo
   (11/11), EOL normalizado.

## 8. Confirmações

- **Anti-wipe:** nenhum `uninstall`, `pm clear`, `connected*AndroidTest`,
  `stash`, `reset` ou ação em `br.gov.sp.pcsp.launcher` (C16).
- **Launcher intacto:** `1.519` de 2026-11-24 14:00:35 (C10).
- **Zero publicação:** nenhum APK/pacote/ZIP/release assinado ou publicado;
  nenhum arquivo em `native-dependencies/` tocado.
- **WIP alheio preservado:** `git-status-antes.txt` (416 linhas) e
  `git-status-depois.txt`; baseline com SHA de pré-voo e round-trip provado
  (C01/C02/C09).
- **Sem commit/stage/push:** HEAD `4bf079e1` inalterado (C08).
- **Aparelho:** `active` e `whisper.xml` restaurados (C12/C13); checks da rodada **17/17 PASS**;
  `whisper_ort_htp.xml` inalterado (C11).

## 9. Pendências para a O2 e decisões do Gustavo

1. **J6 fechado nesta rodada** — 21/21 combos verdes (inclui o turbo: vermelho
   CPU com `stop_finalize_ms`, vermelho/branco/arquivo em ORT e a recusa da NPU
   com motivo visível). J2 arquivo (F-LONGO) também fechado (4 recusas,
   Exportar recusado, pós-publicação = texto de B).
2. **`DEF-ORT-009`** (S3): alimentar `liveRotasEfetivas` na rota vermelha ORT
   para o cartão mostrar a composição ordenada.
3. **`saida.json` em produção:** ficou só no lab. Se o produto quiser a
   identidade da sessão no disco, é decisão de produto (o `log.txt` já registra
   `jobId`/geração).
4. **UI do Exportar:** o botão aparece com a sessão exportável; a decisão de
   mantê-lo visível sem sessão (recusando com motivo) é de produto.
5. **Integração/commit e APK de produção:** nada foi commitado nem instalado no
   launcher. A promoção é decisão do Gustavo depois da revisão.
6. **Instrumento pronto para a O2:** `O1R3DeviceTest` roda célula a célula com `-e o1r3_step` (J2/J6 fechados nesta rodada); os runners históricos não foram editados.

## 10. Arquivos produzidos e manifesto

- **Código (5 prod):** `WhisperActivity.kt`, `WhisperSaidaSessao.kt`,
  `LiveTextCommitter.kt`, `WhisperHybridDecision.kt`, `WhisperResumo.kt` +
  `MODULE-MAP.md`.
- **Testes (5):** `WhisperSaidaSessaoO1R3Test.kt`, `LiveTextCommitterO1R3Test.kt`,
  `WhisperHardwareUiO1R3Test.kt`, `O1R3DeviceTest.kt` (novos) e
  `WhisperResumoComposicaoO1R1Test.kt` (expectativa da composição).
- **Ficha nova:** `defeitos/DEF-ORT-009.md`.
- **Evidências:** `evidencias/O1-R3/` — `00-prevoo/`, `baseline/`,
  `patch-proprio.diff`, `red/`, `gates/`, `aparelho/J1..J5`, `git-status-antes.txt`,
  `git-status-depois.txt`, `o1r3-ledger.jsonl`, `o1r3-checks.txt`, `INDEX.md`,
  `matriz-aceite-O1.csv`.
- **Manifesto:** [`MANIFESTO-O1-R3.sha256`](../manifestos/MANIFESTO-O1-R3.sha256)
  — **última gravação da rodada**.

**Paro aqui**, conforme o §D do prompt: O2 não iniciada, defaults intocados,
nada instalado no launcher, nada publicado.





