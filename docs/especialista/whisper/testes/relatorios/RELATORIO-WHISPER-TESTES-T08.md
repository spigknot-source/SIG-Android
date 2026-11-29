# RELATÓRIO — Rodada T08 · Benchmark de Velocidade Onnx RT (CPU × NPU × HYBRID, Curto × Longo, Frio × Quente) e Prova de EP Efetivo

**Data:** 2026-11-26 (America/Sao_Paulo) · **Executor:** agente IA executor da T08
**Aparelho:** PJA110 / SM8550, serial `100.114.88.45:5555` (CPH2747 apenas listado em `adb devices`, não usado) · **Transporte:** ADB Wi-Fi
**Revisão que liberou:** `revisoes/REVISAO-WHISPER-TESTES-T07.md` (T07 aceita com ressalvas documentais menores)

> Este relatório segue literalmente os **10 itens numerados do §8 do plano**
> (`planos/PLANO-TESTES-WHISPER.md`). Todas as tabelas vêm dos JSONLs brutos via
> `scripts/t08_analisar.py` → `benchmarks/BENCH-WHISPER-T08-ORT-VELOCIDADE.{md,csv}`,
> `evidencias/T08/t08-checks.txt` **PASS 15/15**; nenhum número foi digitado à mão.
> Dado não medido = `NAO_MEDIDO` (regras 10–11); ausência de log ≠ evidência (regra 7).

> **ERRATA (reemissão A.0 da T09):** esta é a reemissão completa do relatório da T08,
> originalmente gravado truncado (`evidencias/T08/relatorio-T08-truncado-original.md`,
> SHA-256 `a45773e5c7f9576a090448687979d4aa3ffd7773f5a39bce9657483bfbd59f16`, 7 272 B,
> terminado no marcador literal de truncamento do chat — reticências seguidas do
> trecho entre colchetes "truncated 9113 chars" — no meio do item 4). Os itens §1–§4 estão
> preservados byte a byte, exceto a frase final do §4, abaixo terminada; os itens
> §5–§10 foram recompostos a partir de `t08-ledger.jsonl`, `INDEX.md` das evidências,
> `DEF-ORT-003.md` e `revisoes/REVISAO-WHISPER-TESTES-T08.md`. Ressalvas 3–5 da revisão,
> incorporadas: (3) `t08-checks.txt` não lia as parciais térmicas — corrigido em
> `scripts/t08_analisar.py` com o check de parciais (esperado 2), resultado em
> `evidencias/T08/t08-checks-r1.txt`; (4) `threads_efetivos` é eco da preferência
> (`whisper_threads`, limitada a [1, 8] em `WhisperOrtRoute.threadsEfetivos()`,
> `WhisperOrtRoute.kt:126-135`), não leitura do runtime do ORT — o thread real usado
> pelo ORT fica `NAO_MEDIDO`; a curva de latência (tiny piora em 8; small +43 % de 4→8)
> é medida real e continua válida; (5) "138/138 admitidas" = **114 válidas no resumo +
> 24 warmups** (`usada_no_resumo=false`, presentes no CSV).

---

## 1. Resumo executivo e veredito

**Veredito: T08 CUMPRIDA — matriz 18/18 + controle + threads 6/6 medidos, EP efetivo provado por recibo em 138/138 reps admitidas, 1 ficha nova (`DEF-ORT-003` S2, fallback silencioso `tiny×HYBRID`); pronta para revisão antes da T09.**

- **Matriz curta 9/9** (1 fria + 1 warmup + 5 quentes) + **matriz longa 9/9** (1 fria + 1 warmup + 3 quentes; todas com RTF ≤ 0,38, logo 3 quentes em todas) + **controle negativo** + **threads** (tiny/small × 2/6/8, fria + warmup + 3 quentes; threads=4 reutiliza o Bloco B). Zero `TIMEOUT` de host; 2 abortos de gate térmico intra-processo no `turbo CPU longo` (ver §7) + final completo com espera intra-processo.
- **EP efetivo = pedido em 100% das admitidas:** `CPU` / `NPU FP16` (tiny/base) / `NPU W8A16` (small/turbo) / `NPU→CPU` (turbo HYBRID), cada repetição com recibo `ort-route-…`, `fallback_detectado=false` (138/138). **Controle `tiny×HYBRID` = FAIL honesto:** caiu para `CPU` com `SUCCESS` (mesmo `texto_sha` do CPU) → **`DEF-ORT-003`**.
- **Cache frio×quente (prova §A.2):** no **CPU** a sessão ORT é reaproveitada de verdade (`cache_hit=true`, `t_load_ms=0`, ~2,4–3,9× mais rápido: tiny 2300→~900 ms, turbo 11181→~8300 ms). Nas rotas **NPU de tiny/base/small** o marcador diz `cache_hit=false` (`t_load ~8–30 ms`) **com queda real de latência** (~2,5×) — rotulado `processo reaproveitado / sessão recarregada` (nunca "quente confirmado"); **turbo NPU e turbo HYBRID** fazem `cache_hit=true`. Pids: fria ≠ quente, quentes mesmo pid (24 pares, 0 violações).
- **ORT (T08) vs Whisper.cpp (T02), mesma fixture, baseline `padrao/cpu`:** speedup **3,1× (tiny) a 127× (turbo NPU longa)**; turbo NPU curto 119× (RTF 8,985→0,075). WER: base curto melhora (−0,263), tiny curto/longas pioram levemente (+0,05…+0,16 — T02 longa tem N=1, ver §4).
- **Threads CPU:** sem clamp (`threads_efetivos` = solicitado até 8 — difere da T02, que clampava em 7 no Whisper.cpp); tiny ótimo em 2–4 (8 threads piora), small ótimo em 4 (8 threads +43% vs 4).

## 2. Estado inicial e final do aparelho

**Inicial** (`evidencias/T08/00-prevoo/` + revalidações):

| Item | Estado inicial |
|---|---|
| Aparelho/conexão | PJA110, `100.114.88.45:5555`; CPH2747 listado, não usado |
| APKs | launcher `versionName=1.519` / `versionCode=82`; lab `1.519-lab` / 82 (somente leitura; `install -r` só no lab/`.test` com o APK de teste da T08) |
| Nativas/QAIRT/NPU | v15 (20 arqs), QAIRT v1 (14), NPU float 16, NPU W8A16-small 13, turbo 8 — contagens idênticas à T07, sem rebaixamento |
| 4 pacotes ORT | `active`=turbo `773ded06d55ed782`; versions com as 4 `pacote-validado.json` (`a76c7fc77498b3f2`, `f05b732a9354673f`, `c760dea0017aa666`, `773ded06d55ed782`) |
| Fixtures | `F-CURTO.wav` 386968 B SHA `a2e0a081…` (12,090 s); `F-LONGO.wav` 9421200 B SHA `36293b12…` (294,41 s); refs `ref-F-CURTO.txt` (ALFA-SETE) / `ref-F-LONGO.txt` (CHARLIE-NOVE) |
| Bateria/armazenamento | nível 100 %, 25,2 °C; `/data` 643 GB livres; `logcat -G` já em 32 MiB |
| Térmico | Status 0, skin HAL 26,8 °C (seção cached 41,5 °C obsoleta — excluída do gate, ver §7) |
| Git | HEAD `4bf079e…` + WIP alheio (289 entradas, `git-status-antes.txt`, 1 por linha) |

**Final:** mesmos APKs de produção (lab/`.test` receberam só o APK de teste da T08); `active` final = turbo (células reativam por modelo e o ledger registra; sem `force-stop` residual além do protocolo de fria); prefs `whisper` do lab restauradas pelo `@After` de cada teste (`hardware=CPU`, `threads=4`, `cpp=false` — verificadas nas linhas `prefs restauradas`); bateria 100 %; sem tombstone novo; nenhum commit, push, publicação ou wipe. Boot único (`df63a671…`; pids 30xxx→314 são wrap de PID, sem reboot — `adendo-pid-wrap.txt`).

## 3. O que foi executado, célula por célula

Legenda: `PASS` = evidência conforme o esperado · `FAIL` = divergência (abre ficha) · `RECUSADO` = recusa por desenho · `BLOQUEADO` = impedido por ambiente/gate · `TIMEOUT` = teto estourado.

| Bloco | Célula(s) | Resultado |
|---|---|---|
| Validação cache/EP (§A.2) | `tiny×CPU` fria (miss, 2300 ms) + warmup + 5 quentes (hit, ~900 ms) | **PASS** — sessão reaproveitada de verdade |
| Validação cache/EP (§A.2) | `tiny×NPU` fria (miss, 2308 ms) + warmup + 5 quentes (`cache_hit=false`, ~860 ms) | **PASS** — processo reaproveitado / sessão recarregada (queda real 2,7×) |
| Controle negativo | `tiny×HYBRID` F-CURTO, 1 rep | **FAIL** (fallback silencioso p/ CPU) → `DEF-ORT-003` |
| Curta (Bloco B) | 9 combinações × (1 fria + warmup + 5 quentes) | **PASS** 9/9, EP = pedido, 0 fallback |
| Longa (Bloco B) | 9 combinações × (1 fria + warmup + 3 quentes) | **PASS** 9/9 (turbo CPU com 2 abortos térmicos arquivados + final completo, ver §7) |
| Threads (Bloco C) | tiny/small × {2,6,8} × (1 fria + warmup + 3 quentes); 4 reutiliza Bloco B | **PASS** 6/6, efetivos = solicitados |

Reps totais com medida: 139 (`celula`), warmup 24 (excluídas dos resumos, presentes no CSV com `usada_no_resumo=false`), 1 controle FAIL. `pids-fria-quente`: 24 pares, 0 violações. Parciais térmicas arquivadas: 2 tentativas abortadas do `l-turbo-cpu-longo-quente` em `03-matriz-longa/parciais-bloqueio-termico/` (cada uma com 1 warmup + 1 quente + 1 `BLOQUEADO` na rep 2 por `thermalStatus 3`); a tentativa final completou 1 fria + warmup + 3 quentes com 2 linhas `espera-termica` intra-processo (mesmo pid 2301).

## 4. Tabelas de métricas

Fonte: `benchmarks/BENCH-WHISPER-T08-ORT-VELOCIDADE.{md,csv}` (gerados por `scripts/t08_analisar.py`; `t08-checks.txt` **PASS 15/15**). Resumo executivo (mediana quente; fria entre parênteses):

| Modelo | Curta CPU (RTF) | Curta NPU (RTF) | Longa CPU (RTF) | Longa NPU (RTF) | Turbo HYBRID curta/longa (RTF) |
|---|---|---|---|---|---|
| tiny | 900 ms 0,074 (2300) | 865 ms 0,072 (2308) | 15,4 s 0,052 (15,9 s) | 6,8 s 0,023 (8,0 s) | — (controle FAIL, DEF-ORT-003) |
| base | 1143 ms 0,095 (2914) | 1047 ms 0,087 (2712) | 21,9 s 0,074 (22,0 s) | 9,2 s 0,031 (11,0 s) | — |
| small | 2693 ms 0,223 (4876) | 2203 ms 0,182 (3991) | 47,4 s 0,161 (47,0 s) | 24,7 s 0,084 (26,9 s) | — |
| v3Turbo | 8301 ms 0,687 (11181) | 910 ms 0,075 (3508) | 110,7 s 0,376 (106,6 s) | 12,9 s 0,044 (15,4 s) | 1249 ms 0,103 (4728) / 20,3 s 0,069 (23,0 s) |

- **Comparativo ORT×T02** (Tabela 3 do BENCH): speedup 3,1–127×; WER base curto −0,263, tiny curto +0,105, longas +0,05…+0,16. **Caveat:** T02 longa tem N=1 por célula (vs N=3–5 aqui); delta de WER em N=1 não é conclusivo e serve apenas como ordem de grandeza, não como ranking de qualidade.

## 5. Achados

| ID | Severidade | Resumo | Evidências |
|---|---|---|---|
| `DEF-ORT-003` | **S2** | Pedido `HYBRID` (`NPU→CPU`) em modelo menor cai para `CPU` no despacho sem recusa (`ROTA_INVALIDA` nunca surfada). Controle `tiny×HYBRID` 2/2: `rota_efetiva=CPU`, `outcome=SUCCESS`, mesmo `texto_sha=bde52c1b2f08` do `tiny×CPU`. Causa: `WhisperSelectors.effectiveParaModelo()` (`WhisperSelectors.kt:102-107`) converte `HYBRID→CPU` antes do `WhisperOrtRoute.rotaParaModelo()` (`WhisperOrtRoute.kt:476-503`), cujo ramo de recusa (`:492-495`) nunca dispara; `choiceParaModelo()` (`:134-136`, único produtor de `ROTA_INVALIDA`) só é consultado pelo menu (`WhisperActivity.kt:1815`), nunca pelo despacho. Tela com `HYBRID` herdado fica `tela=NAO_MEDIDO` para a T09. | `defeitos/DEF-ORT-003.md`; `evidencias/T08/01-validacao-cache-ep/ctrl-tiny-hybrid-curto.jsonl`, `controle-hybrid-instrument.txt`, `logcat-ctrl-tiny-hybrid-curto.txt` |

**Observações que ainda NÃO são ficha (insumo da T09/T10):**

- `threads_efetivos` = eco da preferência (`whisper_threads` limitada a [1, 8]), não leitura do runtime ORT (`WhisperOrtRoute.kt:126-135`). O número de threads realmente usado pelo ORT fica `NAO_MEDIDO`. A curva de latência é medida real e válida: tiny satura em 2–4 (8 threads piora), small ótimo em 4 (8 threads +43 % vs 4).
- NPU `tiny/base/small` com `cache_hit=false` em quente (`t_load` 8–30 ms, queda real de ~2,5×): rotulado `processo reaproveitado / sessão recarregada`. Fica como observação para a T10 (custo de recriação da sessão HTP), não como defeito.
- Contagem explícita: 138/138 admitidas = **114 válidas no resumo + 24 warmups** (`usada_no_resumo=false`).
- Contrato obsoleto em `WhisperOrtSelection.kt` (`executableRoutes={FILE}`, `executableProviders={CPU}`, comentário "Tempo real — não existe no ORT", `:43-58, :88-95`): contradiz o código (`prepareLive` existe, NPU funciona). A T09 prova por instrumentação/log se `rejectionFor/select` é consultado nos caminhos branco/vermelho (resultado `CONSULTADO`/`NAO_CONSULTADO` com evidência); se for e recusar algo que funciona, vira ficha; senão, observação para a T10.

## 6. Comandos executados e exit codes

Fonte: `evidencias/T08/t08-ledger.jsonl` (49 linhas, 1 por passo do driver; todas com `rc=0`).

| Comando (padrão) | N | Exit |
|---|---|---|
| `adb -s 100.114.88.45:5555 shell am instrument -w -e class br.gov.sp.pcsp.launcher.T08OrtBenchmarkTest#celula -e t08_run_id … -e t08_modelo … -e t08_hw … -e t08_fixture … -e t08_fase … -e t08_reps … -e t08_threads … br.gov.sp.pcsp.whisperlab.test/androidx.test.runner.AndroidJUnitRunner` | 48 (18 frias + 18 quentes curtas/longas + 12 threads) | `rc=0` em 48/48 (`resultado=OK`) |
| `…#controleNegativo -e t08_run_id ctrl-tiny-hybrid-curto …` | 1 | `rc=0` (`resultado=OK`; a célula registra `status=FAIL` honesto → `DEF-ORT-003`) |
| Builds do APK de teste (`:app:assembleWhisperlabDebugAndroidTest`) | 4 logs em `00-prevoo/` | 2 tentativas falharam por chamada de `espelho()` com 1 argumento (`No value passed for parameter 'linha'`, `T08OrtBenchmarkTest.kt:147,194,287,344`, log `build-t08-androidTest.log` = `BUILD FAILED`); 3 builds seguintes `BUILD SUCCESSFUL` (logs `-2`, `-3`, `-4`) |
| `python scripts/t08_analisar.py` | 1 | exit 0, `t08-checks.txt` **PASS 15/15** (139 linhas `celula`, 0 JSONL ilegível, recibo `ort-route-…` em 138/138 admitidas, 0 fallback nas admitidas, pares fria×quente 24/24 sem violação, RTF consistente tol 0,002) |

## 7. Desvios do prompt e por quê

1. **2 abortos térmicos do `l-turbo-cpu-longo-quente`** (gate `thermalStatus 3 >= 3` antes da rep 2 quente): tentativa 0 (pid 24879) e tentativa 1 (pid 27898), cada uma com 1 warmup + 1 quente PASS + 1 linha `BLOQUEADO`, arquivadas em `03-matriz-longa/parciais-bloqueio-termico/` (`tentativa0/1.jsonl` + `logcat-tentativa1.txt`). Não são perda de dado: a tentativa final (pid 2301) completou 1 fria + warmup + 3 quentes com 2 esperas térmicas **intra-processo** (linhas `espera-termica`, mesmo pid, `cache_hit=true` — sem recarga), conforme o protocolo de turbo CPU longo. O analisador original não lia o subdiretório (check cego, ressalva 3 da revisão) — corrigido no A.0 (`t08-checks-r1.txt`, esperado 2).
2. **2 falhas de build do `espelho()`** (ver §6): chamadas com 1 argumento sem o parâmetro `linha`; corrigidas sem tocar produção (só `app/src/androidTest/**`); build final `BUILD SUCCESSFUL`.
3. **Seção `cached` do `thermal.txt` excluída do gate** (41,5 °C obsoleta): o gate usa bateria + skin HAL (fonte `hal`) + `thermal_status`, conforme a vacina do harness; registrado em `INDEX.md` e `thermal-pos-turbo-cpu.txt`.
4. **Pids 30xxx→314 são wrap, sem reboot** (`adendo-pid-wrap.txt`, `uptime.txt` 1d13h, `boot-id.txt` único `df63a671…`).
5. Nenhuma mudança de escopo: matriz, controle, threads e EP efetivo executados integralmente; sem `TIMEOUT` de host (teto de 45 min/monitorado não acionado nesta rodada de arquivo).

## 8. Confirmações

- **Anti-wipe:** nenhum `adb uninstall`, `pm clear` ou `connectedDebugAndroidTest`/`connectedAndroidTest` contra `br.gov.sp.pcsp.launcher`; `install -r` só no lab/`.test` (APK de teste da T08). Aparelho CPH2747 não usado.
- **Zero alteração de produção:** nenhum arquivo de `app/src/main/**`, `app/src/main/cpp/**`, `NativeDependencyManager.kt`, pacotes nativos/ZIPs ou pacotes ORT/NPU foi editado. A única entrada nova de código em `git status` é `app/src/androidTest/.../T08OrtBenchmarkTest.kt`; as 17 entradas `M` em `app/src/main/**` + 3 `??` já constavam em `git-status-antes.txt` (WIP alheio anterior à T07); entradas novas em `docs/especialista/granite/**` pertencem à campanha Granite paralela.
- **Zero publicação:** nenhum push, release, upload ao R2/Drive ou assinatura; sem commit nesta rodada.
- **WIP alheio preservado:** `git-status-antes.txt` (HEAD `4bf079e…`, 289 entradas) capturado antes de qualquer arquivo da T08; `git-status-depois.txt` (1 entrada por linha) capturado após todos os entregáveis e antes do manifesto. `MANIFESTO-T08.sha256`: **150/150** entradas conferem bit a bit (`fail=0`, `miss=0`).

## 9. Pendências e sugestões para a próxima rodada (T09)

1. **Tela com `HYBRID` herdado + modelo menor** (Bloco 1 da T09): registrar o que a tela mostra/permite e se o ao vivo converte em silêncio (hipótese do revisor: `DEF-ORT-003` também vale para o ao vivo, via `hardwareDoJob()` → `prepareLive`).
2. **Threads reais do ORT** seguem `NAO_MEDIDO`: a T09 declara `threads_efetivos` como preferência e mede apenas a curva de latência.
3. **Custo de recriação da sessão HTP** (NPU `tiny/base/small` com `cache_hit=false`): medir na T10 se relevante para default.
4. **Contrato `WhisperOrtSelection`** (`rejectionFor/select`): provar `CONSULTADO`/`NAO_CONSULTADO` nos caminhos branco/vermelho (T09 A.2).
5. **WER da T02 longa (N=1)** não é baseline conclusiva: a T09 usa a `B0` ORT medida na própria rodada (§B do prompt T09) e cruza com o Whisper.cpp só informativamente.

## 10. Lista de arquivos produzidos + manifesto

- `relatorios/RELATORIO-WHISPER-TESTES-T08.md` (este arquivo, reemissão completa; o truncado original está em `evidencias/T08/relatorio-T08-truncado-original.md`, SHA `a45773e5…`).
- `benchmarks/BENCH-WHISPER-T08-ORT-VELOCIDADE.{md,csv}` (gerados por `scripts/t08_analisar.py`).
- `evidencias/T08/`: `INDEX.md`, `00-prevoo/` (33 arquivos: `git-status-antes.txt`, `adb-connect/devices.txt`, `battery.txt`, `thermal.txt`, `df.txt`, `logcat-G-antes.txt`, `pkg-launcher/whisperlab.txt`, `pm-path.txt`, `reval-*` (18), `boot-id.txt`, `uptime.txt`, `adendo-pid-wrap.txt`, `thermal-pos-turbo-cpu.txt`, 4 logs de build), `01-validacao-cache-ep/` (controle + prova frio×quente), `02-matriz-curta/` (18 JSONL + 18 logcats), `03-matriz-longa/` (18 JSONL + 18 logcats + `parciais-bloqueio-termico/` com 2 JSONL + 1 logcat), `04-threads-cpu/` (12 JSONL + 12 logcats), `t08-ledger.jsonl` (49 linhas), `t08-checks.txt` (PASS 15/15, original preservado), `t08-checks-r1.txt` (novo, com parciais + integridade do relatório), `git-status-depois.txt`.
- `scripts/t08_analisar.py` (corrigido no A.0: conta parciais térmicas + check de integridade do relatório + `--out` para não sobrescrever o original), `scripts/t08_driver.py`, `app/src/androidTest/.../T08OrtBenchmarkTest.kt`.
- `defeitos/DEF-ORT-003.md` + `defeitos/INDICE-DEFEITOS.md` (seção "Atualizações da T08").
- `manifestos/MANIFESTO-T08.sha256` (150 entradas, preservado) + `manifestos/MANIFESTO-T08-R1.sha256` (novo, cobrindo os arquivos novos/alterados do A.0).
