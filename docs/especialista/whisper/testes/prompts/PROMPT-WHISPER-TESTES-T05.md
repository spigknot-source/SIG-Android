# PROMPT — Rodada T05 · Robustez, Ciclo de Vida, Estresse Térmico e Alucinação em Silêncio (Whisper.cpp)

Você é o **executor** da campanha de testes do Whisper local do SIG Android no aparelho **PJA110 / SM8550** via ADB (`adb connect 100.114.88.45:5555`). **O usuário não vai tocar no celular.**

A **T04 foi aceita com ressalvas documentais menores** (`revisoes/REVISAO-WHISPER-TESTES-T04.md`). **Esta é a Rodada T05** — última bateria de execução da Fase A (Whisper.cpp) antes da consolidação (T06).

---

## 0. Regras invioláveis (valem do início ao fim)

1. **Anti-wipe:** NUNCA rodar `adb uninstall`, `pm clear` ou `connectedDebugAndroidTest`/`connectedAndroidTest` contra `br.gov.sp.pcsp.launcher`. Só instrumentar `br.gov.sp.pcsp.whisperlab` / `.test` (`adb install -r` apenas no `.test`).
2. **Zero edição de produção:** NÃO alterar `app/src/main/**`, `app/src/main/cpp/**`, `NativeDependencyManager.kt`, pacotes nativos ou ZIPs. Código novo somente em `app/src/androidTest/**` (flavor `whisperlab`) e `docs/especialista/whisper/testes/scripts/`.
3. **Zero publicação / git write:** NÃO commitar, NÃO dar push, NÃO publicar nada. Preservar 100% do WIP alheio (`git status --porcelain` + `HEAD` antes/depois).
4. **Não sobrescrever T01–T04:** evidências novas exclusivamente em `docs/especialista/whisper/testes/evidencias/T05/` e manifesto próprio em `docs/especialista/whisper/testes/manifestos/MANIFESTO-T05.sha256`.
5. **Zero troca silenciosa de motor/hardware (regra 10):** sob estresse térmico, OOM ou erro de modelo/disco, a falha **tem de ser explícita e diagnosticável**. Troca oculta GPU→CPU, CPU→outro modelo ou ORT→CPP é **`FAIL`** + ficha `DEF-*`.
6. **Dado não medido é `NAO_MEDIDO` (regra 11) + ausência de log ≠ evidência (regra 7).**
7. **Segurança do aparelho nos testes destrutivos:**
   - Testes de modelo ausente/corrompido/truncado acontecem **somente no sandbox do lab** (`br.gov.sp.pcsp.whisperlab`), fazendo backup antes e **restaurando + conferindo SHA-256** ao fim do bloco.
   - **NUNCA** encher `/data` a ponto de deixar menos de **1 GB livre** (risco de corromper dados do sistema ou do launcher). Para armazenamento baixo/erro de escrita, usar método seguro (detalhado no Bloco 4).
8. **Relatório no formato exato de 10 itens do plano §8** + todas as tabelas geradas automaticamente dos JSONs/CSV pelo script analisador.
9. **Parar ao fim da T05** após entregar o relatório e aguardar revisão antes da T06.

---

## A. Pré-voo e saneamento documental rápido da T04 (5 min, sem reexecutar T04)

1. **Pré-voo do aparelho:** conferir `100.114.88.45:5555`, bateria (exigir ≥ 50% ou carregando), temperatura inicial (< 38 °C), armazenamento livre em `/data` e `/sdcard`, `libsig_whisper.so` v15, pacotes instalados, modelos `tiny`/`base`/`small`/`v3Turbo`, fixtures (`F-CURTO`, `F-SILENCIO`, `F-LIVE-C1`, `F-LIVE-C5`, `F-LONGO`). Salvar em `evidencias/T05/00-prevoo/`.
2. **Saneamento documental da T04 (sem reexecutar testes):**
   - `defeitos/INDICE-DEFEITOS.md`: remover cabeçalho vazio duplicado `## Atualizações da T04` (linha 25), trocar `\DEF-WCPP-*\` por crases `` `DEF-WCPP-*` `` (linhas 50–56) e atualizar o `Estado` do `DEF-WCPP-005` na tabela principal.
   - `evidencias/T04/INDEX.md`: corrigir referência a `benchmarks/BENCH-WHISPER-T04-BRANCO.md` e remover parágrafo `Blocos:` duplicado.
   - **Verificação rápida de `ref-F-LIVE-C1.txt` vs `c1_75s.pcm` (1 min):** conferir apenas por que `c1_75s.pcm` deu WER 1,0–1,4 em todos os modelos na T04 (ex.: referência mais curta/diferente do áudio) e registrar em 3 linhas na seção de pendências/notas para a T06.

---

## B. Blocos obrigatórios da T05

### Bloco 1 — 20 sessões seguidas (vazamento de memória, threads, FDs e arquivos temporários)
- Executar **20 sessões consecutivas sem `force-stop`** na mesma instância do lab:
  - **Rota arquivo (10 sessões):** `F-CURTO` em `tiny` Vulkan (ou intercalando `tiny` CPU / `tiny` Vulkan).
  - **Rota microfone vermelho (10 sessões):** `F-LIVE-C4` (28 s) ou `F-CURTO` em `tiny` Vulkan com `Parar` normal.
- A cada sessão (`i = 1..20`), coletar:
  - `dumpsys meminfo br.gov.sp.pcsp.whisperlab` (Total PSS, Native Heap, Dalvik Heap, Graphics/GL/Vulkan),
  - contagem de threads (`/proc/<pid>/status` `Threads:` ou `/proc/<pid>/task`),
  - contagem de file descriptors abertos (`/proc/<pid>/fd` via `run-as`),
  - lista/tamanho de arquivos em `cache/` e `files/` temporários (detectar WAV/PCM/spool órfãos),
  - `t_transcribe_ms` / `stop_finalize_ms`, `effectiveBackendKind()`, status final e temperatura.
- **Critério:** reportar inclinação/tendência (sessão 1 vs 10 vs 20). Se houver crescimento monotônico de PSS (> +50 MB líquidos após estabilização), FDs, threads ou arquivos órfãos, abrir ficha `DEF-WCPP-*`.

### Bloco 2 — Troca rápida de modelo, backend e rota (estresse de estado e lifecycle)
- Na mesma instância do lab (sem `force-stop` entre passos), executar uma sequência rápida de **≥ 12 transições** alternando:
  - modelos: `tiny` → `base` → `small` → `tiny` → `v3Turbo` (curto) → `tiny`,
  - backends: `CPU` ↔ `Vulkan`,
  - rotas: Arquivo → Microfone Vermelho (com `Cancelar` no meio) → Microfone Branco → Arquivo → Microfone Vermelho (com `Parar` normal).
- Verificar em cada transição: ausência de crash/ANR, `effectiveBackendKind()` exato (zero fallback silencioso), texto/resumo coerente (sem mistura), e liberação do modelo anterior (`releaseLoadedModel` / queda de PSS após sair do `v3Turbo`).

### Bloco 3 — Modelo ausente, vazio (0 B), truncado e corrompido (sandbox do lab apenas)
- Fazer backup prévio de `ggml-tiny.bin` (ou usar caminho isolado no sandbox do lab, restaurando o original ao final e conferindo SHA-256!).
- Testar os **4 cenários negativos** tanto na **rota arquivo** quanto no **microfone vermelho** (com CPU e Vulkan onde aplicável):
  1. **M1 — Modelo ausente** (arquivo removido do sandbox do lab).
  2. **M2 — Modelo vazio (0 bytes)**.
  3. **M3 — Modelo truncado** (primeiros 1 MB de `ggml-tiny.bin`).
  4. **M4 — Modelo corrompido** (1 MB de bytes aleatórios / cabeçalho inválido).
- **O que provar em cada cenário:**
  - O processo **não sofre crash nativo** (`SIGSEGV`/`SIGABRT`/tombstone) nem ANR;
  - A UI exibe **mensagem de erro explícita e compreensível** (capturar `status`, `resumo_text`, `terminal_text` e logcat);
  - **Não** ocorre fallback silencioso para outro modelo/backend;
  - **Recuperação:** após restaurar o `ggml-tiny.bin` íntegro (SHA conferido), a transcrição seguinte funciona normalmente sem precisar reiniciar o aparelho.

### Bloco 4 — Armazenamento baixo / erro de escrita (método seguro)
- **NUNCA** deixar `/data` do aparelho com menos de 1 GB livre.
- Testar de forma segura a reação do app a erro de escrita/espaço:
  - Verificar primeiro quanto espaço livre existe em `/data`.
  - No sandbox do lab, simular falha de escrita no diretório de saída/gravação (ex.: diretório de destino sem permissão de escrita `chmod 500`, ou arquivo bloqueando o nome do diretório esperado, ou destino indisponível no fluxo de gravação/exportação) **sem** comprometer o sistema.
  - Testar na rota **arquivo**, **microfone branco** (gravação WAV) e **microfone vermelho** (spool PCM).
  - Registrar exatamente o comportamento (erro explícito vs falha silenciosa vs crash) e restaurar permissões ao fim.
  - Se alguma condição de espaço real não puder ser simulada com segurança sem violar a margem de 1 GB em `/data`, classificar essa parcela como `NAO_MEDIDO (segurança do dispositivo)` e explicar.

### Bloco 5 — Estresse de memória / OOM do `v3Turbo` em GPU (Vulkan)
- Executar `v3Turbo` em **GPU (Vulkan)** na rota arquivo (`F-CURTO`, 3 reps seguidas sem `force-stop`) e na rota ao vivo (`F-LIVE-C4`, 1 rep — ou reutilizar o dado se já estiver no limite, mas aqui o foco é **telemetria fina de memória/GPU**):
  - Coletar `dumpsys meminfo` durante o carregamento, no pico da inferência e após `releaseLoadedModel()` (intervalo de 2–5 s durante a execução).
  - Inspecionar logcat para `OutOfMemoryError`, `VK_ERROR_OUT_OF_DEVICE_MEMORY`, `lowmemorykiller`, `lmkd`, `trimMemory` e `effectiveBackendKind()`.
  - **Regra 10:** se a GPU falhar por memória, a falha deve ser explícita; qualquer queda silenciosa Vulkan → CPU é **`FAIL`** + ficha `DEF-*`.

### Bloco 6 — Corrida térmica sustentada de 5 min (300 s)
- Executar carga contínua sustentada por **5 minutos** em **2 condições** (com resfriamento entre elas até `temp_bateria ≤ 33 °C`):
  - **T5-TERM-1 (Vulkan):** `small` em GPU (Vulkan) — loop contínuo de `F-CURTO` (ou `F-LONGO` + `F-CURTO`) por ≥ 5 min sem pausa.
  - **T5-TERM-2 (CPU):** `base` em CPU — loop contínuo de `F-CURTO` (ou `F-LIVE-C5` × 2,5) por ≥ 5 min sem pausa.
- Coletar série temporal a cada 15–30 s: `t_elapsed_s`, `temp_bateria_c`, `temp_skin_c`, `thermal_status`, `RTF` da iteração, `t_load_ms`, `t_transcribe_ms`, `pss_mb`, `effectiveBackendKind()`.
- **Provar:**
  - Degradação térmica de RTF (início vs meio vs fim da corrida de 5 min);
  - Ausência de crash/ANR/thermal kill;
  - **Zero fallback silencioso GPU→CPU** sob aquecimento (regra 10).

### Bloco 7 — `F-SILENCIO` (alucinação em silêncio puro)
- Verificar a fixture `F-SILENCIO` (10–15 s de silêncio puro 16 kHz mono PCM16; conferir no manifesto/sandbox).
- Executar `F-SILENCIO` em **4 modelos (`tiny`, `base`, `small`, `v3Turbo`)** × **{CPU, Vulkan}** na **rota arquivo** (2 reps cada) + em `tiny`/`base`/`small` (Vulkan) no **microfone branco** e **microfone vermelho** (2 reps cada).
- Para cada célula, registrar o **texto bruto retornado**, contagem de palavras/caracteres, se houve alucinação clássica do Whisper (`"Obrigado"`, `"Legendas"`, `"Inscreva-se"`, loops repetitivos), tempo de inferência e status.
- Classificar cada célula: `SILENCIO_LIMPO` (vazio / sem alucinação) vs `ALUCINACAO` (+ abrir/atualizar ficha `DEF-WCPP-*` se reproduzível).

---

## C. Entregáveis obrigatórios da T05

Salvar tudo em `D:\Projetos\SIG\docs\especialista\whisper\testes\`:
1. `relatorios/RELATORIO-WHISPER-TESTES-T05.md` — **obrigatório seguir literalmente os 10 itens numerados do plano §8** (1. Resumo executivo e veredito; 2. Estado inicial e final do aparelho; 3. O que foi executado célula por célula; 4. Tabelas de métricas geradas do JSON/CSV; 5. Achados / `DEF-*`; 6. Comandos executados e exit codes; 7. Desvios; 8. Confirmações de governança; 9. Pendências/sugestões para T06; 10. Lista completa de arquivos produzidos + manifesto).
2. `benchmarks/BENCH-WHISPER-T05-ROBUSTEZ.md` + `.csv` — curvas das 20 sessões (PSS/FDs/threads/órfãos), matriz de modelos corrompidos/ausentes, memória `v3Turbo`, série temporal da corrida térmica (5 min) e matriz de alucinação `F-SILENCIO`.
3. Fichas `defeitos/DEF-WCPP-013+` para cada defeito distinto encontrado (ex.: crash nativo em modelo corrompido, leak de PSS/FD/órfãos, alucinação sistemática em silêncio, falha silenciosa de escrita, fallback silencioso sob estresse térmico/OOM, etc.) + atualização de `defeitos/INDICE-DEFEITOS.md`.
4. `evidencias/T05/` com `INDEX.md`, JSONs/CSVs brutos, dumps `meminfo`, séries térmicas, tombstones/logcat de erro se houver crash.
5. `manifestos/MANIFESTO-T05.sha256` (escopo próprio da T05) + atualização do `INDEX.md` da campanha.

Ao concluir, **pare** e devolva o caminho do relatório da T05 para revisão antes da consolidação da Fase A (T06).
