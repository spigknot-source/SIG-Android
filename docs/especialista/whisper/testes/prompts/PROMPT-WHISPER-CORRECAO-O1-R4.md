# PROMPT — O1-R4 · Fechamento da Onda O1: cartão de hardware na NPU, matriz gerada da evidência e veredito único

Você é o **executor** da campanha de correção do Whisper no SIG Android. Esta rodada é **curta**: corrige a regressão do cartão, cobre a NPU do Onnx RT que a regressão anterior pulou e fecha a Onda O1 com uma matriz **gerada por script**.

Leia antes:

- [PLANO-CORRECAO-O1](../planos/PLANO-CORRECAO-O1.md) — as regras do §4 valem integralmente;
- as revisões [O1-R1](../revisoes/REVISAO-WHISPER-CORRECAO-O1-R1.md), [O1-R2](../revisoes/REVISAO-WHISPER-CORRECAO-O1-R2.md) e [O1-R3](../revisoes/REVISAO-WHISPER-CORRECAO-O1-R3.md). **As §2 e §3 da O1-R3 são vinculantes**, e o diagnóstico da [DEF-ORT-009](../defeitos/DEF-ORT-009.md) vale como está na §2 da revisão, não como está na ficha.

O usuário não toca no aparelho.

## 0. Limites

- **Escopo:**
  - `DEF-ORT-009`, a regressão de `DEF-ORT-006`;
  - a contagem de trechos no cartão;
  - a regressão da NPU do ORT;
  - a matriz de aceite gerada da evidência;
  - o veredito da O1.
- Nada de O2 nem O3. Não mexer em `DEF-WCPP-001` (reapareceu na J4, fica na O2), na memória de falhas da HTP, em VAD, qualidade, defaults ou nas decisões de produto da revisão O1-R3 §4.
- **Baseline com SHA de pré-voo antes da primeira edição** (como na O1-R3: `00-prevoo/sha-baseline.txt` + check). O patch próprio inclui os arquivos modificados e os novos. Sem stage, commit, stash, push ou publicação. Não reverter nem reformatar código alheio.
- **Aparelho:**
  - só `adb -s 100.114.88.45:5555`, só `whisperlab`/`.test`, só `adb install -r`;
  - proibido `uninstall`, `pm clear`, `connected*AndroidTest` e qualquer ação no `br.gov.sp.pcsp.launcher`; CPH2747 proibido;
  - `active` e prefs restaurados pelo fluxo suportado, **inclusive as prefs**. Se o runner não conseguir pelo fluxo, registrar por quê.
  - Runner novo `O1R4DeviceTest.kt`.
- **TDD:** RED por asserção contra o código atual.
- **Selo:** o manifesto é a última gravação.

## A. Pré-voo

1. `git-status-antes.txt`, baseline + `sha-baseline.txt`, `testDebugUnitTest` antes de editar (esperado: 1891 testes, 0 falhas).
2. No PJA110, somente leitura: SHA do `whisperlab` (esperado `f37218af…`), `active`, `whisper.xml`, `whisper_ort_htp.xml` (3/1, inalterado), estado de prontidão dos pacotes NPU de `tiny`, `base` e `small` (`WhisperNpuFloatPacotes` / W8A16), térmica e armazenamento.

## B. `DEF-ORT-009` — cartão do ao vivo ORT volta a mostrar o hardware efetivo, com contagem real

1. **Reproduzir antes de mexer (RED no aparelho, APK atual).** No vermelho, `base` com NPU, fala de 12 s (igual à J4-b), adicionar instrumentação de diagnóstico **só no lab** (`WhisperLabSeams`), com log por evento:
   - cada chamada de `onRotaEfetiva` (`rota`, `gen`, identidade da Activity);
   - o conteúdo de `liveRotasEfetivas` e o valor de `liveModeloOrtId` no instante em que o cartão é composto (`hardwareEfetivoLiveParaCartao`, todas as 6 chamadas).

   **Prove a causa com esse log** antes de corrigir. Hipóteses a separar, sem presumir nenhuma:
   - o cartão é composto antes de o primeiro trecho registrar a rota;
   - o conjunto é limpo ou trocado entre o último trecho e a composição;
   - a composição usa um caminho de stop que não passa por `liveModeloOrtId`;
   - a Activity/instância é outra.

   Compare com a G5 da O1-R1, onde essa mesma rota funcionava.
2. **Correção mínima** da causa provada.
3. **Contagem real.** Trocar o acúmulo `Set` (`WhisperActivity.kt:256`) por um acumulador **ordenado com contagem** (multiconjunto), num seam puro (por exemplo `LiveRotasAcumulador`). A Activity só chama `registrar(rota)` e `rotas()`.
   - **RED por asserção:** registrar `htp, htp, cpu` no acumulador atual (o `Set`) e compor devolve `· 1 trecho` para cada rota.
   - **GREEN:** `NPU (HTP FP16) · 2 trechos + CPU · 1 trecho`.
   - **Negativos:** sem registro = `indisponível`; rótulos WCPP iguais.
4. **Vacina permanente:** um teste que exercite o **caminho de acumulação de verdade** (acumulador + composição), não só `comporHardware` com lista pronta.

## C. Prova no aparelho

`run_id` novo por tentativa; sempre puxar o JSONL da sessão, o dump final e o logcat filtrado (incluindo a instrumentação do B1 e `ort-rota efetiva=`).

| Célula | O que prova | Exige |
|---|---|---|
| K1 | `DEF-ORT-009` | Vermelho, ORT, NPU, para `tiny`, `base` e `small`. O cartão é igual à contagem de `ort-rota efetiva=` no logcat do job (por exemplo `NPU (HTP FP16) · N trechos [+ CPU · M]`). Para `small`, o rótulo é `NPU (HTP W8A16)`. |
| K2 | Branco e arquivo com NPU | `tiny`, `base` e `small` com NPU. O cartão mostra o hardware efetivo do recibo e o texto é coerente (as 6 famílias, A→B). |
| K3 | `DEF-ORT-003` com NPU real | `HYBRID` + `tiny`/`base`/`small` com pacote NPU pronto. A recusa oferece CPU **e** NPU. Escolher NPU executa em NPU, com cartão e recibo concordando. |
| K4 | `DEF-ORT-008`/`007` | Vermelho `v3Turbo` NPU. Continua recusado com o motivo visível (memória de falhas = 3). Não zerar. |
| K5 | Regressão rápida | Uma execução de cada: G1 (oferta de ativar), J1 reduzido (Copiar recusado durante a finalização de `base` CPU, depois só B) e J3 reduzido (`committed_reescritas = 0`, `tiny` CPU). |

## D. Matriz de aceite gerada da evidência e veredito único

1. Criar `scripts/o1_matriz_aceite.py` (com teste host `o1_matriz_aceite_test.py`). Ele:
   - lê os JSONs de célula de `evidencias/O1-R1`, `O1-R2`, `O1-R3` e `O1-R4`;
   - gera `evidencias/O1-R4/matriz-aceite-O1-final.csv`, com uma linha por ficha (as 10 da O1: `ORT-001`, `003`, `006`/`009`, `008`, `WCPP-002`, `007`, `008`, `009`, `011` e `015`) × modelo × rota × motor × hardware;
   - preenche cada linha com `PASS`/`FAIL`/`NAO_MEDIDO` e com o **caminho do JSON de origem** e o check usado. Nenhuma linha escrita à mão.
   - Uma linha é `PASS` só com evidência de aparelho da rodada mais recente que cobriu aquela combinação **depois** da última mudança de código que a afeta. Se a evidência for anterior a essa mudança, a linha é `NAO_MEDIDO` com motivo.
   - Testes do script, com RED por mutação: linha sem origem → falha; JSON com check reprovado → `FAIL`; combinação sem evidência → `NAO_MEDIDO`.
2. **O veredito da O1 sai da matriz por regra fixa:**
   - `ACEITA_NO_LAB` se não houver nenhum `FAIL` e todo `NAO_MEDIDO` for de combinação **inexistente por desenho** (por exemplo, NPU→CPU em modelo menor), com motivo;
   - senão, `ACEITA_COM_PENDENCIAS` com a lista;
   - ou `NAO_ACEITA` se sobrar algum `FAIL`.
3. **Consistência do relatório**, verificada por check: o veredito do cabeçalho, a tabela por ficha e o §9 têm de bater com a matriz. Proibido cabeçalho dizer "pendente" e outra seção dizer "fechado".

## E. Gates e entregáveis

- **6 gates** na árvore final, com stdout e exit code do processo: `:app:testDebugUnitTest`, `:app:lintDebug` (heap 3g/768m), `:app:assembleDebug`, `-PwhisperLab=true :app:assembleDebug`, e, via `pwsh -NoProfile -File`, o `validate-agent-harness.tests.ps1 -Quiet` e o `check-module-map.ps1 -Quiet`. Rodar também `python scripts/o1_matriz_aceite_test.py`.
- `MODULE-MAP.md` atualizado para o seam novo.
- `evidencias/O1-R4/`:
  - `00-prevoo/`, `baseline/`, `patch-proprio.diff`;
  - `red/`, com o RED do acumulador e o log de diagnóstico do B1 antes da correção;
  - `gates/`;
  - `aparelho/K1..K5/`;
  - `matriz-aceite-O1-final.csv`;
  - `git-status-antes.txt` e `git-status-depois.txt`;
  - `o1r4-ledger.jsonl`, `o1r4-checks.txt` (sem `check(..., True, ...)`) e `INDEX.md`.
- `relatorios/RELATORIO-WHISPER-CORRECAO-O1-R4.md` com os **10 itens do §8** em `## 1.` a `## 10.`:
  1. Resumo executivo, **veredito final da Onda O1** (da matriz) e veredito por ficha.
  2. Estado inicial e final do aparelho e do lab.
  3. O que foi executado, célula por célula (K1–K5), com a causa provada do `DEF-ORT-009`.
  4. RED → GREEN e o resumo da matriz final, com link para o CSV.
  5. Achados (ficha nova com severidade, quando houver; fichas seladas não são editadas).
  6. Comandos e exit codes reais.
  7. Desvios do prompt e por quê.
  8. Confirmações: anti-wipe, launcher intacto, zero publicação, WIP alheio preservado, sem commit.
  9. Pendências para a O2 e as decisões do Gustavo (O1-R3 §4) — **sem itens da O1 em aberto**, a não ser que o veredito seja `ACEITA_COM_PENDENCIAS`, e então listados um a um.
  10. Arquivos produzidos e `manifestos/MANIFESTO-O1-R4.sha256` (última gravação, validado 100 %).

**Pare ao entregar a O1-R4** e aguarde a revisão. Não abrir a O2, não mudar defaults, não instalar nada no launcher e não publicar.
