# Prompt da Rodada 2 (`R02`) — Alternativa Simples (`C1`) + Streaming Intra-Decode ORT + Instrumentação e Benchmark `B0` vs `C1`

Você é o **executor** desta rodada sob coordenação do especialista do projeto SIG Android (`D:\Projetos\SIG`).  
Consulte antes de iniciar:
- Plano mestre: `D:\Projetos\SIG\docs\especialista\microfones\planos\PLANO_MESTRE_MICROFONE_VERMELHO.md`
- Parecer da R01: `D:\Projetos\SIG\docs\especialista\microfones\pareceres\R01_PARECER_ESPECIALISTA.md`

---

## 1. Regras operacionais obrigatórias desta rodada

1. **Pasta de documentação:** Todos os documentos produzidos por você devem ser salvos sob `D:\Projetos\SIG\docs\especialista\microfones\`, na subpasta do tipo correspondente:
   - Relatório final desta rodada (obrigatório): `D:\Projetos\SIG\docs\especialista\microfones\relatorios\R02_RELATORIO.md`
   - Benchmark comparativo `B0` vs `C1`: `D:\Projetos\SIG\docs\especialista\microfones\benchmarks\R02_BENCHMARK_B0_VS_C1.md`
   - Evidências (logs redigidos, JSONL, manifesto dos fixtures, script de cálculo de métricas, saídas de build/teste/lint): `D:\Projetos\SIG\docs\especialista\microfones\evidencias\R02\`
2. **Aparelho de teste:** PJA110 / SM8550 via ADB Wireless Debugging em `100.114.88.45:5555`.
3. **REGRA ANTI-WIPE (lição crítica da R01):**
   - **NUNCA** execute `connectedDebugAndroidTest` contra o pacote `br.gov.sp.pcsp.launcher` (isso desinstala o app e apaga modelos/nativos).
   - Para testes determinísticos no aparelho, use exclusivamente o flavor isolado **`whisperlab`** (`-PwhisperLab=true`, com `applicationId` próprio) ou mecanismo que não desinstale o pacote de produto.
   - **Não** baixe pacotes nativos nem modelos de GBs da internet sem autorização explícita do usuário. Se o PJA110 continuar sem modelos/nativos ao chegar na Frente D, **não bloqueie as Frentes A, B e C**: execute tudo que for local/JVM, registre o estado exato do aparelho e deixe a matriz on-device pronta para disparo assim que os modelos forem re-provisionados.
4. **Escopo estrito:** Somente microfone vermelho (transcrição local ao vivo em `Whisper.cpp` e `Onnx RT`). **Não** alterar microfone branco, **não** alterar C++/nativo, **não** mexer em `NativeDependencyManager.kt`, **não** gerar/publicar APK de release ou ZIPs nativos, **não** tocar no WIP alheio pré-existente na árvore e **não** fazer commit/push sem autorização.
5. **Restrição de motor:** Nunca fazer troca silenciosa de motor ou hardware.
6. **Regras do repositório:** Todo novo `.kt` de produção precisa de KDoc acima da primeira declaração e linha correspondente em `MODULE-MAP.md`. **Nunca** commitar arquivos `.wav`/áudio pesados no git.

---

## 2. Objetivos da Rodada 2

Executar em ordem as 4 frentes abaixo:

### Frente A — Estratégia VAD `C1` calibrada + seleção A/B (`B0` vs `C1`) + higiene R01
1. Em `WhisperActivity.kt` (próximo a `DEFAULT_LIVE_STRATEGY`) e/ou em um seam puro de perfis de estratégia live (registrado em `MODULE-MAP.md`, se criado):
   - Preservar a definição explícita da baseline **`B0`**: `firstSegmentMs = 2_000`, `firstSilenceCutMs = 600`, `maxSegmentMs = 15_000`, `silenceCutMs = 3_000`, `contextMs = 2_000`, `padMs = 300`.
   - Definir a estratégia **`C1`** (alternativa simples calibrada): `firstSegmentMs = 2_000`, `firstSilenceCutMs = 600`, `maxSegmentMs = 8_000`, `silenceCutMs = 1_000`, `contextMs = 2_000`, `padMs = 300`.
   - Promover **`C1`** como o novo `DEFAULT_LIVE_STRATEGY` do microfone vermelho, mantendo override limpo pelo `WhisperLabSeams` (ex.: seleção de perfil `B0` vs `C1` por parâmetro/extra do lab) para que o mesmo build de laboratório execute comparações `B0` vs `C1` sem precisar recompilar.
2. Verificar em `LiveVadSegmenter.kt` se `minSilenceCutMs` / `minQuietFrames` funcionam corretamente com `silenceCutMs = 1_000` e `maxSegmentMs = 8_000` (garantindo que pausas ≥ 1.000 ms fechem o segmento sem cortar palavras e que o corte no teto de 8 s continue procurando `lastQuietEnd`).
3. **Higiene herdada da R01:** atualizar o KDoc de `LiveStopRequestTest.kt` para refletir o contrato pós-R01 (`Parar` normal = `requestStop()`/dreno; `Cancelar` explícito = `LiveStopRequest`).

### Frente B — Streaming progressivo intra-decode no `Onnx RT`
Inspecionar `WhisperOrtGeneration.kt`, `WhisperOrtTranscriber.kt`, `WhisperOrtTranscriptionProducer.kt`, `WhisperOrtRoute.kt` e `WhisperActivity.kt`:
1. **Callback opcional de parcial no gerador ORT:**
   - Adicionar `onPartialText: ((String) -> Unit)? = null` (default `null`, preservando 100% da compatibilidade dos chamadores existentes, inclusive microfone branco / arquivo) em:
     - `WhisperOrtGenerator.generate(...)`
     - `WhisperOrtTranscriber.transcribe(...)` / `temporal(...)` / `textual(...)`
     - `WhisperOrtTranscriptionProducer.Request`
     - `WhisperOrtRoute.prepareLive(...)` (ou sobrecarga/parâmetro opcional no lambda retornado).
   - Dentro do laço greedy de `WhisperOrtGenerator.generate`:
     - Somente quando `onPartialText != null`: acumular tokens de texto (ignorando timestamps e tokens especiais) e, respeitando um throttle mínimo (ex.: **~200 ms** via `clock()` e mudança efetiva de texto não vazio), decodificar o prefixo atual e invocar `onPartialText(textoParcial)`.
     - Garantir: (a) se `isCancelled()` for true, **nunca** emitir parcial; (b) se o callback lançar ou o decode falhar/for cancelado, não corromper o resultado final; (c) quando `onPartialText == null`, **zero** alocação/decodificação extra no hot loop.
2. **Publicação segura da parcial intra-decode na `WhisperActivity`:**
   - **Regra de ouro:** texto parcial intra-decode **NUNCA** entra no `LiveTextCommitter` e **NUNCA** reescreve texto já confirmado (`COMMITTED`).
   - Exibir a parcial como cauda transitória concatenada após `committer.displayText()` (removendo eventual prefixo duplicado curto em relação ao final de `committer.displayText()`, reutilizando ou criando helper puro testável em JVM).
   - Assim que `committer.onWindow(...)` concluir aquele chunk (ou o chunk for cancelado/falhar/terminar), **zerar** a parcial transitória atomicamente e publicar o texto oficial do `committer`.
   - *(O destaque visual `SpannableStringBuilder` confirmado × revisável e a edição só no sufixo ficam para a `R04`; na `R02` basta garantir publicação limpa, segura por `sessionGeneration` e sem reescrita do confirmado.)*

### Frente C — Instrumentação de métricas e análise automatizada (`Δ_ui`, `lag`, `queue`, `stop_finalize_ms`)
1. Em `WhisperActivity.kt` (caminho `publishLiveTextNow` e `completeLiveMicStop`):
   - Emitir evento estruturado no `liveEvent` quando houver mudança efetiva de texto publicado na tela (ex.: `live_ui_publish`) contendo: `t_mono_ms`, `source`, `text_len`, `covered_audio_ms` (posição de áudio coberta até o momento), `queue_size` (tamanho atual da fila do pipeline), `is_partial` (`true` para streaming intra-decode, `false` para commit/reparo/terminal).
   - No `completeLiveMicStop()`, registrar `stop_finalize_ms` (`elapsedRealtime() - liveMicStopStartedAt` quando `liveMicStopStartedAt > 0`).
2. Criar um script de análise leve em `D:\Projetos\SIG\docs\especialista\microfones\evidencias\R02\analyze_live_metrics.py` (não alterar scripts do harness) que consuma o JSONL de eventos live + transcrição de referência opcional e calcule automaticamente:
   - `first_visible_ms` (TTFT);
   - `Δ_ui` (p50, p95, max) durante fala contínua;
   - `lag` (`t_ui - t_audio_covered`: p50, p95, final e inclinação/deriva);
   - `queue_size` (p95, max / `indexHighWatermark`);
   - `stop_finalize_ms` e presença da frase final;
   - WER / CER (quando referência fornecida).

### Frente D — Testes JVM, gates, fixtures PT-BR e Benchmark `B0` vs `C1` no PJA110
1. **Testes unitários JVM novos:**
   - `WhisperOrtGenerator`: emissão de `onPartialText` com throttle, filtragem de tokens de timestamp/especiais, silêncio ao cancelar, e zero emissão quando `onPartialText == null`.
   - `LiveVadSegmenter`: comportamento com perfil `C1` (`max=8s`, `silence=1000ms`, `first=2s/600ms`) — fecha em pausa de 1.000 ms, não fecha em pausa curta de 400 ms, respeita `lastQuietEnd` ao atingir 8 s.
   - Helper de junção/recorte de prefixo da parcial transitória (garantindo ausência de duplicação óbvia na fronteira e limpeza ao commitar).
   - Teste do script `analyze_live_metrics.py` em cima de um JSONL sintético salvo em `evidencias\R02\`.
2. **Gates obrigatórios (salvar saídas em `evidencias\R02\`):**
   - `.\gradlew.bat :app:testDebugUnitTest`
   - `.\gradlew.bat :app:lintDebug`
   - `.\gradlew.bat :app:assembleDebug`
   - `& .\scripts\tests\validate-agent-harness.tests.ps1 -Quiet`
   - `powershell -File scripts/check-module-map.ps1 -Quiet`
3. **Preparação dos 4 fixtures PT-BR determinísticos (fora do git):**
   - Gerar localmente (ex.: via TTS local do Windows/PowerShell `System.Speech` ou outra ferramenta offline disponível no PC, em PCM 16 kHz mono WAV, **fora da árvore versionada** — ex.: `D:\Projetos\SIG\build\live-fixtures\` ou `C:\Temp\sig-live-fixtures\`) os 4 cenários em PT-BR com texto de referência conhecido:
     1. `c1_fala_continua_75s.wav`: ~75 s de leitura corrida em PT-BR (estilo relato de ocorrência), sem pausas > 400 ms;
     2. `c2_pausas_curtas_60s.wav`: ~60 s com pausas controladas de 400 ms, 700 ms, 1.000 ms e 1.500 ms;
     3. `c3_ruido_ambiente_60s.wav`: fala PT-BR com ruído contínuo de fundo (SNR ~12 dB) + 2 trechos de 5 s só com ruído;
     4. `c4_parada_meio_frase.wav`: fala PT-BR com pontos de parada definidos (~1,5 s, ~4,5 s, ~7,5 s no 2º+ segmento).
   - Salvar o manifesto (duração, caminhos locais, parâmetros de geração e **transcrições de referência exatas**) em `D:\Projetos\SIG\docs\especialista\microfones\evidencias\R02\fixtures_manifest.md`.
4. **Benchmark `B0` vs `C1` no PJA110 (`100.114.88.45:5555`) via flavor `whisperlab`:**
   - Verificar primeiro o estado do aparelho (`adb -s 100.114.88.45:5555 devices` e presença de modelos/nativos).
   - **Se os modelos e nativos estiverem presentes no aparelho:** rodar a matriz `B0` vs `C1` via flavor `whisperlab` (`-PwhisperLab=true`, **nunca** desinstalando `br.gov.sp.pcsp.launcher`) separadamente por:
     - `Whisper.cpp` × CPU (`base`, `small`)
     - `Whisper.cpp` × Vulkan (`small`, `v3Turbo`)
     - `Onnx RT` × CPU (`base`, `small`, `v3Turbo`)
     - `Onnx RT` × NPU (somente se pacotes NPU estiverem presentes; caso contrário marcar como "não provisionado")
     - Processar os JSONL com `analyze_live_metrics.py` e preencher `benchmarks\R02_BENCHMARK_B0_VS_C1.md`.
   - **Se o aparelho continuar sem modelos/nativos** (consequência do wipe na R01, aguardando re-provisionamento pelo usuário): **não baixar nada**, documentar o estado exato em `benchmarks\R02_BENCHMARK_B0_VS_C1.md` e `relatorios\R02_RELATORIO.md`, e deixar o comando exato pronto para execução assim que o usuário re-provisionar o PJA110.

---

## 3. Formato obrigatório do relatório final (`relatorios\R02_RELATORIO.md`)

Ao concluir a rodada, grave `D:\Projetos\SIG\docs\especialista\microfones\relatorios\R02_RELATORIO.md` contendo obrigatoriamente:
1. **Resumo executivo** (status das Frentes A, B, C, D — concluída / parcial / bloqueada).
2. **Mudanças implementadas** (arquivos criados/alterados, resumo técnico, verificação de `MODULE-MAP.md`).
3. **Resultados dos testes e gates** (comandos exatos, exit codes, contagem de testes novos/existentes).
4. **Fixtures PT-BR e script de métricas** (resumo do manifesto e validação do `analyze_live_metrics.py`).
5. **Resultados do benchmark `B0` vs `C1` no PJA110** (ou status exato de provisionamento + comando pronto de disparo, com link para `benchmarks\R02_BENCHMARK_B0_VS_C1.md`).
6. **Riscos, desvios e achados para o especialista** antes da `R03`.

Após salvar todos os artefatos nas subpastas corretas, **encerre a rodada e reporte ao especialista** (não avance para a `R03` sem novo prompt).
