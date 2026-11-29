# PROMPT — Rodada T07 · Diagnóstico do Bloqueio Onnx RT (`DEF-ORT-001`), Inventário Real e Provisionamento Oficial

Você é o **executor** da campanha de testes do Whisper local do SIG Android no aparelho **PJA110 / SM8550** via ADB (`adb connect 100.114.88.45:5555`). **O usuário não vai tocar no celular.**

A **Fase A (Whisper.cpp) foi encerrada** com a aceitação da T06 (`revisoes/REVISAO-WHISPER-TESTES-T06.md`). **Esta é a Rodada T07** — abertura da **Fase B (Onnx RT)**, dedicada a diagnosticar completamente o bloqueio relatado pelo usuário (`DEF-ORT-001`), inventariar e provisionar oficialmente os pacotes ORT e NPU no sandbox do lab, e provar cada estado do fluxo antes do benchmark da T08.

---

## 0. Regras invioláveis (valem do início ao fim)

1. **Anti-wipe:** NUNCA rodar `adb uninstall`, `pm clear` ou `connectedDebugAndroidTest`/`connectedAndroidTest` contra `br.gov.sp.pcsp.launcher`. Só instrumentar `br.gov.sp.pcsp.whisperlab` / `.test` (`adb install -r` apenas no lab/test).
2. **Zero edição de produção:** NÃO alterar `app/src/main/**`, `app/src/main/cpp/**`, `NativeDependencyManager.kt`, pacotes nativos ou ZIPs. Código novo somente em `app/src/androidTest/**` (flavor `whisperlab`) e `docs/especialista/whisper/testes/scripts/`. **Sem correção de código de produção nesta rodada** — T07 é diagnóstico, provisionamento e prova.
3. **Zero publicação / git write:** NÃO commitar, NÃO dar push, NÃO publicar nada. Preservar 100% do WIP alheio.
   - **Ressalva obrigatória da revisão T06:** capturar `evidencias/T07/git-status-antes.txt` **antes** de criar qualquer arquivo da T07 e `evidencias/T07/git-status-depois.txt` **somente depois** de criar/atualizar **todos** os entregáveis da T07 (incluindo relatório, fichas, scripts e `evidencias/T07/INDEX.md`), imediatamente antes de gerar `manifestos/MANIFESTO-T07.sha256`.
4. **Não sobrescrever T01–T06:** evidências novas exclusivamente em `docs/especialista/whisper/testes/evidencias/T07/` e manifesto próprio em `docs/especialista/whisper/testes/manifestos/MANIFESTO-T07.sha256`.
5. **Zero troca silenciosa de motor/hardware (regra 10):** se o pedido for Onnx RT (CPU ou NPU/HTP), qualquer troca oculta para `Whisper.cpp`, para outro modelo (ex.: cair em `whisper-large-v3-turbo` sem consentimento) ou de NPU→CPU sem aviso explícito é **`FAIL`** + ficha `DEF-ORT-*`.
6. **Dado não medido é `NAO_MEDIDO` (regra 11) + ausência de log ≠ evidência (regra 7).**
7. **Vacinas do harness (obrigatórias desde T05/T06):**
   - **Driver único:** verificar antes de iniciar que não há outro `python.exe` ou `adb.exe` remanescente rodando a campanha (`Get-CimInstance Win32_Process`); encerrar por PID se houver.
   - **Validação de `adb exec-out`:** nunca confiar em `rc == 0` isolado; rejeitar saídas que comecem com `cat:`, `ls:`, `run-as:`, `No such file`.
   - **Caminhos com `files/` explícito e permissões `chown UID:GID` numérico** (nunca `chown <package>`) em qualquer manipulação root no sandbox do lab.
   - **Gate térmico completo antes de qualquer inferência:** bateria `< 38 °C`, skin `< 38 °C` e `thermal_status < 3`.
   - **Espaço em disco:** nunca deixar `/data` com menos de 1 GB livre (atualmente há ~647 GB livres).
   - **Sem números digitados à mão:** toda tabela do relatório deve ser gerada por script a partir dos JSONs/CSVs coletados.
8. **Relatório no formato exato de 10 itens do plano §8** (`relatorios/RELATORIO-WHISPER-TESTES-T07.md`).
9. **Parar ao fim da T07** após entregar o relatório e aguardar revisão antes da T08.

---

## A. Baseline já levantado pelo especialista + Pré-voo de confirmação

O especialista já executou uma diligência inicial por ADB no PJA110 (`100.114.88.45:5555`) e constatou o estado de partida abaixo — **use-o como hipótese verificada e salve o snapshot oficial em `evidencias/T07/00-prevoo/`**:

- **Modelos `ggml-*.bin` (Whisper.cpp):** presentes nos dois pacotes em `/sdcard/Android/data/<pkg>/files/whisper_models/` (`ggml-tiny.bin` 77.691.713 B, `ggml-base.bin` 147.951.465 B, `ggml-small.bin` 487.601.967 B, `ggml-large-v3-turbo.bin` 1.624.555.275 B).
- **Pacotes ORT (`files/ort-model/`):** **ausentes** tanto em `br.gov.sp.pcsp.launcher` quanto em `br.gov.sp.pcsp.whisperlab` (não há `active`, `versions/` nem `pacote-validado.json`).
- **Pacotes NPU (`no_backup/whisper-npu*`) e QAIRT (`no_backup/qairt/`):** **ausentes** nos dois pacotes.
- **Dependências nativas (`no_backup/native_dependencies/15-arm64-v8a/`):**
  - Presentes em `br.gov.sp.pcsp.launcher` (inclui `libonnxruntime.so`, `libonnxruntime4j_jni.so`, `libsig_whisper.so`, `libsig_npu_probe.so`, `libggml-htp-v81.so`).
  - **Ausentes em `br.gov.sp.pcsp.whisperlab`** (que tem apenas `files/whisperlab-libs/` com `libc++_shared.so`, `libomp.so` e `libsig_whisper.so` — **sem `libonnxruntime.so` nem `libonnxruntime4j_jni.so`**).
- **Preferências (`shared_prefs/whisper.xml`):**
  - `br.gov.sp.pcsp.launcher`: `whisper_engine_cpp=false` (**Onnx RT ativo por padrão**), `flash_attention=false`.
  - `br.gov.sp.pcsp.whisperlab`: `whisper_engine_cpp=true` (Whisper.cpp ativo por causa da Fase A), `beam_size=5`, `best_of=5`, `whisper_threads=4`, `vad_mode=none`.
- **Armazenamento:** ~647 GB livres em `/data` e `/sdcard`.

**Pré-voo obrigatório (`evidencias/T07/00-prevoo/`):**
1. Salvar `git-status-antes.txt` (`git rev-parse HEAD` + `git status --porcelain`).
2. Confirmar conectividade `100.114.88.45:5555`, bateria, temperatura (bateria + skin + `thermal_status`), `df -h /data /sdcard`, versão/SHA do APK do `launcher` e do `whisperlab`, listagem inicial de `files/`, `no_backup/` e `shared_prefs/whisper.xml` dos dois pacotes.
3. **NÃO alterar nada em `br.gov.sp.pcsp.launcher`** (somente leitura para inventário).

---

## B. Blocos obrigatórios da T07

### Bloco 1 — Diagnóstico completo de `DEF-ORT-001` (antes de provisionar ORT/NPU)

Objetivo: provar com evidência instrumentada todas as causas e ramificações do erro relatado pelo usuário: *“Instale ou ative `<modelo>` no Onnx RT pelo fluxo de arquivo antes de gravar.”*

1. **Auditoria das 3 sondas e do mapeamento de modelo (teste instrumentado no `whisperlab`):**
   - Medir `WhisperOrtModelCatalog.modeloParaPedido(<entrada>)` para:
     - os 4 rótulos oficiais de `officialModels()` (`"tiny"`, `"base"`, `"small"`, `"v3Turbo"`),
     - `null` e `""` (provar se cai em `whisper-large-v3-turbo` por legado),
     - um rótulo desconhecido (ex.: `"medium"` ou `"desconhecido"` — provar retorno `null`).
   - Para cada modelo mapeado, registrar: `conjuntoPara(m)` (5 arquivos + tamanhos esperados), `identity(m)`, `WhisperNpuModelos.contratoDe(m)` (`tipo`, `melBins`, `rotas`), e `WhisperOrtPackageFlow.estado(ctx, m)` + `WhisperOrtPackageFlow.estado(ctx)` (sem argumento!) + `WhisperOrtRoute.temPacote(ctx)` + `WhisperOrtPackageFlow.temVersaoInstalada(ctx, m)`.
2. **Reprodução controlada do bloqueio no Microfone Branco (`WhisperActivity.kt:4780-4839`):**
   - Com `whisper_engine_cpp=false` (Onnx RT selecionado), todos os 4 `ggml-*.bin` presentes em disco e `files/ort-model` ausente:
   - Disparar a rota do **microfone branco** para cada um dos 4 modelos (`tiny`, `base`, `small`, `v3Turbo`).
   - Capturar `status`, `resumo_text`, `terminal_text`, diálogo (se houver) e logcat. Provar que **4/4 modelos** emitem exatamente `"Instale ou ative <modelo> no Onnx RT pelo fluxo de arquivo antes de gravar."` (`WhisperActivity.kt:4806`) mesmo com `ggml-*.bin` baixado.
3. **Contraste nas outras duas rotas no mesmo estado (`ort-model` ausente, `whisper_engine_cpp=false`):**
   - **Rota ARQUIVO (`WhisperActivity.kt:2255-2296`):** despachar `F-CURTO.wav` para cada um dos 4 modelos; provar qual diálogo abre (`oferecerDownloadModeloOrt` com título `"Modelo ORT não instalado"` e botões `"Baixar <efetivo> (... MB)"` / `"Usar whisper.cpp"`), texto no `status`, e confirmar zero fallback silencioso para Whisper.cpp.
   - **Rota MICROFONE VERMELHO / ao vivo (`WhisperActivity.kt:5310-5349` → `WhisperOrtRoute.prepareLive:385-453`):** disparar para os 4 modelos (com `LivePcmSource` de fixture, sem captação ambiental); capturar a mensagem exata de recusa — primeiro **antes** de instalar nativas no lab (se falhar em `loadOrtRuntime`) e novamente **após** instalar nativas v15 no lab (ainda sem `ort-model`), para provar a mensagem distinta `"Prepare o pacote Onnx RT de <model> pela transcrição de arquivo: ..."` (`WhisperOrtRoute.kt:403`).

---

### Bloco 2 — Provisionamento oficial completo no sandbox do lab (`br.gov.sp.pcsp.whisperlab`)

Objetivo: deixar o sandbox do `whisperlab` com **100% dos insumos oficiais do Onnx RT (CPU + NPU)** instalados pelos próprios caminhos oficiais do app, verificados por tamanho e SHA-256, prontos para T07-Bloco 3 e T08.

> **Atenção:** todo provisionamento acontece **exclusivamente em `br.gov.sp.pcsp.whisperlab`**. Não tocar em `br.gov.sp.pcsp.launcher`.

1. **Dependências nativas v15 no `whisperlab`:**
   - Instalar via `NativeDependencyManager.install(ctx)` (ver `WhisperOrtInstalarNativasTest.kt` já existente no repo) ou verificar se já baixa do R2 e instala em `/data/user/0/br.gov.sp.pcsp.whisperlab/no_backup/native_dependencies/15-arm64-v8a/`.
   - Provar `NativeDependencyManager.isInstalled(ctx) == true` e `NativeDependencyManager.loadOrtRuntime(ctx).isSuccess == true` (com `libonnxruntime.so` e `libonnxruntime4j_jni.so` carregados).
2. **QAIRT (`sig-qairt-arm64-v8a-v1.zip`, ~53 MB):**
   - Instalar via `QairtDependencyManager.install(ctx)` (ver padrão em `WhisperOrtGpuR1Test.kt:90`).
   - Provar `QairtDependencyManager.isInstalled(ctx) == true` e conferir presença + tamanho de `libQnnHtp.so`, `libQnnHtpPrepare.so`, `libQnnHtpV73Stub.so` e `libQnnHtpV73Skel.so` em `no_backup/qairt/v1/lib/`.
3. **Pacotes ORT (4 modelos):**
   - Provisionar `whisper-tiny`, `whisper-base`, `whisper-small` e `whisper-large-v3-turbo` via `WhisperOrtModelDownload.baixarDoModelo(m, staging)` + `WhisperOrtPackageInstaller.install(staging, raizOrt, identity(m), conjuntoPara(m))` (ver padrão em `WhisperNpuR131ProvisaoTest.kt`).
   - Registrar para cada modelo: `versionKey`, tamanho em bytes, tempo de download/instalação, conteúdo de `pacote-validado.json`, e confirmar que o instalador valida tamanho + SHA-256 + fingerprint dos 5 arquivos.
4. **Pacotes NPU (4 modelos):**
   - `whisper-tiny` (FP16, ~117 MB): `WhisperNpuFloatInstalador.instalar(ctx, "whisper-tiny")` → confirmar `WhisperNpuFloatPacotes.estado(ctx, "whisper-tiny") is Pronto`.
   - `whisper-base` (FP16, ~201 MB): `WhisperNpuFloatInstalador.instalar(ctx, "whisper-base")` → confirmar `Pronto`.
   - `whisper-small` (W8A16, ~339 MB): `WhisperNpuFloatInstalador.instalar(ctx, "whisper-small")` → confirmar `Pronto`.
   - `whisper-large-v3-turbo` (W8A16 v3, ~987 MB): `WhisperOrtNpuPacote.instalar(ctx)` (ver `WhisperNpuR132TurboTest.kt` / `WhisperNpuR133TurboTest.kt`) → confirmar `WhisperOrtNpuPacote.verificarAgora(ctx) is Pronto` e `versao == "3"` (`pontaAPonta == true`).
   - **Se algum download oficial falhar** (rede, HTTP, SHA divergente, espaço): registrar a falha exata em evidência + ficha `DEF-ORT-*`, nunca improvisar artefato paralelo.
5. **Inventário pós-provisionamento (`evidencias/T07/02-inventario-pos-provisao/`):**
   - Salvar listagem completa com tamanhos e SHA-256 de `files/ort-model/` (`active` + `versions/*` + `pacote-validado.json`), `no_backup/native_dependencies/`, `no_backup/qairt/`, `no_backup/whisper-npu-float/`, `no_backup/whisper-npu-w8a16/` e `no_backup/whisper-npu/`.

---

### Bloco 3 — Prova de todos os estados do fluxo `WhisperOrtPackageFlow` e ativação entre modelos

Com os 4 modelos ORT e NPU provisionados no `whisperlab`, provar **cada estado e transição real**:

1. **Estado `Pronto` (4/4 modelos):**
   - Ativar cada modelo (`WhisperOrtPackageInstaller.ativar`) um por vez e provar que `WhisperOrtPackageFlow.estado(ctx, m)` retorna `Pronto(versionKey)` e `active` contém a `versionKey` correspondente.
2. **Troca de modelo já instalado (o segundo gatilho real de `DEF-ORT-001`):**
   - Com `active` apontando para `whisper-tiny`, consultar os outros 3 modelos (`whisper-base`, `whisper-small`, `whisper-large-v3-turbo`):
     - Provar que `temVersaoInstalada(ctx, outro) == true` e `WhisperOrtRoute.temPacote(ctx) == true`, **mas** `WhisperOrtPackageFlow.estado(ctx, outro)` retorna `Invalido("IDENTIDADE: ...")`!
     - **Rota ARQUIVO:** provar que abre o diálogo `oferecerAtivarModeloOrt` (`"Modelo ORT já instalado"` → `"Usar <efetivo> instalado"`), que ativar troca `active` e permite prosseguir.
     - **Rota MICROFONE BRANCO:** provar que **mesmo com `temVersaoInstalada(ctx, outro) == true`** (modelo ORT já baixado e validado em `versions/`!), o microfone branco **não oferece ativação** e bloqueia novamente com `"Instale ou ative <outro> no Onnx RT pelo fluxo de arquivo antes de gravar."`!
     - **Rota MICROFONE VERMELHO:** provar o comportamento exato ao tentar gravar com `outro` (mensagem `"Prepare o pacote Onnx RT de <outro> pela transcrição de arquivo: ..."`).
   - Repetir o cheque de `WhisperOrtPackageFlow.estado(ctx)` **sem argumento** quando `active` = `whisper-tiny` (provar que retorna `Invalido(IDENTIDADE)` porque o default é `whisper-large-v3-turbo`).
3. **Estados `Invalido` negativos controlados (sandbox do lab, com backup + restauração + SHA):**
   - Sobre uma cópia ou com backup íntegro de `files/ort-model` (restaurado e conferido por SHA ao final do sub-bloco):
     - `N1 — ATIVO_INVALIDO`: escrever chave inexistente em `files/ort-model/active`;
     - `N2 — SEM_MARCADOR`: mover `pacote-validado.json` do modelo ativo;
     - `N3 — MARCADOR_CORROMPIDO`: JSON inválido em `pacote-validado.json`;
     - `N4 — FINGERPRINT/TAMANHO`: truncar/alterar 1 byte de `encoder_model_int8.onnx` na cópia de teste.
   - Provar para N1–N4: código de recusa exato retornado por `WhisperOrtPackageFlow.estado`, comportamento da UI (erro explícito, sem crash/ANR, **sem fallback silencioso para Whisper.cpp**), e recuperação 100% após restauração.
4. **Smoke funcional pós-provisionamento (preparo para T08 — `F-CURTO.wav`, 1 rep por célula):**
   - Executar **8 células smoke** na rota ARQUIVO com `F-CURTO.wav` (`idioma=pt`, `threads=4`, gate térmico aplicado):
     - `whisper-tiny` × {`CPU`, `NPU`}
     - `whisper-base` × {`CPU`, `NPU`}
     - `whisper-small` × {`CPU`, `NPU`}
     - `whisper-large-v3-turbo` × {`CPU`, `NPU`}
   - **Obrigatório em cada célula:**
     - Provar o **EP/rota efetiva em runtime** (`ROTA_CPU` vs `ROTA_HTP` / `WhisperOrtHtpRota` logs + recibo) — se uma célula pedida em `NPU` rodar em `CPU`, marcar **`FAIL` (violação regra 10)** ou registrar o motivo explícito de recusa (`ADMISSAO_RECUSADA` / `QAIRT_AUSENTE` / etc.).
     - Registrar `t_total_ms`, RTF, texto transcrito, WER contra `ref-F-CURTO.txt` e confirmação de texto na tela.

---

## C. Entregáveis obrigatórios

1. **Relatório completo** em `docs/especialista/whisper/testes/relatorios/RELATORIO-WHISPER-TESTES-T07.md` seguindo **exatamente os 10 itens do plano §8**.
2. **Atualização da ficha `docs/especialista/whisper/testes/defeitos/DEF-ORT-001.md`** com todos os achados provados (causa raiz dupla: ausência de `ort-model` separado dos `ggml-*.bin` + `active` único por modelo que bloqueia branco/vermelho mesmo quando o modelo ORT já está instalado em `versions/`, taxas de reprodução, passos ADB, evidências e arquivo:linha exatos). **Sem correção de código.**
3. **Novas fichas `docs/especialista/whisper/testes/defeitos/DEF-ORT-00X.md`** para qualquer outro defeito encontrado (ex.: divergência `temPacote` vs `estado`, `oferecerModeloNaoSuportadoOrt` forçando turbo, falha de provisionamento, falha de NPU/HTP, fallback silencioso, etc.) + atualização de `docs/especialista/whisper/testes/defeitos/INDICE-DEFEITOS.md`.
4. **Evidências estruturadas** em `docs/especialista/whisper/testes/evidencias/T07/`:
   - `INDEX.md`
   - `00-prevoo/` (incluindo `git-status-antes.txt`)
   - `01-inventario-inicial/`
   - `02-bloco1-diagnostico/` (CSVs/JSONLs + logcats + capturas de status/diálogos)
   - `03-inventario-pos-provisao/` (manifestos, tamanhos, SHAs de ORT/NPU/QAIRT/nativas)
   - `04-bloco3-estados-e-smoke/` (JSONLs/CSVs dos estados, negativos N1–N4 e 8 células smoke CPU/NPU)
   - `git-status-depois.txt` (**capturado DEPOIS de todos os arquivos acima e do relatório estarem prontos**)
5. **Script analisador** em `docs/especialista/whisper/testes/scripts/t07_analisar.py` gerando automaticamente as tabelas do relatório (nenhum número digitado à mão).
6. **Manifesto SHA-256** em `docs/especialista/whisper/testes/manifestos/MANIFESTO-T07.sha256` cobrindo todos os entregáveis da T07, validado com 0 divergências.

---

## D. Critério de parada

Ao concluir todos os blocos, gerar o relatório, atualizar as fichas e validar o `MANIFESTO-T07.sha256` (com `git-status-depois.txt` refletindo todos os arquivos novos da T07), **pare e aguarde a revisão do especialista** antes de iniciar a Rodada T08 (benchmark completo Onnx RT).
