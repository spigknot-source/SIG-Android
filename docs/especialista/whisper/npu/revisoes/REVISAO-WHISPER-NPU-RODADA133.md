# Revisão independente — Whisper NPU, Rodada 133

23/11/2026, São Paulo. [Relatório recebido](<D:/tmp/r133/wt/docs/especialista/whisper/npu/relatorios/RELATORIO-WHISPER-NPU-RODADA133.md>) · [Ordem R133](<../prompts/PROMPT-WHISPER-NPU-RODADA133.md>) · [Auditoria independente](<revisao-rodada133-2026-11-23/AUDITORIA-INDEPENDENTE-R133.json>). A EV selada está na worktree da R133: [`evidencias-rodada133-2026-11-22`](<D:/tmp/r133/wt/docs/especialista/whisper/npu/evidencias/evidencias-rodada133-2026-11-22/SELO-R133.json>) (branch `npu/r133-aceite-sm8550`, `HEAD bbd97fe`).

## Veredito: PARCIAL — candidata NÃO apta à decisão de release

A R133 resolveu o maior vício metodológico das rodadas anteriores: o **vínculo por sessão** (token único, `logcat -d -v threadtime --pid` capturado dentro do processo, PID único coincidente entre recibo e logcat, `ort-rota pedida`/`efetiva` por job e `apk_sha256` por job) e o **contador mecânico de orçamento** funcionaram de verdade, e **os 9 pares dos menores + falha isolada ficaram APTOS**.

Porém, a auditoria no bruto e no código revelou **um defeito real de produção no B1** (confirmado no logcat do PJA110), **lacunas de cobertura no B1 para os menores**, **quatro cenários reprovados ou incompletos** (`S1`, `S2/small`, `S3`, `turbo v3`, `capacidade`) e **dois cenários não executados** (`turbo v2`, `capacidade 2`). Liberação para release: **não**. Publicação, R2, merge, push, bump ou assinatura: **não**.

| Tarefa | Parecer |
|---|---|
| T01 — Contas, baseline 82 e espelho R132 | **Aceita em parte.** Espelho R132 67/67 íntegro na worktree (`b66061b7…`), adendo completo (incluindo o achado `adb shell` LF→CRLF vs `adb exec-out`), 5/5 controles negativos no host e produto 82 intacto no início e no fim. Faltaram: baseline depois da 2ª instalação (`install-par2.log`), `apk_sha256`/logcat nos recibos de T03 e limpeza do teste vermelho não versionado deixado em `D:\tmp\r132\wt`. |
| T02 — B1–B6 e N1/N2/N4/N5 | **Reprovada em B1; B2–B6 e N1/N2/N4/N5 aceitos no código e no gate.** Gate completo pelo hook (`79711e0`, 1.713 testes, 0 falhas/erros, 8 pulados) e par de lab final de árvore limpa (`3ea0918`, app `b7789f07…`, teste `eafc906d…`). Mas B1 falha no manifesto real do turbo no PJA110 (`modelo_trocado`), não é passado a `abrirFloat`/`abrirSmall` e cai para `dirPacote`/`dirAtivo` quando `snapshot == null`. |
| T03 — Tela, instalação e rollback | **Reprovada.** `S1` reprovado nas 2 tentativas (defeito de célula: popup e medição em `bytesEmDisco` em vez do cache); `S2` parcial (`base` baixado de verdade em 101,4 s, mas `small` levou 880 ms por já estar instalado, sem download público real); `S3` reprovado (verificador falso recusava o anterior; correção em `3ea0918` não executada). |
| T04 — Turbo, pares, capacidade e falha isolada | **Parcial.** **APTOS:** os 9 pares (`tiny`, `base`, `small`) e `falha-isolada`. **REPROVADOS:** `turbo v3` (1º job caiu em CPU por `verificacao:sessao_anterior` e revelou o bug B1 no manifesto; demais subcenários não rodaram) e `capacidade` (o job NPU terminou com `replay_na_cpu=false` e o "replay" foi um 2º job CPU separado; além disso, a asserção exigia erroneamente incremento de falha). **NÃO EXECUTADOS:** `turbo v2` e `capacidade 2` (cancelamento). |
| T05 — Fecho e orçamento | **Aceita com ressalvas.** Manifesto **90 OK, 0 FAILED**; `SELO-R133.json`, lista, sidecar e relatório `.md`/`.txt` byte-idênticos (`32dacadb…`, 9.024 B), sem ciclo de hash. Ledger mecânico provou recusa no teto de sessões antes da autorização das 00:39 (`AUTORIZACAO-2026-11-23-0039.txt`). |

## 1. O que está provado no bruto (não precisa repetir integralmente)

- **Pares de `tiny`, `base` e `small` (APTOS):** em recibos novos por sessão, PID único coincidente com `logcat-threadtime-pid.log` (`24908`, `26037`, `27408`), token presente em recibo e logcat, `apk_sha256 = b7789f07…`, 21 `ort-rota pedida` + 21 `ort-rota efetiva` + 9 aberturas HTP por modelo, 0 desvios, todos `SUCCESS`: `tiny` `NPU FP16` (1,13 / 0,94 / 0,77 s vs CPU 1,63 / 1,41 / 1,31 s), `base` `NPU FP16` (1,26 / 1,22 / 1,10 s vs CPU 2,40 / 1,95 / 1,92 s), `small` `NPU W8A16` (2,18 / 2,55 / 2,46 s vs CPU 4,42 / 4,27 / 4,28 s). O disjuntor herdado do `small` (`3`) foi zerado com backup em `T04/disjuntor-antes.xml`.
- **Falha isolada (`small` + turbo, APTA):** PID `28019` coincidente com logcat, 5/5 rotas, `falhas:<small>` `0→1`, `falhas:<turbo>` `0→0`, `falhas:runtime` `0→1`, `runtime_quebrado=true`, replay CPU `SUCCESS` no `small` e `NPU W8A16` `SUCCESS` (`rota=htp-ponta-a-ponta`) no turbo no mesmo processo.
- **Instalação pública do `base` (parte de T03/S2):** pacote movido antes, baixado pela URL pública em 101,4 s (201.610.565 B), `Pronto`, 80 bins de mel e `.installed` verificado.
- **Produto 82 intacto:** `1.519`, APK `03b613b0…`, `whisper.xml` `0511056c…` (medido via `adb exec-out`), `no_backup/whisper-npu` preservado, `validade.acao=seguir` em `BASELINE-ANTES-R133.json`, `BASELINE-depois-install-1.json` e `BASELINE-FINAL-R133.json`.
- **Achado útil de instrumento (T01):** `adb shell cat` converte LF→CRLF (+5 B em `whisper.xml`, gerando `3f9d9c1e…` nas R130/R132); `adb exec-out` lê os bytes reais (`0511056c…`, 171 B; `.installed` `fde28d51…`, 1.257 B).

## 2. Achados críticos de código e divergências prosa × bruto

1. **BUG REAL em B1 no manifesto do turbo (prosa × bruto divergente).** O relatório da R133 (§4.3) afirma que a linha `snapshot=recusado motivo=snapshot:manifesto:modelo_trocado` no `T04/turbo-v3-tentativa1` seria "o encadeamento B1 funcionando como projetado". **Falso.** O logcat bruto (`T04/turbo-v3-tentativa1/logcat-threadtime-pid.log`) mostra:
   `pacote verificado versao=3 soc=SM8550 arquivos=6 dir=3 snapshot=recusado motivo=snapshot:manifesto:manifesto: modelo_trocado:`
   `WhisperOrtHtpRota.pacoteVerificado()` chama `WhisperNpuSnapshot.verificar(dir, TURBO.id, ...)`, que chama `WhisperNpuModelos.lerManifesto()` — e este exige um campo `modelo` que o `manifest.json` real do pacote turbo (`WhisperOrtNpuPacote`, v2 e v3) **não tem**. Resultado: em produção no PJA110, o snapshot do turbo **sempre** falha e fica `null`.
2. **B1 desconectado dos menores.** Em `WhisperOrtHtpRota.abrirPorModelo` (`WhisperOrtHtpRota.kt:988-991`), o parâmetro `snapshot` é passado apenas para `abrir(...)` (turbo) e **ignorado** em `abrirFloat(contrato.id, threads)` e `abrirSmall(contrato.id, threads)`. A ordem R133 exigia snapshot no turbo v2/v3 **e nos menores**.
3. **B1 com fallback silencioso para `dirPacote`/`dirAtivo`.** Quando `snapshot == null` (inclusive quando a conferência rápida `Conferencia.Ok` passa sem chamar `capturarSnapshot()`), `abrir()` usa `dirPacote ?: dirAtivo` sem verificar `snapshot.mudou()`.
4. **T03/S2 marcado `APTO` sem download real do `small`.** No recibo `T03/S2/recibo.jsonl`, `instalacao-whisper-small` levou **880 ms** porque o pacote já estava no lab; só o `base` (101.439 ms) baixou pela URL pública. Além disso, `S1`, `S2` e `S3` não gravaram `apk_sha256` nem `logcat-threadtime-pid.log`.
5. **T04/capacidade não exercitou replay automático no produtor.** No recibo `T04/capacidade-tentativa1/recibo.jsonl`, `pedido-npu-do-mesmo-clipe` (`ptbr-test_1782.wav`, 20,94 s, 34 palavras) terminou com `replay_na_cpu=false` e o "replay" foi um 2º job CPU separado.
6. **Baseline pós-instalação incompleta e toque na worktree R132.** Houve 2 instalações de par (`install-par.log` e `install-par2.log`), mas só existe `BASELINE-depois-install-1.json`. O teste vermelho de T02 cobriu apenas 2 casos (`b6`, `n2`) e deixou arquivo não versionado em `D:\tmp\r132\wt`, descumprindo o isolamento de worktrees antigas.

## 3. Decisão de projeto fechada para a R134

- **Replay por limite de capacidade (200 posições) NÃO conta falha da identidade do modelo.** O comportamento atual de `WhisperOrtTranscriptionProducer.kt:162-165` está **correto**: estourar 200 tokens numa janela longa é limite de capacidade do cache fixo para aquele áudio, não defeito do pacote NPU (se contasse, 3 áudios longos desligariam a NPU para sempre). A célula da R134 deve verificar que `falhas:<identidade>` **permanece inalterado** após o replay por capacidade.
- **1ª abertura do turbo (`verificacao:sessao_anterior`):** a R134 deve identificar no bruto por que a conferência rápida respondeu `Reverificar(motivo=sessao_anterior)` no lab (marcador sem impressão atual ou troca de boot) e provar tanto a recuperação automática quanto um 2º processo frio com `conferencia rapida ok` abrindo `NPU W8A16` já no 1º job.

## 4. Orçamento auditado

| Recurso | Base + Reserva autorizada | Ledger R133 | Status |
|---|---:|---:|---|
| Gradle | 8 + 10 (autorizações 23:02 e 00:39) | **17** reservas | Dentro do teto autorizado (1 restante) |
| APKs individuais | 6 + 2 | **4** reservas | Dentro do teto |
| Sessões `am instrument` | 14 + 3 | **17** reservas + **1 recusa** | Teto atingido (0 restante); recusa mecânica provada |
| Janela | 8 h | ~2,7 h | Dentro do teto |

Divergência prévia (10 Gradle + 1 lançamento da tentativa anterior) declarada no `SELO-R133.json`.

**Próximo passo:** [Ordem R134 — cinco tarefas](<../prompts/PROMPT-WHISPER-NPU-RODADA134.md>): fechar B1 no turbo (manifesto real v2/v3) e nos menores com testes vermelho→verde; fechar `S1`, `S2/small` (download real) e `S3` com `apk_sha256` e logcat; fechar `turbo v3`, `turbo v2` (`v2-sem-preferencia` + `v2-HYBRID`) e `capacidade` + `cancelamento` com replay real no produtor; selar. **Sem publicar.** `small` segue no escopo. Aceite → autorização de release → Vulkan → OnePlus 15.
