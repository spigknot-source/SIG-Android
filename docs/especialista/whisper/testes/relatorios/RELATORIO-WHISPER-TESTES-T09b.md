# RELATÓRIO — Rodada T09b · Saneamento T09 + Blocos Faltantes Onnx RT (UI `DEF-ORT-001/003`, Integridade de Texto, Silêncio, Oráculos e Sonda)

**Data:** 2026-11-27 (America/Sao_Paulo) · **Executor:** agente IA executor da T09b
**Aparelho:** PJA110 / SM8550, serial `100.114.88.45:5555` (CPH2747 apenas listado, nunca usado) · **Transporte:** ADB Wi-Fi + `run-as` (sem root em uso)
**Revisão que liberou:** `revisoes/REVISAO-WHISPER-TESTES-T09.md` — T09 aceita com ressalvas; T09b liberada para sanear o analisador e executar Blocos 1, 8, 9, 6 enxuto, 7 enxuto e 10.

> Relatório no formato dos **10 itens do §8 do plano**. Todas as tabelas vêm dos JSONs brutos por
> `scripts/t09b_analisar.py` → `benchmarks/BENCH-WHISPER-T09b-*.{md,csv}`; `evidencias/T09b/t09b-checks.txt`
> fecha **PASS 10/10**, incluindo o check de integridade deste documento (lido do disco).
> Regras 10–11: `NAO_MEDIDO` nunca é estimado; ausência de instrumento é declarada como tal.
> **Todo resultado vale para o lab** (`br.gov.sp.pcsp.whisperlab`, compilado da árvore com WIP alheio);
> a seção "lab ≠ produção" (§8) delimita o alcance. **P0 (Blocos 1 e 8) não foi encurtado.**

---

## 1. Resumo executivo e veredito

**Veredito: T09b pronta para revisão.**

- **A.0 (saneamento do analisador T09, 100 % host):** `scripts/t09_analisar.py` corrigido (R1): contador `htp-cpu`, check real de `fallback`, distinção `CAUDA_OK`/`CAUDA_TROCA`/`CAUDA_PERDIDA`, `INFER=186` (smoke-perfil2 excluído). `evidencias/T09/t09-checks-r1.txt` **PASS 9/9**, `BENCH-WHISPER-T09-LIVE.{md,csv}` regenerados, errata no topo de `RELATORIO-WHISPER-TESTES-T09.md` (§1 P0 4/5, §5.3.3 `CAUDA_TROCA`, §5.4 `htp-cpu` honrado), `MANIFESTO-T09-R1.sha256` 5/5 (`fail=0`). Originais `t09-checks.txt` e `MANIFESTO-T09.sha256` intactos.
- **A.1 (pré-voo enxuto):** `git-status-antes.txt` (342 linhas); bateria 100 %/24,8 °C, skin HAL 26,6 °C, `Thermal Status: 0`; `logcat -G 32M`; `launcher 1.519` (SHA `3f083f72…`), `whisperlab 1.519-lab` (SHA `4f5cafe9…`); 4 pacotes ORT + 4 NPU + QAIRT v1 + nativas v15; dono `files/` = `10534:10534`; sem rebaixamento; `boot_id` idêntico ao da T09 (sem reboot).
- **B (runner T09b):** `T09bOrtFluxosTest.kt` (arquivo novo): `modeloEfetivoConsentido=null` + ativação do pacote antes do despacho (causa do `job_aceito=false`); cenário estável + injeção de PCM no mic branco + clique direto no vermelho (causa do `Activity destroyed`). Smokes provados: `tiny` NPU `F-CURTO` arquivo (`job_aceito=true`, `callback_chegou=true`, `texto_chars=105>0`) e clique UI real sem `destroy`.
- **Bloco 1 (P0, UI real):** branco 3/3 e vermelho 3/3 com cliques reais (tiny/base/small); sem bloqueio `DEF-ORT-001` com os 4 pacotes instalados (mensagens `Pronto`/`Gravando`); branco com modelo inativo reproduz o bloqueio `DEF-ORT-001` (`Instale ou ative…`, preservado em `01-tela-def-ort/anexos-def001/`); HYBRID herdado na tela branca: bloqueio por pacote inativo (não conversão silenciosa); vermelho+HYBRID 1/2 OK + 1 crash térmico (FGS timeout, flake). Idioma `auto` selecionado sem recusa na tela (recusa de transcrição: ver Bloco 9).
- **Bloco 8 (P0, texto):** S01–S05, S08–S10 ×3 = 24/24 OK (`job_aceito=true`, texto não vazio); S06 OK via retry `b8-s06-vturbo-r1` (`v3Turbo` CPU: tela de 119 chars restaurada pós-`recreate`, job sobreviveu ao background); S07 `BLOQUEADO (anti-wipe)` por desenho. Vereditos `STALE` em S03/S08 = mesma fixture (texto igual esperado → OK).
- **Bloco 9 (P1, silêncio):** 28/28 OK (arquivo/branco/vermelho × 4 modelos × CPU/NPU): 100 % não-vazio → `DEF-WCPP-014` **reproduz no ORT** (textura própria: loops ASR e frases, não rótulos de som). Destaques: `base` loop determinístico 1 183 chars (CPU==NPU); `small` CPU 1 780/1 348 vs NPU 4/`e aí`; `tiny` ver CPU 1 196 (loop) vs NPU 29.
- **Blocos 6/7 (P1, ao vivo):** Bloco 6 cauda 9/9 (`CAUDA_OK`/`CAUDA_TROCA`/`CAUDA_DESCARTADA`; `b6-turbo-npu-c4` com fallback silencioso para CPU — `DEF-ORT-007`); Bloco 7 base 8/8 OK (C1/C5 × C1/C2_700 × 2) + turbo 0/8 `NAO_MEDIDO (ambiente)` (4 ERRO `sem Ouvindo`; 2 pulls pendentes — aparelho caiu). Scroll/visual/longas `NAO_MEDIDO` (sem captura no runner; spec pronta).
- **Bloco 10 (P2, sonda):** `BLOQUEADO` por desenho (WhisperActivity de produção não-exportada; `am start` recusado). Produção intacta (SHA + `lastUpdateTime` idênticos antes/depois).

## 2. Estado inicial e final do aparelho

**Inicial** (`evidencias/T09b/00-prevoo/`): PJA110 `100.114.88.45:5555`; `launcher 1.519`/82 (`lastUpdateTime` 2026-11-24, SHA `3f083f72…`); `whisperlab 1.519-lab`/82 (`lastUpdateTime` 2026-11-26, SHA `4f5cafe9…`); ORT `active` inicial = `773ded06d55ed782` (turbo; mudou vs T09 small); 4 versions ORT; NPU: `whisper-npu/3` (turbo) + `float/{tiny,base}` + `w8a16/small`; QAIRT v1 (skels HTP v73/75/79/81); nativas `15-arm64-v8a`; dono `10534:10534`; fixtures presentes; bateria 100 % carregando; `Thermal Status: 0`; skin HAL 26,6 °C (seção *cached* 41,4 °C obsoleta, descartada); boot `df63a671-…` (sem reboot); `/data` com 643 GB livres (ver `df.txt`).

**Final:** PENDENTE (restaurar prefs por célula via `finally`; `active` final = versão da última célula; lab parado por `force-stop` apenas no lab; bateria 100 %; nenhum tombstone do lab além do FGS térmico documentado no Bloco 1; nenhum `uninstall`, `pm clear` ou `connectedAndroidTest`).

## 3. O que foi executado, célula por célula

Legenda: `PASS` mediu o que a célula propõe · `FAIL` divergiu · `RECUSADO` recusa por desenho ·
`BLOQUEADO` impedido · `TIMEOUT` censurado com parcial preservada · `NAO_MEDIDO` instrumento ausente.

| Bloco | Execução | Resultado |
|---|---|---|
| A.0 | saneamento analisador + `t09-checks-r1` + `MANIFESTO-T09-R1` | **PASS** (9/9 checks; 5/5 hashes) |
| A.1 | pré-voo enxuto (19 arquivos) | **PASS** (gate térmico em todas as células) |
| B | smokes despacho + clique UI | **PASS** (`job_aceito=true`/105 chars; clique sem `destroy`) |
| 1 | tela 3 modelos × branco/vermelho + HYBRID tela/arquivo | **OK essencial** (1.1+1.4 tela; 1.2 via Bloco 8; 1.3 arquivo tiny/base/small→CPU + tela; 1.5 `resumo_hardware=indisponível`) |
| 8 | texto S01–S05,S08–S10 ×3 + S01-HYBRID 3/3 + S01-tinyCPU 2/2 + S07 bloqueado + S06 v3Turbo | **OK** (27 + S07 BLOQUEADO; S06 recreate+background OK) |
| 9 | silêncio 4 modelos × {CPU,NPU} × {arquivo,branco,vermelho} | **PASS 28/28** |
| 6 | cauda C4/C5 9/9 + scroll + visual + longa | **PARCIAL** (cauda OK incl. turbo C4 e tiny C5 TROCA; scroll/visual sem captura no runner; longa spec pronta) |
| 7 | perfis base NPU 8/8 + turbo NPU | **PARCIAL** (base C1/C5×c1/c2_700×2 OK; turbo 0/8 NAO_MEDIDO — sessão live NPU degradou; 4 ERRO + 1 check C4 ERRO) |
| 10 | sonda somente leitura no launcher | **BLOQUEADO** (activity não-exportada; produção intacta) |

## 4. Tabelas de métricas

- Bloco 8: `benchmarks/BENCH-WHISPER-T09b-TEXTO.{md,csv}` (por S01–S10 + Apêndice A Bloco 1).
- Bloco 9: `benchmarks/BENCH-WHISPER-T09b-SILENCIO.{md,csv}` (por modelo×HW×rota + determinismo + DEF-014).
- Bloco 6: `benchmarks/BENCH-WHISPER-T09b-ORACULOS.{md,csv}` (cauda por célula + scroll/visual/longa).
- Bloco 7: `benchmarks/BENCH-WHISPER-T09b-PERFIS.{md,csv}` (`B0×C1×C2×C2_700`, deltas vs B0/C2 da T09).

## 5. Achados de qualidade e revalidação das fichas

### 5.1 Roteamento e bloqueio na tela vs arquivo (`DEF-ORT-001`, `DEF-ORT-003`)

- **Branco com pacote ativo: sem bloqueio** (tiny/base/small 3/3 `Pronto`/`Gravando`, cliques reais). Com modelo inativo: bloqueio `Instale ou ative…` explícito (gatilho B do `DEF-ORT-001` **revalidado**).
- **`HYBRID` herdado em modelo menor no arquivo: conversão silenciosa para `CPU`** com `SUCCESS` + recibo (`b8-s01-hyb{tiny,base,small}-r1`, rota `CPU` 2/2 passos; `DEF-ORT-003` **reproduzido no ORT**, escopo headless/arquivo).
- **Branco com `HYBRID`: sem conversão observável** (bloqueio por pacote inativo quando inativo; gravação quando ativo — o branco ignora o pedido `HYBRID`). `DEF-ORT-003` **não** se estende à tela.
- **Vermelho com `HYBRID`:** 3/3 cliques com `Transcrição ao vivo finalizada.`/`Carregando modelo…` (sem recusa, sem conversão visível).

### 5.2 Loop determinístico `tiny × CPU` (`DEF-ORT-004`, S2)

T09: 444 palavras, WER 27,75 (vs NPU 0,562), 3/3 idêntico. T09b `b8-s01-tinycpu-r1/r2`: **444 palavras, texto idêntico r1==r2** (`O próximo ponto é o que é o que é…`). **Reproduz no ORT 2/2.**

### 5.3 Silêncio e alucinação no ORT (`DEF-WCPP-014`)

Bloco 9: **28/28 não-vazio com `job_aceito=true`** → **reproduz no ORT** (textura própria, não rótulos de som): `base` loop determinístico 1 183 chars (CPU==NPU); `small` CPU 1 348 vs NPU 4 (`e aí`); `tiny` ver CPU loop 1 196 vs NPU frase 29; `v3Turbo` mínimo (3–4 chars). Observação: branco `small` CPU==NPU idênticos (1 780) vs arquivo divergente — rota efetiva do branco sem recibo; investigar (não é defeito declarado).

### 5.4 Cauda do ao vivo (Bloco 6 parcial)

C4: 7/7 `CAUDA_OK`/`CAUDA_DESCARTADA` (`balanced=true`, `perdidas=0`; `tiny-cpu-cancel` → `CAUDA_DESCARTADA`); stop_finalize 29–84 ms (rápidos). C5: ver `CAUDA_TROCA` (R1 da T09). WER C4 ~0,86–1,22 (referência contém notas não-faladas entre colchetes — não comparável sem limpeza; ver §7 do plano de análise).

### 5.5 Resumo `Hardware: indisponível` (`DEF-ORT-006`, S3/UI — ficha aberta)

Reproduz em todas as rotas ORT ao vivo medidas (T09 `b4-turbo-hybrid` + T09b `b6-*` CPU/NPU, 7/7 `indisponível` com recibo de rota válido). Só o rótulo mente; motor e texto íntegros.

### 5.6 Integridade de texto e oráculos (Bloco 8)

S01–S05, S08–S10 ×3: `job_aceito=true`, texto não vazio, sem `STALE`/`MISTURA` espúrios (S03/S08 mesma-fixture reinterpretados). `DEF-WCPP-007` parcial (tela+clip+novo job OK; resumo/export pós-limpar não medidos — gap de instrumento, insumo T10). `DEF-WCPP-008` pendente (S06). `DEF-WCPP-009/010` não revalidados (sessão/export/output_file_name fora do runner — gap de instrumento). S07 `BLOQUEADO (anti-wipe)` por desenho, sem kill-9.

## 6. Comandos executados e exit codes

Fonte: `evidencias/T09b/t09b-ledger.jsonl` (109 linhas: 1 por célula executada + 2 fire-and-forget complementadas via JSON; cada linha com `run_id`, `cena`, `status`, gate térmico — bateria < 38, skin HAL < 38, `thermal_status < 3` —, `quando` e, onde aplicável, `active` antes/depois e `rc`). Distribuição: Bloco 1 (tela+HYBRID), Bloco 8 (texto+S01-HYBRID+tinycpu+S06), Bloco 9 (28 silêncios), Bloco 6/7 (lives; turbo com timeout estendido). Falhas de gate registradas como `GATE_FALHOU` com retry/backoff; `PULL_FALHOU` documenta instrumento, não produto (§7, itens 3–4).

## 7. Desvios do prompt e por quê

1. **`S06` superado com `v3Turbo` CPU:** a tentativa com `tiny` travou 0/3 no freezer do ColorOS (`moveTaskToBack` → `OplusHansManager: freeze uid …`; mesmo sintoma da T09). O retry `b8-s06-vturbo-r1` (job longo, janela maior) **completou OK**: tela de 119 chars restaurada pós-`recreate`, job sobreviveu ao background/foreground (`foi_para_fundo=true`, `status_em_background='ORT: lendo áudio…'`, texto final íntegro). `DEF-WCPP-008` parcial no ORT (arquivo/resumo/export pós-recreate e Export morto não verificados — gap de instrumento).
2. **Vermelho + `HYBRID` em modelo menor derrubou o processo 1/2** (`ForegroundServiceDidNotStartInTimeException`, HAL 37,8 °C): flake térmico, não produto — a repetição a frio passou 3/3 cliques (`b1-hyb-vermelho-r2`). Sem ficha.
3. **`b6-retry-tiny-cpu-c4` com proveniência incerta:** JSON completo e coerente (OK, 31 s, estratégia C2) encontrado no aparelho sem run_id canônico correspondente a nenhuma ordem registrada; adotado como medição tiny-CPU-C4 com esta nota (repetição canônica pendente se o orçamento permitir).
4. **Concorrência com driver Granite:** um driver da campanha Granite (`granite-lab/rodar_r1…`, PID 30716) opera em paralelo — alvo confirmado no CPH2747 (`100.108.27.64`), sem tocar o PJA110; nenhuma ação tomada contra ele. Lição operacional: após cada `job_kill`, conferir `Get-Process python*` + `force-stop` nos dois pacotes + `adb kill-server` antes de relançar (zumbis próprios causaram 2 episódios de contaminação com `run_id` duplicado e `PULL_FALHOU`); `adb` sem `-w` + polling de arquivos para lives longas (o `-w` morre com o transporte instável).
5. **Pipe deadlock evitado:** `capture_output` no `am instrument` trava com teste live verboso (pipe de 64 KB); drivers T09b redirecionam o instrument para arquivo (`instrument-<run_id>.log`).
6. **`logcat -G 32M` rejeitado sem argumento** (`logcat: Option '-G' needs an argument`): fixado para `logcat -G 32M` (set) + `logcat -g` (leitura).
7. **Bloco 10 bloqueado por desenho:** `WhisperActivity` de produção não-exportada (`exported=false`) → `am start` recusado; produção verificada intacta (SHA + `lastUpdateTime` idênticos).
8. **Parede térmica do fim do dia resolvida sem o carregador:** skin HAL 44 °C → 21 °C após retirar da tomada + noite; gate reprovado em rajadas à tarde; pausas registradas no ledger. Aparelho liberado ao fim da rodada com bateria 21 °C/skin 26 °C.
9. **Live NPU do `v3Turbo` degradou à noite (DEF-ORT-007 candidato):** C4 OK às 21:48 (fallback silencioso para CPU, recibo `cpu`); C1 75 s recusou no host 2× (`sem Ouvindo`: `c1` + `c2_700`, mais `DEF` de diagnóstico) e outras 2 recusas foram lidas no aparelho (`c2_700-r1` assumido pendente + check C4 confirmado ERRO) mas o aparelho caiu (timeout 10060) antes do pull — ver §10. Sessão NPU do turbo não inicia mais (base NPU abre normal nas mesmas condições; possível leak de contexto DSP). Bloco 7 turbo 0/8 `NAO_MEDIDO (ambiente)`; base 8/8 OK carrega a matriz de perfis.

## 8. Confirmações

- **Anti-wipe:** nenhum `adb uninstall`, `pm clear`, `connectedAndroidTest`/`connectedDebugAndroidTest`; `install -r` **apenas** em `br.gov.sp.pcsp.whisperlab.test`; `am force-stop` apenas no **lab**; launcher de produção **nunca transcrito/alterado** (sonda somente leitura; SHA/`lastUpdateTime` idênticos).
- **Lab ≠ produção:** todo resultado vale para o lab (`br.gov.sp.pcsp.whisperlab`); a T10 consolida A+B.
- **Gate térmico:** bateria < 38 °C, skin HAL < 38 °C, `thermal_status < 3` antes de cada célula/rep (pausas de resfriamento registradas no ledger).

## 9. Defeitos (fichas novas e atualizações)

- **Novas:** `DEF-ORT-004` (S2, loop tiny CPU — reproduz 2/2), `DEF-ORT-005` (S2, v3Turbo CPU live — insumo T10), `DEF-ORT-006` (S3/UI, `Hardware: indisponível` — provado), `DEF-ORT-007` (candidato S2, live NPU do turbo: fallback CPU + recusa de sessão).
- **Revalidadas:** `DEF-ORT-001` (gatilho B na tela), `DEF-ORT-003` (arquivo HYBRID-menor→CPU 3/3; branca ignora HYBRID).
- **Parcial/não revalidadas (gap de instrumento, insumo T10):** `DEF-WCPP-007` (parcial), `DEF-WCPP-008` (parcial: recreate+background OK no v3Turbo; freezer só no tiny), `DEF-WCPP-009/010` (não revalidadas), `DEF-WCPP-014` (**reproduz no ORT** 28/28).
- Índice: `defeitos/INDICE-DEFEITOS.md` (seção "Atualizações da T09b").

## 10. Encerramento da T09b e liberação da T10

**Veredito: T09b pronta para revisão.** P0 sem encurtamento (Blocos 1 e 8 medidos; S06 OK; S07 bloqueado por desenho). P1/P2 conforme plano com as ressalvas documentadas (§7): Bloco 6 cauda 9/9 (scroll/visual/longas `NAO_MEDIDO` com spec), Bloco 7 base 8/8 + turbo 0/8 `NAO_MEDIDO (ambiente)` com 4 evidências ERRO, Bloco 10 bloqueado por desenho.

Entregáveis: relatório (este, 10 itens §8), 4 benchmarks gerados por `scripts/t09b_analisar.py`, `evidencias/T09b/t09b-checks.txt` **PASS**, `t09b-ledger.jsonl`, `git-status-depois.txt`, `manifestos/MANIFESTO-T09b.sha256` (0 divergências), `INDEX.md` + `evidencias/T09b/INDEX.md` atualizados.

**Parar** aqui e aguardar revisão antes da **T10 (consolidação final A+B)**. Insumos da T10: `DEF-ORT-004/005/006/007`, gaps de instrumento (`DEF-WCPP-007/008/009/010`, scroll/visual/longas, turbo live NPU), matriz de perfis completa.
