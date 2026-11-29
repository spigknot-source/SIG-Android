# PROMPT — O1-R5 · `DEF-WCPP-016` e as 10 pendências medíveis da matriz: fechamento da Onda O1

Você é o **executor** da campanha de correção do Whisper no SIG Android. A rodada é **focada**: corrigir o `DEF-WCPP-016`, medir as 10 linhas da matriz que foram marcadas como "inexistentes por desenho" sem prova e regenerar o veredito da O1.

Antes de começar, leia:

- [PLANO-CORRECAO-O1](../planos/PLANO-CORRECAO-O1.md) (as regras da §4 valem integralmente);
- a [revisão O1-R4](../revisoes/REVISAO-WHISPER-CORRECAO-O1-R4.md) — **as §2 e §3 são vinculantes**; o diagnóstico do `DEF-WCPP-016` que vale é o da §2, não o da ficha;
- as fichas [DEF-WCPP-016](../defeitos/DEF-WCPP-016.md) e [DEF-WCPP-011](../defeitos/DEF-WCPP-011.md).

O usuário não toca no aparelho.

## 0. Limites

- **Escopo:** o `DEF-WCPP-016`, as 10 linhas da revisão O1-R4 §3 e a regeneração da matriz e do veredito.
- **Fora de escopo:**
  - mudar o desfecho `ERROR`/"parcial" depois de um reparo falho — é o `DEF-WCPP-001`, da O2;
  - memória de falhas da HTP, VAD, qualidade e defaults;
  - as decisões de produto pendentes.
- **Baseline:** copiar os arquivos com SHA de pré-voo **antes da primeira edição** e registrar em `00-prevoo/sha-baseline.txt` + check. O patch próprio inclui os arquivos modificados e os novos.
- Sem stage, commit, stash, push ou publicação. Não reverter nem reformatar código alheio. A árvore tem WIP alheio de vídeo (`VideoConversion*`) — não tocar.
- **Aparelho:**
  - só `adb -s 100.114.88.45:5555`, só `whisperlab`/`.test`, só `adb install -r`;
  - proibido `uninstall`, `pm clear`, `connected*AndroidTest` e qualquer ação no `br.gov.sp.pcsp.launcher`; CPH2747 proibido;
  - `active` e prefs restaurados pelo fluxo suportado;
  - runner novo `O1R5DeviceTest.kt`.
- **TDD:** RED por asserção contra o código atual.
- **Selo:** o manifesto é a última gravação da rodada.

## A. Pré-voo

1. `git-status-antes.txt`, baseline + `sha-baseline.txt` e `testDebugUnitTest` antes de editar. Esperado: 1 907 testes e 0 falhas, salvo variação do WIP alheio de vídeo, que deve ser explicada.
2. No PJA110, somente leitura: SHA do `whisperlab` (esperado `91e63054…`), `active`, `whisper.xml`, `whisper_ort_htp.xml` (turbo 3, `small` 0), estado dos pacotes NPU, térmica e armazenamento.

## B. `DEF-WCPP-016` — o terminal depois de reparo falho não pode inserir texto no prefixo `COMMITTED`

1. **Provar a causa antes de corrigir (RED no aparelho, APK atual).**
   - Ligar a captura do committer só no lab (`CommitCapture` ou `WhisperLabSeams`). Ela deve registrar a `timeline` completa antes e depois de `finalize()`: para cada bloco, `regionId`, `windowIndex`, `regionStart`/`regionEnd`, o estado de cada palavra (`HELD`/`REVIEWABLE`/`COMMITTED`), `repairState` e a decisão `protegida`.
   - Reproduzir no vermelho, `small` CPU, `Whisper.cpp`, com a mesma fala da K5 (`F-PAR-A` em laço, 22 s). Esperado: reparo falho na região 4 e divergência na posição ~67.
   - Separar com a captura as duas hipóteses da revisão §2.2, sem presumir nenhuma:
     - **(a)** a proteção é decidida antes de `promoteReviewableLocked()`, e a região é drenada "no lugar" (`LiveTextCommitter.kt:469-499`);
     - **(b)** depois do reparo falho, a região retida fica numa posição da `timeline` que não corresponde ao tempo dela.
   - Se a causa for outra, prove-a.
2. **RED unitário por asserção** com uma sequência sintética de janelas que reproduza a causa provada (reparo falho na região retida e depois `finalize()`, sem áudio real). O teste tem de falhar contra o código atual porque o prefixo `[0, committed_end)` muda.
3. **Correção mínima** dentro do contrato da O1-R3 §5.6:
   - nada some (vale o `R8B-5`);
   - nada entra no meio do confirmado (vale o `DEF-WCPP-011`);
   - o texto pendente de uma região que não pode ser posta no lugar vai para o fim, ou fecha tipado (`REPAIR_COMMITTED_PROTECTED`).
4. **Regressão:** todas as suítes do committer continuam verdes (`LiveTextCommitterTest`, `…TecnicaAd27Test`, `…ConcurrencyTest`, `…O1R3Test` e as demais existentes).

## C. Prova no aparelho

`run_id` novo por tentativa. Para cada célula, puxar o JSONL da sessão, as amostras (texto + `committed_end` a cada 120 ms, fechando **depois** da publicação) e o logcat filtrado.

| Célula | O que prova | Exige |
|---|---|---|
| L1 | `DEF-WCPP-016` | Vermelho, `small` CPU, `Whisper.cpp`, a mesma sequência da K5, **2 execuções**. `committed_reescritas=0` e, se o reparo falhar de novo, a captura mostra onde o texto pendente foi posto. |
| L2 | `DEF-WCPP-011`, regressão do reparo | Vermelho `tiny` Vulkan e `base` CPU (as combinações da J3) e `small` ORT CPU, com `committed_reescritas=0`. |
| L3 | `DEF-WCPP-002` × branco × `Whisper.cpp` (4 linhas) | `tiny`, `base`, `small` e `v3Turbo` pelo branco, com `whisper_engine_cpp=true` e A → B. Exige as 6 famílias coerentes e o motor provado (sem `ort-route-*`). É o caminho `transcribeRecordedWav`. |
| L4 | `DEF-ORT-003` × escolher CPU (3 linhas) | `HYBRID` + `tiny`/`base`/`small` no vermelho. Clicar **Usar CPU**, executar em CPU com cartão e recibo concordando, e a preferência gravada só por esse toque. |
| L5 | `DEF-ORT-001` × CPU (3 linhas) | Vermelho com pacote **inativo** e hardware CPU para `tiny`/`base`/`small`. Exige a oferta de ativar e nada iniciar antes de ativar. |

## D. Matriz e veredito

1. Atualizar `scripts/o1_matriz_aceite.py`:
   - incluir as evidências da O1-R5;
   - marcar a mudança de código do `DEF-WCPP-011`/`016` (`MUDANCA`), para que linhas anteriores à correção não contem como `PASS`;
   - restringir "inexistente por desenho" a uma **lista fechada** no script, com motivo e referência de código. Hoje só a `DEF-ORT-008` × modelos menores × NPU cabe nessa lista.
2. Teste novo do script, com RED por mutação: um `NAO_MEDIDO` "por desenho" fora da lista fechada → falha.
3. Gerar `evidencias/O1-R5/matriz-aceite-O1-final.csv` e o veredito pela regra fixa da O1-R4 §D. O check confere que o cabeçalho, a tabela por ficha e o §9 do relatório batem com a matriz.

## E. Gates e entregáveis

- **6 gates** na árvore final, com stdout e exit code do processo: `:app:testDebugUnitTest`, `:app:lintDebug` (heap 3g/768m), `:app:assembleDebug`, `-PwhisperLab=true :app:assembleDebug`, e, via `pwsh -NoProfile -File`, o `validate-agent-harness.tests.ps1 -Quiet` e o `check-module-map.ps1 -Quiet`. Rodar também `python scripts/o1_matriz_aceite_test.py`.
- **`evidencias/O1-R5/`**:
  - `00-prevoo/`, `baseline/` e `patch-proprio.diff`;
  - `red/`, com a captura da causa antes da correção e o RED unitário;
  - `gates/`;
  - `aparelho/L1..L5/`;
  - `matriz-aceite-O1-final.csv`;
  - `git-status-antes.txt` e `git-status-depois.txt`;
  - `o1r5-ledger.jsonl`, `o1r5-checks.txt` (sem `check(..., True, ...)`) e `INDEX.md`.
- **`relatorios/RELATORIO-WHISPER-CORRECAO-O1-R5.md`**, com os **10 itens do §8** em `## 1.` a `## 10.`:
  1. Resumo executivo, **veredito final da Onda O1** (da matriz) e veredito por ficha.
  2. Estado inicial e final do aparelho e do lab.
  3. O que foi executado célula por célula (L1–L5), com a causa provada do `DEF-WCPP-016`.
  4. RED → GREEN e o resumo da matriz, com link para o CSV.
  5. Achados: ficha nova, com severidade, se houver. Fichas seladas não são editadas.
  6. Comandos e exit codes reais.
  7. Desvios do prompt e por quê.
  8. Confirmações: anti-wipe, launcher intacto, zero publicação, WIP alheio preservado, sem commit.
  9. Pendências para a O2 e decisões do Gustavo (O1-R3 §4).
  10. Arquivos produzidos e `manifestos/MANIFESTO-O1-R5.sha256` (última gravação, validado 100 %).

**Pare ao entregar a O1-R5** e aguarde a revisão. Não abra a O2, não mude defaults, não instale nada no launcher e não publique.
