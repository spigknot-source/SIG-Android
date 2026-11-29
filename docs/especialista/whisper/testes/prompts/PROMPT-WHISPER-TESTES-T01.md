# PROMPT — Rodada T01 · Whisper.cpp · Abertura, provisionamento, harness automatizado, matriz smoke e sonda do bug de texto

> Você é o **executor**. O especialista (orquestrador) revisará seu relatório antes de liberar a T02.
> Esta é uma rodada **longa** de **teste e diagnóstico**. Você **não corrige** código de produção.
> O usuário **não vai tocar no celular**: tudo é feito por ADB a partir do PC.

---

## 0. Leia antes de começar

1. Plano mestre: `D:\Projetos\SIG\docs\especialista\whisper\testes\planos\PLANO-TESTES-WHISPER.md`
   (regras invioláveis §3, estrutura de pastas §4, fixtures §5, métricas/oráculos §6, relatório §8).
2. Guia do repositório: `D:\Projetos\SIG\AGENTS.md` e `MODULE-MAP.md`.
3. Insumos da campanha anterior (ao vivo), para reaproveitar e **não** reinventar:
   - runner ao vivo: `app/src/androidTest/java/br/gov/sp/pcsp/launcher/R05LiveMatrixTest.kt`
   - analisador: `docs/especialista/microfones/evidencias/R02/analyze_live_metrics.py`
   - fixtures ao vivo (fora do git): `C:\Temp\sig-live-fixtures\` (c1–c4 + `refs_c*.txt`)
   - comandos de build/instalação do lab já usados: `docs/especialista/microfones/relatorios/R06a_RELATORIO.md`
     e `R06b_RELATORIO.md`
4. Infra do laboratório a inspecionar (leia, não altere produção):
   - `app/src/whisperlab/java/br/gov/sp/pcsp/launcher/WhisperLabSeams.kt` e `WhisperLabDrive` (como o
     lab recebe parâmetros: mídia injetada `injectedMediaUri`, PCM ao vivo `injectedLiveSource`,
     gravação injetada `injectedRecordingSource`, threads, backend forçado, modelo pedido, eventos JSONL)
   - `WhisperLabFixtureProvider` (onde o lab procura as fixtures de mídia)
   - `scripts/whisper-lab-instalar.py` (provisionamento do lab já existente)
   - runners de arquivo já existentes para reaproveitar: `WhisperJobChainRealTest.kt`,
     `WhisperCpuAbR105Test.kt`, `WhisperEspecialSeletores2Test.kt`, `WhisperLabThreadsPedidoTest.kt`

### Armadilhas conhecidas (não repita)
- O lab carrega `files/whisperlab-libs/libsig_whisper.so`; instalar APK **não** troca essa lib. Registre o
  SHA-256 da `.so` efetivamente carregada em toda célula (produção v15 =
  `e937ed6b0737cd5c2ca123a19817e21b74846f43517c25f035de94af4f9e0723`).
- `adb exec-out run-as <pkg> cat <arq>` devolve rc=0 mesmo quando o arquivo não existe (o erro vai para o
  stdout). Valide o conteúdo, rejeite prefixos `cat:`/`ls:`/`run-as:`.
- ADB por Wi-Fi já truncou transferências grandes. Para arquivos > 50 MB você pode usar o USB `1164a04`
  **se ele aparecer em `adb devices`** (é o mesmo aparelho); registre qual transporte usou.
- `run-as` não consegue ler `/sdcard`; para gravar em sandbox a partir do sdcard use `su -c` (root Magisk
  disponível) e depois ajuste dono/permissão (`chown <uid>:<gid>` numérico).
- ColorOS pode congelar o processo quando a tela muda de estado. Mantenha a tela ligada e desbloqueada
  durante as células (`input keyevent KEYCODE_WAKEUP`, `wm dismiss-keyguard`, `svc power stayon true`
  se disponível) e registre o estado da tela.
- Ausência de log não é evidência: prove que o instrumento captaria o evento antes de concluir que ele
  não ocorreu.
- Se um build/instalação falhar (`RC != 0`), **aborte** as células seguintes — senão elas rodam binário velho.

---

## 1. Regras invioláveis desta rodada

- **Aparelho:** `adb connect 100.114.88.45:5555` → serial `100.114.88.45:5555` (PJA110 / SM8550).
- **Anti-wipe:** nunca `adb uninstall`, `pm clear`, `connectedDebugAndroidTest`/`connectedAndroidTest`
  contra `br.gov.sp.pcsp.launcher`. Launcher só com `adb install -r`; se aparecer
  `INSTALL_FAILED_UPDATE_INCOMPATIBLE`, pare e reporte. Instrumentação só via
  `am instrument` no pacote `br.gov.sp.pcsp.whisperlab.test`.
- **Sem correção de produção:** proibido editar `app/src/main/**` (Kotlin, C++, recursos),
  `NativeDependencyManager.kt` e pacotes nativos. Permitido: criar/editar testes em
  `app/src/androidTest/**` e scripts em `docs/especialista/whisper/testes/scripts/`. Se precisar
  mexer em `app/src/whisperlab/**`, justifique no relatório e mantenha o mínimo.
- **Sem publicação, sem commit, sem push.** Preserve WIP alheio: registre `git status --porcelain` e o
  SHA-256 dos arquivos já modificados **antes** de começar e **no fim**; o seu diff só pode conter
  arquivos de teste/scripts/documentos desta campanha.
- **Downloads autorizados:** apenas modelos oficiais do R2
  `https://pub-6476622beda24c82875cb84f11f660ea.r2.dev/models/whisper/<arquivo>`, baixados no PC e
  enviados por ADB, conferindo tamanho (e SHA-256 registrado). Nada de terceiros.
- **Sem áudio real de ocorrência.** Fixtures sintéticas ou de domínio público (licença registrada).
  Áudio fica em `C:\Temp\sig-whisper-testes\` (fora do git).
- **Documentos:** tudo o que você produzir vai para
  `D:\Projetos\SIG\docs\especialista\whisper\testes\` na subpasta do tipo (ver plano §4).
  Nada de documento solto na raiz, no Desktop ou em `docs/` fora desta árvore.

---

## 2. Estado do aparelho observado pelo especialista (24/11/2026 ~18:30) — confirme

- Instalados: `br.gov.sp.pcsp.launcher` (versionName `1.519`, versionCode 82, APK SHA-256
  `3F083F72A3232F4D09DE2E4BBE7E5672A82BEBD90C67EEE4930BE1937736C4A2`, instalação limpa às 16:00 → uid
  `u0_a532`) e `br.gov.sp.pcsp.whisperlab.test`. **O app `br.gov.sp.pcsp.whisperlab` não está instalado.**
- Pacote nativo v15 do launcher provisionado manualmente com root em
  `/data/user/0/br.gov.sp.pcsp.launcher/no_backup/native_dependencies/15-arm64-v8a` (`.installed`=15).
  Verifique o SHA-256 de cada `.so` contra o `manifest.json` do ZIP
  `native-dependencies/build/sig-android-dependencies-v15-arm64-v8a.zip`.
- Modelos ggml do launcher em `/sdcard/Android/data/br.gov.sp.pcsp.launcher/files/whisper_models/`:
  `ggml-tiny.bin` (77.691.713 B), `ggml-base.bin` (147.951.465 B), `ggml-small.bin` (487.601.967 B).
  **Falta `ggml-large-v3-turbo.bin`** (esperado 1.624.555.275 B).
- Hardware oferecido pelo Whisper.cpp na UI (`WhisperActivity.kt` enum `WhisperBackend`):
  `CPU`, `GPU (Vulkan)`, `GPU (OpenCL)`. O OpenCL é recusado por desenho para `large/turbo` em Adreno A7x
  (`app/src/main/cpp/whisper_jni.cpp` ~1788-1802) — confirmar no aparelho.

---

## 3. Frentes da rodada

### Frente A — Pré-voo e linha de base (obrigatória, antes de qualquer alteração)
1. `adb connect`, `adb devices -l`, propriedades (`ro.product.model`, `ro.build.version.release`,
   `ro.soc.model`), uptime, bateria/temperatura (`dumpsys battery`), térmica (`dumpsys thermalservice`),
   armazenamento livre (`df -h /data /sdcard`), root (`su -c id`).
2. Pacotes instalados, `versionName/versionCode`, `firstInstallTime/lastUpdateTime`, SHA-256 do
   `base.apk` instalado vs. `app/build/outputs/apk/debug/app-debug.apk`.
3. Inventário com tamanho + SHA-256 de: pacote nativo do launcher, modelos ggml, sandboxes do lab (se houver).
4. `git status --porcelain` + SHA-256 dos arquivos já modificados (WIP alheio).
5. Salvar tudo em `evidencias/T01/00-prevoo/` e resumir no relatório.

### Frente B — Provisionamento completo (Whisper.cpp)
1. **Launcher:** baixar `ggml-large-v3-turbo.bin` no PC (`C:\Temp\sig-whisper-testes\models\`), conferir
   1.624.555.275 B, calcular SHA-256, enviar para a pasta de modelos do launcher e ajustar dono/permissão
   iguais aos outros modelos (`u0_a532`/`ext_data_rw`, 660). Registrar SHA-256 de todos os 4 modelos.
2. **Laboratório:** compilar e instalar o flavor `whisperlab` + APK de instrumentação com os comandos já
   validados na campanha `microfones` (ex.: `.\gradlew.bat -PwhisperLab=true :app:assembleDebug
   :app:assembleWhisperlabDebugAndroidTest`; confirme o comando exato nos relatórios R06a/R06b).
   Logs de build em arquivo; no relatório só status e erros filtrados.
3. Provisionar o lab: `files/whisperlab-libs/` com as `.so` do pacote v15 (SHA de `libsig_whisper.so`
   = `e937ed6b…0723`) e os 4 modelos ggml no caminho que o lab lê (descubra em `WhisperLabDrive`/
   `expectedModelPath`/`scripts/whisper-lab-instalar.py`; prefira cópia por root a novo download).
4. Prova de provisionamento: uma transcrição de fumaça (tiny, CPU, `F-CURTO`) no lab **e** a tela do
   launcher listando os 4 modelos como instalados (dump de UI + screenshot).

### Frente C — Fixtures (plano §5)
1. Criar `F-CURTO` (10–15 s), `F-LONGO` (~300 s), `F-PAR-A`, `F-PAR-B` (8–12 s, conteúdos totalmente
   diferentes) e `F-SILENCIO` (10 s silêncio digital + 10 s ruído leve), PT-BR, 16 kHz mono PCM16 WAV.
   Cada fixture de fala deve conter **palavras-marcadoras únicas** (ex.: “código ALFA-SETE”,
   “protocolo BRAVO-TRÊS”) que provem de qual fixture veio o texto exibido.
2. Gerador preferido: o mesmo usado nas fixtures da campanha `microfones` (descubra no relatório R02);
   registrar ferramenta, voz e versão. `F-LONGO` pode ser composto por trechos com pausas naturais.
3. Referências em `fixtures/ref-<ID>.txt`; manifesto `fixtures/MANIFESTO-FIXTURES.md` com SHA-256, duração
   exata, sample rate, origem/licença. Áudio em `C:\Temp\sig-whisper-testes\fixtures\` (fora do git).
4. Enviar as fixtures para o local que o lab consome (`WhisperLabFixtureProvider`) e para
   `/sdcard/Download/sig-testes/` (para a sonda de produção).

### Frente D — Harness automatizado (reutilizável nas rodadas seguintes)
Construa um harness que rode **sem mão humana** e seja reaproveitado em T02–T05:

1. **Runner de arquivo pronto** (androidTest no flavor `whisperlab`), parametrizado por argumentos de
   instrumentação: `fixture`, `model` (`tiny|base|small|v3Turbo`), `backend` (`cpu|vulkan|opencl`),
   `threads`, `beam`, `bestOf`, `flashAttention`, `lang`, `runId`, `cold` (bool). Reaproveite os runners
   existentes; não duplique infraestrutura que já existe.
2. Saída por célula (JSON em `files/art-lab/` do lab, puxado para `evidencias/T01/celulas/<runId>/`):
   - tempos: `t_load_ms`, `t_transcribe_ms`, `t_total_ms`, duração do áudio, RTF;
   - backend **efetivo** (não o pedido) + detecção de fallback silencioso, threads efetivas,
     beam/best_of/FA efetivos, SHA da `.so` carregada, modelo efetivo (arquivo e SHA);
   - **as cinco fontes do texto** do oráculo (plano §6.3): tela (`live_transcript_text`), arquivo de saída,
     resultado nativo/JSONL, clipboard após Copiar, `resumo_text` + `status`;
   - PSS pico, temperatura início/fim, status terminal, erros.
3. **Driver de host** em `scripts/` (Python ou PowerShell) que: valida pré-condições (pacotes, SHA da
   `.so`, modelos, fixtures), executa a lista de células com timeout por célula, aplica resfriamento entre
   células pesadas (bateria ≤ 38 °C), coleta e valida os arquivos (sem o falso rc=0), calcula WER/CER
   contra `ref-*.txt` e gera `benchmarks/*.csv` + `.md`. Aborta se build/instalação falhou.
4. **Sonda de UI de produção** em `scripts/`: lê a tela do launcher via `uiautomator dump`
   (`live_transcript_text`, `status`, `resumo_text`, `output_file_name`, `terminal_text`) e grava
   screenshot (`screencap -p`) — usada pela Frente F.
5. Teste do próprio harness: rodar 1 célula 2× e provar que os números e o texto são lidos corretamente
   (inclui um caso negativo deliberado, ex.: fixture inexistente → `BLOQUEADO`, não `PASS`).

### Frente E — Matriz smoke Whisper.cpp (4 modelos × 3 hardwares)
1. Para cada `model ∈ {tiny, base, small, v3Turbo}` × `backend ∈ {CPU, Vulkan, OpenCL}` com `F-CURTO`
   e os **padrões do produto** (os que a UI usa hoje: confirme beam/best_of/FA/threads no código):
   1 execução fria + 2 quentes. **12 células.**
2. Para cada célula: status (`PASS`/`FAIL`/`RECUSADO`/`TIMEOUT`/`BLOQUEADO`), tempos, RTF, WER/CER,
   backend efetivo, veredito do oráculo de texto. Uma recusa por desenho (ex.: OpenCL × v3Turbo) deve
   vir com a mensagem exibida ao usuário e a linha de código responsável.
3. Validação do caminho longo (prévia, **não** é o benchmark oficial): `F-LONGO` em `tiny` e `base` na CPU,
   1 execução cada.
4. Tabela em `benchmarks/BENCH-WHISPER-T01-SMOKE.md` (+ `.csv`). Atenção especial aos modelos de menor
   qualidade (`tiny`, `base`): registre a qualidade mesmo quando ela for ruim — isso é dado, não falha do teste.

### Frente F — Sonda inicial do bug “o texto exibido não é o da transcrição que acabou de ser feita”
Objetivo: **reproduzir e caracterizar** (não corrigir). Use o oráculo de 5 fontes (plano §6.3) e as
fixtures `F-PAR-A`/`F-PAR-B` (marcadoras diferentes). Cada cenário 3×, registrando a taxa de reprodução.

**No laboratório (determinístico):**
- S1 — arquivo A e, na mesma Activity, arquivo B: a tela mostra só B?
- S2 — arquivo A com `tiny`, troca para `base`, arquivo B: texto e `resumo_text` correspondem a B/`base`?
- S3 — arquivo A, depois microfone branco (gravação injetada com `F-PAR-B`).
- S4 — microfone vermelho (PCM injetado `F-PAR-A`), Parar, depois arquivo B.
- S5 — arquivo B cancelado no meio: o que fica na tela, no arquivo de saída e no resumo?
- S6 — Limpar e nova execução: resta texto antigo em alguma das 5 fontes?
- S7 — recriação da Activity após concluir (rotação forçada por `settings put system
  accelerometer_rotation 0` + `user_rotation 1`, ou `am` com mudança de configuração) e após
  background/foreground: o texto restaurado é o da última execução?

**No launcher de produção (UI real, somente leitura + navegação por ADB):**
- P1 — abrir a tela do Whisper após as execuções anteriores: há texto pré-preenchido? de qual execução?
- P2 — Limpar, sair, voltar; e `am force-stop` + reabrir: o texto volta? de onde?
- P3 — se for viável automatizar o seletor de arquivo (DocumentsUI) por `uiautomator`, rodar A e depois B
  a partir de `/sdcard/Download/sig-testes/`; se não for viável, documentar o bloqueio e o que seria
  necessário (ficará para a T03).

Para cada divergência: ficha `defeitos/DEF-WCPP-<NNN>.md` com reprodução por ADB, taxa x/3, evidências e
hipótese de causa apontando arquivo:linha (pistas: `publishLiveTextNow`/`applyLivePatch` em
`WhisperActivity.kt`, geração/`currentSessionGeneration`, restauração de estado, `LiveTextCommitter`,
`LiveTranscriptCoalescer`, gravação do arquivo de saída). Atualize `DEF-WCPP-002`.

### Frente G — Checagem rápida dos defeitos-semente
- `DEF-WCPP-001` (falso `pipeline-rejected` no Parar): reproduzir no lab com o microfone vermelho e PCM
  injetado (`R05LiveMatrixTest`, parada no meio da fala), em `tiny` CPU, 3×. Registrar o `statusLine`
  e o veredito (`parcial`/`sucesso`) e se houve perda real de amostras (`isBalanced`, contadores).
- Criar as fichas `DEF-WCPP-001` a `DEF-WCPP-005` (plano §9) com o estado “confirmado / não reproduzido /
  pendente” e as evidências desta rodada. `DEF-ORT-001` só como ficha-semente (Fase B).

### Frente H — Fechamento
1. Relatório completo em `relatorios/RELATORIO-WHISPER-TESTES-T01.md` (estrutura do plano §8 — todos os
   10 itens), com links para benchmarks, fichas e evidências.
2. `defeitos/INDICE-DEFEITOS.md` (ID, título, severidade, estado, rodada, link).
3. `evidencias/T01/INDEX.md` listando cada arquivo de evidência e o que ele prova.
4. `manifestos/MANIFESTO-T01.sha256` com SHA-256 de **todos** os arquivos que você produziu nesta rodada
   (gerado **depois** do último documento; confira com `sha256sum -c` ou equivalente).
5. Atualize a linha da T01 em `INDEX.md` (raiz da campanha).
6. Estado final do aparelho (mesmo inventário da Frente A) e diff de `git status` (prova de WIP preservado).
7. **Pare** e aguarde a revisão do especialista. Não inicie a T02.

---

## 4. Critérios de aceite da T01

- Os 4 modelos ggml presentes e verificados no launcher e no lab; `.so` do lab = v15.
- Harness roda as células sem intervenção humana e falha de forma explícita (nunca `PASS` falso).
- 12 células da matriz smoke com status e motivo; nenhuma célula “sem dado” sem explicação.
- Oráculo de texto aplicado em todas as células e nos cenários S1–S7/P1–P3.
- Fichas DEF para todo comportamento divergente encontrado, com reprodução por ADB.
- Relatório com os 10 itens do plano §8 e manifesto SHA-256 conferido.
- Confirmações explícitas: anti-wipe, zero alteração de produção, zero publicação/commit, WIP preservado.

Se algo bloquear uma frente (ex.: build do lab falhar, OpenCL travar o aparelho, adb cair após reboot),
**registre o bloqueio com evidência, siga com as frentes independentes** e deixe claro no relatório o que
ficou pendente e por quê. Se o `adbd` cair, tente `adb connect` novamente por até 5 min antes de declarar
bloqueio.
