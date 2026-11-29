# PROMPT — Rodada T08 · Benchmark de Velocidade Onnx RT (CPU × NPU × HYBRID, Curto × Longo, Frio × Quente) e Prova de EP Efetivo

Você é o **executor** da campanha de testes do Whisper local do SIG Android no aparelho **PJA110 / SM8550** via ADB (`adb connect 100.114.88.45:5555`). **O usuário não vai tocar no celular.**

A **Rodada T07 foi aceita com ressalvas documentais menores** (`revisoes/REVISAO-WHISPER-TESTES-T07.md`), deixando `br.gov.sp.pcsp.whisperlab` 100 % provisionado com nativas v15, QAIRT v1, 4 pacotes ORT e 4 pacotes NPU. **Esta é a Rodada T08** — benchmark completo de velocidade e qualidade do **Onnx RT (arquivo pronto)** no mesmo rigor da T02, acrescido da **prova obrigatória do backend/EP efetivo em runtime por célula** e do **comparativo direto ORT (T08) vs Whisper.cpp (T02)**.

---

## 0. Regras invioláveis (valem do início ao fim)

1. **Anti-wipe:** NUNCA rodar `adb uninstall`, `pm clear` ou `connectedDebugAndroidTest`/`connectedAndroidTest` contra `br.gov.sp.pcsp.launcher`. Só instrumentar `br.gov.sp.pcsp.whisperlab` / `.test` (`adb install -r` apenas no lab/test). Não usar CPH2747.
2. **Zero edição de produção:** NÃO alterar `app/src/main/**`, `app/src/main/cpp/**`, `NativeDependencyManager.kt`, pacotes nativos ou ZIPs. Código novo somente em `app/src/androidTest/**` (flavor `whisperlab`) e `docs/especialista/whisper/testes/scripts/`. **Sem correção de código de produção nesta rodada.**
3. **Zero publicação / git write:** NÃO commitar, NÃO dar push, NÃO publicar nada. Preservar 100 % do WIP alheio.
   - **Ressalva da revisão T07:** capturar `evidencias/T08/00-prevoo/git-status-antes.txt` **antes** de criar qualquer arquivo da T08 e `evidencias/T08/git-status-depois.txt` **somente depois** de criar/atualizar **todos** os entregáveis da T08, usando redirecionamento direto (`git status --porcelain >> ...` ou `Out-File`) para garantir **1 entrada por linha** (nunca colapsar tudo em uma única linha).
4. **Não sobrescrever T01–T07:** evidências novas exclusivamente em `docs/especialista/whisper/testes/evidencias/T08/`, benchmark em `benchmarks/BENCH-WHISPER-T08-ORT-VELOCIDADE.{md,csv}` e manifesto em `manifestos/MANIFESTO-T08.sha256`.
5. **Zero troca silenciosa de motor/hardware (regra 10):** se a célula pede `NPU` ou `HYBRID` (`NPU→CPU`), qualquer fallback silencioso para `CPU` (ou troca para `Whisper.cpp` ou para outro modelo) é **`FAIL`** + ficha `DEF-ORT-00X` (próximo ID livre a partir de `DEF-ORT-003`; `DEF-ORT-002` já pertence à T07). Rotas recusadas por desenho (ex.: `HYBRID` em modelos menores) devem ser classificadas como **`RECUSADO`** / `NAO_ENGAJADO`, nunca misturadas em CPU.
6. **Dado não medido é `NAO_MEDIDO` (regra 11) + ausência de log ≠ evidência (regra 7).**
7. **Vacinas do harness (obrigatórias):**
   - **Driver único:** conferir via `Get-CimInstance Win32_Process` antes de começar que não há outro `python.exe`/`adb.exe` da campanha pendurado.
   - **Buffer de logcat:** aplicar `adb -s 100.114.88.45:5555 logcat -G 32M` no pré-voo e extrair/arquivar os recibos **por bloco/célula** (além de gravar JSONL em `files/` agora que `files/` pertence a `10534:10534`), para nunca perder tempos por rotação de buffer.
   - **Validação de `adb exec-out`:** nunca confiar em `rc == 0` isolado; rejeitar saídas começando com `cat:`, `ls:`, `run-as:`, `No such file`.
   - **Gate térmico completo antes de cada célula:** bateria `< 38 °C`, skin `< 38 °C` e `thermal_status < 3`. Nunca paralelizar inferências.
   - **Sem números digitados à mão:** todas as tabelas de `BENCH-WHISPER-T08-ORT-VELOCIDADE.md` e do relatório devem ser geradas por `scripts/t08_analisar.py` a partir dos JSONLs/CSVs brutos.
8. **Relatório no formato exato de 10 itens do plano §8** (`relatorios/RELATORIO-WHISPER-TESTES-T08.md`).
9. **Parar ao fim da T08** após entregar relatório, benchmark e manifesto, e aguardar revisão antes da T09.

---

## A. Pré-voo, integridade dos insumos e validação do instrumento (cache frio × quente + EP efetivo)

1. **Pré-voo (`evidencias/T08/00-prevoo/`):**
   - Salvar `git-status-antes.txt` (`git rev-parse HEAD` + `git status --porcelain`, 1 entrada por linha).
   - Confirmar `100.114.88.45:5555` (PJA110), bateria, temperatura (bateria + skin + `thermal_status`), `df -h /data /sdcard`, `logcat -G 32M`, integridade do `launcher` (somente leitura).
   - Revalidar (sem rebaixar se íntegro) os 4 pacotes ORT em `br.gov.sp.pcsp.whisperlab/files/ort-model/` (`active` + 4 `pacote-validado.json` com versionKeys `a76c7fc77498b3f2`, `f05b732a9354673f`, `c760dea0017aa666`, `773ded06d55ed782`), nativas v15, QAIRT v1 e 4 pacotes NPU.
   - Revalidar as fixtures fixas da T01/T02: `F-CURTO.wav` (12,090 s, SHA `a2e0a081…`) e `F-LONGO.wav` (294,410 s) + `fixtures/ref-F-CURTO.txt` e `fixtures/ref-F-LONGO.txt`. Confirmar presença de ambas em `files/art-lab/fixtures/` (copiar do host se `F-LONGO.wav` ainda não estiver no diretório do lab, conferindo SHA).
2. **Validação real de cache de sessão (frio × quente):**
   - Diferente do `Whisper.cpp` (que liberava o modelo após cada job), o ORT usa `WhisperOrtSessionCache(maxEntries=1)`. Antes da matriz principal, validar na dupla `whisper-tiny × CPU × F-CURTO` e `whisper-tiny × NPU × F-CURTO`:
     - **Fria:** após `am force-stop br.gov.sp.pcsp.whisperlab` (processo novo, sem `drop_caches`).
     - **Quente:** repetições consecutivas no mesmo processo, mesmo modelo e mesmo hardware.
   - Provar por marcador de runtime/log (`cache_hit=true/false`, tempo de carga/criação de sessão `t_load_ms` se observável, e queda real de latência) se a sessão ORT/HTP foi **reaproveitada de verdade** ou recarregada. Se alguma rota recarregar em quente, rotular explicitamente `processo reaproveitado / sessão recarregada`, nunca `quente confirmado`.
3. **Prova obrigatória do backend/EP efetivo por célula:**
   - Toda repetição deve registrar: `hardware_pedido` (`CPU` / `NPU` / `HYBRID`), `rota_efetiva` reportada pelo runtime (`CPU` / `NPU FP16` / `NPU W8A16` / `NPU→CPU`), ID do recibo (`ort-route-...`), e verificação explícita de ausência de `FALLBACK_CPU` / troca silenciosa nos logs de `WhisperOrtRoute` e `WhisperOrtHtpRota`.

---

## B. Matriz principal de velocidade (arquivo pronto, idioma `pt`, `threads=4`)

Cruzar **4 modelos × hardwares admitidos × 2 durações (`F-CURTO` 12,090 s e `F-LONGO` 294,410 s)**:

| Modelo | Hardwares admitidos na matriz | Controle negativo |
|---|---|---|
| `whisper-tiny` | `CPU`, `NPU` (FP16) | `HYBRID` (`NPU→CPU`) → provar `RECUSADO` (`ROTA_INVALIDA` / sem fallback silencioso) |
| `whisper-base` | `CPU`, `NPU` (FP16) | — |
| `whisper-small` | `CPU`, `NPU` (W8A16) | — |
| `whisper-large-v3-turbo` | `CPU`, `NPU` (W8A16 v3 ponta-a-ponta), `HYBRID` (`NPU→CPU`) | — |

Total: **9 combinações admitidas × 2 durações = 18 células principais** + **1 célula de controle negativo** (`tiny × HYBRID`).

**Protocolo de repetições e execução:**
- **Ativação de modelo:** ativar o pacote ORT correspondente (`WhisperOrtPackageInstaller.ativar`) ao trocar de modelo; registrar o tempo de ativação separadamente (não somar dentro de `t_total_ms` da transcrição).
- **Células curtas (`F-CURTO`, 12,090 s):**
  - **1 fria** (processo novo via `am force-stop br.gov.sp.pcsp.whisperlab`) + **1 aquecimento** (registrado mas excluído do resumo quente) + **5 quentes** válidas no mesmo processo.
- **Células longas (`F-LONGO`, 294,410 s):**
  - **1 fria** + **3 quentes** válidas quando `RTF ≤ 1,5`.
  - Se `RTF > 1,5` (ex.: `v3Turbo × CPU`), reduzir para **1 fria + 1 quente** (desde que a fria conclua dentro do orçamento).
  - **Prazo máximo (teto duro):** **45 min por tentativa longa**, monitorado no host. Em timeout, preservar evidência/log, encerrar **somente** `br.gov.sp.pcsp.whisperlab`, registrar tempo censurado e seguir para a próxima célula.
- **Ordem de execução (retomável por ledger/checkpoint):**
  1. Primeiro todas as **9 células curtas** (fria + aquecimento + 5 quentes) + controle negativo `tiny × HYBRID`.
  2. Depois todas as **9 células longas** (começando pelas rápidas `tiny`/`base`/`small` NPU e CPU, deixando `v3Turbo × CPU` longo por último).
- **Separação fria vs quente:** NUNCA misturar fria e quente na mesma mediana. Publicar sempre **mediana, min, max e N** (não alegar p95 com N ≤ 5).
- **Telemetria obrigatória por repetição:** `run_id`, `modelo`, `hardware_pedido`, `rota_efetiva`, `fixture`, `duracao_s`, `fase` (`fria`/`warmup`/`quente`), `rep`, `pid`, `cache_hit`, `threads_solicitados`, `threads_efetivos`, `t_total_ms`, `t_load_ms` (ou `NAO_MEDIDO`), `t_pos_carga_ms`, `rtf` (`t_total_ms / (duracao_s * 1000)`), `pss_antes_mb`, `pss_depois_mb`, `temp_bat_antes`, `temp_bat_depois`, `temp_skin_antes`, `thermal_status`, `palavras`, `wer`, `cer`, `erros_abs`, `n_ref`, `recibo`, `status` (`PASS`/`FAIL`/`RECUSADO`/`TIMEOUT`/`BLOQUEADO`), `fallback_detectado` (`false`/`true`), `texto_sha`.

---

## C. Varredura de threads na CPU (paridade com T02)

- Varrer **`2 / 4 / 6 / 8` threads** em ORT **`CPU`** para **`whisper-tiny`** e **`whisper-small`** em **`F-CURTO.wav`** (`idioma=pt`):
  - Mínimo **1 fria + 3 quentes** válidas por configuração (reutilizar a célula de 4 threads do Bloco B se as condições forem idênticas).
  - Registrar `threads_solicitados` vs `threads_efetivos` (rotular clamp se houver, ex.: capacidade 7 CPUs no PJA110).
  - Verificar se no ORT CPU o `tiny` também satura em 4 threads e se o `small` escala até 6–7 threads (como na T02 do Whisper.cpp).

---

## D. Análise, comparativo cruzado (T08 ORT vs T02 Whisper.cpp) e entregáveis

1. **Benchmark consolidado** em `docs/especialista/whisper/testes/benchmarks/BENCH-WHISPER-T08-ORT-VELOCIDADE.md` e `BENCH-WHISPER-T08-ORT-VELOCIDADE.csv` (100 % gerado por `scripts/t08_analisar.py`), contendo:
   - **Tabela 1:** Matriz principal ORT — `F-CURTO` e `F-LONGO`, frio e quente separados (mediana, faixa, N, RTF, `cache_hit`, `rota_efetiva`, WER/CER + `erros/Nref`, PSS, temp).
   - **Tabela 2:** Varredura de threads CPU (`2/4/6/8` para `tiny` e `small`).
   - **Tabela 3:** Ranking ORT por modelo (CPU vs NPU vs HYBRID) + **Comparativo direto ORT (T08) vs Whisper.cpp (T02)** lido automaticamente de `benchmarks/BENCH-WHISPER-T02-VELOCIDADE.csv` nas mesmas fixtures `F-CURTO` e `F-LONGO` (ganho de speedup e delta WER/CER).
   - **Nota sobre qualidade:** mostrar exemplos curtos de erros/diferenças entre CPU e NPU (FP16 / W8A16) nos mesmos trechos (ex.: `F-CURTO` e um trecho de `F-LONGO`), sem descartar `tiny`/`base`.
2. **Relatório completo** em `docs/especialista/whisper/testes/relatorios/RELATORIO-WHISPER-TESTES-T08.md` seguindo **exatamente os 10 itens do plano §8** (incluindo classe `NAO_MEDIDO` por desenho para SLOs ao vivo §6.4.1 e `VAD=N/A` por ser rota de arquivo).
3. **Fichas de defeito** (`defeitos/DEF-ORT-003.md` em diante) para qualquer anomalia/falha/fallback/OOM/timeout real encontrado + atualização de `defeitos/INDICE-DEFEITOS.md`. (**Não reusar `DEF-ORT-002`**, já atribuído na T07.)
4. **Evidências estruturadas** em `docs/especialista/whisper/testes/evidencias/T08/`:
   - `INDEX.md`
   - `00-prevoo/` (incluindo `git-status-antes.txt`)
   - `01-validacao-cache-ep/` (prova de frio vs quente + controle negativo `tiny × HYBRID`)
   - `02-matriz-curta/` (JSONLs/CSVs + logcats por célula)
   - `03-matriz-longa/` (JSONLs/CSVs + logcats por célula)
   - `04-threads-cpu/` (JSONLs/CSVs + logcats)
   - `t08-checks.txt` (validações automáticas do analisador, `PASS N/N`)
   - `git-status-depois.txt` (**1 entrada por linha**, capturado **DEPOIS** de todos os arquivos acima, do benchmark e do relatório estarem gravados)
5. **Scripts e runner** em `docs/especialista/whisper/testes/scripts/t08_*.py` e `app/src/androidTest/java/br/gov/sp/pcsp/launcher/T08OrtBenchmarkTest.kt`.
6. **Manifesto SHA-256** em `docs/especialista/whisper/testes/manifestos/MANIFESTO-T08.sha256` cobrindo todos os entregáveis da T08 (exceto o próprio manifesto), validado com 0 divergências.

---

## E. Critério de parada

Ao concluir todos os blocos (ou entregar ledger/spec retomável se alguma célula longa atingir teto/bloqueio), gerar `BENCH-WHISPER-T08-ORT-VELOCIDADE.{md,csv}`, `RELATORIO-WHISPER-TESTES-T08.md`, `git-status-depois.txt` e validar `MANIFESTO-T08.sha256`, **pare e aguarde a revisão do especialista** antes da Rodada T09 (texto + microfones branco/vermelho no Onnx RT).
