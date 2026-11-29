# REVISÃO — Rodada T08 (Onnx RT — Benchmark de Velocidade CPU × NPU × HYBRID e Prova de EP Efetivo)

**Data:** 2026-11-26  
**Revisor:** Especialista / Orquestrador  
**Fontes auditadas:**
- `relatorios/RELATORIO-WHISPER-TESTES-T08.md` (SHA-256 `a45773e5c7f9576a090448687979d4aa3ffd7773f5a39bce9657483bfbd59f16`, 7 272 B, idêntico ao anexo recebido)
- `benchmarks/BENCH-WHISPER-T08-ORT-VELOCIDADE.{md,csv}`
- `evidencias/T08/INDEX.md`, `t08-checks.txt`, `t08-ledger.jsonl`, `00-prevoo/git-status-antes.txt`, `git-status-depois.txt`, `03-matriz-longa/parciais-bloqueio-termico/`
- `defeitos/DEF-ORT-003.md`, `defeitos/INDICE-DEFEITOS.md`
- `manifestos/MANIFESTO-T08.sha256`
- `git status --porcelain` atual comparado com `00-prevoo/git-status-antes.txt`
- Código citado: `WhisperOrtRoute.kt:126-135, 385-453, 476-503`, `WhisperActivity.kt:5318-5325, 5815-5831`, `WhisperOrtSelection.kt:43-58, 88-95`

---

## 1. Veredito

**T08 ACEITA TECNICAMENTE, COM RESSALVA DOCUMENTAL BLOQUEANTE DO RELATÓRIO (itens 5–10 do §8 ausentes por truncamento) — REEMISSÃO OBRIGATÓRIA NO PASSO A.0 DA T09. RODADA T09 LIBERADA, condicionada a esse passo.**

O que foi conferido e está correto:

- **Manifesto:** **150/150** entradas de `MANIFESTO-T08.sha256` conferem bit a bit (`fail=0`, `miss=0`).
- **Analisador:** `t08-checks.txt` **PASS 15/15** (139 linhas `celula`, 0 JSONL ilegível, recibo `ort-route-…` em 138/138 admitidas, 0 fallback nas admitidas, pares fria×quente 24/24 sem violação, RTF consistente com tolerância 0,002).
- **Isolamento:** a única entrada nova de código em `git status` é `app/src/androidTest/.../T08OrtBenchmarkTest.kt`. As modificações em `app/src/main/**` (17 `M` + 3 `??`) **já constavam** em `git-status-antes.txt` (WIP alheio anterior à T07); as entradas novas em `docs/especialista/granite/**` pertencem à campanha Granite paralela. Zero commit/publicação.
- **Benchmark:** matriz curta 9/9 + longa 9/9 + threads 6/6, EP efetivo = pedido em todas as admitidas (`CPU` / `NPU FP16` / `NPU W8A16` / `NPU→CPU`). Contagem fecha: 9×6 curtas + 9×4 longas + 6×4 threads = 114 válidas + 24 warmups = 138 admitidas + 1 controle = 139.
- **`DEF-ORT-003` (S2) conferido no código:** `rotaParaModelo` só loga a recusa quando o hardware que chega é `HYBRID` (`WhisperOrtRoute.kt:492-495`), mas o despacho já recebe `CPU` convertido por `effectiveParaModelo`. Ficha aceita como escrita, severidade S2 mantida.
- **Achado adicional do revisor (para a T09 provar):** o microfone vermelho resolve o hardware pelo **mesmo** `hardwareDoJob(id)` (`WhisperActivity.kt:5323`) antes de `prepareLive`; com `HYBRID` herdado em modelo menor, o `check` de `WhisperOrtRoute.kt:407` passa porque já chega `CPU`. Hipótese: **`DEF-ORT-003` também vale para o ao vivo**. Não é ficha nova até prova em runtime.

---

## 2. Ressalvas

### 2.1 Bloqueante (documental) — relatório truncado

1. `RELATORIO-WHISPER-TESTES-T08.md` termina na linha 69 com o **marcador literal** `...[truncated 9113 chars]` no meio do item 4 ("delta de WER em N=1 não é concl"). Faltam **§5 Achados, §6 Comandos e exit codes, §7 Desvios (citado em §1 e §3 como fonte dos 2 abortos térmicos), §8 Confirmações, §9 Pendências e §10 Lista de arquivos**. Pelo plano §3 regra 8, "rodada sem relatório = rodada não feita": os dados estão íntegros, o documento não.
2. O manifesto **selou a versão truncada** (linha 148) e nenhum check verificava a integridade do relatório. **Vacina nova obrigatória a partir da T09:** antes do manifesto, um check automático exige os 10 títulos `## 1.` … `## 10.`, rejeita qualquer ocorrência de `[truncated` e confere o SHA relido do disco com o SHA do conteúdo gerado.

### 2.2 Não bloqueantes (corrigir na reemissão)

3. **Check cego:** `t08-checks.txt` linha 8 diz `abortos de gate=0 (nenhum)`, mas o próprio relatório e o `INDEX.md` registram **2 abortos térmicos** (`thermalStatus 3`) do `l-turbo-cpu-longo-quente`, arquivados em `03-matriz-longa/parciais-bloqueio-termico/` (`tentativa0/1.jsonl`). O analisador não lê o subdiretório. Corrigir o check para contar as parciais (esperado 2).
4. **`threads_efetivos` é eco da preferência, não leitura do runtime:** `WhisperOrtRoute.threadsEfetivos()` (`:126-135`) devolve a preferência `whisper_threads` limitada a `[1, 8]`; não lê o `SessionOptions`/intra-op do ORT. A frase "sem clamp" vale apenas como **"a camada do app não limita até 8"**. O número de threads realmente usado pelo ORT fica `NAO_MEDIDO`. A curva de latência (tiny piora em 8; small +43 % de 4→8) é medida real e continua válida.
5. **"138/138 admitidas" inclui os 24 warmups.** Declarar explicitamente no relatório: 114 válidas no resumo + 24 warmups (`usada_no_resumo=false`).
6. **NPU `tiny/base/small` com `cache_hit=false` em quente** (`t_load` 8–30 ms, queda real de ~2,5×): o rótulo `processo reaproveitado / sessão recarregada` está correto. Fica como observação para a T10 (custo de recriação da sessão HTP), não como defeito.
7. **Contrato obsoleto em `WhisperOrtSelection.kt`:** `executableRoutes = {FILE}`, `executableProviders = {CPU}` e o comentário "Tempo real — não existe no ORT desta rodada" (`:50-58`, `:91`) contradizem o código (`prepareLive` existe, NPU funciona). Não há chamador externo de `rejectionFor` fora do próprio arquivo. A T09 deve provar se esse contrato é consultado em algum caminho (se não, é observação para a T10; se for, e recusar algo que funciona, vira ficha).

---

## 3. Síntese validada da T08 (base para T09/T10)

| Modelo | Curta CPU | Curta NPU | Longa CPU | Longa NPU | Turbo HYBRID curta / longa |
|---|---|---|---|---|---|
| tiny | 900 ms · RTF 0,074 | 865 ms · 0,072 | 15,4 s · 0,052 | 6,8 s · 0,023 | controle → `DEF-ORT-003` |
| base | 1 143 ms · 0,095 | 1 047 ms · 0,087 | 21,9 s · 0,074 | 9,2 s · 0,031 | — |
| small | 2 693 ms · 0,223 | 2 203 ms · 0,182 | 47,4 s · 0,161 | 24,7 s · 0,084 | — |
| v3Turbo | 8 301 ms · 0,687 | 910 ms · 0,075 | 110,7 s · 0,376 | 12,9 s · 0,044 | 1 249 ms · 0,103 / 20,3 s · 0,069 |

(Medianas quentes, copiadas do relatório §4, que foi gerado por `t08_analisar.py`.) Consequência para a T09: em arquivo pronto, **todas as rotas ORT NPU e o CPU tiny/base/small têm folga de RTF para o ao vivo**; o único candidato a "pesado" é o **turbo CPU** (RTF 0,69 curto / 0,38 longo).

---

## 4. Semente `DEF-ORT-002` do plano §9 (paridade do ao vivo)

O WIP alheio instalado no lab já contém a "R01/Frente B": `prepareLive` converte os segmentos com timestamps em `LiveSegmentTime` e os entrega ao committer (`WhisperOrtRoute.kt:438-444`), além do streaming intra-decode `onPartialText` (`WhisperActivity.kt:5817-5831`, suprimido durante a prévia). A semente pode já estar resolvida **no lab**. A T09 prova em runtime. Se a paridade não se confirmar, a ficha recebe o **próximo ID livre (`DEF-ORT-004` em diante)**. Atenção: o `launcher` de produção `1.519` **pode não conter** esse WIP. Achado de lab ≠ comportamento de produção, e o relatório deve dizer isso.

---

## 5. Liberação

**Rodada T09 (Fase B — integridade do texto + microfone branco + microfone vermelho no Onnx RT + paridade do ao vivo §6.4.4e) liberada** conforme `prompts/PROMPT-WHISPER-TESTES-T09.md`, com o **passo A.0 obrigatório**: reemitir o relatório da T08 completo e emitir `MANIFESTO-T08-R1.sha256`.
