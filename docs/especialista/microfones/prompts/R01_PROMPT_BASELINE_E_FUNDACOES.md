# Prompt da Rodada 1 (`R01`) — Baseline `B0` no PJA110 + Fundações (Paridade ORT Live e Parada sem Perda)

Você é o **executor** desta rodada sob coordenação do especialista do projeto SIG Android (`D:\Projetos\SIG`).  
Consulte o plano mestre em `D:\Projetos\SIG\docs\especialista\microfones\planos\PLANO_MESTRE_MICROFONE_VERMELHO.md` antes de iniciar.

---

## 1. Regras operacionais obrigatórias desta rodada

1. **Pasta de documentação:** Todos os documentos produzidos por você devem ser salvos dentro de `D:\Projetos\SIG\docs\especialista\microfones\`, separados por subpasta conforme o tipo:
   - Relatório final desta rodada (obrigatório): `D:\Projetos\SIG\docs\especialista\microfones\relatorios\R01_RELATORIO.md`
   - Resultados da baseline `B0`: `D:\Projetos\SIG\docs\especialista\microfones\benchmarks\R01_BASELINE_B0.md`
   - Evidências (logs redigidos, JSONL, saídas de build/teste/lint): `D:\Projetos\SIG\docs\especialista\microfones\evidencias\R01\`
2. **Aparelho de teste:** PJA110 / SM8550 acessível via ADB Wireless Debugging em `100.114.88.45:5555`.
3. **Escopo estrito:** Somente microfone vermelho (transcrição local ao vivo em `Whisper.cpp` e `Onnx RT`). **Não** alterar o microfone branco, **não** alterar código C++/nativo, **não** mexer em `NativeDependencyManager.kt`, **não** gerar/publicar APK de release nem ZIPs nativos, e **não** fazer commit/push sem autorização.
4. **Restrição de motor:** Nunca introduzir troca silenciosa de motor ou hardware.
5. **Regras do repositório:** Qualquer novo arquivo `.kt` de produção precisa de KDoc na primeira declaração e entrada em `MODULE-MAP.md`.

---

## 2. Objetivos da Rodada 1

Executar em ordem as 4 frentes abaixo:

### Frente A — Verificação do PJA110 e medição da Baseline `B0` (antes de alterar código)
1. Conectar em `100.114.88.45:5555` via `adb connect 100.114.88.45:5555` e confirmar `adb -s 100.114.88.45:5555 devices` e o estado do app instalado.
2. Fazer o inventário rápido dos modelos disponíveis no aparelho para `Whisper.cpp` (CPU / Vulkan) e `Onnx RT` (CPU / NPU HTP), registrando quais modelos existem no dispositivo.
3. Rodar a baseline **`B0`** (código atual, `DEFAULT_LIVE_STRATEGY`: 1ª janela `2s/600ms`, demais `15s/3s`, `ctx=2s`, `pad=300ms`) usando o mecanismo de lab/injeção determinística existente no projeto (`WhisperLabSeams` / `LivePcmSource` ou roteiro existente de lab do Whisper) — e, se algum cenário não tiver fixture pronta, registrar exatamente quais fixtures existem e usar as disponíveis em PT-BR cobrindo:
   - **Fala contínua** (≥ 60 s sem pausas ≥ 3 s);
   - **Pausas curtas naturais** (~400–1.500 ms);
   - **Fala com ruído ambiente**;
   - **Parada no meio de uma frase** (confirmar o comportamento atual de descarte da cauda).
4. Medir e tabular em `benchmarks\R01_BASELINE_B0.md`, **separadamente por Motor × Hardware × Modelo × Cenário**:
   - `first_visible_ms` (TTFT);
   - intervalos entre atualizações visíveis (`Δ_ui` p50 / p95 / max) durante fala contínua;
   - atraso estimado (`lag`) e tamanho máximo de fila (`indexHighWatermark` / `spoolBytesPeak`);
   - qualidade (WER/CER se houver referência, ou transcrição e observações objetivas de cortes/perdas);
   - `stop_finalize_ms` e se a última frase foi perdida ou preservada ao parar.
5. Salvar logs/JSONL brutos (redigidos) em `evidencias\R01\baseline_b0\`.

*(Se o aparelho não estiver acessível ou algum modelo não estiver presente, registre o bloqueio exato com evidência no relatório e prossiga com as Frentes B, C e D.)*

### Frente B — Paridade do `Onnx RT` ao vivo (`LiveSegmentTime` + telemetria + reparo)
Inspecionar `WhisperOrtRoute.kt` (especialmente `prepareLive`, linhas ~372–427), `WhisperOrtTranscriber.kt` / `WhisperOrtSegments.kt` e o ramo ORT em `WhisperActivity.kt` (linhas ~5735–5875):
1. **Repassar timestamps dos segmentos no `Onnx RT`:** em `WhisperOrtRoute.prepareLive`, ao receber `WhisperOrtTranscriptionProducer.Outcome.Done`, extrair os segmentos com timestamps de `t.windows` (`retrieval.segments`) convertendo `startSeconds`/`endSeconds` para milissegundos relativos ao chunk (`LiveSegmentTime(text, t0Ms, t1Ms)`) e retornar `LiveChunkResult.Success(t.text, segments)` em vez de `LiveChunkResult.Success(t.text)` sem timestamps.
   - Garantir ordenação monotônica e sanitização (ex.: `t1Ms >= t0Ms`, descartar segmentos com texto em branco), de modo que `LiveTextCommitter` passe a usar o caminho temporal (`KIND_SEG`) também no ORT.
2. **Paridade de telemetria e contadores no ramo ORT live de `WhisperActivity.kt`:** atualizar `liveDecodeWallMsTotal`, `liveDecodeWindowsCount`, `liveFirstSpeechMs` (quando aplicável), e emitir `clock_worker_start` e `live_window` equivalentes ao caminho `Whisper.cpp` (incluindo identificação do motor/rota efetiva sem vazar dados sensíveis).
3. **Passe de reparo deferido no ORT live:** garantir que, assim como no `Whisper.cpp`, eventual reparo pendente rode fora do lock do pipeline antes do próximo chunk (e no terminal), sem estancar o `feed` do leitor.

### Frente C — Separar `Parar` (normal, com dreno da cauda) de `Cancelar` (abort imediato)
Inspecionar `WhisperActivity.kt` (`stopLiveMicTranscription`, `cancelTranscription`, `evaluateLiveMicStop`, `completeLiveMicStop`), `LiveStopRequest.kt`, `LivePcmPipeline.kt` (`requestStop` vs `cancel`) e `LiveVadSegmenter.kt` (`flush`):
1. **Parada normal pelo botão vermelho (`stopLiveMicTranscription`):**
   - Parar a captura (`liveMicActive = false`, encerrar `AudioRecord`) e **não** chamar `liveStopRequest?.request(...)` (nem `pipeline.cancel()`).
   - Chamar `liveMicPipeline?.requestStop()` para que o `LiveVadSegmenter.flush()` emita a cauda pendente (`kind="tail"`) e o worker drene o(s) último(s) chunk(s) definitivos, execute o passe de reparo deferido, chame `committer.finalize()` e publique `LiveTextPublication.SOURCE_TERMINAL`.
   - Manter proteção contra travamento da UI: se o dreno ultrapassar um teto de segurança (definido explicitamente, ex.: `LIVE_MIC_STOP_TIMEOUT_MS`), exibir estado claro de espera/possibilidade de cancelar explicitamente, sem nunca anunciar "finalizada" enquanto o worker estiver vivo.
2. **Cancelamento explícito (`cancelTranscription`, ação de cancelar na notificação, saída/destruição):**
   - Preservar integralmente o comportamento do `LiveStopRequest` (cancelamento por-dono + `pipeline.cancel()` + `committer.cancel()` + `LiveTextPublication.SOURCE_CANCEL_DROP`), mantendo intactas as garantias do R13/F2-fix.
3. **Atenção ao `cancelled` lambda do ORT live (`WhisperActivity.kt:5739`):**
   - Hoje o lambda faz `!liveMicActive || liveStopFoiCancelamento || !whisperSession.isCurrent(sessionGeneration)`. Com `liveMicActive = false` no stop normal, **isso cancelaria o último chunk do ORT durante o dreno!**
   - Corrigir essa condição para que a parada normal (`liveStopDoUsuario && !liveStopFoiCancelamento`) permita drenar o chunk em voo e a cauda no ORT, enquanto cancelamento explícito ou mudança de sessão abortem imediatamente.

### Frente D — Testes, gates locais e verificação de parada no PJA110
1. Escrever/atualizar testes unitários JVM cobrindo:
   - Conversão de `WhisperOrtSegments` → `LiveSegmentTime` em `WhisperOrtRoute` (ou helper puro extraído se facilitar testabilidade sem Android, registrado em `MODULE-MAP.md`).
   - Fluxo de parada normal (`requestStop` → `flush` → dreno da cauda → `committer.finalize()` → `SOURCE_TERMINAL`, com `isBalanced() == true`) vs fluxo de cancelamento explícito (`LiveStopRequest` → `cancel` → `SOURCE_CANCEL_DROP`).
   - Condição de cancelamento do worker ORT em parada normal vs cancelamento explícito.
2. Executar os gates obrigatórios localmente (salvando saída completa em `evidencias\R01\`):
   - `.\gradlew.bat :app:testDebugUnitTest`
   - `.\gradlew.bat :app:lintDebug`
   - `.\gradlew.bat :app:assembleDebug`
   - `& .\scripts\tests\validate-agent-harness.tests.ps1 -Quiet` (se `MODULE-MAP.md` foi alterado ou para confirmar conformidade).
3. Instalar o APK debug no PJA110 (`100.114.88.45:5555`) e executar a verificação do cenário **"parada no meio de uma frase"** nos dois motores (`Whisper.cpp` e `Onnx RT`), comprovando:
   - 0% de perda da última frase na parada normal;
   - `stop_finalize_ms` medido;
   - `LiveTextCommitter` recebendo `KIND_SEG` também no `Onnx RT`;
   - cancelamento explícito continuando a abortar rapidamente sem travar.

---

## 3. Formato obrigatório do relatório final (`relatorios\R01_RELATORIO.md`)

Ao concluir a rodada, grave `D:\Projetos\SIG\docs\especialista\microfones\relatorios\R01_RELATORIO.md` contendo obrigatoriamente:
1. **Resumo executivo** (status de cada frente: A, B, C, D — concluída / parcial / bloqueada).
2. **Inventário do PJA110 e resumo da Baseline `B0`** (com link para `benchmarks\R01_BASELINE_B0.md`).
3. **Mudanças implementadas** (lista de arquivos alterados/criados, resumo objetivo de cada alteração e verificação do `MODULE-MAP.md`).
4. **Resultados dos testes e gates** (comandos exatos, exit codes, contagem de testes novos/existentes).
5. **Resultados da verificação pós-R01 no PJA110** (parada no meio da frase em `Whisper.cpp` e `Onnx RT`, confirmação de `KIND_SEG` no ORT, `stop_finalize_ms`, e evidências em `evidencias\R01\`).
6. **Riscos, desvios ou achados inesperados** que o especialista deva considerar antes de redigir o prompt da `R02`.

Após salvar o relatório e todos os artefatos nas subpastas corretas, **encerre a rodada e reporte ao especialista** (não avance para a `R02` sem novo prompt).
