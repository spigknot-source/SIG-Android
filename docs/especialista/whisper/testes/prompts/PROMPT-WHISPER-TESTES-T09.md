# PROMPT — Rodada T09 · Integridade do Texto + Microfone Branco + Microfone Vermelho no Onnx RT e Paridade do Ao Vivo (§6.4.4e)

Você é o **executor** da campanha de testes do Whisper local do SIG Android no aparelho **PJA110 / SM8550** via ADB (`adb connect 100.114.88.45:5555`). **O usuário não vai tocar no celular.**

A **T08 foi aceita tecnicamente**, com uma ressalva documental bloqueante: o relatório foi gravado truncado (`revisoes/REVISAO-WHISPER-TESTES-T08.md`). **Esta é a Rodada T09**: a T03 (integridade do texto) e a T04 (microfones branco e vermelho) refeitas no **Onnx RT**, com a bateria completa do §6.4 do plano e a **paridade do ao vivo ORT × Whisper.cpp** de §6.4.4(e). É uma rodada longa. Os blocos são retomáveis por ledger e estão priorizados (§F).

---

## 0. Regras invioláveis (valem do início ao fim)

1. **Anti-wipe:** NUNCA rodar `adb uninstall`, `pm clear` ou `connectedDebugAndroidTest`/`connectedAndroidTest` contra `br.gov.sp.pcsp.launcher`. Só instrumentar `br.gov.sp.pcsp.whisperlab` / `.test`; `adb install -r` só no `.test` (o APK do lab só pode ser reinstalado se for indispensável, e nesse caso registrar SHA antes/depois e justificar no §7). Não usar CPH2747.
2. **Zero edição de produção:** NÃO alterar `app/src/main/**`, `app/src/main/cpp/**`, `NativeDependencyManager.kt`, pacotes nativos/ZIPs nem pacotes ORT/NPU. Código novo somente em `app/src/androidTest/**` e `docs/especialista/whisper/testes/scripts/`. **Sem correção de código.**
3. **Zero publicação / git write.** Preservar 100 % do WIP alheio. `git-status-antes.txt` **antes** de criar qualquer arquivo da T09; `git-status-depois.txt` **depois** de todos os entregáveis e **antes** do manifesto, por redirecionamento direto (1 entrada por linha).
4. **Não sobrescrever T01–T08**, com a única exceção do passo A.0. Evidências novas só em `evidencias/T09/`; manifesto em `manifestos/MANIFESTO-T09.sha256`.
5. **Zero troca silenciosa de motor/hardware (regra 10), agora por chunk:** cada janela definitiva e cada prévia do ao vivo registra a linha `live ort-rota efetiva=<rota> replay=<x>` (`WhisperOrtRoute.kt:432`). `rota_efetiva ≠ pedido`, `replay ≠ "-"` sem sinal na UI, ou execução no Whisper.cpp (sinal: `faJobBegin("live")`, `WhisperActivity.kt:5806`) é **`FAIL` + ficha**. Recusa por desenho = `RECUSADO`. Nada executou = `NAO_ENGAJADO` (nunca `fallback=true`).
6. **`NAO_MEDIDO` (regra 11) + ausência de log ≠ evidência (regra 7):** antes de afirmar "não ocorreu", provar que o instrumento captaria o evento (controle positivo).
7. **Vacinas do harness (obrigatórias, herdadas da T05–T08):** driver único (`Get-CimInstance Win32_Process` sem `python.exe`/`adb.exe` órfão); `logcat -G 32M` + extração por célula; `adb exec-out` validado (rejeitar `cat:`/`ls:`/`run-as:`/`No such file`); gate térmico **antes de cada célula E de cada repetição** (bateria < 38 °C, skin HAL < 38 °C — fonte `hal`, nunca `cached` —, `thermal_status < 3`), com espera e retry; extras de `am instrument` lidos como String (`toIntOrNull`); nunca paralelizar inferências; tabelas só por `scripts/t09_analisar.py`.
8. **Vacina nova (ressalva T08):** `scripts/t09_analisar.py` inclui um check de **integridade do relatório**: os 10 títulos `## 1.` … `## 10.` presentes, zero ocorrência de `[truncated`, e SHA relido do disco = SHA do conteúdo gerado. **Gravar o relatório em partes, se necessário, e reler do disco antes do manifesto.** O check também lê **todos os subdiretórios** (parciais, abortos, retries).
9. **Lab ≠ produção:** o `whisperlab` foi compilado da árvore com WIP alheio em `app/src/main/**` (ex.: `WhisperOrtRoute.kt`, `LiveTextCommitter.kt`, `LivePreviewPolicy.kt`, `WhisperActivity.kt`). Registrar no pré-voo o SHA-256 desses 20 fontes e o SHA do APK do lab instalado. Todo achado vale para **o lab**; o relatório não pode afirmar que o `launcher 1.519` se comporta igual.
10. **Relatório no formato exato dos 10 itens do plano §8.** **Parar ao fim da T09** e aguardar revisão antes da T10.

---

## A. Pré-voo, saneamento da T08 e preparação

### A.0 — Reemissão do relatório da T08 (obrigatória, antes de qualquer célula)

1. Arquivar a versão truncada como `evidencias/T08/relatorio-T08-truncado-original.md` (cópia byte a byte; SHA `a45773e5…` deve conferir).
2. Reescrever `relatorios/RELATORIO-WHISPER-TESTES-T08.md` **completo**: §1–§4 preservados (com a frase do §4 terminada) + **§5 Achados, §6 Comandos e exit codes (do `t08-ledger.jsonl`), §7 Desvios (incluindo os 2 abortos térmicos do turbo CPU longo e as 2 falhas de build do `espelho()`), §8 Confirmações, §9 Pendências, §10 Lista de arquivos**. Errata no topo listando as ressalvas 3–5 da revisão: check cego de abortos; `threads_efetivos` = eco da preferência (o thread real do ORT fica `NAO_MEDIDO`); 138 = 114 válidas + 24 warmups.
3. Corrigir `scripts/t08_analisar.py`: contar as parciais térmicas (esperado 2) e incluir o check de integridade do relatório. Gravar o resultado em `evidencias/T08/t08-checks-r1.txt` (o `t08-checks.txt` original não é alterado).
4. Emitir `manifestos/MANIFESTO-T08-R1.sha256` cobrindo os arquivos novos ou alterados do A.0. **`MANIFESTO-T08.sha256` não é alterado.**

### A.1 — Pré-voo do aparelho (`evidencias/T09/00-prevoo/`)

- `git-status-antes.txt`; `adb connect/devices`; bateria (≥ 50 % ou carregando), temperaturas (HAL), `thermal_status`, `df`, `logcat -G 32M`, `boot_id`.
- `launcher` somente leitura (`1.519`/82, SHA do APK). Lab e `.test`: versão + SHA do APK + `lastUpdateTime`.
- Revalidar, sem rebaixar: nativas v15 (20), QAIRT v1 (14), NPU float 16 / W8A16-small 13 / turbo 8, os 4 pacotes ORT (`a76c7fc77498b3f2`, `f05b732a9354673f`, `c760dea0017aa666`, `773ded06d55ed782`) e o ponteiro `active`. Dono de `files/` = `10534:10534` (vacina `DEF-ORT-002`).
- Fixtures por SHA: `F-CURTO`, `F-PAR-A`, `F-PAR-B`, `F-SILENCIO`, `F-LIVE-C1..C4`, `F-LIVE-C5` (121,005 s, `979cf490…`, marcadores `ECHO-DOIS` / `ZULU-OITO`) + referências.

### A.2 — Passo 0 (§6.4.3) e contrato ORT ao vivo

1. **Perfil VAD padrão do APK do lab com motor ORT:** 1 sessão curta sem override; perfil provado por `strategy_desc` (nunca pelo campo `strategy`).
2. **Parâmetros efetivos do ORT ao vivo:** registrar o que o motor honra (greedy, prompt com timestamps, idioma fixo pt/en/es) e o que recusa (`WhisperOrtSelection.UnsupportedKnob`). `beam`/`best_of` da tela **não se aplicam** ao ORT: registrar como `N/A (ORT greedy)`, não como `5`.
3. **Contrato obsoleto (ressalva 7):** provar por instrumentação ou log se `WhisperOrtSelection.rejectionFor/select` é consultado nos caminhos branco/vermelho. Resultado: `CONSULTADO` / `NAO_CONSULTADO`, com evidência.

---

## B. Métricas obrigatórias

**Toda célula (branco, vermelho, arquivo):** `run_id`, motor (`ORT` provado), `modelo`, `hardware_pedido`, `rota_efetiva` por chunk, `replay`, `active` antes/depois, `strategy_desc`, `threads` (preferência), `pss_pico_mb`, temperaturas antes/depois, `thermal_status`, `status`, oráculo de texto.

**Ao vivo (§6.4.2), idêntico à T04:** `first_speech_ms`, `first_partial_ms`, `ttft_motor_ms`, `Δ_ui` p50/p95 (declarar que mede publicação), `lag` p50/p95, `idx_peak`, `spool_peak`, spool pós-stop, `balanced`, `perdidas`, `stop_finalize_ms`, série de fila/lag em C5, WER/CER + **erros absolutos/Nref**, `churn` por amostragem de `live_transcript_text` a **1 Hz** (sem amostra válida → `NAO_MEDIDO`, e a célula não pode ser `DENTRO`), reescritas de `COMMITTED`, três relógios do cartão (§6.4.4f) com `eficiência ≈ 1/RTF`, `preview_failures`/`SkipReason`/`ema_preview_ms`.

**Classes §6.4.1 (declarar no relatório):**
- **Rápidos:** todas as rotas ORT **NPU** (inclusive turbo NPU e turbo `NPU→CPU`) + ORT **CPU `tiny`/`base`**.
- **Pesados:** ORT **CPU `small`/`v3Turbo`**.
- **ΔWER e critérios "vs `B0`"** são calculados contra a **`B0` ORT medida nesta rodada** (Bloco 3). O cruzamento com a `B0` do Whisper.cpp (T04) vai numa tabela separada, apenas informativa.

---

## C. Blocos de execução

### Bloco 1 — O caminho real do usuário: `DEF-ORT-001` / `DEF-ORT-003` na tela (P0)

Na `WhisperActivity` do lab, por UI real (cliques via instrumentação/uiautomator, screenshot + dump em cada passo):

1. **Troca de modelo com os 4 ORT instalados** (`active=turbo`): selecionar `tiny`, `base` e `small` → clicar no microfone **branco** e no **vermelho**. Registrar a mensagem exata, o que é oferecido (ativar? arquivo?) e se algum caminho ativa o modelo sem passar pelo arquivo. Esperado pela T07: bloqueio pela Gatilho B. 3 reps por modelo × microfone.
2. **Ativação pelo fluxo de arquivo** → repetir os microfones: provar `Pronto` e transcrição ORT efetiva (marcador `ALFA-SETE` presente).
3. **`HYBRID` herdado (`DEF-ORT-003`):** com `turbo` + `HYBRID` selecionado, trocar para `tiny`/`base`/`small` e registrar **o que a tela mostra** (rótulo, menu, resumo). Em seguida rodar arquivo, branco e vermelho. Provar por `live ort-rota efetiva=`/recibo se executou em `CPU`, e se houve recusa visível ou conversão silenciosa. Ao vivo convertido em silêncio → atualizar `DEF-ORT-003` (escopo ao vivo, taxa x/N).
4. **Idioma não suportado:** `auto` (e um idioma fora de pt/en/es) com motor ORT nas 3 rotas. Esperado: recusa explícita (`WhisperOrtRoute.kt:396-398`), sem cair no Whisper.cpp.

### Bloco 2 — Microfone branco no ORT (P0)

- PCM injetado (`WhisperLabSeams.injectedRecordingSource`) → WAV → transcrição ORT. **`tiny`/`base`/`small` × {CPU, NPU}** e **`v3Turbo` × {CPU, NPU, `NPU→CPU`}**, com `F-CURTO` + `F-PAR-A` → `F-PAR-B`; 3 reps (turbo CPU: 2).
- Medir `t_transcribe_ms`, RTF, WER/CER + erros/Nref, rota efetiva + recibo, oráculo de 6 fontes (tela, árvore de acessibilidade, arquivo de saída, JSONL/terminal, Copiar real, `resumo_text`/`status`/`output_file_name`).
- Comparar com a T08 (arquivo, mesmo modelo/hardware): `Δ` de tempo e WER, gerados pelo script.

### Bloco 3 — Baseline `B0` ORT (§6.4.7 adaptado) (P0)

- Perfil `B0` (`max=15000ms, corte=3000ms`) via `WhisperLabSeams.liveStrategySpec()` → `LiveStrategyProfiles.named("B0")`, provado por `strategy_desc`.
- `F-LIVE-C1` e `F-LIVE-C5` em `tiny`/`base`/`small` × {CPU, NPU} + `v3Turbo` NPU; 2 reps nos rápidos, 1 nos pesados.
- Gerar `benchmarks/BENCH-WHISPER-T09-LIVE-B0.{md,csv}`.

### Bloco 4 — Matriz principal do microfone vermelho (perfil padrão do APK) (P0)

- **9 combinações:** `tiny`/`base`/`small` × {CPU, NPU} + `v3Turbo` × {CPU, NPU, `NPU→CPU`}.
- **Fixtures:** `F-LIVE-C1` (contínua) e `F-LIVE-C2` (pausas): 3 reps nos rápidos, 2 nos pesados. `F-LIVE-C3` (ruído): 1–2 reps, para medir falsos positivos/alucinação e `first_speech_ms`. `F-LIVE-C5`: 2 reps nos rápidos e 1 nos pesados, para medir **deriva de fila em 90–120 s** (`idx_peak`, `spool_peak`, `lag` por janela, spool pós-stop = 0).
- **Teto:** 45 min por tentativa, monitorado no host. Em timeout, preservar a parcial, encerrar só o lab e registrar como censurado.
- **Contraste com a T04** (mesma fixture e perfil): tabela ORT × Whisper.cpp por modelo, com `Δ_ui`, `lag`, `idx_peak`, `stop_finalize_ms`, WER e reescritas `COMMITTED`, gerada pelo script a partir de `BENCH-WHISPER-T04-LIVE.csv`.

### Bloco 5 — Paridade do ao vivo ORT (§6.4.4e — semente `DEF-ORT-002` do plano) (P0)

Para cada item: controle positivo do instrumento + medição + veredito `PARIDADE_OK` / `PARIDADE_PARCIAL` / `SEM_PARIDADE`.

1. **`LiveSegmentTime` → committer:** por sessão, contar os commits pelo caminho temporal (`KIND_SEG`) × estimado (`KIND_EST`) e as janelas com `segs` vazio (`WhisperOrtRoute.kt:438-444`, `WhisperOrtLiveSegments`). Conferir os `t0/t1` contra a posição do marcador na fixture. Mesmo cálculo para o Whisper.cpp (T04 ou 1 sessão de controle CPP `base` CPU em C1, se o log da T04 não tiver o campo).
2. **Streaming intra-decode (`onPartialText`):** contar as parciais publicadas por janela (`publishOrtPartialNow`), provar que **nunca entram no committer** (o texto `COMMITTED` não muda por parcial), que são suprimidas com a prévia em andamento (`livePreviewRunning`, `WhisperActivity.kt:5824`) e que não sobrevivem a cancelar/stop (fence por geração).
3. **Isolamento de `previewCancelled`:** sob carga (`small` CPU e `v3Turbo` CPU em C5), provar que cancelar/descartar uma prévia **não cancela** a janela definitiva (`deveCancelarChunkOrt`, `WhisperActivity.kt:~7277`): 0 janelas definitivas perdidas, com `balanced == true`.
4. **Telemetria equivalente:** diff campo a campo entre o JSONL ao vivo ORT e o JSONL ao vivo CPP da T04 (mesmos eventos: `live_job_start`, `clock_preview_end`, `live_terminal`, `first_partial_ms`, `idx_peak`, `spool_peak`, `balanced`, `stop_finalize_ms`, `native_params`/equivalente, `ema_preview_ms`…). Todo campo ausente no ORT vira linha `NAO_MEDIDO` na tabela de conformidade.
5. **Veredito:** se a paridade se confirmar, a semente do plano fecha como `NAO_REPRODUZIDO NO LAB` (com a ressalva lab ≠ produção). Se não se confirmar, abrir ficha com o **próximo ID livre (`DEF-ORT-004` em diante)**.

### Bloco 6 — Oráculos críticos do ao vivo (§6.4.4) (P1)

1. **Cauda — `Parar` × `Cancelar`:** `F-LIVE-C4` e `F-LIVE-C5`, Parar no meio da frase final em `tiny`/`base`/`small` × {CPU, NPU} + turbo NPU, ≥ 3 reps nos rápidos. Vereditos: `CAUDA_OK` / `PERDIDA` / `PARCIAL` / `DUPLICADA` (`DUPLICADA` só vale em C5), com `balanced`, `perdidas == 0` e spool pós-stop = 0. `Cancelar` → `CAUDA_DESCARTADA`, com a próxima sessão limpa.
2. **Falso `pipeline-rejected` (`DEF-WCPP-001`) no ORT:** taxa x/N em 100 % das paradas normais (meio da fala × EOF). Se reproduzir, atualizar a ficha como **independente do motor**.
3. **Reescrita de `COMMITTED` (`DEF-WCPP-011`) no ORT:** amostrar os spans a cada atualização. Taxa x/N por modelo/hardware.
4. **Disjuntor com histerese:** `small` CPU e `v3Turbo` CPU em C5. Medir prévias descartadas, `preview_failures`, `ema_preview_ms` e provar que as definitivas continuaram saindo.
5. **Scroll com overflow real:** C5, rápido NPU. Provar `contentHeight > viewHeight`, rolar para cima durante a sessão e medir `scrollY` em ≥ 10 atualizações (`OK` / `SCROLL_PUXADO`).
6. **Distinção visual:** screenshot + spans (`#FFB8F7FF` normal × `#88B8F7FF` itálico) e parcial intra-decode visualmente distinta do confirmado.
7. **Sessão longa de 5 min:** `base` NPU e `tiny` CPU (loop de C5 ou `F-LONGO` em PCM). Registrar PSS inicial/pico/final, temperatura, `thermal_status`, fila, `balanced`, `perdidas`, `stop_finalize_ms` e os três relógios.

### Bloco 7 — Matriz de perfis `B0 × C1 × C2 × C2_700` (§6.4.6) (P1)

- Mesma fixture (`F-LIVE-C1` e `F-LIVE-C5`), uma linha por perfil, em **`base` CPU**, **`base` NPU** e **`v3Turbo` NPU**. Registrar `strategy_desc`, `Δ_ui`, `lag`, `idx_peak`, WER, `stop_finalize_ms`, `churn` e RTF das definitivas.

### Bloco 8 — Integridade do texto no ORT (protocolo T03, oráculo de 6 fontes, ≥ 3 reps) (P1)

Baseline `tiny` NPU, com trocas para `base`/`small`, CPU ↔ NPU e **ORT ↔ Whisper.cpp**:

- **S01** A → B (`F-PAR-A`/`F-PAR-B`) no arquivo ORT. **S02** troca de modelo/hardware/**motor** entre execuções (`STALE`/`MISTURA`/`RESUMO_ERRADO`). **S03** Copiar/Compartilhar/Exportar em A → B. **S04** Limpar + novo Copiar + novo job (revalidar `DEF-WCPP-007` no ORT). **S05** cancelar B no meio + C (callback tardio de B). **S06** `recreate()` pós-conclusão (`DEF-WCPP-008`) + background/foreground durante job (turbo CPU para durar). **S07** `kill -9` com job ORT em andamento + reabertura. **S08/S09** arquivo ↔ branco ↔ vermelho na mesma Activity (`DEF-WCPP-009`/`010` no ORT). **S10** troca de `active` (ativar outro modelo pelo arquivo) entre dois jobs: o texto/resumo seguinte é do modelo novo?
- Cada `DEF-WCPP-00x` revalidado recebe a anotação **"reproduz no ORT x/N"** ou **"não reproduz no ORT"**. Defeitos que reproduzem nos dois motores são marcados como **independentes do motor** (insumo da T10).

### Bloco 9 — Silêncio e alucinação no ORT (`DEF-WCPP-014` equivalente) (P1)

- `F-SILENCIO` × 4 modelos × {CPU, NPU} × {arquivo, branco, vermelho}, 1–2 reps. Texto não vazio = registrar o rótulo por modelo. Se reproduzir, ficha `DEF-ORT-00x` (ou anotação cruzada na `DEF-WCPP-014`, se o padrão for idêntico).

### Bloco 10 — Sonda no `launcher` de produção (somente leitura) (P2)

- Abrir a tela Whisper do `br.gov.sp.pcsp.launcher`, ler o motor/modelo/hardware selecionados e o estado dos pacotes ORT, e capturar screenshot + dump. **Sem gravar, baixar, ativar ou transcrever.** Objetivo: registrar se o estado de produção é compatível com o relato original (`DEF-ORT-001`). Qualquer passo que exija alterar estado → `BLOQUEADO (anti-wipe)`.

---

## D. Defeitos

- Próximo ID livre: **`DEF-ORT-004`**. Ficha no formato do plano §8 (taxa x/N, passos ADB, esperado × obtido, evidências, hipótese com arquivo:linha). **Sem correção.**
- Atualizar `DEF-ORT-001` (caminho real da tela, Bloco 1), `DEF-ORT-003` (tela + ao vivo) e as `DEF-WCPP-*` revalidadas no ORT, além de `defeitos/INDICE-DEFEITOS.md` (seção "Atualizações da T09" e coluna de motor).
- Toda célula ao vivo `FORA` do §6.4.1 abre ou atualiza ficha (nunca "motor reprovado").

---

## E. Entregáveis

1. **A.0:** `RELATORIO-WHISPER-TESTES-T08.md` completo, `evidencias/T08/relatorio-T08-truncado-original.md`, `t08-checks-r1.txt`, `MANIFESTO-T08-R1.sha256`.
2. `relatorios/RELATORIO-WHISPER-TESTES-T09.md` com os 10 itens do §8, perfil VAD em cada linha ao vivo, classe `DENTRO`/`FORA`/`NAO_MEDIDO` por métrica e por célula, e a seção "lab ≠ produção".
3. `benchmarks/BENCH-WHISPER-T09-LIVE-B0.{md,csv}`, `BENCH-WHISPER-T09-LIVE.{md,csv}` (perfis + matriz principal + cauda + relógios + paridade + ORT × CPP), `BENCH-WHISPER-T09-BRANCO.{md,csv}` e `BENCH-WHISPER-T09-TEXTO.{md,csv}`, todos gerados por `scripts/t09_analisar.py`.
4. **Tabela de conformidade parcial §6.4.1** (ORT × hardware × modelo × métrica × classe): insumo direto da T10.
5. `evidencias/T09/` com `INDEX.md`, `00-prevoo/`, uma pasta por bloco (`01-tela-def-ort` … `10-sonda-producao`), JSONL/logcat por célula, amostras de `churn` a 1 Hz, screenshots/dumps, `t09-ledger.jsonl`, `t09-checks.txt` (`PASS N/N`, incluindo o check de integridade do relatório) e `git-status-depois.txt`.
6. Runner em `app/src/androidTest/.../T09Ort*Test.kt` (reaproveitar `T03TextIntegrityTest`/`T04LiveTest`/`T08OrtBenchmarkTest` por composição, sem editar os arquivos das rodadas anteriores) + `scripts/t09_*.py`.
7. `manifestos/MANIFESTO-T09.sha256` validado com 0 divergências + `INDEX.md` da campanha atualizado.

---

## F. Prioridade e critério de parada

- **Ordem:** A.0 → A.1/A.2 → Blocos 1–5 (**P0**) → Blocos 6–9 (**P1**) → Bloco 10 (**P2**).
- Se o orçamento acabar, os blocos P1/P2 não executados entram como `NAO_MEDIDO (não executado — ledger retomável)`, com as specs prontas em `scripts/spec-t09-*.json`. **Nunca encurtar um bloco P0 para caber.**
- Ao concluir, gerar benchmarks, relatório, `git-status-depois.txt`, `t09-checks.txt` (com o relatório relido do disco) e o manifesto. **Pare** e devolva o caminho do relatório da T09 para revisão antes da T10 (consolidação final).
