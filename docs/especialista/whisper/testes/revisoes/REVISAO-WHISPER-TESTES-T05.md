# REVISÃO — Rodada T05 (Robustez, Ciclo de Vida, Estresse Térmico e Alucinação em Silêncio — Whisper.cpp)

**Data:** 2026-11-26  
**Revisor:** Especialista / Orquestrador  
**Fontes auditadas:**
- `relatorios/RELATORIO-WHISPER-TESTES-T05.md`
- `benchmarks/BENCH-WHISPER-T05-ROBUSTEZ.md`, `BENCH-WHISPER-T05-SESSOES.csv` e `BENCH-WHISPER-T05-TERMICA.csv`
- `defeitos/DEF-WCPP-013.md`, `defeitos/DEF-WCPP-014.md` e `defeitos/INDICE-DEFEITOS.md`
- `evidencias/T05/INDEX.md`, `evidencias/T05/00-prevoo/nota-C1-WER.md`, `evidencias/T04/INDEX.md` e `INDEX.md`
- `manifestos/MANIFESTO-T05.sha256`

---

## 1. Veredito

**T05 ACEITA — EXECUÇÃO DA FASE A CONCLUÍDA; RODADA T06 (CONSOLIDAÇÃO WHISPER.CPP) LIBERADA.**

A T05 cumpriu integralmente os 7 blocos planejados (**41/41 células `COMPLETA`**, zero fallback silencioso, zero crash/ANR/tombstone, relatório fiel aos 10 itens do §8, todas as tabelas geradas automaticamente por `scripts/t05_analisar.py`, manifesto de 365 entradas conferido, anti-wipe e WIP alheio preservados). O saneamento documental da T04 (`INDICE-DEFEITOS.md`, `evidencias/T04/INDEX.md` e `nota-C1-WER.md`) também foi concluído com precisão.

A auto-auditoria dos 4 bugs de harness no §7 — em especial a detecção e erradicação do driver Python órfão concorrente (PID 28176), a correção de posse (`chown UID:ext_data_rw`), a divergência `/data/data` × `/data/user/0` e o rerun limpo de todas as células contaminadas — manteve a integridade científica da rodada.

---

## 2. Principais achados comprovados na T05

1. **Bloco 1 — 20 sessões consecutivas sem vazamento:**
   - Rota arquivo (sessões 1–10): PSS 170 213 → 207 756 KiB (Δ +37 543 KiB, padrão dente-de-serra de GC com pico 211 164 e vale 174 712), FDs Δ −2 (151→149), threads 31–32.
   - Rota microfone vermelho (sessões 11–20): PSS 372 266 → 375 879 KiB (Δ +3 613 KiB, plano), FDs Δ +4 (147→151), threads 32.
   - Critério de defeito (> +50 MB monotônicos ou órfãos) **não atingido**; `t_transcribe_ms` e `stop_finalize_ms` estáveis; `effectiveBackendKind() == 1` nas 20 sessões.
2. **Bloco 2 — 12 transições rápidas de modelo, backend e rota:**
   - **12/12 `OK`**, `effectiveBackendKind() == pedido` em todas (zero fallback silencioso), processo único sem crash/ANR, marcador `ALFA-SETE` preservado.
   - `releaseLoadedModel()` comprovado pós-`v3Turbo`: queda de PSS de **409 739 KiB** (arquivo) e **1 716 428 KiB** (ao vivo, de pico ~2,3 GB).
3. **Bloco 3 — Modelos ausente/vazio/truncado/corrompido → `DEF-WCPP-013` (S2):**
   - **16/16 sem crash nativo**, sem ANR, sem tombstone, restore com SHA-256 conferido 16/16.
   - **Defeito confirmado:** o app não exibe mensagem de erro explícita — rota arquivo estaciona em `Mídia selecionada.` e rota ao vivo em `tiny pronto.`, apoiando-se apenas no diálogo de download e em `DownloadFileStorage.isComplete` (checagem apenas por tamanho, sem validação de integridade/conteúdo).
   - **Nota semântica aceita:** o `fallback=True` mecânico do runner nas 8 negativas Vulkan ocorreu porque nada executou (`effectiveBackendKind == 0` = estado ocioso padrão), **não** sendo troca silenciosa GPU→CPU. Deve ser renomeado (ex.: `NAO_ENGAJADO`) no harness da Fase B.
4. **Bloco 4 — Erro de escrita / armazenamento baixo:**
   - Sonda em diretório isolado detectou `chmod 500` e arquivo-bloqueio em **6/6** sem crash; transcrições reais seguiram íntegras porque o probe não intercepta o diretório real de saída.
   - Classificação da reação na saída real como **`NAO_MEDIDO (segurança do dispositivo)`** está **correta e aderente à regra 11** (sabotar `/sdcard/SIG/Whisper` afetaria área compartilhada com o launcher).
5. **Bloco 5 — Estresse de memória / OOM do `v3Turbo` em Vulkan:**
   - **4/4 `OK`** (3× arquivo + 1× ao vivo C4), `effectiveBackendKind == 1` sempre, pico PSS ~610 MB (arquivo) e **2 310 111 KiB (~2,25 GB)** no ao vivo, pós-release ~166/592 MB, sem `OutOfMemoryError`/`VK_ERROR_OUT_OF_DEVICE_MEMORY`/`lmkd`.
6. **Bloco 6 — Corrida térmica sustentada (2× 5 min):**
   - `small` Vulkan (22 iters, 313 s, RTF 1,208→1,078, ef=1) e `base` CPU (42 iters, 302 s, RTF 0,626→0,623, ef=0), sem crash/ANR/thermal kill nem fallback silencioso.
   - **Ressalva metodológica correta:** Δtemp bateria ≤ 1 °C (27,3→27,6 °C e 27,7→28,7 °C) e `thermal_status=0` o tempo todo. Portanto, **degradação térmica real de RTF permanece `NAO_MEDIDO`** (limite ambiental, não prova de imunidade sob calor real).
7. **Bloco 7 — `F-SILENCIO` → `DEF-WCPP-014` (S3):**
   - **28/28 repetições não-vazias** com alucinação sistemática por modelo (`tiny`: `[MÚSICA]`, `base`: `[MÚSICA DE FUNDO]`, `small`: `[Som de fio]`, `v3Turbo`: `...`).
   - **Achado secundário importante para a T06:** no microfone branco, `rep2` acumulou **2×** o texto de `rep1`, o que se conecta diretamente a `DEF-WCPP-002`/`DEF-WCPP-007` (comportamento de apêndice/limpeza entre gravações).
8. **Nota `C1-WER` (saneamento T04):**
   - Causa do WER > 1,0 em `F-LIVE-C1` na T04 comprovada em `00-prevoo/nota-C1-WER.md`: `refs_c1.txt` (596 chars, 1 ocorrência) vs `c1_75s.pcm` (loop ~3–4×). Nenhuma reexecução da T04 necessária; registrar na T06.

---

## 3. Pontos de atenção a carregar para a T06 e Fase B

1. **Consolidar todas as lacunas `NAO_MEDIDO` da Fase A** em uma seção explícita da `CONSOLIDACAO-FASE-A.md` (T02 longa quente, T04 `audio_ctx` e OpenCL, T04 censuras `v3Turbo`, T05 B4 saída real e B6 degradação térmica sob calor real), sem estimar números.
2. **Cruzar o achado de B7 (`BRANCO rep2 = 2× rep1`)** com `DEF-WCPP-002` e `DEF-WCPP-007` no catálogo priorizado da T06.
3. **Formalizar as 6 vacinas de harness da T05 como regras permanentes** para a Fase B (T07–T09): encerrar driver órfão por PID/cmdline (`Get-CimInstance`), prefixo `files/` no `run-as`, `chown UID:ext_data_rw` pós-`cp` root, backup com gate de tamanho+SHA oficial, dreno `esperar_morte` pós-`force-stop`, parcial-antes-da-limpeza e `resfriar()` com bateria + skin + `thermal_status`, além de renomear `fallback` mecânico em células sem execução para `NAO_ENGAJADO`.
4. **Nota documental (pendência do especialista):** as revisões formais `REVISAO-WHISPER-TESTES-T02.md` e `REVISAO-WHISPER-TESTES-T03.md` ainda não têm arquivo salvo em `revisoes/`; a T06 deve citar apenas os relatórios e benchmarks de T01–T05 (e `REVISAO-T01/T04/T05`) sem inventar links inexistentes.

---

## 4. Liberação

**Rodada T06 (Consolidação da Fase A — Whisper.cpp) liberada** conforme `prompts/PROMPT-WHISPER-TESTES-T06.md`.
