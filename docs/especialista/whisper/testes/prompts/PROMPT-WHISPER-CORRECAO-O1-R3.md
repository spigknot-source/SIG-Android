# PROMPT — O1-R3 · Janela de saída antiga, `COMMITTED` intocável e aceite da Onda O1

Você é o **executor** da campanha de correção do Whisper no SIG Android. Esta é a **última rodada da Onda O1**: ela fecha as fichas que restam e entrega o aceite da onda inteira. Leia antes:

- [PLANO-CORRECAO-O1](../planos/PLANO-CORRECAO-O1.md) — as regras do §4 valem integralmente;
- as revisões [O1-R1](../revisoes/REVISAO-WHISPER-CORRECAO-O1-R1.md) e [O1-R2](../revisoes/REVISAO-WHISPER-CORRECAO-O1-R2.md) — a **§2 da O1-R2 é o diagnóstico vigente do `DEF-WCPP-015`** e substitui o da ficha;
- as fichas [DEF-WCPP-015](../defeitos/DEF-WCPP-015.md), [DEF-WCPP-011](../defeitos/DEF-WCPP-011.md) e [DEF-WCPP-002](../defeitos/DEF-WCPP-002.md);
- a [adenda R2](../relatorios/ADENDA-PLANO-CORRECAO-T10-R2.md).

O usuário não toca no aparelho.

## 0. Limites

- **Escopo:** as partes **B1 a B5** desta rodada (`DEF-WCPP-015`, `DEF-WCPP-011`, os resíduos da O1-R1, o `saida.jsonl` restrito ao lab e a captura real do `Intent`) e a regressão e aceite da §C. Nada de O2/O3. Não zerar a memória de falhas da HTP, não mexer em VAD/qualidade/silêncio/defaults, não mexer em `DEF-WCPP-010`.
- **Baseline antes da primeira edição** (ressalva 1 da O1-R2):
  - copiar cada arquivo a tocar para `evidencias/O1-R3/baseline/` e registrar o SHA-256 em `00-prevoo/sha-baseline.txt` **antes** de qualquer edição;
  - o checks tem de provar que `SHA(baseline) == SHA(arquivo no pré-voo)`;
  - o patch próprio inclui os arquivos modificados **e** os novos.
- Sem stage, commit, stash, push ou publicação. Não reverter nem reformatar código alheio.
- **Aparelho:**
  - usar só `adb -s 100.114.88.45:5555`, só `whisperlab`/`.test` e `adb install -r`;
  - proibido `uninstall`, `pm clear`, `connected*AndroidTest` e qualquer ação no `br.gov.sp.pcsp.launcher`; CPH2747 proibido;
  - restaurar `active` **pelo fluxo suportado** (`WhisperOrtPackageInstaller.ativar` / fluxo de arquivo), não escrevendo o marcador;
  - runner novo em arquivo novo `O1R3*Test.kt`.
- **TDD:** RED por **asserção** contra o código atual, com seam extraído e caracterizado antes, quando for preciso.
- **Selo:** o manifesto é a última gravação. Nada selado muda depois dele.

## A. Pré-voo

1. Rodar `git-status-antes.txt`, o `sha-baseline.txt` com as cópias e o `testDebugUnitTest` antes de editar (esperado: 1865 testes, 0 falhas).
2. No PJA110, somente leitura: SHA do `whisperlab` (esperado `8f82c526…`), `active`, `whisper.xml`, `whisper_ort_htp.xml` (falhas 3/1, inalterado), térmica e armazenamento. Arquivar em `evidencias/O1-R3/00-prevoo/`.

## B. Correções (nesta ordem), cada uma em TDD

### B1. `DEF-WCPP-015` — nenhuma ação entrega o texto do job anterior (S2, prioridade 1)

- **Causa provada (revisão O1-R2 §2):**
  - O `WhisperSaidaSessao` não tem estado de "job em andamento". Quando o job B começa, a sessão de A continua sendo a "atual" até a publicação de B.
  - Como Copiar, Compartilhar e Exportar usam o texto **da sessão**, durante essa janela eles entregam A, enquanto a tela já mostra B.
  - Medido no H7 `h7-r6`: Copiar às 09:43:06.9 com o texto de A; a sessão de B só foi publicada às 09:43:07.4.
- **Contrato GREEN:**
  - **No início de qualquer job** (arquivo, branco, vermelho; ORT e `Whisper.cpp`), a sessão anterior deixa de ser a sessão de saída das ações.
  - Até o job atual publicar a sessão dele, Copiar, Compartilhar, Exportar e Salvar ficam **desabilitados ou recusam com motivo**: "Transcrição em andamento — aguarde a conclusão."
  - Depois da publicação, entregam só o job atual.
  - Se o job atual falhar ou for cancelado, as ações continuam recusando com o motivo do terminal. A sessão anterior **não volta** como sessão atual; os arquivos dela continuam intactos no disco.
- **Testes:**
  - RED por asserção no seam: depois de `iniciarJob` sem `abrir`, `decidir(COPIAR)` hoje devolve `Permitir(texto de A)`.
  - Negativo: depois de `abrir(B)`, permite B.
  - Fronteiras: falha e cancelamento do job atual; e a sequência Limpar → job novo.

### B2. `DEF-WCPP-011` — reparo nunca reescreve `COMMITTED` (S2)

- **Observável:**
  - T04: 47 de 95 repetições com reescrita de `COMMITTED` no dreno final + reparo (T03 S10 teve 0/937);
  - T10-R2: `v-tiny-vk-c5` com `committed_reescritas=3`.
- **Ponto de partida:** `LiveTextCommitter.kt` (o reparo da região retida e o dreno final). Leia os testes existentes `LiveTextCommitterTest`, `LiveTextCommitterTecnicaAd27Test` e `LiveTextCommitterConcurrencyTest` antes de mexer.
- **Contrato GREEN:**
  - Um reparo que alcance texto já `COMMITTED` é rejeitado ou recortado para a região aberta.
  - A cadeia `COMMITTED` só cresce por sufixo durante o job.
  - O dreno final não altera prefixo confirmado.
  - Edição em região aberta continua sendo aplicada.
- **Testes:**
  - RED por asserção que reproduz a reescrita com uma sequência de janelas sintética (sem áudio real);
  - fronteira: reparo exatamente na borda `COMMITTED`/aberto;
  - regressão: as suítes atuais do committer continuam verdes.

### B3. Resíduos da O1-R1 (UI, S3)

- **`ortHardware()`** (`WhisperActivity.kt:~1740-1749`): com `HYBRID` salvo e modelo menor, o rótulo e o menu da tela mostram o estado real, "NPU→CPU (indisponível para `<modelo>`)", e **não** `CPU`. O seam `WhisperHybridDecision` é a única fonte.
- **Composição de hardware no cartão:**
  - ordem pela rota dominante, com contagem de trechos, por exemplo `NPU (HTP FP16) · 32 trechos + CPU · 1 trecho`;
  - atualizar os testes de `WhisperResumo` (composição);
  - os rótulos WCPP, incluindo `GPU (QNN enc) + CPU (dec)`, continuam iguais.

### B4. `saida.jsonl` só no lab (ressalva 3 da O1-R2)

- **`saida.jsonl`** (recibo de ações): gravado somente quando `WhisperLabSeams.isLab`. No build de produção, nenhuma linha. O teste prova os dois sabores pelo seam.
- **`saida.json`:**
  - se a restauração do recreate (`DEF-WCPP-008`) depender dele, ele fica e a dependência é documentada no relatório;
  - se não depender, passa a ser só do lab.
  - O relatório declara qual dos dois casos vale e por quê.
- **Formato do `job_id`:** o mesmo para arquivo e ao vivo (sem o prefixo `ort-route-` misturado com inteiro), com teste.
- Nenhuma mudança de default, versão ou caminho de saída.

### B5. Captura real do Compartilhar (ressalva 2 da O1-R2)

- No runner novo, usar `Instrumentation.ActivityMonitor` com `onStartActivity(Intent)` (API 24+) para **ler o `Intent` real** (`ACTION_SEND`/`ACTION_CHOOSER`, `EXTRA_TEXT`/`EXTRA_STREAM`) e bloquear o envio.
- O payload capturado é comparado com a tela e com o arquivo. O recibo do produto deixa de ser prova principal.

## C. Prova no aparelho e aceite da O1

Use fixtures distintas `F-PAR-A`↔`F-PAR-B`, `run_id` novo por tentativa, e a classificação por haste. **Nunca** meça a tela no instante do stop sem esperar o render estabilizar. **Exceção deliberada:** a célula J1 mede justamente durante a janela.

| Célula | O que prova | Exige |
|---|---|---|
| J1 | `DEF-WCPP-015` | Pressionar Copiar, Compartilhar e Exportar **durante a finalização** de B (depois do stop e antes da publicação), com `small` **CPU** no vermelho e no `Whisper.cpp` (janela longa) e também no ORT. Esperado: recusa com motivo, nunca o texto de A. Depois da publicação: só B. |
| J2 | `DEF-WCPP-015` | A mesma sequência no branco e no arquivo (`base`). |
| J3 | `DEF-WCPP-011` | Vermelho `tiny` **Vulkan** C5 (o caso do `v-tiny-vk-c5`) e vermelho `base` CPU C5. Esperado: `committed_reescritas=0` no JSONL, com a série de spans arquivada. |
| J4 | Resíduos da O1-R1 | `HYBRID` + `tiny`: o rótulo da tela mostra o estado inválido. Vermelho `base` NPU: o cartão traz a composição ordenada e com contagem. |
| J5 | B4 | No lab, o `saida.jsonl` existe. Na produção, prova por teste unitário do seam; **não instalar o launcher**. |
| **J6 — aceite da O1** | Regressão das **10 fichas** (as 9 da O1 + `DEF-WCPP-015`) | `tiny`, `base`, `small` e `v3Turbo` × arquivo/branco/vermelho, cada uma com A → B e as 6 famílias de oráculo. O Compartilhar vale pelo `Intent` capturado. **Duas cobranças a mais:** as células G1/G3/G4 da O1-R1 e H4/H5/H6 da O1-R2 voltam verdes; e uma combinação por modelo roda no `Whisper.cpp` e no ORT. Para o `v3Turbo`, o vermelho em CPU vale com uma célula C4 curta, registrando `stop_finalize_ms`. A NPU do turbo continua recusada pela memória de falhas: o **esperado é a recusa com motivo visível**, não a transcrição. |

Para cada célula arquivar:
- o JSONL da sessão puxado do aparelho;
- o `uiautomator dump` final e, na J1, um dump também **durante** a janela;
- os bytes do arquivo de saída e o SHA;
- o `Intent` capturado;
- o logcat filtrado.

No fim, restaurar `active` e as prefs pelo fluxo suportado e provar. O `whisper_ort_htp.xml` não muda.

## D. Gates e entregáveis

- **6 gates** na árvore final, com stdout e exit code do processo: `:app:testDebugUnitTest`, `:app:lintDebug` (heap 3g/768m), `:app:assembleDebug`, `-PwhisperLab=true :app:assembleDebug`, e por `pwsh -NoProfile -File` o `scripts\tests\validate-agent-harness.tests.ps1 -Quiet` e o `scripts\check-module-map.ps1 -Quiet`.
- `MODULE-MAP.md` atualizado.
- Em `evidencias/O1-R3/`:
  - `00-prevoo/`, com `sha-baseline.txt`;
  - `baseline/`;
  - `patch-proprio.diff` (modificados e novos);
  - `red/`;
  - `gates/`;
  - `aparelho/J1..J6/`;
  - `git-status-antes.txt` e `git-status-depois.txt`;
  - `o1r3-ledger.jsonl`;
  - `o1r3-checks.txt`, sem `check(..., True, ...)`;
  - `INDEX.md`;
  - `matriz-aceite-O1.csv`: uma linha por ficha × modelo × rota × motor, com `PASS`/`FAIL`/`NAO_MEDIDO` e motivo.
- `relatorios/RELATORIO-WHISPER-CORRECAO-O1-R3.md` com os **10 itens do §8** em `## 1.` a `## 10.`:
  1. Resumo executivo, veredito por ficha e **veredito da Onda O1** (`ACEITA_NO_LAB` / `ACEITA_COM_PENDENCIAS` / `NAO_ACEITA`).
  2. Estado inicial e final do aparelho e do lab.
  3. O que foi executado, ficha a ficha e célula a célula (J1–J6).
  4. Tabela RED → GREEN por ficha e a matriz de aceite (resumo, com link para o CSV).
  5. Achados: efeitos colaterais e defeito novo (ficha nova, com severidade; não editar fichas seladas).
  6. Comandos e exit codes reais.
  7. Desvios do prompt e por quê.
  8. Confirmações: anti-wipe, launcher intacto, zero publicação, WIP alheio preservado (baseline com SHA de pré-voo), sem commit.
  9. Pendências para a O2 e lista do que ainda depende de decisão do Gustavo: `saida.json` em produção, UI do Exportar, integração/commit e APK de produção.
  10. Arquivos produzidos e `manifestos/MANIFESTO-O1-R3.sha256`, como última gravação, validado 100 %.

**Pare ao entregar a O1-R3** e aguarde a revisão. Não abrir a O2, não mudar defaults, não instalar nada no launcher e não publicar.
