# REVISÃO — Rodada T06 (Consolidação da Fase A — Whisper.cpp)

**Data:** 2026-11-26  
**Revisor:** Especialista / Orquestrador  
**Fontes auditadas:**
- `relatorios/CONSOLIDACAO-FASE-A.md`
- `relatorios/RELATORIO-WHISPER-TESTES-T06.md`
- `evidencias/T06/tabelas-consolidadas.md`, `consolidacao-checks.txt`, `INDEX.md`, `git-status-antes.txt`, `git-status-depois.txt`
- `scripts/t06_consolidar.py`
- `manifestos/MANIFESTO-T06.sha256` e `INDEX.md`

---

## 1. Veredito

**T06 ACEITA COM RESSALVA DOCUMENTAL MENOR — FASE A (WHISPER.CPP) ENCERRADA; RODADA T07 (ONNX RT — DIAGNÓSTICO DO BLOQUEIO E PROVISIONAMENTO) LIBERADA.**

A T06 entregou a consolidação completa da Fase A sem tocar no aparelho (rodada 100 % de host) e sem alterar código de produção:

- **Integridade de dados:** `scripts/t06_consolidar.py` agregou todos os **557 registros** dos 9 CSVs oficiais (T01: 39, T02: 218, T03: 97, T04: 117, T05: 41 + 20 + 25) com **PASS 64/64** verificações automáticas e zero números digitados à mão.
- **Manifesto SHA-256:** todas as **9/9 entradas** de `manifestos/MANIFESTO-T06.sha256` conferem bit a bit com os arquivos em disco.
- **Conformidade com as regras invioláveis:** zero fallback silencioso mascarado (distinção `NAO_ENGAJADO` preservada), zero estimativa sobre lacunas (9 lacunas listadas explicitamente como `NAO_MEDIDO`), zero commit/publicação e WIP alheio intacto.
- **Conferência de código citada:** a referência `WhisperActivity.kt:4715` para `releaseLoadedModel()` em `CONSOLIDACAO-FASE-A.md` foi conferida diretamente no código (definição em `:4715`, chamadas em `:3068`, `:3184` e `:3263`).

---

## 2. Ressalva documental registrada (não bloqueante)

1. **`git-status-antes.txt` e `git-status-depois.txt` são byte-idênticos (`a7b41329…`, 276 linhas):** ambos foram capturados com o mesmo snapshot (anterior à gravação dos entregáveis da T06 ou sem os arquivos novos de `T06/`), contrariando a observação textual do relatório sobre a diferença antes→depois. Como todos os 9 artefatos em disco conferem com `MANIFESTO-T06.sha256` e nenhum arquivo de produção foi alterado, a ressalva é puramente de captura de evidência de encerramento — **não bloqueia a T07**, mas o executor deve garantir a partir da T07 que `git-status-depois.txt` seja capturado **após** a gravação de todos os entregáveis e antes do manifesto final.

---

## 3. Síntese validada da Fase A (base para T10 e correções)

- **O que funciona hoje no Whisper.cpp (PJA110):** `tiny` CPU curto (RTF 0,230), `base` Vulkan rápido (RTF 0,348; WER 0,368), `small` Vulkan rápido (RTF 0,896), `clipboard == tela` 22/22, 0 reescritas de `COMMITTED` no T03 (937 comparações), 20 sessões sem vazamento, 12/12 transições de backend sem fallback silencioso e 45/45 verificações de cauda sem `CAUDA_PERDIDA` (31 `CAUDA_OK` + 14 `CAUDA_TROCA`).
- **O que está quebrado (prioridade P0/P1):**
  - **94/95** repetições ao vivo **FORA** dos SLOs §6.4.1 (`DEF-WCPP-005` com `idx_peak=10` e `stop_finalize=150–171 s`; `DEF-WCPP-012` no `v3Turbo` com RTF ≈ 15×, PSS 2,3 GB, 33 `main_stall` e `stop_finalize=379 s`; `DEF-WCPP-011` com reescrita de `COMMITTED` em 47/95 reps).
  - `DEF-WCPP-006` (ANR 5/5 em OpenCL), `DEF-WCPP-013` (modelo inválido sem erro explícito), `DEF-WCPP-014` (alucinação 28/28 em silêncio + `rep2 = 2× rep1` no branco em 3/14 células), além da família de integridade de texto (`DEF-WCPP-002/007/008/009/010`).
- **Vacinas de harness formalizadas (§7 da consolidação):** todas as 7 vacinas da T05 + rótulo `NAO_ENGAJADO` ficam obrigatórias na Fase B (T07–T09).

---

## 4. Liberação

**Rodada T07 (Fase B — Onnx RT: diagnóstico do bloqueio “Instale ou ative…” e provisionamento oficial) liberada** conforme `prompts/PROMPT-WHISPER-TESTES-T07.md`.
