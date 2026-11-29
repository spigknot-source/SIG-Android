# PROMPT — O1-R2 · O texto da tela é o da transcrição atual em todas as saídas

Você é o **executor** da campanha de correção do Whisper no SIG Android. Esta rodada ataca o relato original do usuário: **o texto mostrado e o que vai para arquivo, Copiar, Compartilhar e Exportar têm de ser da transcrição que acabou de ser feita**. Leia antes: [PLANO-CORRECAO-O1](../planos/PLANO-CORRECAO-O1.md) (regras §4 valem integralmente), [revisão O1-R1](../revisoes/REVISAO-WHISPER-CORRECAO-O1-R1.md), [DEF-WCPP-002](../defeitos/DEF-WCPP-002.md) (§8), [DEF-WCPP-007](../defeitos/DEF-WCPP-007.md), [DEF-WCPP-008](../defeitos/DEF-WCPP-008.md), [DEF-WCPP-009](../defeitos/DEF-WCPP-009.md), as fichas O1 da [adenda R2](../relatorios/ADENDA-PLANO-CORRECAO-T10-R2.md) e a [revisão T10-B](../revisoes/REVISAO-WHISPER-TESTES-T10-B.md) §2. O usuário não toca no aparelho.

## 0. Limites

- Só estas 4 fichas + o conserto do instrumento S02. Nada de `DEF-WCPP-011`/O1-R3, O2 ou O3. Não mexer de novo nas correções da O1-R1, exceto se um teste provar regressão (registrar).
- Árvore de partida = árvore final da O1-R1 (com o WIP alheio). Baseline: copiar **cada** arquivo a tocar para `evidencias/O1-R2/baseline/` com SHA-256 e capturar `git-status-antes.txt`. O patch próprio tem de incluir **também os arquivos novos**. Sem stage, commit, stash, push ou publicação; não reverter nem reformatar código alheio.
- Aparelho: só `adb -s 100.114.88.45:5555`, só `whisperlab`/`.test`, `adb install -r`. Proibido `uninstall`, `pm clear`, `connected*AndroidTest` e qualquer ação no `br.gov.sp.pcsp.launcher`. CPH2747 proibido. Runner novo em arquivo novo `O1R2*Test.kt`; runners históricos intactos.
- **RED comportamental obrigatório:** o teste unitário RED tem de falhar **por asserção** contra o código atual, não por `Unresolved reference`. Se a regra ainda não tiver seam, extraia primeiro o seam **sem mudar comportamento**, prove-o com um teste de caracterização verde e só então escreva o RED do comportamento desejado.
- **Selo:** o manifesto é a última gravação da rodada. Nenhum arquivo selado é editado depois do re-hash, nem o checks nem o ledger.

## A. Pré-voo

1. `git-status-antes.txt`, baseline e `testDebugUnitTest` antes da edição (esperado 1848/0).
2. No PJA110, somente leitura: SHA do `whisperlab` (esperado o APK final da O1-R1, `D1089E77…`), `active`, `whisper.xml`, `whisper_ort_htp.xml` (inalterado, falhas 3/1), térmica e armazenamento → `evidencias/O1-R2/00-prevoo/`.

## B. Instrumento primeiro: o S02 tem de trocar de motor de verdade

- **Causa provada:** `T09bOrtFluxosTest.kt:850-884`. `despacharHeadless` chama sempre `despacharOrtParaTeste`, inclusive no passo com `motorCpp=true` (`:358`, `:650-654`). Por isso o passo "CPP" registrava `ort-route-…`.
- No runner novo, o passo CPP usa o fluxo real de arquivo da UI com `whisper_engine_cpp=true` (ou um despacho CPP de teste equivalente, que já exista no lab). A prova de motor por passo vem do recibo: ORT = `ort-route-*` mais a rota efetiva; CPP = recibo/telemetria do `Whisper.cpp`, sem `ort-route-*`.
- **Controle negativo obrigatório:** um passo CPP que mostre `ort-route-*` invalida a célula.

## C. Correções (ordem 007 → 002 → 008 → 009), cada uma em TDD

Princípio único: **toda saída (tela, `output_file_name`/arquivo salvo, Copiar, Compartilhar, Exportar e o cartão/resumo) pertence a uma única sessão, identificada por `jobId`/`gen` + SHA da entrada.** Ação sobre sessão inexistente, encerrada ou trocada não entrega texto antigo: entrega o da sessão atual ou é desabilitada com motivo. Essa regra vai para um seam puro (p.ex. `WhisperSaidaSessao.kt`) usado por todas as ações; a Activity só consulta. Pontos de partida no `WhisperActivity.kt` (conferir antes de editar, a árvore muda): botões `:445-466`; Copiar `:3810`/`:4346`/`:4645-4649`; Limpar `:3954`/`:4382`/`:5001`; `lastSession` `:3463`/`:4383`; Compartilhar `:4262-4264`/`:4656-4659`; nome do arquivo de saída `:448`. Não há `onSaveInstanceState` no Whisper hoje.

### C1. `DEF-WCPP-007` — Limpar limpa só a View (S2)
- **RED:** depois de Limpar sem novo job, Exportar (e Compartilhar/Copiar) ainda entregam o texto anterior (T03 S04 3/3 `EXPORT_STALE`).
- **GREEN:** Limpar invalida a sessão de saída: Exportar, Compartilhar e Copiar ficam desabilitados ou recusam com motivo até o próximo job; o resumo deixa de mostrar o job anterior; um novo job exporta só o texto novo.
- **Fronteira:** Limpar durante um job ativo não mistura textos (cancela ou espera o terminal, de forma explícita).

### C2. `DEF-WCPP-002` — vínculo da sessão em todas as saídas (S2)
- **RED:** em uma sequência A→B (fixtures distintas `F-PAR-A`/`F-PAR-B`), pelo menos uma saída não é de B (prova histórica: retenção de clipboard, `EXPORT_STALE`, `ARQUIVO≠TELA` e `EXPORT≠TELA` nas rotas vivas, T03 §8).
- **GREEN:** as 6 famílias de oráculo (JSONL do motor; tela + spans; `uiautomator dump`; **bytes** do arquivo salvo; Copiar com sentinela, **payload** do Compartilhar capturado sem envio e conteúdo do Exportar; cartão/status) mostram a fixture do job atual, com `jobId/gen` iguais.
- **Fronteira:** clipboard global com outro conteúdo antes do job não conta como resultado; trocar de modelo/motor entre A e B não reaproveita texto.

### C3. `DEF-WCPP-008` — texto órfão após recriar a Activity (S3)
- **RED:** depois de recriar (rotação/`recreate()`), a tela volta com texto, mas sem sessão; Exportar fica visível e "morto" (T01 S7, T03 S06A 3/3 `ARQUIVO≠TELA`).
- **GREEN:** ou a sessão é restaurada junto com o texto (tela, arquivo e ações coerentes), ou o texto restaurado vem marcado como sem sessão e as ações dependentes ficam desabilitadas com motivo. Nunca botão ativo que falha em silêncio.
- **Negativo:** kill-9 continua `BLOQUEADO` (anti-wipe); não vira PASS.

### C4. `DEF-WCPP-009` — rotas ao vivo sem sessão de arquivo (S3)
- **RED:** depois do branco e do vermelho, Exportar morre em silêncio ou entrega arquivo de outra sessão (T03 S08/S09 3/3).
- **GREEN:** branco e vermelho criam a mesma sessão de saída que o arquivo (texto final, `output_file_name`, export conferível); falha de gravação do arquivo vira erro nomeado, nunca silêncio.
- **Fronteira:** nome de arquivo longo ou acentuado não quebra o vínculo.

## D. Prova no aparelho (lab novo, `run_id` novo por tentativa)

Fixtures **distintas** em cada transição, sempre `F-PAR-A`↔`F-PAR-B`, com marcadores `BRAVO-TRES`/`DELTA-CINCO` e classificação por haste. Igualdade A/A nunca prova frescor.

| Célula | Sequência | Exige |
|---|---|---|
| H1 | arquivo ORT `base` CPU: **A → B → A** | as 6 famílias = fixture atual em cada passo; bytes do arquivo e payload do Compartilhar comparados |
| H2 | branco ORT `base`: A → B → A | idem, incluindo bytes do arquivo e Exportar |
| H3 | vermelho ORT `base` NPU: A → B → A | idem |
| H4 | arquivo **ORT → CPP → ORT**, fixtures distintas | motor provado por recibo em cada passo (CPP sem `ort-route-*`); texto da tela = motor/fixture do passo |
| H5 | Limpar: job A → Limpar → Exportar/Compartilhar/Copiar → job B → Exportar | após Limpar nada de A; após B só B |
| H6 | recreate: job A concluído → `recreate()` → ações | sessão restaurada coerente **ou** ações desabilitadas com motivo |
| H7 | regressão `tiny` e `small` (arquivo + vermelho, um passo A → B cada) | as 6 famílias coerentes nos modelos menores |
| H8 | regressão O1-R1 (G1, G3 e G4 em uma execução cada) | as correções da O1-R1 continuam valendo |

Para cada célula, arquivar o JSONL da sessão puxado do aparelho, o `uiautomator dump` final, os bytes do arquivo de saída (puxado e com SHA), o payload do Compartilhar (capturado por `IntentsTestRule`/monitor, sem enviar), o conteúdo do Exportar e o logcat filtrado (`WhisperOrt*`, `T09*`, `O1R2*`). Ao final, restaurar `active` e prefs ao estado do pré-voo e provar. `whisper_ort_htp.xml` não é alterado.

## E. Gates e entregáveis

- **6 gates** na árvore final, com stdout e exit code: `:app:testDebugUnitTest`, `:app:lintDebug` (`-Dorg.gradle.jvmargs="-Xmx3g -XX:MaxMetaspaceSize=768m"` ou `GRADLE_OPTS` equivalente), `:app:assembleDebug`, `-PwhisperLab=true :app:assembleDebug`, `scripts\tests\validate-agent-harness.tests.ps1 -Quiet` e `scripts\check-module-map.ps1 -Quiet`. Rode o harness com `pwsh -NoProfile -File … -Quiet` e capture o exit code do processo. Falha atribuída a WIP alheio exige a mesma falha reproduzida na baseline.
- `MODULE-MAP.md` atualizado para os seams novos.
- `evidencias/O1-R2/`: `00-prevoo/`, `baseline/`, `patch-proprio.diff` (modificados + **novos**), `red/` (falha por asserção), `gates/`, `aparelho/H1..H8/`, `git-status-antes.txt`, `git-status-depois.txt`, `o1r2-ledger.jsonl`, `o1r2-checks.txt` (sem `check(..., True, ...)`), `INDEX.md`.
- `relatorios/RELATORIO-WHISPER-CORRECAO-O1-R2.md` com os **10 itens do §8** em `## 1.` a `## 10.`:
  1. Resumo executivo e veredito por ficha (`CORRIGIDA_NO_LAB` / `PARCIAL` / `NAO_CORRIGIDA`) e do instrumento S02.
  2. Estado inicial e final do aparelho e do lab.
  3. O que foi executado, ficha a ficha e célula a célula (H1–H8), com status e motivo.
  4. Tabela RED → GREEN por ficha (teste, asserção, saída antes/depois) e matriz das 6 famílias de oráculo por célula.
  5. Achados: fichas atualizadas, efeitos colaterais, defeito novo (com severidade e ficha nova; não editar fichas seladas).
  6. Comandos e exit codes reais.
  7. Desvios do prompt e por quê.
  8. Confirmações: anti-wipe, launcher intacto, zero publicação, WIP alheio preservado, sem commit.
  9. Pendências para a O1-R3.
  10. Arquivos produzidos + `manifestos/MANIFESTO-O1-R2.sha256` (última gravação da rodada, validado 100 %).

**Pare ao entregar a O1-R2** e aguarde a revisão. Não iniciar a O1-R3, não mudar defaults, não instalar nada no launcher e não publicar.
