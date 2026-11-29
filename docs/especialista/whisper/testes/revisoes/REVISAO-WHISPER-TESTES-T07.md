# REVISÃO — Rodada T07 (Onnx RT — Diagnóstico `DEF-ORT-001`, Inventário e Provisionamento Oficial)

**Data:** 2026-11-26  
**Revisor:** Especialista / Orquestrador  
**Fontes auditadas:**
- `relatorios/RELATORIO-WHISPER-TESTES-T07.md` (SHA-256 `f71e4d01e72c7a2bda8ba962931d46152e8a6d0c057e08b8ebfcb456c768fb65`, idêntico ao anexo recebido)
- `defeitos/DEF-ORT-001.md`, `defeitos/DEF-ORT-002.md`, `defeitos/INDICE-DEFEITOS.md`
- `evidencias/T07/tabelas-t07.md`, `t07-checks.txt`, `INDEX.md`, `00-prevoo/git-status-antes.txt`, `git-status-depois.txt`, `04-bloco3-estados-e-smoke/smoke.jsonl`
- `manifestos/MANIFESTO-T07.sha256` e `INDEX.md`
- `git status --porcelain` atual comparado contra `00-prevoo/git-status-antes.txt`

---

## 1. Veredito

**T07 ACEITA COM RESSALVAS DOCUMENTAIS MENORES — PROVISIONAMENTO OFICIAL ONNX RT (CPU + NPU) CONCLUÍDO NO LAB; RODADA T08 (BENCHMARK DE VELOCIDADE ONNX RT) LIBERADA.**

A T07 cumpriu todos os objetivos técnicos e de governança da abertura da Fase B:

- **Manifesto SHA-256:** **75/75 entradas** de `manifestos/MANIFESTO-T07.sha256` conferem bit a bit (`fail=0`).
- **Consistência automática:** `scripts/t07_analisar.py` reportou **PASS 13/13** em `evidencias/T07/t07-checks.txt`, sem números digitados à mão.
- **Governança e isolamento:** conferência direta de `git status --porcelain` contra `git-status-antes.txt` comprova **zero alteração em `app/src/main/**`** (código novo restrito a `T07OrtBloco1Test.kt`, `T07OrtBloco2Test.kt`, `T07OrtBloco3Test.kt` em `app/src/androidTest/`), `br.gov.sp.pcsp.launcher` intacto (somente leitura), zero commit/publicação e WIP alheio preservado.
- **`DEF-ORT-001` provado com causa raiz dupla:**
  1. **Gatilho A:** `files/ort-model/` é independente de `/sdcard/.../files/whisper_models/ggml-*.bin` — com os 4 `ggml-*.bin` presentes e `ort-model` ausente, o microfone branco bloqueia **4/4** com a frase exata relatada pelo usuário (`WhisperActivity.kt:4806`), enquanto o arquivo abre `oferecerDownloadModeloOrt` (4/4) e o vermelho recusa por nativo/pacote.
  2. **Gatilho B:** ponteiro `active` único por modelo — com `active=whisper-tiny` e os outros 3 modelos já instalados e validados em `versions/` (`temVersaoInstalada=true` e `temPacote=true`), `estado(ctx, outro)` devolve `Invalido(IDENTIDADE)` **3/3** (+ default sem argumento): o arquivo oferece `oferecerAtivarModeloOrt`, mas o microfone branco **não oferece ativação** e repete o mesmo bloqueio do relato, e o vermelho exige preparo via arquivo (`WhisperOrtRoute.kt:403`).
- **`DEF-ORT-002` (novo, S2) provado e reparado no sandbox:** `files/` do `whisperlab` pertencia a `root:root` (`drwxr-xr-x`), fazendo `stagingDir.mkdirs()` falhar e `File.usableSpace` de path inexistente retornar `0`, levando o instalador ORT a abortar em 0–1 ms com diagnóstico falso de espaço insuficiente apesar de ~660 GB livres. Reparo com `chown` numérico `10534:10534` + `chmod 771` validado.
- **Provisionamento oficial 100 % verificado (SHA conferido):** nativas v15 (20/20), QAIRT v1 (14/14), NPU float v1 tiny/base (16/16), NPU W8A16 small v1 (13/13), NPU turbo v3 ponta-a-ponta (8/8) e 4 pacotes ORT (`a76c7fc77498b3f2`, `f05b732a9354673f`, `c760dea0017aa666`, `773ded06d55ed782`), com negativos N1–N4 (4/4) + recuperação 100 %.
- **Smoke 8/8 (`F-CURTO.wav`, pt, threads=4) sem nenhum fallback silencioso:**
  - `whisper-tiny`: CPU 2353 ms (RTF 0,195; WER 0,368) · **NPU FP16 1260 ms (RTF 0,104; WER 0,316)**
  - `whisper-base`: CPU 1869 ms (RTF 0,155; WER 0,263) · **NPU FP16 1673 ms (RTF 0,138; WER 0,263)**
  - `whisper-small`: CPU 3729 ms (RTF 0,308; WER 0,316) · **NPU W8A16 2957 ms (RTF 0,245; WER 0,368)**
  - `whisper-large-v3-turbo`: CPU 9767 ms (RTF 0,808; WER 0,263) · **NPU W8A16 2282 ms (RTF 0,189; WER 0,211)**

---

## 2. Ressalvas documentais registradas (não bloqueantes)

1. **Colisão de ID com a semente `DEF-ORT-002` do plano §9:** o plano (`planos/PLANO-TESTES-WHISPER.md` §9) listava `DEF-ORT-002` como semente *(a confirmar na T09)* para a paridade do ao vivo (`LiveSegmentTime`/telemetria em `WhisperOrtRoute.prepareLive`). A T07 atribuiu `DEF-ORT-002` ao achado de `files/` root-owned + `usableSpace==0` mascarado como espaço insuficiente. **Decisão:** manter `DEF-ORT-002.md` como entregue na T07 (para não quebrar o manifesto já fechado); a semente da T09 receberá o próximo ID livre (`DEF-ORT-003` ou seguinte) quando confirmada na T09.
2. **Formatação de `evidencias/T07/git-status-depois.txt`:** o arquivo ficou com 2 linhas (HEAD + toda a saída de `git status --porcelain` colapsada em uma única linha separada por espaços, efeito de interpolação PowerShell sem quebra de linha). A partir da T08, redirecionar `git status --porcelain` diretamente para o arquivo (1 entrada por linha).
3. **Typo menor em `INDEX.md:149`:** `pp/src/androidTest/...` (corrigido pelo especialista nesta revisão para `app/src/androidTest/...`).
4. **Janela intermediária do vermelho (nativas ON + `ort-model` OFF):** o Bloco 1 provou a recusa com nativas ausentes (`WhisperOrtRoute.kt:392`) e o Bloco 3 provou a recusa por `IDENTIDADE` pós-nativas (`WhisperOrtRoute.kt:403`). Ambas as mensagens de erro do ao vivo foram provadas em runtime; fica apenas a nota de que o cenário intermediário (`nativas ON + ort-model OFF`) não foi capturado isoladamente.
5. **`tela=NAO_MEDIDO` no smoke 8/8:** aceito e bem justificado (`despacharOrtParaTeste` headless); a verificação de tela/widget/oráculo de 6 fontes no ORT será obrigatória na T09.

---

## 3. Liberação

**Rodada T08 (Fase B — Benchmark de velocidade Onnx RT por modelo × hardware + prova de EP efetivo em runtime + varredura de threads + comparativo ORT vs Whisper.cpp) liberada** conforme `prompts/PROMPT-WHISPER-TESTES-T08.md`.
