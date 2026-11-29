# Rodada 5 (`R05`) — Benchmark Comparativo Completo (`B0` vs `C1` vs `C2` vs `C2-700`) + UI E2E + Estabilidade Térmica no PJA110

Você é o **executor** da **Rodada 5 (`R05`)** do plano mestre de melhorias do microfone vermelho (transcrição local ao vivo no SIG Android).

- **Plano mestre:** `docs/especialista/microfones/planos/PLANO_MESTRE_MICROFONE_VERMELHO.md`
- **Parecer da rodada anterior:** `docs/especialista/microfones/pareceres/R04_PARECER_ESPECIALISTA.md`
- **Relatório da rodada anterior:** `docs/especialista/microfones/relatorios/R04_RELATORIO.md`
- **Referência de fixtures e script de análise:** `docs/especialista/microfones/evidencias/R02/fixtures_manifest.md` e `docs/especialista/microfones/evidencias/R02/analyze_live_metrics.py`
- **Dispositivo de teste:** PJA110 / SM8550 via ADB Wireless Debugging em **`100.114.88.45:5555`**

> **Regra de ouro de organização:** todos os documentos, tabelas, logs e evidências gerados por você devem ser gravados sob `D:\Projetos\SIG\docs\especialista\microfones\` nas subpastas corretas:
> - Matriz comparativa consolidada: `D:\Projetos\SIG\docs\especialista\microfones\benchmarks\R05_MATRIZ_COMPLETA.md`
> - Evidências (JSONL, JSONs de métricas, resumos redigidos): `D:\Projetos\SIG\docs\especialista\microfones\evidencias\R05\`
> - Relatório obrigatório da rodada: `D:\Projetos\SIG\docs\especialista\microfones\relatorios\R05_RELATORIO.md`
>
> Ao terminar esta rodada, entregue `R05_MATRIZ_COMPLETA.md` e `R05_RELATORIO.md` e **pare**, aguardando a análise go/no-go do especialista e o direcionamento da `R06`.

---

## Objetivo da Rodada 5

Validar empiricamente no **PJA110 (`100.114.88.45:5555`)** toda a pilha construída nas `R01`–`R04`, comparando **`B0` (baseline)** × **`C1` (alternativa simples)** × **`C2` (principal)** × **`C2_700` (sensibilidade 700 ms)** separadamente por **Motor × Hardware × Modelo**, além de validar a **UI E2E (confirmado × revisável, scroll manual, cópia limpa)** e a **estabilidade térmica (3–5 min contínuos)**.

**Escopo desta rodada:** **medição, validação e análise no PJA110** (sem alterações em código de produção nem em nativos/C++). Caso encontre algum bug real em produção durante o teste, **não** corrija silenciosamente: documente com evidência (JSONL/logcat redigido) no relatório para decisão do especialista.

---

## Regras inegociáveis

1. **Regra anti-wipe (CRÍTICA):** **NUNCA** executar `connectedDebugAndroidTest`, `adb uninstall` ou qualquer comando destrutivo contra `br.gov.sp.pcsp.launcher`. Todas as execuções automatizadas no PJA110 devem usar exclusivamente o flavor isolado **`whisperlab`** (`-PwhisperLab=true`, `applicationId=br.gov.sp.pcsp.whisperlab`).
2. **Sem downloads não autorizados:** **NUNCA** baixar GBs de modelos ou pacotes nativos da internet sem autorização explícita do usuário. Se o PJA110 ainda estiver sem modelos/nativos provisionados, execute apenas a Frente A (pré-checagem + diagnóstico exato do que falta + checagem dos fixtures locais), documente o bloqueio e **pare** imediatamente.
3. **Sem troca silenciosa de motor/hardware:** nunca substituir NPU por CPU ou ORT por CPP para cumprir meta. Se a coluna `Onnx RT × NPU` não estiver provisionada no aparelho, registrar explicitamente como **`NÃO PROVISIONADO`**.
4. **Sem mistura de motores/hardwares:** nunca agregar métricas de `Whisper.cpp` com `Onnx RT`, nem CPU com Vulkan/NPU. Cada combinação `Motor × Hardware × Modelo` tem suas próprias linhas na matriz.
5. **Privacidade e limpeza do repositório:** nunca copiar arquivos `.wav`/`.pcm` dos fixtures para dentro do repositório git; manter os áudios em `C:\Temp\sig-live-fixtures\` e `/sdcard/sig-live-fixtures/`. Redigir eventuais caminhos/tokens sensíveis nos logs.
6. **Zero alteração nativa/C++ e preservação de WIP alheio:** não tocar em código de produção, não fazer `git commit`/`git push`.

---

## Frentes de trabalho

### Frente A — Pré-checagem do PJA110 e preparação do ambiente `whisperlab`

1. Verificar conectividade ADB em `100.114.88.45:5555`, bateria e temperatura inicial do PJA110 (somente leitura).
2. Inventariar modelos e nativos disponíveis no aparelho (`br.gov.sp.pcsp.launcher`, `br.gov.sp.pcsp.whisperlab` e `/sdcard/SIG/`), confirmando quais combinações `Motor × Hardware × Modelo` estão efetivamente disponíveis para teste:
   - `Whisper.cpp × CPU` (`base`, `small`, `v3Turbo`)
   - `Whisper.cpp × Vulkan GPU` (`small`, `v3Turbo`)
   - `Onnx RT × CPU` (`base`, `small`, `v3Turbo`)
   - `Onnx RT × NPU (HTP)` (`base`, `small`, `v3Turbo`)
   - *(Gate de bloqueio)* Se **nenhum** modelo/nativo estiver presente no aparelho e não houver autorização para provisionamento, registrar o inventário em `evidencias/R05/device_inventory.txt`, preencher o estado em `R05_MATRIZ_COMPLETA.md` e `R05_RELATORIO.md` e **parar aqui**.
3. Confirmar os 4 fixtures PT-BR e referências em `C:\Temp\sig-live-fixtures\` (`c1_fala_continua_75s.wav`, `c2_pausas_curtas_60s.wav`, `c3_ruido_ambiente_60s.wav`, `c4_parada_meio_frase.wav` + `refs_c1..c4.txt`) e enviá-los para `/sdcard/sig-live-fixtures/` no PJA110.
4. Compilar e instalar apenas o APK do flavor isolado (`.\gradlew.bat -PwhisperLab=true :app:assembleDebug` + `adb -s 100.114.88.45:5555 install -r <apk-whisperlab>`), confirmando que `br.gov.sp.pcsp.launcher` permanece intacto.

---

### Frente B — Matriz Comparativa (`B0` vs `C1` vs `C2` vs `C2_700`) nos 4 Cenários

Executar via `WhisperLab` com injeção determinística **1× em tempo real** (`speed=1.0`) e `strategy=b0|c1|c2|c2_700` para cada combinação **Motor × Hardware × Modelo** disponível no PJA110:

| Cenário | Fixture | O que medir e comparar |
|---|---|---|
| **1. Fala contínua (75 s)** | `c1_fala_continua_75s.wav` (`refs_c1.txt`) | `first_visible_ms` (TTFT), `Δ_ui` (p50 / p95 / max), `lag` (p50 / p95 / final / slope ms/s), `queue` (p95 / `indexHighWatermark`), `preview_runs`/`skipped`/`preempted`, `WER`/`CER` e `ΔWER` vs `B0`, churn de palavras, `isBalanced()`. |
| **2. Pausas curtas naturais (60 s)** | `c2_pausas_curtas_60s.wav` (`refs_c2.txt`) | Comparar especialmente **`C2` (1.000 ms)** vs **`C2_700` (700 ms)**: verificar se 700 ms melhora latência ou fragmenta frases PT-BR (piorando `WER`, cortes em fronteira ou número de encoders). |
| **3. Ruído ambiente (60 s, SNR ~12 dB + 2× 5 s só ruído)** | `c3_ruido_ambiente_60s.wav` (`refs_c3.txt`) | Verificar falsos disparos de prévia nos trechos de ruído puro, `uncertainWindows`, `repair_attempts`, fechamento de segmento no silêncio e ausência de alucinação em loop. |
| **4. Parada no meio da frase (3 repetições + 1 Cancelar)** | `c4_parada_meio_frase.wav` (`refs_c4.txt`) | Disparar **Parar normal** no meio da frase (~1,5 s, ~4,5 s e ~7,5 s dentro do 2º+ segmento): exigir **0% perda da última frase**, `stop_finalize_ms` dentro do SLO e `isBalanced() == true`. Executar também 1 **Cancelar** explícito confirmando abort rápido sem travamento. |

> **Priorização se o tempo total de execução ficar muito longo:** executar obrigatoriamente a matriz completa (`B0`, `C1`, `C2`, `C2_700` × 4 cenários) em pelo menos **1 modelo representativo rápido e 1 pesado por Motor × Hardware disponível** (ex.: `Whisper.cpp CPU base + small`, `Whisper.cpp Vulkan small + v3Turbo`, `Onnx RT CPU base + small`, `Onnx RT NPU base/small/v3Turbo` se provisionado), mais o teste de stress `v3Turbo CPU` em `C2` no Cenário 1 para comprovar o disjuntor adaptativo sem crescimento de fila.

Processar cada JSONL + texto final com `docs/especialista/microfones/evidencias/R02/analyze_live_metrics.py` (`--ref` + `--hip` + `--out`) e salvar todos os JSONs resultantes em `evidencias/R05/`.

---

### Frente C — Verificação Visual / UI E2E (R04 no aparelho real)

Na configuração **`C2`** no PJA110 (com fixture ao vivo ou microfone real curto), verificar e registrar evidência (log/dump/inspeção de UI) para os 5 pontos da `R04`:
1. **Contraste visual:** `COMMITTED` renderizado em `#FFB8F7FF` normal e `REVIEWABLE + TRANSIENT` em `#88B8F7FF` itálico, sem artefatos ou marcadores `[...]`.
2. **Zero reescrita de `COMMITTED`:** durante fala contínua, o texto já confirmado acima permanece estável (sem flicker nem alteração retrospectiva, exceto reparo explícito).
3. **Preservação de scroll manual:** rolar o `EditText` para cima durante fala contínua e confirmar que novas prévias/commits **não** puxam o scroll de volta ao rodapé; voltar ao rodapé e confirmar que o auto-scroll retoma.
4. **Cópia limpa:** acionar cópia (`button_copy_transcript`) e verificar que o conteúdo copiado é texto puro sem spans itálicos nem duplicação de fronteira.
5. **Terminal limpo pós-Parar:** após `Parar` (e pós-`Cancelar`), confirmar que 100% do texto exibido está em estilo normal (`hasRevisable == false`, nenhum span translúcido/itálico residual).

---

### Frente D — Estabilidade Térmica (corrida contínua de 3–5 min)

Executar 1 corrida contínua de **3–5 minutos** em `C2` (ex.: 3–4× `c1_fala_continua_75s.wav` em sequência ou concatenado em `C:\Temp\sig-live-fixtures\c5_termico_4min.wav`) nas **2 combinações mais usadas disponíveis** (prioridade: `Onnx RT NPU small/v3Turbo` ou `Onnx RT CPU small/base` + `Whisper.cpp Vulkan small`).
Registrar:
- Temperatura da bateria/SoC no início, meio e fim da corrida;
- `Δ_ui` p50/p95, `lag` p50/p95/slope, `queue` p95/`indexHighWatermark`, `preview_runs`/`skipped`/`preempted` comparando o **1º minuto** vs o **último minuto**;
- Presença ou ausência de deriva monotônica de atraso ou throttling que derrube a cadência.

---

### Frente E — Avaliação contra SLOs, Matriz Consolidada e Relatório

1. Consolidar todos os resultados em **`D:\Projetos\SIG\docs\especialista\microfones\benchmarks\R05_MATRIZ_COMPLETA.md`**, com:
   - Inventário do aparelho (SoC, Android, temperatura, modelos e pacotes presentes);
   - Tabelas separadas por **Motor × Hardware × Modelo**, comparando `B0` × `C1` × `C2` × `C2_700` em todos os cenários;
   - Classificação explícita **PASS / WARN / FAIL** por célula contra cada SLO do Plano Mestre §2:
     - **TTFT:** ≤ 3,0 s (rápidos) / ≤ 5,0 s (pesados); rejeitar se piorar > 500 ms vs `B0`.
     - **`Δ_ui` fala contínua:** p50 ≤ 2,5 s / p95 ≤ 4,0 s (rápidos); p50 ≤ 4,5 s / p95 ≤ 7,5 s (pesados); rejeitar se p95 > 8 s em rápido ou ganho < 40% vs `B0`.
     - **`lag` e fila:** `lag p95 ≤ 4,0 s`, `indexHighWatermark ≤ 2` (rápidos) / `≤ 3` (pesados), deriva ≈ 0; rejeitar se fila crescer continuamente em 90 s ou spool acumular pós-stop.
     - **Qualidade (WER):** `ΔWER ≤ +1,0 pp` vs `B0`; rejeitar se `ΔWER > +2,0 pp` ou duplicações/cortes sistemáticos.
     - **Parada:** **0% perda da última frase**, `stop_finalize_ms ≤ 3,0 s` (rápidos) / `≤ 6,0 s` (pesados); rejeitar se perder cauda ou travar > 10 s.
     - **Estabilidade:** `isBalanced() == true`, 0 reescritas de `COMMITTED`, churn < 25%, sem ANR/jank.
   - Comparação objetiva **`C2` (1.000 ms)** vs **`C2_700` (700 ms)** e **`C2`** vs **`C1`**;
   - Diagnóstico explícito sobre a necessidade (ou não) da **Fase 3 / `R06` nativa (`audio_ctx` proporcional no `Whisper.cpp`)** com base nos números reais de `Whisper.cpp` CPU e Vulkan.

2. Salvar o relatório obrigatório em **`D:\Projetos\SIG\docs\especialista\microfones\relatorios\R05_RELATORIO.md`** contendo:
   - Resumo executivo (status por frente A–E e veredito preliminar dos SLOs);
   - Inventário exato do PJA110 e células executadas vs pendentes (incluindo status explícito de `Onnx RT × NPU`);
   - Comandos executados, exit codes e caminhos das evidências em `evidencias/R05/`;
   - Resultados consolidados (apontando para `benchmarks/R05_MATRIZ_COMPLETA.md`), checklist da UI E2E e resultados térmicos;
   - Confirmação explícita de que `br.gov.sp.pcsp.launcher` não foi afetado, nenhum código nativo/C++ foi alterado e o WIP alheio foi preservado;
   - Achados, anomalias e recomendação técnica para a decisão go/no-go da **`R06`**.

Ao finalizar `R05_MATRIZ_COMPLETA.md` e `R05_RELATORIO.md`, **pare** e aguarde o parecer final do especialista e o prompt da `R06`.
