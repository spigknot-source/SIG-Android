# RELATÓRIO — O1-R5 · `DEF-WCPP-016`, as 10 pendências medíveis e o fechamento da Onda O1

**Veredito da rodada: `DEF-WCPP-016` FECHADA e Onda O1 `ACEITA_NO_LAB`.** A matriz
saiu de `NAO_ACEITA` (1 `FAIL` + 13 `NAO_MEDIDO`, O1-R4) para **58 `PASS` / 0 `FAIL` /
3 `NAO_MEDIDO` por desenho**, todos gerados da evidência — nenhuma linha ajustada à
mão. A causa do 016 está provada com captura (não presumida), a correção é mínima
(12 linhas no `holdRegionLocked`), e o aparelho confirma `committed_reescritas=0`
em 5 831 comparações pós-fix. **Lab ≠ produção. Sem commit, sem publicação.**

## 1. Resumo executivo e veredito por ficha

| Ficha | Veredito O1-R5 | Prova principal |
|---|---|---|
| `DEF-WCPP-016` (terminal reinsere no `COMMITTED`) | **FECHADA** | RED aparelho 1/973 (pos 67) + captura da causa + RED→GREEN unitário + L1 GREEN 0/1066 e 0/1044 |
| `DEF-WCPP-011` (invariância de `COMMITTED`) | **CORRIGIDA_NO_LAB** | L1 (small) + L2 (tiny-cpu 0/279, tiny-vk 0/2556, base-cpu 0/367, small-ort-cpu 0/215) |
| `DEF-WCPP-002` (tela × saídas, branco cpp) | **CORRIGIDA_NO_LAB** | L3: 4 modelos A→B, 6 famílias coerentes, motor provado (`ort-route=0`) |
| `DEF-ORT-001` (oferta de ativar × CPU) | **CORRIGIDA_NO_LAB** | L5: 3/3 oferta + botão + nada inicia (pacote inativo) |
| `DEF-ORT-003` (HYBRID × CPU) | **CORRIGIDA_NO_LAB** | L4: 3/3 Usar CPU, cpu=7–9 trechos htp=0, cartão `Hardware: CPU`, pref só pelo toque |
| `DEF-ORT-006/009`, `DEF-ORT-008`, `DEF-WCPP-007/008/009/015` | **CORRIGIDA_NO_LAB** (regressão) | Sem mudança de código: evidência O1-R1..R4 continua válida; suíte 1920/0/0/3 + gates verdes |

**Veredito da Onda O1 (regra fixa da matriz): `ACEITA_NO_LAB`** —
[`matriz-aceite-O1-final.csv`](../evidencias/O1-R5/matriz-aceite-O1-final.csv):
61 linhas, **58 `PASS` / 0 `FAIL` / 3 `NAO_MEDIDO`**, os 3 por desenho na lista
fechada (`DEF-ORT-008` × menores × NPU). Nenhuma ficha nova de produto.

## 2. Estado inicial e final do aparelho e do lab

| Item | Pré-voo | Final |
|---|---|---|
| APK lab | `91e63054…` (`install -r`; esperado do prompt) | builds instrumentado/corrigido instalados com `install -r`; test APK idem |
| `active` (pacote ORT) | `773ded06d55ed782` | **`773ded06d55ed782`** (restaurado nas células) |
| `whisper.xml` | `ort_hardware=NPU`, `whisper_engine_cpp=true`, resto default | idêntico (restaurado via prefs) |
| `whisper_ort_htp.xml` | falhas `turbo=3`, `small=0` | inalterado |
| Térmica / bateria | Thermal Status 0; skin HAL 24,3 °C; bateria 22,7 °C, 100 % (status 5) | mesma faixa (gates térmicos OK: < 38 °C, status < 3) |
| Armazenamento | 672 GB livres | idem |
| Launcher | `1.519` de 2026-11-24 14:00:35 | **intacto** (C11) |
| Unitários | **1912/0/0/3** (210 XMLs; +9 do WIP vídeo, 0 falhas) | **1920/0/0/3** (211 XMLs; +2 O1-R5, +6 deriva do WIP alheio, 0 falhas) |
| HEAD | `4bf079e1` | `7566d95` (commit alheio ffmpeg no meio da rodada; sem stage/commit/stash/push desta rodada) |

## 3. O que foi executado célula por célula (L1–L5)

### Causa provada do `DEF-WCPP-016` (revisão O1-R4 §2.2: nem (a), nem (b))

A captura lab-only (`timeline` antes/depois do `finalize()`, por bloco:
`pos`/`region`/`win`/intervalo/`repair`/estados/`protegida`) mostra na execução
RED (`o1r5-r1-l1`, rep A, 1/973, pos 67):

- a janela 2 retém `ao Pau` **DUAS vezes** e a janela 3 retém `em` **DUAS vezes**
  — os **MESMOS objetos-palavra** em duas regiões (`holdRegion` da
  classificação + `holdRegion` do prefixo sem prova).
- no `finalize()`, o primeiro dreno move as palavras compartilhadas para o FIM
  (correto, `REPAIR_COMMITTED_PROTECTED`); o segundo encontra as mesmas palavras
  já `COMMITTED` (`pending` vazio → retorno 0) **mas ainda marca `REJECTED`**,
  deixando o texto TAMBÉM no meio da `timeline` (pos 3 e pos 6, `out=4` com
  palavras dentro).
- o prefixo `[0, 170)` muda na posição 67 (` ao Pau` no meio); a cauda recebe a
  cópia do fim (` ao Pau em`). Texto final 203 chars = 183 + 20 duplicados.
- ordem da timeline == ordem do tempo (`fora_de_ordem_tempo=0`): a hipótese (b)
  está refutada; e as `protegidas` foram calculadas corretamente (todas `True`)
  — a hipótese (a) também está refutada. É (c): **aliasing de retenção**.

Pós-fix a captura mostra UMA região por texto, ambas esvaziadas no dreno
(`out=4`), caudas `reg 3/4` no fim e prefixo intacto (0/1066 e 0/1044).

### L1 — `DEF-WCPP-016` (vermelho `small` CPU, `Whisper.cpp`, F-PAR-A em laço 22 s)

| Execução | Amostras | Comparações | `reescritas` | Resultado |
|---|---|---:|---:|---|
| `o1r5-r1-l1` rep A (pré-fix) | 1133 | 973 | **1** (pos 67, `ce=170`) | RED — causa provada |
| `o1r5-r1-l1` rep B (pré-fix) | 1173 | 1007 | 0 | falso-verde de instrumento (par rasgado `ce=203 > chars=183`, ver §7.3) |
| `o1r5-r2-l1` rep A (pós-fix) | 1296 | 1066 | **0** | GREEN + `timeline` antes/depois + `rejectedCommittedProtected=2` |
| `o1r5-r2-l1` rep B (pós-fix) | 1275 | 1044 | **0** | GREEN (texto 193 = 183 + 10 só no fim) |

### L2 — regressão do 011 (`o1r5-r3-l2`, OK 8/8)

`tiny-cpu` 0/279 · `tiny-vk` 0/2556 · `base-cpu` 0/367 · `small-ort-cpu` 0/215.
O passo `tiny-cpu` é extensão desta rodada (§7.2): a J3 mediu `tiny` Vulkan
(fora do eixo CPU) e a matriz pós-`MUDANCA` exigia evidência O1-R5 no eixo.

### L3 — 002 × branco × cpp (`o1r5-r15-l3`, OK 36/36)

`tiny`/`base`/`small`/`v3Turbo` A→B (`F-PAR-A`→`F-PAR-B`): tela/arquivo/copiar/
compartilhar/exportar coerentes (`coerencia=OK`), `whisper_engine_cpp=true` e
`ort-route=0` na sessão. 8 tentativas de instrumento superadas (oráculo STALE
do tiny, reserva de geração e teardown do turbo — §7.4, produto intacto).

### L4 — 003 × CPU (`o1r5-r5-l4`, OK 24/24)

`tiny`/`base`/`small`: recusa visível → oferece CPU → clique **Usar CPU** →
job abre → `cpu=7–9` trechos (`htp=0`) → cartão `Hardware: CPU · N trechos` →
recibo com CPU → `ort_hardware=CPU` gravada só pelo toque.

### L5 — 001 × CPU (`o1r5-r6-l5`, OK 9/9)

Pacote **inativo** + CPU: oferta `Modelo ORT já instalado` + botão
`Usar <id> instalado` + `liveMicActive=false` nos 3 modelos.

## 4. RED → GREEN e o resumo da matriz

- **RED unitário** (`LiveTextCommitterO1R5Test`, 2 testes): sequência exata das
  4 janelas da sessão do aparelho. Pré-fix: 2 falhas por asserção — o prefixo
  `...Galpau Norte` vira `...Galpau Norte ao Pau Nenhuma...` (byte a byte o
  final do aparelho) e `Pau` ocorre 2× (`red/01-red-unit.txt`).
- **GREEN**: mesmos 2 testes passam + 5 suítes do committer verdes
  (`LiveTextCommitter`, `…TecnicaAd27`, `…Concurrency`, `…O1R3`, `…O1R5Test` —
  `red/03-green-committer-all.txt`).
- **Matriz** ([CSV](../evidencias/O1-R5/matriz-aceite-O1-final.csv), gerada da
  evidência pelo `scripts/o1_matriz_aceite.py`): 61 linhas, **58 PASS / 0 FAIL /
  3 NAO_MEDIDO** (só `DEF-ORT-008` × menores × NPU, lista fechada) →
  **`ACEITA_NO_LAB`**. O `DEF-WCPP-011 × small × vermelho × cpp × CPU` saiu de
  `FAIL` (contraexemplo O1-R4) para `PASS` (L1 O1-R5); as 10 pendências medíveis
  (§3 da revisão O1-R4) estão todas `PASS`.

## 5. Achados

**Nenhuma ficha nova de produto.** Os dois achados da rodada são de instrumento,
ambos corrigidos no runner (produto intacto):

1. **Torn read do amostrador** — texto e `committed_end` lidos em dois blocos
   main distintos rasgam no patch do terminal (`ce=203 > chars=183`), e o par
   inconsistente ESCONDE a reescrita (falso-verde da rep B). Fix: leitura
   atômica no mesmo bloco main (vale para L1–L5).
2. **Reserva/teardown no branco v3Turbo** — geração anterior detém a reserva
   (`ADMISSAO_RECUSADA`), teardown lento + destroy prematuro cancelava o worker
   e órfão travava a admissão seguinte em silêncio. Fix: retry por evento de
   admissão + 1 Activity por transcrição + gate de sessão publicada. Produto
   admite/recusa corretamente; nada indica defeito de produto.

Fichas seladas (`DEF-WCPP-016`, `DEF-WCPP-011`, revisão O1-R4) **não editadas**:
o diagnóstico que vale é o desta rodada (§3).

## 6. Comandos e exit codes reais

| # | Comando | Exit |
|---|---|---|
| G1 | `.\gradlew.bat :app:testDebugUnitTest` | **0** (1920/0/0/3, 211 XMLs) |
| G2 | `.\gradlew.bat :app:lintDebug -Dorg.gradle.jvmargs=...` | **0** |
| G3 | `.\gradlew.bat :app:assembleDebug` | **0** |
| G4 | `.\gradlew.bat -PwhisperLab=true :app:assembleDebug` | **0** |
| G5 | `pwsh validate-agent-harness.tests.ps1 -Quiet` | **0** |
| G6 | `pwsh check-module-map.ps1 -Quiet` | **0** |
| G7 | `python scripts/o1_matriz_aceite_test.py` | **0** (16 testes OK) |
| R1 | `:app:testDebugUnitTest --tests LiveTextCommitterO1R5Test` (RED) | **1** (2/2 falham por asserção) |
| R2 | 5 suítes do committer (GREEN) | **0** |
| A1 | `adb -s 100.114.88.45:5555 install -r` (lab + test, 4×) | Success |
| C1 | `am instrument … O1R5DeviceTest#l1 -e o1r5_run_id o1r5-r1-l1` | RED esperado (1/973) |
| C2 | `… #l1 -e o1r5_run_id o1r5-r2-l1` | **OK** (0/1066, 0/1044) |
| C3 | `… #l2 -e o1r5_run_id o1r5-r3-l2` | **OK** |
| C4 | `… #l3 -e o1r5_run_id o1r5-r15-l3` (+ 8 tentativas superadas) | **OK** |
| C5 | `… #l4 -e o1r5_run_id o1r5-r5-l4` | **OK** |
| C6 | `… #l5 -e o1r5_run_id o1r5-r6-l5` | **OK** |
| M1 | `python scripts/o1_matriz_aceite.py` | 0 (`ACEITA_NO_LAB`) |

Stdout integral em `evidencias/O1-R5/gates/`; exit codes em `gates/exit-codes.txt`.

## 7. Desvios do prompt e por quê

1. **Captura antes do RED de aparelho** — o código não tinha `timeline`; a
   instrumentação lab-only (`CommitCapture`, no-op desligada) entrou antes do
   primeiro `install -r`. Comportamento idêntico (a divergência reproduziu na
   posição 67, igual à O1-R4).
2. **L2 com 4 passos** (prompt: 3) — `tiny-cpu` extra cobre a linha 011 do tiny
   pós-`MUDANCA` (a J3 mediu `tiny` Vulkan, fora do eixo CPU). Mínimo do prompt
   atendido + 1 passo.
3. **Amostrador atômico** — o par rasgado gerou o falso-verde da rep B
   (§5.1); sem isso nenhum GREEN seria confiável.
4. **L3: retry de admissão + 1 Activity/transcrição + gate de publicação** —
   teardown do turbo vs reserva/nativo singleton (§5.2). 9 tentativas de
   instrumento superadas e arquivadas (`SUPERADAS`), produto intacto.
5. **`aceitaStale` só no tiny (L3)** — oráculo da J6 já documentado: o tiny não
   reproduz o marcador falado; prova = mudou + coerência.
6. **HEAD andou por commit alheio** (`7566d95`, ffmpeg) no meio da rodada.
   Patch calculado contra o baseline congelado (não contra o HEAD); sem stage,
   commit, stash, push ou publicação.

## 8. Confirmações

- **Anti-wipe**: só `adb install -r`; nenhum `uninstall`, `pm clear`,
  `connected*AndroidTest`; CPH2747 intocado; `active`/prefs restaurados pelo
  fluxo suportado (`active` final = inicial `773ded06…`).
- **Launcher intacto**: `1.519` de 2026-11-24 (C11).
- **Zero publicação**: nenhum pacote/versão/release tocados; APKs só no lab.
- **WIP alheio preservado**: `VideoConversion*` e demais 443→446 linhas não
  tocadas (concorrência do ffmpeg commitou no meio da rodada sem interferir;
  patch-próprio prova o escopo).
- **Sem commit**: `git diff --cached` vazio (C11).

## 9. Pendências para a O2 e decisões do Gustavo

- **`DEF-WCPP-001`** (O2): o reparo falho também leva o terminal a
  `ERROR`/"parcial" — o 016 prova a vizinhança (reparo recusado + terminal
  `ERROR integral=false`), mas a correção do 016 **não muda esse desfecho**
  (contrato O1-R3 §5.6 respeitado).
- **Decisões O1-R3 §4** (carregadas): Copiar durante o ao vivo, `saida.json`
  em produção, botão Exportar, integração/commit/APK de produção.
- Sem pendência de medição: as 10 linhas da §3/O1-R4 estão `PASS`.

## 10. Arquivos produzidos e manifesto

- `evidencias/O1-R5/`: `00-prevoo/`, `baseline/` (8 arquivos + SHA), `red/`
  (causa, RED/GREEN, análises), `gates/` (7 gates + builds), `aparelho/L1..L5/`
  (JSONs, JSONLs, amostras, capturas, logcats), `matriz-aceite-O1-final.csv`,
  `matriz-resumo-final.txt`, `git-status-antes/depois.txt`, `o1r5-ledger.jsonl`,
  `o1r5-checks.txt` (29/29, sem `check(..., True, ...)`), `INDEX.md`,
  scripts (`gerar-patch/ledger/index/manifesto`, análises) — ver `INDEX.md`.
- Código: `LiveTextCommitter.kt` (captura lab-only + dedupe de retenção),
  `LiveTextCommitterO1R5Test.kt` (RED→GREEN), `O1R5DeviceTest.kt` (L1–L5);
  matriz: `scripts/o1_matriz_aceite.py` (+`_test.py`, 16 testes).
- Patch próprio: `evidencias/O1-R5/patch-proprio.diff` (5 arquivos, contra o
  baseline — nunca contra o HEAD).
- Selo (ÚLTIMA gravação):
  `manifestos/MANIFESTO-O1-R5.sha256` — validado 100 % pelo
  `verificar-manifesto.py` (ver `gates/`).

**Pare aqui: O1-R5 entregue**, aguardando revisão. O2 fechada (016 não a abre),
sem mudar defaults, sem instalar no launcher, sem publicar.
