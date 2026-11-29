# PROMPT — Rodada T04 · Microfone Branco e Microfone Vermelho (Whisper.cpp)

Você é o **executor** da campanha de testes do Whisper local do SIG Android no aparelho **PJA110 / SM8550** via ADB (`adb connect 100.114.88.45:5555`). **O usuário não vai tocar no celular.**

A **T03 foi aceita com ressalvas menores** pelo especialista. **Esta é a Rodada T04** — bateria completa dos microfones **branco** (grava → transcreve) e **vermelho** (ao vivo) no **Whisper.cpp**, incorporando todas as diligências de §6.4 do `PLANO-TESTES-WHISPER.md` (Revisão 2).

---

## 0. Regras invioláveis (valem do início ao fim)

1. **Anti-wipe:** NUNCA rodar `adb uninstall`, `pm clear` ou `connectedDebugAndroidTest`/`connectedAndroidTest` contra `br.gov.sp.pcsp.launcher`. Só instrumentar `br.gov.sp.pcsp.whisperlab` / `.test` (`adb install -r` apenas no `.test`).
2. **Zero edição de produção:** NÃO alterar `app/src/main/**`, `app/src/main/cpp/**`, `NativeDependencyManager.kt`, pacotes nativos ou ZIPs. Código novo somente em `app/src/androidTest/**` (flavor `whisperlab`) e `docs/especialista/whisper/testes/scripts/`.
3. **Zero publicação / git write:** NÃO commitar, NÃO dar push, NÃO publicar nada. Preservar 100% do WIP alheio (`git status --porcelain` + `HEAD` antes/depois).
4. **Não sobrescrever T01–T03:** evidências novas exclusivamente em `docs/especialista/whisper/testes/evidencias/T04/` e manifesto próprio em `docs/especialista/whisper/testes/manifestos/MANIFESTO-T04.sha256`.
5. **Zero troca silenciosa de motor/hardware (regra 10):** toda célula deve provar `effectiveBackendKind()` + `native_params` (incluindo `beam`/`best_of`/`audio_ctx` efetivos no ao vivo). Fallback silencioso GPU→CPU ou ORT→CPP é `FAIL` + ficha `DEF-*`.
6. **Dado não medido é `NAO_MEDIDO`, nunca estimado (regra 11) + ausência de log ≠ evidência (regra 7):** se algum instrumento não capturou uma métrica (ex.: `churn`), classificar como `NAO_MEDIDO` (nunca `DENTRO` nem valor inferido).
7. **Sem tabelas digitadas à mão:** toda tabela de métricas do relatório e dos benchmarks deve ser gerada diretamente dos JSONs/CSV pelo script analisador (incluir check automático de soma/consistência).
8. **Sem áudio real:** usar apenas fixtures sintéticas/domínio público, mantendo `.wav`/`.pcm` fora do git (`C:\Temp\sig-whisper-testes\`).
9. **Parar ao fim da T04** após entregar o relatório obrigatório (§8 do plano) e aguardar revisão antes da T05.

---

## A. Pré-voo, saneamento rápido da T03 e criação da fixture `F-LIVE-C5`

1. **Pré-voo do aparelho:** conferir `100.114.88.45:5555`, bateria (exigir ≥ 50% ou conectado carregando), temperatura (< 38 °C), espaço livre, `libsig_whisper.so` v15 (`e937ed6b…0723`), modelos `tiny`/`base`/`small`/`v3Turbo`, e fixtures `F-LIVE-C1..C4` + `F-CURTO` + `F-PAR-A`/`F-PAR-B`. Salvar em `evidencias/T04/00-prevoo/`.
2. **Saneamento documental mínimo da T03 (sem reexecutar nada da T03):**
   - Corrigir a linha `S05` em `relatorios/RELATORIO-WHISPER-TESTES-T03.md` (`OK=6` → `OK=9`, alinhando com `BENCH-WHISPER-T03-TEXTO.md`, com errata de 1 linha).
   - Alinhar a contagem de comparações do `S10` (`937` no relatório vs `1 061` em `DEF-WCPP-002.md`) contra o JSON real.
3. **Criar e provisionar `F-LIVE-C5` (obrigatória pelo plano §5):**
   - **120 s de fala contínua em PT-BR**, 16 kHz mono PCM16, **sem pausa > 700 ms**, com **marcador único no início** (ex.: `ECHO-DOIS`) e **marcador único na última frase** (ex.: `ZULU-OITO`) — para provar deriva de fila em 90–120 s contínuos, oráculo da cauda e overflow de scroll.
   - Salvar áudio em `C:\Temp\sig-whisper-testes\`, provisionar no sandbox do lab, adicionar `fixtures/ref-F-LIVE-C5.txt` e atualizar `fixtures/MANIFESTO-FIXTURES.md` com duração exata, sample rate, origem e SHA-256.
4. **Passo 0 obrigatório (§6.4.3 — qual perfil VAD o APK instalado usa por padrão):**
   - Executar 1 rodada curta sem override de estratégia e provar pelo campo **`strategy_desc`** do JSONL qual perfil está ativo por padrão (`B0` = `max=15000ms, corte=3000ms`; `C1` = `8000/1000`; `C2` = `9000/1000`; `C2_700` = `9000/700`). Nunca usar o campo `strategy` (`"vadsegment"`) nem assumir que o APK coincide com o HEAD.

---

## B. Métricas, oráculos e classificação obrigatória em toda célula ao vivo (§6.4)

Em **toda** célula de microfone vermelho, extrair diretamente do JSONL/runner/host:

- **Identificação:** `strategy_desc` (perfil VAD), `model`, `requested_backend`, `effectiveBackendKind()`, `native_params` (`beam`, `best_of`, `threads`, `audio_ctx`), `so_sha16`, `temp_ini_c`, `temp_pos_c`, `pss_pico_mb`.
- **Latência e cadência:** `first_speech_ms`, `first_partial_ms`, `ttft_motor_ms = first_partial_ms - first_speech_ms`, `Δ_ui` (p50 e p95 — declarar que mede intervalo de publicação), `lag` (p50 e p95).
- **Fila, balanço e parada:** `idx_peak` (`indexHighWatermark`), `spool_peak`, spool pós-stop, `balanced` (`isBalanced()`), `perdidas`, `stop_finalize_ms`, e série temporal de fila/lag em `F-LIVE-C5` para provar deriva ≈ 0.
- **Qualidade:** WER e CER contra a referência, **`ΔWER` em pp contra a `B0` medida nesta rodada** E **contagem absoluta de palavras erradas/trocadas** (§6.4.5.3).
- **`churn` (§6.4.5.1):** amostrar `live_transcript_text` a **1 Hz** durante a célula (declarando cadência e custo) e calcular `caracteres reescritos ÷ caracteres publicados`. Se a amostragem falhar ou não existir, marcar `NAO_MEDIDO` (nunca `DENTRO`).
- **Três relógios do cartão (§6.4.4f / `DEF-WCPP-003`):** capturar do `resumo_text` os valores de "Ao vivo" (captura), "Total de áudio transcrito" (`okSamples`), "Tempo de processamento" (`liveDecodeWallMsTotal`) e eficiência exibida, conferindo se `eficiência ≈ 1/RTF`.
- **Classificação por célula (§6.4.1):** classificar cada métrica e a célula como **`DENTRO`**, **`FORA`** (abre/atualiza `DEF-*`) ou **`NAO_MEDIDO`**, separando:
  - **Motores rápidos** (CPP `tiny`/`base` CPU e Vulkan, `small` Vulkan): `TTFT ≤ 3,0 s`; `Δ_ui p50 ≤ 2,5 s / p95 ≤ 4,0 s`; `lag p95 ≤ 4,0 s`, `idx_peak ≤ 2`, deriva ≈ 0; `ΔWER ≤ +1,0 pp` vs `B0`; `0% perda da última frase` + `stop_finalize ≤ 3,0 s`; `balanced == true`, 0 reescritas `COMMITTED`, `churn < 25%`.
  - **Motores pesados** (CPU `small`, CPU/Vulkan `v3Turbo`): `TTFT ≤ 5,0 s` (ou ≤ `B0`); `Δ_ui p50 ≤ 4,5 s / p95 ≤ 7,5 s`; `lag` limitado (sem crescimento monotônico), `idx_peak ≤ 3`; `ΔWER ≤ +1,0 pp` vs `B0`; `0% perda da última frase` + `stop_finalize ≤ 6,0 s`; `balanced == true`, 0 reescritas `COMMITTED`, `churn < 25%`.

> **Nota sobre OpenCL:** a T02 já provou `DEF-WCPP-006` (ANR da ColorOS 5/5) e recusa por desenho em `v3Turbo`. Não gastar a bateria da T04 em matriz OpenCL; registrar OpenCL na tabela como `NAO_MEDIDO (bloqueado por DEF-WCPP-006)` ou, no máximo, 1 sonda curta isolada em `tiny` se quiser confirmar se o ao vivo também dispara ANR.

---

## C. Blocos de execução obrigatórios

### Bloco 1 — Baseline `B0` desta campanha (§6.4.7)

- Selecionar perfil **`B0`** (`max=15000ms, corte=3000ms`) via `WhisperLabSeams.liveStrategySpec()` → `LiveStrategyProfiles.named("B0")`.
- Rodar `F-LIVE-C1` (75 s) e `F-LIVE-C5` (120 s) em `tiny`, `base`, `small` × `{CPU, Vulkan}` (2 reps nos rápidos, 1 rep se RTF > 1,5).
- Gerar `benchmarks/BENCH-WHISPER-T04-LIVE-B0.md` + `.csv`. Todos os deltas da T04 serão calculados contra esta `B0`.

### Bloco 2 — Matriz comparativa de perfis VAD: `B0 × C1 × C2 × C2_700` (§6.4.6)

- Na mesma fixture (`F-LIVE-C1` e `F-LIVE-C5`), comparar os 4 perfis (`B0`, `C1`, `C2`, `C2_700`) em `base` CPU (onde `DEF-WCPP-005` ocorre), `base` Vulkan (rápido) e `small` Vulkan (melhor custo-benefício da T02).
- Registrar `strategy_desc`, `Δ_ui`, `lag`, `idx_peak`, `WER`, `stop_finalize_ms`, `churn` e `RTF` dos chunks definitivos lado a lado.

### Bloco 3 — Matriz principal do Microfone Vermelho (perfil padrão do APK)

- **Modelos × hardware:** `tiny`, `base`, `small` em **CPU** e **GPU (Vulkan)**; `v3Turbo` em **Vulkan** (e CPU se terminar dentro de 5 min por célula; caso contrário limitar a `F-LIVE-C4` / janela curta e registrar teto/censura honestamente).
- **Fixtures:** `F-LIVE-C1` (fala contínua 75 s) e `F-LIVE-C2` (pausas curtas) — 2–3 reps nos rápidos, 1–2 nos pesados; `F-LIVE-C3` (ruído) — medir falsos positivos / alucinação e `first_speech_ms`; `F-LIVE-C5` (120 s contínuos) — medir **deriva de fila em 90–120 s** (`idx_peak`, `spool_peak`, `lag` por janela ao longo do tempo, spool pós-stop = 0).
- **Teto por tentativa longa:** 45 min monitorados no host; em timeout, preservar parcial, encerrar só o lab com segurança e registrar censura (nunca inventar RTF/qualidade).

### Bloco 4 — Oráculos críticos do ao vivo (§6.4.4 + pendências T01/T03)

1. **Oráculo da cauda — `Parar` no meio da frase × `Cancelar`:** em `F-LIVE-C4` e `F-LIVE-C5`, disparar `Parar` no meio da frase final em `tiny`, `base`, `small` (CPU e Vulkan), ≥ 3 reps nos rápidos: classificar cada rep em `CAUDA_OK`, `CAUDA_PERDIDA`, `CAUDA_PARCIAL` ou `CAUDA_DUPLICADA` (em `F-LIVE-C4` o marcador repete 3× na fonte → `CAUDA_OK` por presença; `DUPLICADA` só vale para `C5`), verificando `balanced == true`, `perdidas == 0` e spool pós-stop = 0. Contrastar com `Cancelar` no meio da fala (`CAUDA_DESCARTADA`): confirmar liberação de spool, contadores zerados e próxima sessão limpa.
2. **Falso `pipeline-rejected` no Parar (`DEF-WCPP-001`):** registrar em 100% das paradas normais se `status` diz "parcial — pipeline recusou leitura" enquanto o cartão diz "Concluído" com `balanced=true, perdidas=0` (quantificar taxa x/N por modelo/backend).
3. **Disjuntor com histerese:** sob carga real (`small` CPU e/ou `v3Turbo` Vulkan em `F-LIVE-C5`), medir `preview_failures`, `SkipReason`, `ema_preview_ms`, contagem de prévias descartadas e provar se os chunks definitivos continuaram sendo entregues sem travar.
4. **Scroll manual com overflow real (pendência T03 S11):** em `F-LIVE-C5` (120 s contínuos, `tiny` ou `base` Vulkan), provar primeiro `contentHeight > viewHeight` (overflow real!), rolar a view para cima durante a transcrição ativa e medir `scrollY` ao longo de ≥ 10 atualizações incrementais. Veredito: `OK` (preservou posição) vs `SCROLL_PUXADO` (+ ficha `DEF-*`).
5. **Sessão longa de 5 min (300 s):** executar pelo menos 1 sessão contínua de 5 min no microfone vermelho (`base` Vulkan e `tiny` CPU, usando `F-LONGO` em PCM ou loop contínuo de `F-LIVE-C5`): medir PSS inicial/pico/final, temperatura, `idx_peak`, `spool_peak`, `balanced`, `perdidas`, `stop_finalize_ms` e os três relógios.

### Bloco 5 — Microfone Branco (gravação → transcrição) no Whisper.cpp

- Executar o fluxo completo do microfone branco (PCM injetado no lab → WAV gravado → `transcribeRecordedWav`) em `tiny`, `base`, `small` × `{CPU, Vulkan}` com `F-CURTO` e `F-PAR-A`/`F-PAR-B` (2–3 reps) + `v3Turbo` Vulkan com `F-CURTO` (1–2 reps).
- Medir `t_transcribe_ms`, `RTF`, WER/CER, `effectiveBackendKind()`, `native_params`, coerência texto/resumo/clipboard e confirmar `DEF-WCPP-009` (ausência de `OutputSession` nas rotas vivas).

---

## D. Entregáveis obrigatórios da T04

Salvar tudo em `D:\Projetos\SIG\docs\especialista\whisper\testes\`:

1. `relatorios/RELATORIO-WHISPER-TESTES-T04.md` — contendo todos os 10 itens do plano §8, com todas as tabelas geradas automaticamente do JSON/CSV, perfil VAD (`strategy_desc`) em cada linha e classificação `DENTRO`/`FORA`/`NAO_MEDIDO`.
2. `benchmarks/BENCH-WHISPER-T04-LIVE-B0.md` + `.csv` (baseline `B0`).
3. `benchmarks/BENCH-WHISPER-T04-LIVE.md` + `.csv` (matriz de perfis + matriz principal vermelho + oráculo da cauda + três relógios) e `benchmarks/BENCH-WHISPER-T04-BRANCO.md` + `.csv` (microfone branco).
4. Fichas `defeitos/DEF-WCPP-*.md` atualizadas (`DEF-WCPP-001`, `003`, `004`, `005`, `009`) + novas fichas `DEF-WCPP-011+` para qualquer falha nova (`CAUDA_PERDIDA`, `FORA` de SLO, `SCROLL_PUXADO`, falha do disjuntor, etc.) + `defeitos/INDICE-DEFEITOS.md` atualizado.
5. `fixtures/ref-F-LIVE-C5.txt` + `fixtures/MANIFESTO-FIXTURES.md` atualizado.
6. `evidencias/T04/` com `INDEX.md`, JSONL/JSONs por célula, amostras de 1 Hz de `churn`, screenshots de spans/scroll/cartão e logcat filtrado.
7. `manifestos/MANIFESTO-T04.sha256` + atualização do `INDEX.md` da campanha.

Ao concluir, **pare** e devolva o caminho do relatório da T04 para revisão antes da T05.
