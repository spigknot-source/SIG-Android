# REVISÃO — Rodada T09 (Onnx RT — Microfone Branco, Microfone Vermelho, Paridade §6.4.4e e Reemissão A.0 da T08)

**Data:** 2026-11-27  
**Revisor:** Especialista / Orquestrador  
**Fontes auditadas:**
- `relatorios/RELATORIO-WHISPER-TESTES-T09.md` (SHA-256 `a457a53a36c348d28a8823d651a84f3437d1d5d2bf0e0db23e4f3933a805bb19`, 32 258 B, idêntico ao anexo recebido)
- `relatorios/RELATORIO-WHISPER-TESTES-T08.md` (reemissão A.0), `evidencias/T08/relatorio-T08-truncado-original.md`, `evidencias/T08/t08-checks-r1.txt`, `manifestos/MANIFESTO-T08-R1.sha256`
- `benchmarks/BENCH-WHISPER-T09-{BRANCO,LIVE-B0,LIVE,TEXTO}.md`
- `evidencias/T09/t09-checks.txt`, `05-paridade/NOTA-PARIDADE.md`, `04-vermelho/b4-turbo-hybrid-c5-r1.json`, `logcat-b4-turbo-hybrid-c5-r{1,2}.txt`, `b4-{tiny-cpu,base-cpu,base-npu}-c5-r*.json`
- `scripts/t09_analisar.py`, `app/src/androidTest/.../T09OrtFluxosTest.kt`, `defeitos/DEF-ORT-003.md`, `manifestos/MANIFESTO-T09.sha256`, `INDEX.md`
- `git status --porcelain` atual comparado com `evidencias/T09/00-prevoo/git-status-antes.txt` e `evidencias/T09/git-status-depois.txt`

---

## 1. Veredito

1. **Passo A.0 (reemissão da T08): APROVADO — T08 ENCERRADA E ACEITA.** O truncado original foi arquivado byte a byte (`a45773e5…`), o relatório da T08 foi reemitido completo (10 seções + errata com ressalvas 3–5), `t08-checks-r1.txt` fecha **PASS 17/17** (incluindo as 2 parciais térmicas e integridade do relatório) e `MANIFESTO-T08-R1.sha256` confere **4/4** (`fail=0`, `miss=0`).
2. **Rodada T09: ACEITA COM RESSALVAS no escopo efetivamente medido (A.2 + Blocos 2, 3, 4 e 5 = 186 células válidas de inferência).** Nenhum dado válido desses blocos precisa ser refeito.
3. **Rodada complementar `T09b` LIBERADA (obrigatória antes da T10):** como o **Bloco 1 (P0)** e os **Blocos 6, 7, 8, 9 e 10 (P1/P2)** ficaram sem medição por falha de instrumento ou orçamento — incluindo a integridade de texto no ORT (Bloco 8) e o caminho real de UI de `DEF-ORT-001`/`DEF-ORT-003` (Bloco 1) —, a T10 só será liberada após a `T09b` fechar essas lacunas e sanear os dois erros de interpretação abaixo.

O que foi conferido e está sólido:

- **Manifestos:** `MANIFESTO-T08-R1.sha256` **4/4** e `MANIFESTO-T09.sha256` **37/37** conferem bit a bit (`fail=0`, `miss=0`).
- **Isolamento e anti-wipe:** zero alteração em `app/src/main/**` introduzida pela T09 (as 2 entradas novas de código são `T09OrtLiveTest.kt` e `T09OrtFluxosTest.kt`; o restante novo no `git status` pertence ao WIP de harness e à campanha Granite paralela). `git-status-depois.txt` (342 linhas) foi capturado após os entregáveis (≠ `git-status-antes.txt`, 316 linhas). `launcher 1.519` intacto.
- **Dados de inferência válidos:** Bloco 2 branco ORT (**78/78**, `clipboard==tela` e `a11y⊇tela` 78/78, loop determinístico `tiny×CPU×F-PAR-B` 3/3 WER 27,75), Bloco 3 baseline `B0` (**26/26**), Bloco 4 matriz principal vermelho `C2` (**81/82**, `balanced==true`, `perdidas==0` e 0 reescritas `COMMITTED` em **107/107** células ao vivo) e Bloco 5 paridade (`KIND_SEG` 1179 / `KIND_EST` 0, `ort_partial` com `Δ_ui` p50 ≈ 217 ms, 0 definitivas perdidas sob cancelamento de prévia → semente `DEF-ORT-002` fechada como `NAO_REPRODUZIDO NO LAB`, com ressalva lab ≠ produção).
- **Disciplina da regra 7:** anular os falsos `STALE` do Bloco 8 e declarar Bloco 9 como `NAO_MEDIDO (job_aceito=false)` em vez de "sem alucinação" foi a conduta correta.

---

## 2. Ressalvas e erros factuais encontrados na auditoria

### 2.1 Erro factual 1 — Falso positivo de parser em `v3Turbo × HYBRID` no ao vivo

O relatório §5.4 afirma que `DEF-ORT-003` se confirma no ao vivo porque `v3Turbo × HYBRID` teria executado `chunks 0/0/0` (sem recibo HTP) e "o pedido NPU→CPU não foi honrado no live". **A evidência bruta refuta essa conclusão:**

- `evidencias/T09/04-vermelho/b4-turbo-hybrid-c5-r1.json` registra `"logcat_rotas_n": 60, "logcat_rotas_distintas": ["htp-cpu"]`.
- `logcat-b4-turbo-hybrid-c5-r1.txt` e `r2.txt` contêm as linhas `I WhisperOrtRoute: live ort-rota efetiva=htp-cpu replay=-` em 100 % dos chunks.
- O tempo de processamento de 121 s foi **20,1 s** (vs **150,1 s** em CPU e **13,9 s** em NPU) — compatível com `NPU→CPU` da T08.
- A causa do `0/0/0` é um bug em `scripts/t09_analisar.py:449-452`, que só incrementa `n_htp` para `rota == "htp"` e `n_cpu` para `rota == "cpu"`, ignorando `rota == "htp-cpu"`.

**Correção:** **`v3Turbo × HYBRID` honrou `NPU→CPU` no ao vivo.** Além disso, `DEF-ORT-003` trata de **modelos menores** (`tiny`/`base`/`small`) herdando `HYBRID`, o que ainda **não foi testado** no ao vivo nem na tela (Bloco 1 falhou). Há também contradição interna entre §5.4 ("Atualizada a ficha") e §9.7 ("deve ser atualizada") — em disco `DEF-ORT-003.md` não foi alterada.

### 2.2 Erro factual 2 — `CAUDA_PERDIDA` em C5 é na verdade `CAUDA_TROCA` (erro fonético de ASR)

O relatório §5.3.3 classifica `tiny CPU`, `base CPU` e `base NPU` em C5 como "perda de última janela no dreno do EOF (`CAUDA_PERDIDA parcial`)". **O texto bruto (`src_tela`) refuta a perda de janela:**

- `b4-tiny-cpu-c5-r1.json`: `"... O Loito Incerrado, fim registro continua sem em nenhuma pausa longa no caminho."`
- `b4-base-cpu-c5-r1.json`: `"... Codeguzul 8 encerrado, o continuo o continuo fim do registro, continua sem nenhuma pausa longa no caminho."`
- `b4-base-npu-c5-r2.json`: `"... Codeguzulouito encerrado, FI. O 8 fim do registro, continua continuo sem nenhuma pausa longa no caminho."`

Todos os três transcreveram **até a última palavra da C5**; o marcador `ZULU-OITO` falhou apenas por troca fonética de ASR. O veredito correto é **`CAUDA_TROCA` (0 % de perda de áudio/EOF)**, coerente com `balanced=true` e `perdidas=0`.

### 2.3 Ressalvas de escopo e instrumento (corrigir na T09b)

1. **Bloco 1 era P0, não P1:** no `PROMPT-WHISPER-TESTES-T09.md`, o Bloco 1 (UI real de `DEF-ORT-001` e `DEF-ORT-003`) era **P0**. Com 20/20 `ERRO: Activity destroyed`, o P0 foi **4/5**, não 100 %.
2. **Causa provável de `job_aceito=false` nos Blocos 8 e 9:** `T09OrtFluxosTest.kt:780-783` passa `modeloEfetivoConsentido = modelo` (rótulo curto, ex.: `"tiny"`), pulando `WhisperOrtModelCatalog.modeloParaPedido()` (`WhisperActivity.kt:2265`), que espera `"whisper-tiny"`. Corrigir na `T09b` passando `modeloEfetivoConsentido = null` ou o ID de catálogo completo.
3. **Check `fallback` no-op e contagem 186 vs 187:** `scripts/t09_analisar.py:502` executa `ck("fallback", all(True for _ in pas), ...)` (sempre passa sem validar); além disso, `t09-checks.txt` conta `inferencia=187` enquanto o relatório §3 soma `186` (incluindo `smoke-perfil` no check). Corrigir no A.0 da `T09b`.
4. **Observação de produto para investigar na T09b/T10:** em `b4-turbo-hybrid-c5-r1.json`, o cartão de resumo ao vivo exibiu `Hardware: indisponível` (`resumo_hardware="indisponível"`), embora o motor tenha executado em `htp-cpu`. Verificar se ocorre em todas as rotas ORT ao vivo.
5. **Typos de escape em `INDEX.md`:** corrigidos pelo revisor (`\t09-` / `alanced` / `pp/src`).

---

## 3. Liberação

**Rodada complementar `T09b` liberada** conforme `prompts/PROMPT-WHISPER-TESTES-T09b.md`: saneia `t09_analisar.py` (passo A.0, sem reexecutar Blocos 2–5), executa os blocos faltantes (Blocos 1, 8, 9, 6 enxuto, 7 enxuto e 10) e fecha as fichas pendentes antes da **T10 (Consolidação final A+B)**.
