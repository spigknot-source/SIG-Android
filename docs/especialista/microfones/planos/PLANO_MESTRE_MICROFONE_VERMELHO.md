# Plano Mestre — Atualizações Frequentes na Transcrição Local ao Vivo (Microfone Vermelho — SIG Android)

**Papel do autor:** Especialista em reconhecimento de fala local e transcrição incremental (Whisper).  
**Escopo:** Microfone vermelho (transcrição local ao vivo na `WhisperActivity`) nos motores `Whisper.cpp` (CPU / Vulkan) e `Onnx RT` (CPU / NPU HTP). O microfone branco (gravação de arquivo) está fora de escopo.  
**Restrição inegociável:** O app deve manter estritamente o motor e hardware selecionados pelo usuário; nunca realizar troca silenciosa de motor ou hardware para cumprir metas de latência.  
**Dispositivo de referência:** PJA110 / SM8550 via ADB Wireless Debugging em `100.114.88.45:5555`.

---

## 1. Organização obrigatória de documentos

Todos os artefatos deste trabalho devem ser armazenados sob `D:\Projetos\SIG\docs\especialista\microfones\`, separados por subpasta conforme o tipo de documento:

| Subpasta | Conteúdo | Convenção de nomes |
|---|---|---|
| `planos\` | Plano mestre e revisões/adendos de plano | `PLANO_MESTRE_MICROFONE_VERMELHO.md` |
| `prompts\` | Prompts de cada rodada delegados pelo especialista ao executor | `R01_PROMPT_*.md`, `R02_PROMPT_*.md`, ... |
| `relatorios\` | Relatório detalhado obrigatório entregue pelo executor ao fim de cada rodada | `R01_RELATORIO.md`, `R02_RELATORIO.md`, ... |
| `benchmarks\` | Tabelas comparativas, resultados consolidados A/B/C/D e matrizes por motor/hardware | `R01_BASELINE_B0.md`, `R05_MATRIZ_COMPLETA.md`, ... |
| `evidencias\` | Logs redigidos, JSONL de telemetria, saídas de build/teste/lint e amostras brutas | `evidencias\R01\...`, `evidencias\R02\...` |
| `pareceres\` | Pareceres técnicos, análises de resultados e decisões go/no-go do especialista | `R01_PARECER_ESPECIALISTA.md`, ... |

---

## 2. Objetivo e critérios de sucesso (SLOs)

**Problema atual (`B0`):** Após a 1ª janela (`2.000 ms` / `600 ms` silêncio), o `DEFAULT_LIVE_STRATEGY` sobe para `15.000 ms` de teto e `3.000 ms` de silêncio. Em fala contínua sem pausas longas, a tela congela por até 15 s + fila + inferência. Além disso:
- `WhisperOrtRoute.prepareLive` não repassa `LiveSegmentTime` ao `LiveTextCommitter` e carece de paridade de telemetria/reparo no live.
- `stopLiveMicTranscription()` chama `liveStopRequest?.request(...)`, que cancela o pipeline e descarta a cauda pendente no `LiveVadSegmenter` (perdendo até 15 s de fala ao parar no meio de uma frase).

**Abordagem principal (`C2`):** Dois níveis desacoplados — **Prévia revisável adaptativa** (*latest-only*, fora do spool) + **Commit definitivo em VAD calibrado** (`9 s` teto / `1.000 ms` silêncio nas janelas 2+; `2 s` / `600 ms` na 1ª) + distinção visual confirmado × revisável + dreno completo no stop normal.  
**Alternativa simples para comparação (`C1`):** VAD calibrado (`8 s` / `1.000 ms`) + `LiveSegmentTime` e streaming intra-decode no ORT + dreno no stop normal, sem prévia especulativa.

### Metas iniciais (SLOs) e critérios de rejeição

| Métrica | Meta — motores rápidos (ORT NPU, ORT CPU `tiny/base`, CPP `tiny/base`/Vulkan) | Meta — motores pesados (CPU `small`/`v3Turbo`) | Critério de rejeição (reprovar / recalibrar / recuar p/ `C1`) |
|---|---|---|---|
| **TTFT (`first_visible_ms`)** | ≤ 3,0 s após onset da fala | ≤ 5,0 s (ou ≤ `B0`) | Piorar > 500 ms vs `B0` |
| **Intervalo entre atualizações (`Δ_ui`) em fala contínua** | **p50 ≤ 2,5 s / p95 ≤ 4,0 s** | **p50 ≤ 4,5 s / p95 ≤ 7,5 s** | `p95 > 8 s` em motor rápido ou ganho < 40% sobre `B0` |
| **Atraso (`lag`) e fila** | `lag p95 ≤ 4,0 s`; `indexHighWatermark ≤ 2`; deriva ≈ 0 | `lag` limitado (sem crescimento monotônico); `indexHighWatermark ≤ 3` | Fila crescendo continuamente em 90 s ou spool acumulado pós-stop |
| **Qualidade final (WER)** | ΔWER ≤ +1,0 pp vs `B0` | ΔWER ≤ +1,0 pp vs `B0` | ΔWER > +2,0 pp vs `B0` ou duplicações/cortes sistemáticos |
| **Integridade na parada** | **0% perda da última frase**; `stop_finalize_ms` ≤ 3,0 s | **0% perda da última frase**; `stop_finalize_ms` ≤ 6,0 s | Qualquer perda da cauda em parada normal ou travamento > 10 s |
| **Estabilidade e balanço PCM** | `isBalanced() == true`; 0 reescritas de `COMMITTED`; churn < 25% | Idem | Reescrita de texto confirmado, `isBalanced() == false`, ou ANR/jank |

---

## 3. Mapa de Rodadas

| Rodada | Foco | Tipo | Escopo resumido | Gate de saída |
|---|---|---|---|---|
| **R01** | **Baseline `B0` + Fundações (`ORT` paridade + Stop sem perda)** | Medição + Código (APK-only) | (1) Medir `B0` no PJA110 (`100.114.88.45:5555`); (2) repassar `LiveSegmentTime` e alinhar telemetria/reparo no ORT live; (3) separar `Parar` (dreno + `flush()`) de `Cancelar` (`LiveStopRequest`); (4) testes JVM + prova de parada sem perda no aparelho. | Baseline `B0` registrada; 0% perda na parada normal; `testDebugUnitTest`, `lintDebug`, `assembleDebug` verdes. |
| **R02** | **Alternativa Simples (`C1`) + Streaming Intra-Decode ORT + Benchmark `B0` vs `C1`** | Código + Benchmark | (1) Calibrar VAD (`C1`: `max=8s`, `silence=1000ms` p/ 2+); (2) streaming progressivo de tokens em `WhisperOrtGenerator.generate`; (3) instrumentar `Δ_ui`, `lag`, `queue`, `stop_finalize_ms`; (4) rodar comparativo `B0` vs `C1` no PJA110 por Motor × Hardware × Modelo. | Tabela `B0` vs `C1` completa; melhoria medida sem regressão de WER ou crescimento de fila. |
| **R03** | **Prévia Revisável Adaptativa (`C2`) — Seams Puros e Pipeline** | Código (APK-only) | (1) Seam puro `LivePreviewPolicy.kt` (cadência adaptativa, disjuntor com histerese, recorte de contexto, LocalAgreement-2 leve) + `MODULE-MAP.md` + testes JVM; (2) snapshot read-only do segmento aberto em `LiveVadSegmenter`/`LivePcmPipeline` fora do spool; (3) slot *latest-only* no worker (`beam=1/best_of=1` no CPP; `previewCancelled` isolado no ORT). | Todos os testes JVM (incluindo balanço PCM, preempção e auto-throttling) + gates verdes. |
| **R04** | **UI Confirmado × Revisável + Coalescência Incremental** | Código + Verificação UI | (1) `LiveTextPublication.kt` e `WhisperActivity.kt`: `SpannableStringBuilder` (`COMMITTED` normal `#FFB8F7FF`, `REVIEWABLE+DRAFT` `#88B8F7FF` + itálico); (2) `MainTextCoalescer` + `editable.replace` apenas no sufixo revisável (sem saltar scroll manual); (3) cópia/compartilhamento em texto limpo. | Zero reescrita de `COMMITTED`; testes JVM + verificação visual e de cópia no PJA110. |
| **R05** | **Benchmark Comparativo Completo (`B0` vs `C1` vs `C2` vs `C2-700`) + Estabilidade Térmica** | Teste no PJA110 | Executar matriz completa por Motor × Hardware × Modelo nos 4 cenários (fala contínua, pausas curtas, ruído, parada no meio da frase) + microfone real + corrida térmica de 3–5 min. Avaliar SLOs e critérios de rejeição. | Matriz completa em `benchmarks/`; decisão go/no-go documentada pelo especialista. |
| **R06** *(condicional)* | **Otimização Nativa `audio_ctx` no `Whisper.cpp` OU Fechamento** | Condicional / Fechamento | Só toca em `libsig_whisper.so` se R05 provar necessidade no `Whisper.cpp` (e com aprovação explícita p/ release nativo). Caso contrário: limpeza de flags de experimento, revisão de `MODULE-MAP.md`, gate completo + harness (`validate-agent-harness.tests.ps1 -Quiet`) e relatório final. | Todos os gates verdes; árvore limpa; plano encerrado. |

---

## 4. Regras transversais para todas as rodadas

1. **Harness e `MODULE-MAP.md`:** Todo novo arquivo `.kt` de produção exige KDoc acima da primeira declaração e entrada correspondente em `MODULE-MAP.md`.
2. **Pacote nativo:** R01–R05 são estritamente **APK-only** (Kotlin/XML). Não alterar `NativeDependencyManager.kt`, não gerar/republicar ZIPs nativos.
3. **Sem troca silenciosa de motor/hardware:** Nunca fazer fallback silencioso de NPU→CPU ou ORT→CPP para bater meta de latência.
4. **Segurança e privacidade:** Nunca gravar chaves, tokens ou áudios sensíveis no repositório; redigir logs antes de salvar em `evidencias/`.
5. **Relatório obrigatório ao fim de cada rodada:** Toda rodada termina com um relatório detalhado em `D:\Projetos\SIG\docs\especialista\microfones\relatorios\RXX_RELATORIO.md`, listando objetivos, arquivos alterados, comandos executados com exit codes, métricas obtidas, riscos/bloqueios e estado dos gates.
6. **Não assumir aprovação automática entre rodadas:** Ao concluir uma rodada, o executor para, entrega o relatório e aguarda o parecer + prompt da próxima rodada do especialista.
