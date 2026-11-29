# PROMPT — Rodada T09b · Saneamento T09 + Blocos Faltantes Onnx RT (UI `DEF-ORT-001/003`, Integridade de Texto, Silêncio, Oráculos e Sonda)

Você é o **executor** da campanha de testes do Whisper local do SIG Android no aparelho **PJA110 / SM8550** via ADB (`adb connect 100.114.88.45:5555`). **O usuário não vai tocar no celular.**

A **T08 (A.0) foi encerrada e aceita**. A **T09 foi aceita com ressalvas no escopo medido** (Blocos 2, 3, 4 e 5 = 186 células válidas — **NÃO reexecutar nenhum desses blocos**). Esta é a **Rodada complementar T09b** (`revisoes/REVISAO-WHISPER-TESTES-T09.md`): ela saneia o analisador da T09 (passo A.0) e executa exclusivamente o que faltou por falha de instrumento ou orçamento (**Blocos 1, 8, 9, 6 enxuto, 7 enxuto e 10**), liberando em seguida a **T10 (consolidação final A+B)**.

---

## 0. Regras invioláveis (valem do início ao fim)

1. **Anti-wipe:** NUNCA rodar `adb uninstall`, `pm clear` ou `connectedDebugAndroidTest`/`connectedAndroidTest` contra `br.gov.sp.pcsp.launcher`. Só instrumentar `br.gov.sp.pcsp.whisperlab` / `.test`; `adb install -r` só no `.test`. Não usar CPH2747.
2. **Zero edição de produção:** NÃO alterar `app/src/main/**`, `app/src/main/cpp/**`, `NativeDependencyManager.kt`, pacotes nativos/ZIPs nem pacotes ORT/NPU. Código novo somente em `app/src/androidTest/**` e `docs/especialista/whisper/testes/scripts/`. **Sem correção de código.**
3. **Zero publicação / git write.** Preservar 100 % do WIP alheio. `git-status-antes.txt` **antes** de criar qualquer arquivo da T09b; `git-status-depois.txt` **depois** de todos os entregáveis e **antes** do manifesto, por redirecionamento direto (1 entrada por linha).
4. **Não sobrescrever T01–T09**, com a única exceção do passo A.0 (novo arquivo `t09-checks-r1.txt` + `MANIFESTO-T09-R1.sha256`; **nunca** alterar `MANIFESTO-T09.sha256` nem `t09-checks.txt` originais). Evidências novas só em `evidencias/T09b/`; manifesto em `manifestos/MANIFESTO-T09b.sha256`.
5. **Zero troca silenciosa (regra 10):** cada célula de inferência exige recibo de rota efetiva (`ort-rota efetiva=<rota>`, incluindo **`htp-cpu`**) e validação automática real no analisador (nunca check no-op).
6. **`NAO_MEDIDO` (regra 11) + ausência de log/execução ≠ evidência (regra 7):** nos Blocos 8 e 9, exigir controle positivo `job_aceito=true` + transcrição executada antes de qualquer veredito de texto/alucinação.
7. **Vacinas do harness (obrigatórias):** driver único sem `python.exe`/`adb.exe` órfão; `logcat -G 32M` + coleta de JSON/JSONL **antes** de `logcat -t 60000`; gate térmico (bateria < 38 °C, skin **HAL** < 38 °C, `thermal_status < 3`) antes de cada célula/rep; nunca paralelizar inferências; tabelas só por script; vacina anti-truncamento (10 títulos `## 1.` … `## 10.`, zero `[truncated`, SHA relido do disco).
8. **Lab ≠ produção:** manter a delimitação explícita em todo achado; registrar SHA do APK do lab no pré-voo.
9. **Relatório no formato exato dos 10 itens do plano §8.** **Parar ao fim da T09b** e aguardar revisão antes da T10.

---

## A. Saneamento da T09 e Pré-voo

### A.0 — Saneamento do analisador da T09 (100 % host, antes de tocar no aparelho)

Corrigir `scripts/t09_analisar.py` (sem alterar JSON/JSONL/logcat brutos da T09):

1. **Contagem de chunks `htp-cpu`:** em `t09_analisar.py:449-452`, reconhecer `rota == "htp-cpu"` (contador próprio `htp_cpu` ou coluna `htp/htp-cpu/cpu/rp`). Provar que `v3Turbo × HYBRID` tem chunks `htp-cpu > 0` em 100 % das células.
2. **Check real de `fallback`:** substituir `ck("fallback", all(True for _ in pas), ...)` por validação real que compara `hw_pedido` × `logcat_rotas_distintas` / `rota_efetiva` por célula (`HYBRID` em modelo menor → `FAIL`; `v3Turbo × HYBRID` com `htp-cpu` → `OK`; demais `rota_efetiva ≠ hw_pedido` sem replay rotulado → `FAIL`).
3. **Distinção `CAUDA_OK` / `CAUDA_TROCA` / `CAUDA_PERDIDA` em C5:** checar presença do marcador `ZULU-OITO` **e** da frase final (`"fim do registro"` / `"nenhuma pausa longa"`). Se a frase final está presente sem o marcador literal, classificar `CAUDA_TROCA` (erro fonético de ASR), **não** `CAUDA_PERDIDA`.
4. **Alinhar contagem `186` vs `187`:** explicitar no check quais células entram em `INFER` (excluindo ou rotulando `smoke-perfil` explicitamente).
5. Gerar `evidencias/T09/t09-checks-r1.txt` (sem sobrescrever `t09-checks.txt`), regenerar `benchmarks/BENCH-WHISPER-T09-LIVE.{md,csv}` corrigidos, acrescentar uma **Errata A.0 da T09b** no topo de `RELATORIO-WHISPER-TESTES-T09.md` corrigindo §1 (P0 foi 4/5 porque Bloco 1 era P0), §5.3.3 (`CAUDA_TROCA` em C5) e §5.4 (`v3Turbo × HYBRID` honrou `htp-cpu`), e emitir `manifestos/MANIFESTO-T09-R1.sha256` (sem alterar `MANIFESTO-T09.sha256`).

### A.1 — Pré-voo enxuto (`evidencias/T09b/00-prevoo/`)

- `git-status-antes.txt`; `adb devices`; bateria, skin HAL, `thermal_status`, `df`, `boot_id`, `logcat -G 32M`.
- Confirmar sem rebaixar: `launcher 1.519` (SHA `3f083f72…`), `whisperlab` (SHA `4f5cafe9…`), 4 pacotes ORT + 4 NPU + QAIRT + nativas v15, dono `files/` = `10534:10534`.

---

## B. Correção do runner (diagnóstico já levantado na revisão)

Antes de rodar os Blocos 1, 8 e 9, corrigir os dois defeitos do runner em `T09bOrtFluxosTest.kt` (arquivo novo, sem editar `T09OrtFluxosTest.kt`):

1. **Causa de `job_aceito=false` (Blocos 8 e 9):** `T09OrtFluxosTest.kt:780-783` passava `modeloEfetivoConsentido = modelo` com rótulo curto (`"tiny"`), pulando `WhisperOrtModelCatalog.modeloParaPedido()` (`WhisperActivity.kt:2265`). Passar **`modeloEfetivoConsentido = null`** (ou o ID completo `WhisperOrtModelCatalog.modeloParaPedido(modelo)`) e garantir `active` apontando para o modelo pedido antes do despacho. **Provar com 1 célula smoke (`tiny` NPU `F-CURTO`) que `job_aceito=true`, `callback_chegou=true` e `texto_chars > 0` antes de rodar os Blocos 8 e 9.**
2. **Causa de `Activity destroyed` (Bloco 1):** diagnosticar no logcat por que a `Activity` do lab foi destruída ao clicar o microfone (permissão `RECORD_AUDIO` não concedida ao lab? diálogo/picker fechando a tela? `ActivityScenario` fechado?). Conceder `pm grant br.gov.sp.pcsp.whisperlab android.permission.RECORD_AUDIO` se faltar, usar `UiDevice` / `ActivityScenario` estável e **provar 1 clique smoke antes do Bloco 1**.

---

## C. Blocos de execução (priorizados)

### Bloco 1 — UI real: `DEF-ORT-001`, `DEF-ORT-003` e idioma `auto` (P0)

Na `WhisperActivity` do lab, por UI real (screenshot + `uiautomator dump` em cada passo):

1. **`DEF-ORT-001` na tela (com os 4 ORT instalados, `active=turbo`):** selecionar `tiny`, `base` e `small` → clicar no microfone **branco** e no **vermelho** (2–3 reps por modelo × microfone). Registrar a mensagem exata exibida na tela, o que é oferecido (ativar? arquivo?) e se algum caminho ativa sem passar pelo arquivo.
2. **Ativação pelo fluxo de arquivo → repetir branco e vermelho:** provar `Pronto` e transcrição ORT efetiva (`ALFA-SETE` presente).
3. **`DEF-ORT-003` (`HYBRID` herdado em modelo menor):** salvar `turbo` + `HYBRID`, trocar para `tiny`, `base` e `small`. Registrar **o que a tela mostra** (rótulo do hardware, menu, resumo). Rodar **arquivo**, **branco** e **vermelho** (1–2 reps por modelo). Provar por `ort-rota efetiva=` se converteu silenciosamente para `CPU` sem recusa visível. **Somente com essa prova real** atualizar `DEF-ORT-003.md` (escopo tela + branco + ao vivo, taxa x/N).
4. **Idioma não suportado (`auto`):** com motor ORT nas 3 rotas (arquivo, branco, vermelho), provar recusa explícita sem cair no Whisper.cpp.
5. **Verificação `Hardware: indisponível`:** registrar o campo `resumo_hardware` no cartão de resumo ao vivo (observado como `"indisponível"` na T09 em `b4-turbo-hybrid-c5-r1.json`) para `CPU`, `NPU` e `HYBRID`.

### Bloco 8 — Integridade do texto no ORT (protocolo T03, oráculo de 6 fontes, 3 reps) (P0)

Baseline `tiny` NPU, com trocas para `base`/`small`, CPU ↔ NPU e **ORT ↔ Whisper.cpp**. Toda célula exige `job_aceito=true` e texto não vazio:

- **S01** A → B (`F-PAR-A`/`F-PAR-B`) no arquivo ORT.
- **S02** troca de modelo / hardware / **motor (ORT ↔ CPP)** entre execuções (`STALE`/`MISTURA`/`RESUMO_ERRADO`).
- **S03** Copiar / Compartilhar / Exportar em A → B (sentinela real no clipboard).
- **S04** Limpar + novo Copiar + novo job (revalidar **`DEF-WCPP-007`** no ORT).
- **S05** cancelar B no meio + C (callback tardio de B).
- **S06** `recreate()` pós-conclusão (**`DEF-WCPP-008`**) + background/foreground durante job (`v3Turbo` CPU para durar).
- **S07** `kill -9` com job ORT em andamento + reabertura (se o runner não puder matar o próprio processo, executar via driver de host `adb shell kill -9 <pid>` + reabertura).
- **S08/S09** arquivo ↔ branco ↔ vermelho na mesma Activity (**`DEF-WCPP-009`/`010`** no ORT).
- **S10** troca de `active` (ativar outro modelo pelo arquivo) entre dois jobs: texto/resumo seguinte é do modelo novo?

Cada `DEF-WCPP-*` revalidada recebe a anotação **"reproduz no ORT x/N (independente do motor)"** ou **"não reproduz no ORT"**.

### Bloco 9 — Silêncio e alucinação no ORT (`DEF-WCPP-014`) (P1)

- `F-SILENCIO` × 4 modelos (`tiny`, `base`, `small`, `v3Turbo`) × `{CPU, NPU}` na rota **arquivo** (2 reps) e **branco** (1–2 reps) + rota **vermelho** em `tiny`/`base` × `{CPU, NPU}` (1 rep).
- Obrigatório `job_aceito=true` e recibo ORT em 100 % das células. Registrar texto exato produzido; se não vazio, classificar padrão de alucinação e cruzar com `DEF-WCPP-014` (ou abrir ficha `DEF-ORT-*`).

### Bloco 6 enxuto — Oráculos críticos do ao vivo faltantes (§6.4.4) (P1)

1. **Cauda — `Parar` no meio da frase final × `Cancelar`:** `F-LIVE-C4` em `tiny`/`base`/`small` × `{CPU, NPU}` + `v3Turbo` NPU (2 reps nos rápidos, 1 em `small` CPU). Vereditos: `CAUDA_OK` / `CAUDA_TROCA` / `CAUDA_PERDIDA` / `CAUDA_PARCIAL`, com `balanced`, `perdidas==0` e spool pós-stop = 0. `Cancelar` → `CAUDA_DESCARTADA` + próxima sessão limpa.
2. **Scroll com overflow real:** `F-LIVE-C5` em `base` NPU. Provar `contentHeight > viewHeight`, rolar para cima durante a sessão e medir `scrollY` em ≥ 10 atualizações (`OK` / `SCROLL_PUXADO`).
3. **Distinção visual:** screenshot + dump de spans durante sessão ao vivo (`#FFB8F7FF` normal × `#88B8F7FF` itálico + parcial intra-decode distinta do confirmado).
4. **Sessão longa de 5 min:** 1 sessão em `base` NPU (loop de C5 ou `F-LONGO` em PCM). Registrar PSS inicial/pico/final, temperatura, `thermal_status`, `idx_peak`, `balanced`, `perdidas`, `stop_finalize_ms` e os três relógios.

### Bloco 7 enxuto — Matriz de perfis `C1` e `C2_700` (§6.4.6) (P1)

- `B0` e `C2` já existem na T09 — **não reexecutar**.
- Rodar apenas **`C1`** (`8000/1000`) e **`C2_700`** (`9000/700`) em **`base` NPU** e **`v3Turbo` NPU** nas fixtures `F-LIVE-C1` e `F-LIVE-C5` (2 reps por célula; provar `strategy_desc`).
- O script `t09b_analisar.py` gera a tabela completa `B0 × C1 × C2 × C2_700` cruzando com `BENCH-WHISPER-T09-LIVE*.csv`.

### Bloco 10 — Sonda somente leitura no `launcher 1.519` de produção (P2)

Procedimento estritamente **somente leitura** via host (sem instrumentação, sem `pm clear`, sem `force-stop`, sem clicar em gravar/baixar/ativar/transcrever):

1. Abrir a `WhisperActivity` do `br.gov.sp.pcsp.launcher` via `adb shell am start -n br.gov.sp.pcsp.launcher/.WhisperActivity` (ou activity exata do `dumpsys package`).
2. Aguardar 3 s para renderização, capturar `uiautomator dump` e `screencap` (armazenar em `evidencias/T09b/10-sonda-producao/`).
3. Ler na árvore/screenshot: motor selecionado, modelo, hardware, status exibido.
4. Voltar para a Home (`adb shell input keyevent KEYCODE_HOME`) sem tocar em nenhum controle.
5. Conferir SHA-256 do APK e `lastUpdateTime` do launcher antes e depois (devem ser idênticos).

---

## D. Defeitos (fichas novas e atualizações obrigatórias)

- **Abrir `DEF-ORT-004`:** loop de repetição determinístico `tiny × CPU × F-PAR-B` (3/3 na T09, 444 palavras, WER 27,75 vs NPU 0,562) — severidade sugerida **S2** (resultado errado de transcrição em rota padrão CPU, reproduzível 3/3).
- **Abrir `DEF-ORT-005`:** `v3Turbo × CPU` ao vivo com crescimento monotônico de fila em 90–120 s (`idx_peak` 3–5, `lag` p95 até 100 s, `stop_finalize_ms` até 96 s na T09) — escopo ao vivo.
- **Avaliar `Hardware: indisponível`** no cartão de resumo ao vivo (Bloco 1.5): se reproduzir em todas as rotas ORT ao vivo, abrir **`DEF-ORT-006`** (S3/UI).
- **Atualizar `DEF-ORT-001`** (Bloco 1 UI real), **`DEF-ORT-003`** (somente com prova real de modelo menor no Bloco 1.3), e as **`DEF-WCPP-007/008/009/010/014`** revalidadas no ORT + **`defeitos/INDICE-DEFEITOS.md`** (seção "Atualizações da T09/T09b").
- Qualquer defeito novo encontrado nos Blocos 1, 6, 7, 8 ou 9 segue numeração sequencial `DEF-ORT-006+`. **Sem correção de código.**

---

## E. Entregáveis

1. **A.0:** `scripts/t09_analisar.py` corrigido, `evidencias/T09/t09-checks-r1.txt`, `BENCH-WHISPER-T09-LIVE.{md,csv}` regenerados, errata no topo de `RELATORIO-WHISPER-TESTES-T09.md`, `manifestos/MANIFESTO-T09-R1.sha256`.
2. `relatorios/RELATORIO-WHISPER-TESTES-T09b.md` com os **10 itens do plano §8**, incluindo a seção "lab ≠ produção".
3. `benchmarks/BENCH-WHISPER-T09b-TEXTO.{md,csv}`, `BENCH-WHISPER-T09b-SILENCIO.{md,csv}`, `BENCH-WHISPER-T09b-ORACULOS.{md,csv}` e `BENCH-WHISPER-T09b-PERFIS.{md,csv}` (cruzando `B0 × C1 × C2 × C2_700`), todos gerados por `scripts/t09b_analisar.py`.
4. `evidencias/T09b/` com `INDEX.md`, `00-prevoo/`, pastas por bloco (`01-tela-def-ort`, `06-oraculos`, `07-perfis`, `08-texto`, `09-silencio`, `10-sonda-producao`), `t09b-ledger.jsonl`, `t09b-checks.txt` (`PASS N/N` com check real de fallback + integridade do relatório) e `git-status-depois.txt`.
5. Runner novo `app/src/androidTest/.../T09bOrtFluxosTest.kt` (+ `T09bOrtOraculosTest.kt` se necessário) + `scripts/t09b_*.py`.
6. Fichas `DEF-ORT-004`, `DEF-ORT-005` (+ eventuais `006+`), atualizações de `DEF-ORT-001/003` e `DEF-WCPP-*`, e `defeitos/INDICE-DEFEITOS.md`.
7. `manifestos/MANIFESTO-T09b.sha256` validado com 0 divergências + `INDEX.md` da campanha atualizado.

---

## F. Prioridade e critério de parada

- **Ordem:** A.0 → A.1 → B (smoke do runner) → **Bloco 1 (P0)** → **Bloco 8 (P0)** → **Bloco 9 (P1)** → **Bloco 6 enxuto (P1)** → **Bloco 7 enxuto (P1)** → **Bloco 10 (P2)**.
- **Nunca encurtar P0 (Blocos 1 e 8).** Se algum bloco P1/P2 não couber no orçamento, registrar `NAO_MEDIDO (orçamento)` com spec pronta.
- Ao concluir, gerar benchmarks, relatório, `git-status-depois.txt`, `t09b-checks.txt` (relatório relido do disco) e manifesto. **Pare** e devolva o caminho de `relatorios/RELATORIO-WHISPER-TESTES-T09b.md` para revisão antes da **T10 (consolidação final A+B)**.
