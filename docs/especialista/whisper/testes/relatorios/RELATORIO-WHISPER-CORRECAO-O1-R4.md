# RELATÓRIO — O1-R4 · Fechamento da Onda O1: cartão de hardware na NPU, matriz gerada da evidência e veredito único

Prompts: [PROMPT-WHISPER-CORRECAO-O1-R4](../prompts/PROMPT-WHISPER-CORRECAO-O1-R4.md) ·
Plano: [PLANO-CORRECAO-O1](../planos/PLANO-CORRECAO-O1.md) ·
Revisões base: [O1-R1](../revisoes/REVISAO-WHISPER-CORRECAO-O1-R1.md), [O1-R2](../revisoes/REVISAO-WHISPER-CORRECAO-O1-R2.md), [O1-R3](../revisoes/REVISAO-WHISPER-CORRECAO-O1-R3.md).

Aparelho: **PJA110 / SM8550**, somente o lab `br.gov.sp.pcsp.whisperlab` (`adb -s 100.114.88.45:5555`). **Lab ≠ produção.**
Sem commit, sem stage, sem stash, sem push e **zero publicação**. WIP alheio preservado.

**Veredito da Onda O1: `NAO_ACEITA`.**

O cartão de hardware e a contagem de trechos estão corrigidos e provados no aparelho (K1, K2 e K3);
a matriz é gerada da evidência e fecha 61 linhas com origem e check. Sobrou **um** `FAIL`: a
combinação `DEF-WCPP-011 × small × vermelho × cpp × CPU`, que expôs uma ficha nova
([DEF-WCPP-016](../defeitos/DEF-WCPP-016.md), S2, **determinística** — 1 reescrita por execução em
2/2 execuções, 1 434 e 1 424 comparações). A regra fixa do §D manda `NAO_ACEITA` quando sobra
qualquer `FAIL`; nenhuma linha foi reescrita à mão para virar verde.

## 1. Resumo executivo, veredito da Onda O1 e veredito por ficha

| Ficha | Veredito da rodada | Prova |
|---|---|---|
| `DEF-ORT-009` (regressão do cartão) | **CORRIGIDA_NO_LAB** | causa provada no aparelho (K1 vermelho) e GREEN nas 3 combinações; 12 testes host |
| `DEF-ORT-006` (cartão mostra hardware efetivo) | **CORRIGIDA_NO_LAB** | K1 (vermelho) + K2 (arquivo e branco) com NPU |
| `DEF-ORT-003` (HYBRID não troca sozinho) | **CORRIGIDA_NO_LAB** | K3: recusa oferece CPU **e** NPU; escolher NPU executa em NPU |
| `DEF-ORT-001` (oferta de ativar no vermelho) | **CORRIGIDA_NO_LAB** | K5-G1 nos 3 modelos (oferta + botão + nada inicia sem ativar) |
| `DEF-ORT-008` (recusa visível) | **CORRIGIDA_NO_LAB** | K4: `v3Turbo` recusado com motivo, sem job, memória de falhas intacta (3) |
| `DEF-WCPP-002/007/008/009` | **CORRIGIDA_NO_LAB** (sem mudança nesta rodada) | R3 J6 (24 linhas) + R2 H4/H5/H6 |
| `DEF-WCPP-011` (`COMMITTED` invariante) | **PARCIAL** — 2 de 3 combinações PASS | R3 J3 (`base` CPU) + K5-J3 (`tiny` CPU); **`small` CPU falha** (ficha nova 016) |
| `DEF-WCPP-015` (janela de saída) | **CORRIGIDA_NO_LAB** | R3 J1/J2 + K5-J1 (`base` ORT) |
| **`DEF-WCPP-016`** (nova) | **ABERTA** (S2, determinística) | K5-J3 `small` CPU: 1 reescrita em 1 434 e em 1 424 comparações |

Distribuição da matriz (61 linhas): **47 `PASS` · 1 `FAIL` · 13 `NAO_MEDIDO`** — os 13 são todos
“inexistente por desenho”, com motivo no CSV (ex.: HYBRID→CPU é o próprio pedido aceito; NPU
admitida no modelo menor não tem recusa a mostrar; `branco`+cpp usa o mesmo caminho de lote de
`arquivo`+cpp).

## 2. Estado inicial e final do aparelho e do lab

| Item | Pré-voo | Fim da rodada |
|---|---|---|
| SHA-256 do APK do `whisperlab` instalado | `f37218af…924b` (**o esperado pelo prompt**) | `91e63054…cb12` (build da rodada, com a correção) |
| Pacote de conteúdo ORT (`active`) | `773ded06d55ed782` | **`773ded06d55ed782`** (restaurado pelo fluxo suportado) |
| `whisper.xml` | `word_timestamps=false`, `best_of=5`, `ort_hardware=NPU`, `whisper_engine_cpp=true`, `beam_size=5`, `whisper_threads=4`, `flash_attention=false` | **idêntico** |
| `whisper_ort_htp.xml` | turbo **3**, small **1** | turbo **3** (exigido), small **0** — ver nota |
| Pacotes NPU | `tiny` FP16 v1, `base` FP16 v1, `small` W8A16 v1 — todos prontos | inalterados |
| Bateria / térmica | 100 %, 22,4 °C, status 5 | 99 %, 24,8 °C, status 2 (charging) |
| Armazenamento | 641 GB livres (32 % usado) | idem |
| `br.gov.sp.pcsp.launcher` | `versionName=1.519`, `lastUpdateTime=2026-11-24 14:00:35` | **intocado** |

**Nota (estado do lab):** o contador `falhas:whisper-small…` ia de 1 para **0** porque K1/K2 rodaram
`small` com **sucesso** na HTP e o produto zera a memória de falhas em caso de sucesso
(`WhisperOrtHtpRota.registrarSucesso`). Não foi zerado pela correção nem por escrita externa; o
contador do turbo — o que a ficha `DEF-ORT-008/007` exige preservado — continua **3**. O
`active` e as prefs do lab foram restaurados pelas células (`celula()` restaura `active` e
`whisper` no `finally`) e conferidos no fim (`00-prevoo-aparelho-final.txt`).

## 3. O que foi executado, célula por célula, e a causa provada do `DEF-ORT-009`

### 3.1 Causa provada (B1) — medida antes de corrigir, com instrumentação só de lab

Rodada `o1r4-r1-k1-base` no **APK de diagnóstico** (baseline + `WhisperLabSeams`, sem a correção):
`base`, rota vermelha, ORT, NPU, 12 s de fala. O log do lab (`WhisperLabSeams`, no-op em
produção) mostrou, no mesmo job:

- `live_rota_observada` **9×** `rota=htp`, `gen=1`, `inst=260581545` → a rota **chegava** e sempre
  na **mesma** Activity (elimina “a composição usa outro stop”, “outra instância” e “o conjunto é
  limpo entre o último trecho e o cartão”);
- `live_cartao_composto` (`chamada=stop_pipeline`): `rotas="htp"`, **`rotas_n=1`**,
  `modelo_ort="whisper-base"`, `composto="NPU (HTP FP16) · 1 trecho"` → a composição acontece
  **depois** dos chunks e com o modelo certo, mas o **`Set`** (`WhisperActivity.kt:256`) colapsava
  9 trechos em 1;
- `live_cartao_final`: `bruto="NPU (HTP FP16) · 1 trecho"` → **`exibido="indisponível"`** → a
  re-normalização de `mostrarResumo` (`hardwareDe` sobre o rótulo já composto) **apagava** o efetivo.

Causa única provada: **dupla normalização** do hardware no cartão. `comporHardware` passou a
devolver, na O1-R3, um rótulo de exibição com a contagem (`· N trechos`) e `hardwareDe` — que só
conhece rótulo cru de recibo — não reconhece o sufixo e devolve `indisponível`. A comparação com a
G5 da O1-R1 fecha o diagnóstico: lá o cartão saía `CPU+NPU (HTP FP16)`, **sem** o sufixo de
contagem, porque o sufixo nasceu na O1-R3.

Cartão no vermelho: `Modelo: base / Hardware: indisponível / … / Status: Concluído`, com
`rotas={"htp":9}` contadas no logcat do próprio job. Evidência:
[aparelho/red](../evidencias/O1-R4/aparelho/red).

### 3.2 Células GREEN

| Célula | Run | Resultado | Números |
|---|---|---|---|
| **K1** `DEF-ORT-009` | `o1r4-r3-k1` | **PASS** | `tiny` `NPU (HTP FP16) · 9 trechos` (= 9 `htp` no logcat) · `base` `… · 9 trechos` · `small` `NPU (HTP W8A16) · 8 trechos`; cartão **igual** ao esperado composto pelo mesmo seam, sem `(pedido)` |
| **K2** arquivo e branco com NPU | `o1r4-r4-k2` | **PASS** | 6 combinações (3 modelos × arquivo/branco): cartão com o hardware do **recibo** (`NPU (HTP FP16)` ×4, `NPU (HTP W8A16)` ×2), coerência das 6 famílias `OK` em todas; `tiny` sem marcador é a limitação conhecida (`DEF-WCPP-004`), não staleness |
| **K3** `DEF-ORT-003` + NPU real | `o1r4-r8-k3` | **PASS** | `tiny`/`base`/`small`: diálogo com `Usar CPU` **e** `Usar NPU`; clique no NPU; `htp` 8/9/8 trechos; cartão `NPU (HTP FP16/W8A16) · N trechos`; recibo `backend=Onnx RT / NPU` |
| **K4** `DEF-ORT-008/007` | `o1r4-r9-k4` | **PASS** | `v3Turbo`+NPU: `liveMicActive=false`, 0 caracteres, status com o motivo (`3 falhas … FALHAS_CONSECUTIVAS`) e memória do turbo **3 → 3** |
| **K5** regressão rápida | `o1r4-r10-k5` | **PARCIAL** | G1 `tiny`/`base`/`small` **3/3** (oferta “Modelo ORT já instalado” + botão “Usar `<modelo>` instalado” + nada inicia); J1 `base` ORT **PASS** (3 recusas na finalização, 0 vazamento, B publicado); J3 `tiny` CPU **PASS** (`0`/295) e J3 `small` CPU **FAIL** (`1`/1 434) |

K5-J3 `small` foi reexecutado (`o1r4-r12-k5-j3`): **mesma** reescrita única (`1`/1 424), agora com
a amostra isolada — ` ao Pau` inserido dentro do prefixo comprometido (`committed_end=170`). Detalhe
e evidência na [DEF-WCPP-016](../defeitos/DEF-WCPP-016.md).

## 4. RED → GREEN e resumo da matriz final

### 4.1 RED → GREEN (host)

| Momento | Artefato | Resultado |
|---|---|---|
| RED do acumulador (12 testes novos, código atual) | [red/unit-red-acumulador.txt](../evidencias/O1-R4/red/unit-red-acumulador.txt) | **`12 tests, 7 failed`** — todas por asserção (`expected:<NPU (HTP FP16) · 2 trechos + CPU · 1 trecho> but was:<indisponível>`) |
| GREEN do acumulador | [gates/unit-o1r4-acumulador.txt](../evidencias/O1-R4/gates/unit-o1r4-acumulador.txt) | **`12 tests, 0 failed`** |
| RED de mutação da matriz (3 mutações) | [red/matriz-red-mutacao.txt](../evidencias/O1-R4/red/matriz-red-mutacao.txt) | **3/3** mutações reprovadas (`MUTACOES_RED_OK`) |
| Testes do gerador da matriz | [gates/gate7-o1-matriz-teste.txt](../evidencias/O1-R4/gates/gate7-o1-matriz-teste.txt) | **`Ran 13 tests … OK`** |
| Suíte completa | [gates/gate1-testDebugUnitTest.txt](../evidencias/O1-R4/gates/gate1-testDebugUnitTest.txt) | **1 907 testes, 0 falhas, 3 skipped** |

O teste permanente (`LiveRotasAcumuladorO1R4Test`) exercita o **caminho de verdade**
(`LiveRotasAcumulador` → `comporHardware` → `hardwareDoCartao`), não `comporHardware` com lista
pronta — exatamente a lacuna que deixou a regressão passar na O1-R3.

### 4.2 Matriz final

Arquivo: [matriz-aceite-O1-final.csv](../evidencias/O1-R4/matriz-aceite-O1-final.csv) — gerado por
[scripts/o1_matriz_aceite.py](../../../../../scripts/o1_matriz_aceite.py), **nenhuma linha escrita à
mão**; cada linha traz `origem_json` e `checks`.

| Ficha | PASS | FAIL | NAO_MEDIDO | Total |
|---|---|---|---|---|
| `DEF-ORT-001` | 3 | 0 | 3 | 6 |
| `DEF-ORT-003` | 3 | 0 | 3 | 6 |
| `DEF-ORT-006/009` | 9 | 0 | 0 | 9 |
| `DEF-ORT-008` | 1 | 0 | 3 | 4 |
| `DEF-WCPP-002` | 20 | 0 | 4 | 24 |
| `DEF-WCPP-007` | 1 | 0 | 0 | 1 |
| `DEF-WCPP-008` | 1 | 0 | 0 | 1 |
| `DEF-WCPP-009` | 2 | 0 | 0 | 2 |
| `DEF-WCPP-011` | 2 | **1** | 0 | 3 |
| `DEF-WCPP-015` | 5 | 0 | 0 | 5 |
| **Total** | **47** | **1** | **13** | **61** |

Regras aplicadas (implementadas e testadas): `PASS` só com evidência de aparelho da rodada mais
recente que cobriu a combinação **depois** da última mudança que afeta a ficha
(`MUDANCA` no script, com a justificativa por ficha); evidência anterior → `NAO_MEDIDO` **com
motivo**; combinação inexistente por desenho → `NAO_MEDIDO` (não é pendência); tentativa superada
por correção de código/instrumento fica fora (`SUPERADAS`, com motivo); e um contraexemplo no
**mesmo build** derruba a linha mesmo com reexecução limpa. O veredito sai da matriz por regra fixa.

## 5. Achados

**`DEF-WCPP-016` (nova, S2, ABERTA, determinística)** —
[ficha](../defeitos/DEF-WCPP-016.md). No vermelho `small` + CPU, o prefixo `[0, committed_end)` é
reescrito **uma vez por execução** (2/2): 1 reescrita em 1 434 e 1 em 1 424 comparações. A
combinação **não estava** no protocolo da O1 (o J3 da O1-R3 mediu `tiny` Vulkan e `base` CPU) e foi
incluída no K5 desta rodada justamente para a matriz não herdar o buraco. É o único `FAIL` da
matriz e o motivo do veredito `NAO_ACEITA`. Fichas seladas não foram editadas.

Sem outras fichas novas: `DEF-WCPP-001` (J4 da O1-R3) não foi tocada e continua O2, e nenhum
defeito novo apareceu em K1–K4.

## 6. Comandos e exit codes reais

Registro completo: [o1r4-ledger.jsonl](../evidencias/O1-R4/o1r4-ledger.jsonl) ·
[gates/exit-codes.txt](../evidencias/O1-R4/gates/exit-codes.txt) ·
[o1r4-checks.txt](../evidencias/O1-R4/o1r4-checks.txt).

```
GATE=unit         EXIT=0  MIN=9   :app:testDebugUnitTest             (1 907 / 0 falhas / 3 skipped)
GATE=lint         EXIT=0  MIN=3   :app:lintDebug -Dorg.gradle.jvmargs=-Xmx3g -XX:MaxMetaspaceSize=768m
GATE=assemble     EXIT=0  MIN=0   :app:assembleDebug
GATE=assemble_lab EXIT=0  MIN=0   -PwhisperLab=true :app:assembleDebug
GATE=harness      EXIT=0  MIN=1   pwsh -NoProfile -File scripts\tests\validate-agent-harness.tests.ps1 -Quiet
GATE=module_map   EXIT=0  MIN=0   pwsh -NoProfile -File scripts\check-module-map.ps1 -Quiet
GATE=matriz_py    EXIT=0  MIN=0   python scripts\o1_matriz_aceite_test.py   (Ran 13 tests … OK)
```

Aparelho (uma invocação por célula, `am instrument -w -r -e class …#k -e o1r4_run_id <run>`):

```
o1r4-r1-k1-base  EXIT=0  RED     (cartão indisponível; 9 trechos htp)      → K1 vermelho
o1r4-r3-k1       EXIT=0  OK (1 test)   3 modelos                           → K1
o1r4-r4-k2       EXIT=0  OK (1 test)   6 combinações arquivo/branco        → K2
o1r4-r5-k3       EXIT=0  FAIL          instrumento (botão CAIXA ALTA)      → tentativa superada
o1r4-r8-k3       EXIT=0  OK (1 test)   3 modelos                           → K3
o1r4-r9-k4       EXIT=0  OK (1 test)   v3Turbo + NPU                       → K4
o1r4-r10-k5      EXIT=0  FAIL          J3 small (1/1434)                   → K5 + DEF-WCPP-016
o1r4-r12-k5-j3   EXIT=0  FAIL          reexecução do J3 small (1/1424)     → confirmação
```

## 7. Desvios do prompt e por quê

1. **`testDebugUnitTest` do pré-voo não fechou contagem limpa.** A primeira execução falhou na
   compilação porque um arquivo **WIP alheio** (`VideoConversionEngine.kt`, não rastreado, escrito
   às 15:10–15:11) referenciava `VideoConversion.arguments` ainda inexistente; a segunda rodada
   colidiu com um build meu concorrente (`NoSuchFileException … in-progress-results-generic.bin`,
   EXIT=1) e foi invalidada. A contagem foi fechada de forma aritmética na suíte final: **1 907 − 12
   novos = 1 895** pré-existentes, e **1 895 − 1 891 esperados = 4** vindos do WIP de vídeo
   (`VideoConversionTest` 3 + `VideoConversionLayoutTest` 1). Zero falhas nas duas leituras.
2. **Instrumento do diálogo.** A primeira tentativa do K3 reprovou `oferece_cpu` porque os botões de
   `AlertDialog` saem em **CAIXA ALTA** (“USAR CPU”) e o `UiSelector().text(...)` era sensível a
   caixa. O instrumento passou a casar por regex `(?i)` e a célula foi reexecutada; a tentativa
   antiga ficou registrada como superada (`SUPERADAS`), não como contraexemplo do produto.
3. **`o1r4_step` é prefixo nos dois sentidos.** A primeira “confirmação” do J3 `small` rodou vazia
   (`k5-j3-small` não casa com `codigo.startsWith(filtro)`), foi **descartada** e a reexecução usou
   `k5-j3`.
4. **K5-J3 foi de `tiny` (prompt) para `tiny` + `small`.** A extensão é o que expôs a
   `DEF-WCPP-016`; sem ela a matriz herdaria o buraco da O1-R3.
5. **Elenco da matriz declarado por protocolo** (`ELENCO` no script): `DEF-WCPP-011` cobre
   `tiny`/`base`/`small` (o `v3Turbo` ao vivo em CPU nunca fez parte do protocolo da ficha);
   `DEF-WCPP-015` cobre as combinações de J1/J2/K5; `branco`+cpp é marcado inexistente por desenho
   porque a gravação transcreve o WAV pelo **mesmo** caminho de lote de `arquivo`+cpp
   (`stopWhiteRecording` → `transcribeSelectedMedia`).
6. **`whisper_ort_htp.xml`**: o contador do `small` foi de 1 para 0 por **sucesso** na HTP (K1/K2),
   comportamento de produto; o do turbo ficou em 3 como exigido. Não houve escrita externa de prefs.
7. **`DEF-ORT-009` não está registrada na ficha 006.** As fichas seladas não foram editadas: o
   diagnóstico oficial é o da revisão O1-R3 §2 mais o deste relatório (§3.1).

## 8. Confirmações

- **Anti-wipe:** nenhum `uninstall`, nenhum `pm clear`, nenhum `connectedAndroidTest`; instalação só
  com `adb install -r` no `whisperlab` e no `.test`. Nenhuma ação no `br.gov.sp.pcsp.launcher`
  (`versionName=1.519` e `lastUpdateTime=2026-11-24 14:00:35` inalterados). CPH2747 não foi tocado.
- **Estado do lab:** `active=773ded06d55ed782` no pré-voo e no fim; `whisper.xml` idêntico; pacotes
  NPU de `tiny`/`base`/`small` intactos. Ressalva única documentada no §2 (contador do `small`).
- **Zero publicação:** nenhum APK de produção, nenhuma assinatura, nenhum upload, nenhum R2.
- **WIP alheio preservado:** o patch próprio foi calculado **contra as cópias congeladas** em
  `baseline/` (nunca contra o HEAD), não houve `git add`, `stash`, `reset`, formatação ou
  reorganização de código de terceiros. `git-status-antes.txt` e `git-status-depois.txt` registram a
  árvore inteira nas duas pontas.
- **Sem commit:** a árvore continua suja, como recebida; a integração é decisão do Gustavo.

## 9. Pendências para a O2 e decisões do Gustavo

**Pendências da O1 (uma):** `DEF-WCPP-016` — reescrita do prefixo `COMMITTED` no vermelho `small` +
CPU, determinística (1 evento por execução). Não é regressão desta rodada e não estava coberta por
nenhuma célula anterior. Enquanto ela estiver aberta o veredito não pode ser `ACEITA_NO_LAB`.

**Para a O2 (herdado, sem mudança nesta rodada):** `DEF-WCPP-001` (J4 da O1-R3: “parcial — pipeline
recusou leitura” com cartão “Concluído”), memória de falhas da HTP, VAD, qualidade e defaults.

**Decisões do Gustavo (carregadas da revisão O1-R3 §4):**
1. **Copiar durante o ao vivo** — o B1 recusa as quatro ações durante qualquer job; a alternativa é
   um “Copiar parcial” explícito, identificado como do job atual.
2. **`saida.json` em produção** — ficou só no lab.
3. **Exportar** — o botão aparece quando existe sessão exportável.
4. **Integração/commit e APK de produção** — só depois do aceite da O1, que nesta rodada é
   `NAO_ACEITA`.

## 10. Arquivos produzidos e manifesto

Evidência completa em [evidencias/O1-R4](../evidencias/O1-R4) (índice em
[INDEX.md](../evidencias/O1-R4/INDEX.md)):

- `00-prevoo/` (props, SHA do APK, `active`, prefs, NPU, térmica, armazenamento, `sha-baseline.txt`),
  `00-prevoo-aparelho-final.txt`;
- `baseline/` (5 arquivos com o SHA do pré-voo) e `patch-proprio.diff` (**10 arquivos**: 5 alterados
  + 5 novos, calculado contra o baseline);
- `red/` (RED host com 7 falhas por asserção, RED de aparelho com o log de diagnóstico do B1 e o RED
  de mutação da matriz);
- `gates/` (7 gates com stdout e exit code);
- `aparelho/K1..K5/` (+ `aparelho/red/` e `aparelho/K5/confirmacao/`);
- `matriz-aceite-O1-final.csv`, `matriz-resumo-final.txt`;
- `git-status-antes.txt`, `git-status-depois.txt`;
- `o1r4-ledger.jsonl`, `o1r4-checks.txt`, `INDEX.md`;
- código: `app/src/main/java/br/gov/sp/pcsp/launcher/LiveRotasAcumulador.kt`,
  `WhisperResumo.kt`, `WhisperActivity.kt`, os dois `WhisperLabSeams.kt`,
  `app/src/test/java/.../LiveRotasAcumuladorO1R4Test.kt`,
  `app/src/androidTest/java/.../O1R4DeviceTest.kt`, `scripts/o1_matriz_aceite.py`,
  `scripts/o1_matriz_aceite_test.py`, `MODULE-MAP.md`, e a ficha
  [DEF-WCPP-016](../defeitos/DEF-WCPP-016.md).

**Selo:** [MANIFESTO-O1-R4.sha256](../manifestos/MANIFESTO-O1-R4.sha256) é a **última gravação** da
rodada (SHA-256 por arquivo, manifesto fora da própria lista). A verificação correspondente lê o
manifesto linha a linha e reconfere os hashes no disco, imprimindo `OK n/n`.
