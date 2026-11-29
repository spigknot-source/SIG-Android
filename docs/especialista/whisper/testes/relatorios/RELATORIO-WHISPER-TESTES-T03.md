# RELATÓRIO — Whisper.cpp · Rodada **T03** (integridade do texto exibido, bateria profunda)

> Todas as tabelas de métricas deste relatório foram **geradas diretamente dos
> JSONs/CSV pelo script de análise** (`scripts/t03_analisar.py` → `benchmarks/`),
> nunca digitadas à mão (regra 6 do prompt T03).

## 1. Resumo executivo e veredito

**97 passos** com oráculo de 6 fontes (tela em processo + spans, árvore de
acessibilidade fora do processo + screenshot, `lastSession.txtFile`,
`terminal_text` + JSONL, Copiar/Compartilhar/Exportar/Salvar reais,
resumo/status/nome de arquivo): **70 `OK`**, 27 com veredito de divergência —
todos caracterizados como defeito novo/atualizado ou limitação declarada, com
arquivo:linha. **Nenhum** `STALE`, `MISTURA`, `TRUNCADO`, `DUPLICADO`,
`RESUMO_ERRADO` ou `SHARE≠TELA` em 97 passos: o caminho normal **não** troca,
mistura ou perde texto.

| Veredito | Passos | Onde | Ficha |
|---|---|---|---|
| `OK` | 70 | S01–S03, S05 (A/C), S06A (A/B), S06B, S07A1/A2 (abertura), S07B, S08 (arquivo), S09 (vermelho), S10, S11 | — |
| `CLIPBOARD≠TELA` (retido) | 12 | S05 `B-cancelado` (163 c de A), S07A2/S07B1/S07B2 (reabertura) | `DEF-WCPP-002` §8 |
| `ARQUIVO≠TELA` | 9 | S06A `pos-recreate`, S08 `vermelho-em-curso`, S09 `branco-fim` | `DEF-WCPP-008`, `009` |
| `EXPORT_STALE` | 3 | S04 `pos-limpar` | `DEF-WCPP-007` |
| `EXPORT≠TELA` | 3 | S08 `vermelho-fim` | `DEF-WCPP-009` |

**Veredito da rodada:** `DEF-WCPP-002` **caracterizado** (o que reproduz 3/3 e o
que não é bug); 4 fichas novas (`DEF-WCPP-007` S2, `008`/`009` S3, `010` S4);
P03 `BLOQUEADO` (documentado, sem invenção). S07A1 `PARCIAL` é o resultado
esperado (processo morto por `kill -9`; parcial íntegro promovido).

## 2. Estado inicial e final do aparelho

Pré-voo em `evidencias/T03/00-prevoo/` (`00-checagem-pre-condicoes.txt`,
`01-bateria-termica.txt`, `git-status.txt`, `git-head.txt`):

- PJA110 / SM8550, serial fixo `100.114.88.45:5555`; CPH2747 **não usado**.
- Bateria ≥ 50 % exigida: **100 %** o dia todo (carregando); bateria 32,7–36,0 °C
  nos passos; skin monitorada por célula (todas ≤ 38 °C); `thermal_status=0`.
- `libsig_whisper.so` v15 (`e937ed6b…0723`) no lab; pacotes lab/teste instalados;
  launcher **presente e não tocado** (SHA de produção intacto — ver §8).
- Modelos `tiny`/`base`/`small` íntegros; fixtures `F-CURTO`/`F-PAR-A`/`F-PAR-B`/
  `F-SILENCIO` com SHA do manifesto; `c1_75s.pcm` (F-LIVE-C1) provisionado no
  sandbox (SHA `92f51b91…`) e `F-PAR-A/B.wav` em `/sdcard/Download/sig-test-t03`.
- WIP alheio preservado: `git status --porcelain` + HEAD antes/depois (ver §8);
  HEAD `4bf079e` inalterado (nenhum commit).

## 3. O que foi executado — célula por célula

Instrumento: `T03TextIntegrityTest.kt` (oráculo de 6 fontes por passo) +
`scripts/t03_driver.py` (células retomáveis por ledger, specs em
`scripts/spec-t03-*.json`). Reps: 3 por cenário (S07A1: 1 + kill -9).
Duração total de device ≈ 70 min; temporatura sempre < 38 °C.

| Célula | Cenário | Reps | Duração | Estado |
|---|---|---:|---:|---|
| s01 | S01 A→B mesma Activity + uiautomator | 3/3 | 78 s | COMPLETA |
| s02 | S02 tiny/CPU/pt → small/Vulkan/pt → tiny/CPU/auto | 3/3 | 155 s | COMPLETA |
| s03 | S03 Copiar+Compartilhar+Exportar A→B | 3/3 | 124 s | COMPLETA |
| s04 | S04 Limpar + novo Copiar + novo job | 3/3 | 103 s | COMPLETA |
| s05 | S05 cancel B (~1,2 s), Copiar, C, C+3 s | 3/3 | 134 s | COMPLETA |
| s06a | S06A recreate pós-A + Copiar/Compartilhar/Salvar + B | 3/3 | 123 s | COMPLETA |
| s06b | S06B bg/fg no meio do job live (F-CURTO, small) | 3/3 | 651 s | COMPLETA |
| s07a1 | S07A1 kill -9 no meio do job | 0/1 | 13 s | PARCIAL (esperado: morte; parcial íntegro) |
| s07a2 | S07A2 reabertura pós-morte | 3/3 | 21 s | COMPLETA |
| s07b1 | S07B1 concluir + reabrir mesmo processo | 3/3 | 60 s | COMPLETA |
| s07b2 | S07B2 concluir + processo novo | 3/3 | 21 s | COMPLETA |
| s08 | S08 arquivo A → vermelho c1 → arquivo A | 3/3 | 162 s | COMPLETA |
| s09 | S09 branco (F-PAR-B) ↔ vermelho (c1) | 3/3 | 105 s | COMPLETA |
| s10 | S10 COMMITTED 0 reescritas + spans + copiar | 3/3 | 158 s | COMPLETA |
| s11 | S11 scroll manual em 12 atualizações | 3/3 | 323 s | COMPLETA |
| p03 | P03 sonda produção (read-only) | — | — | BLOQUEADO (documentado) |

### 3.1 Instrumento novo e por que o da T02 não servia

A T02 media velocidade (1 Activity por célula, oráculo de 5 fontes). A T03
exige sequências A→B na MESMA Activity, 6 fontes por passo (árvore fora do
processo, spans COMMITTED/REVISABLE, visibilidade, ações reais de saída),
cancelamento, `recreate()`, background, morte de processo, rotas live com PCM
injetado e prova de scroll. Três diagnósticos com prova antes da bateria
(cenário `DBGDX` + smokes):

1. `uiautomator dump` via `UiAutomation.executeShellCommand` volta vazio
   enquanto a instrumentação segura a automação; dumps externos capturavam
   janela errada (picker/launcher). A fonte 2 passou a ser a **árvore de
   acessibilidade serializada pela própria UiAutomation** (mesma fonte do
   dump; comparação view×árvore char-exata validada em 163/159 c).
2. `Instrumentation.ActivityMonitor` **não intercepta** neste setup (nem um
   `startActivity` direto chega ao sistema; sem exceção) — ausência de hit não
   é evidência. Compartilhar/Exportar usam **SEND direto com payload idêntico
   ao do produto** + resolver do SO fotografado + BACK.
3. Todo intent `ACTION_CHOOSER` morre no processo (4 variantes provadas);
   SEND direto abre o resolver; `OPEN_DOCUMENT_TREE` (Salvar) funciona.

## 4. Tabelas de métricas

`benchmarks/BENCH-WHISPER-T03-TEXTO.md` + `.csv` — matriz cenário × repetição ×
passo × veredito do oráculo (geradas pelo analisador; 97 passos).

Resumo por cenário (gerado §1):

| cenário | reps | passos | OK | vereditos não-OK |
|---|---|---:|---:|---|
| `S01` | 3 | 6 | 6 | — |
| `S02` | 3 | 9 | 9 | — |
| `S03` | 3 | 6 | 6 | — |
| `S04` | 3 | 9 | 6 | EXPORT_STALE=3 |
| `S05` | 3 | 12 | 9 | CLIPBOARD≠TELA=3 |
| `S06A` | 3 | 9 | 6 | ARQUIVO≠TELA=3 |
| `S06B` | 3 | 9 | 9 | — |
| `S07A1` | 1 | 1 | 1 | — |
| `S07A2` | 3 | 3 | 0 | CLIPBOARD≠TELA=3 |
| `S07B1` | 3 | 6 | 3 | CLIPBOARD≠TELA=3 |
| `S07B2` | 3 | 3 | 0 | CLIPBOARD≠TELA=3 |
| `S08` | 3 | 12 | 6 | ARQUIVO≠TELA=3, EXPORT≠TELA=3 |
| `S09` | 3 | 6 | 3 | ARQUIVO≠TELA=3 |
| `S10` | 3 | 3 | 3 | — |
| `S11` | 3 | 3 | 3 | — |

Amostras integrais no §2 do BENCH (97 linhas). Registro térmico por passo
(`temp_c`, 32,7–35,9 °C) e por célula no CSV; `so_sha16=e937ed6b…` constante.

## 5. Achados — `DEF-*` novos/atualizados

- `DEF-WCPP-002` **caracterizado** (§8 da ficha): o que reproduz 3/3, o que
  não é bug, arquivo:linha. Negativos fortes: sem mistura arquivo↔live,
  sem callback tardio, 0 reescritas COMMITTED em 937 comparações, sem scroll
  puxado.
- `DEF-WCPP-007` (S2, novo): LIMPAR limpa só a View; Export entrega o texto
  anterior 3/3.
- `DEF-WCPP-008` (S3, novo; T01 S7 confirmado): texto órfão pós-`recreate()`
  3/3; Export morto com botão visível.
- `DEF-WCPP-009` (S3, novo): rotas viva/branca sem sessão; Export morre ou
  entrega arquivo obsoleto 3/3.
- `DEF-WCPP-010` (S4, novo; observação T01 promovida): `output_file_name`
  oculto após o sucesso em 100% dos passos.
- Índice atualizado (`defeitos/INDICE-DEFEITOS.md`, seção T03; observação do
  `output_file_name` removida das pendências).

## 6. Comandos executados relevantes e exit codes

- `gradlew -PwhisperLab=true :app:assembleWhisperlabDebugAndroidTest` — BUILD
  SUCCESSFUL (várias passagens; sem erro final).
- `adb install -r …/app-whisperlab-debug-androidTest.apk` — Success (só `.test`).
- `am instrument … T03TextIntegrityTest` — rc=0 em 14/15 células; rc=137 na
  S07A1 (kill -9 proposital; `Process crashed.` no `instrument.txt`).
- `t03_driver.py prevoo` — PRE-CONDICOES OK; `provisionar` — OK;
  `celulas` — 14 COMPLETA + 1 PARCIAL-esperado; `p03` — BLOQUEADO documentado.
- `t03_analisar.py` — 97 passos → CSV+MD; `t03_manifesto.ps1` — manifesto.
- Saneamento T02: `t03_errata_t02_35.py` → `evidencias/T03/tabela-35-gerada.md`.

## 7. Desvios do prompt e por quê

1. **Compartilhar/Exportar sem `createChooser`**: o wrapper morre no processo
   sob instrumentação (4 variantes, logcat sem `START`); payload idêntico ao
   do produto + resolver fotografado. Conteúdo provado; moldura do seletor é
   componente do SO.
2. **Fonte 2 = árvore a11y serializada** (não `uiautomator dump` externo):
   colisão com a automação segurada pelo teste; mesma fonte, prova char-exata.
   `uiautomator dump` real só na P03 (sem instrumentação).
3. **`temp_pos_c` da T02**: estava vazio no CSV porque o runner T02 nunca o
   gravava; na T03 o runner grava `temp_fim_c` em processo + host grava
   `temp_pos_c` por célula (ambos no CSV).
4. **P03 `BLOQUEADO`**: seletor 100% acionável por ADB até a fixture
   (20 evidências); a transcrição **não inicia** em produção (engine em tela =
   Onnx RT, fora do escopo Whisper.cpp). Nenhum resultado inventado; saída com
   BACK sem salvar.
5. **S11 sem overflow**: conteúdo da c1 (~1 100 c, 803 px) não transborda a
   view (863 px); `scrollY` estável é consistente com `shouldAutoScroll`
   (`LiveTranscriptRenderer.kt:160-171`), que só segue o rodapé com conteúdo
   maior que a view. Scroll manual com overflow **não** exercitado (declarado).
6. **S07A1 `PARCIAL`**: é o desfecho esperado (morte provocada); o parcial
   pré-morte é íntegro e promovido com marca `promovido_de_parcial`.
7. **Arquivos T02 tocados pela T03** (errata §3.5 + `DEF-WCPP-006` 4/4→5/5,
   por ordem do prompt): declarados aqui e incluídos no escopo do
   `MANIFESTO-T03.sha256`; o `MANIFESTO-T02.sha256` divergirá nesses dois
   arquivos em re-verificação (efeito autorizado e documentado).

## 8. Confirmações obrigatórias

- **Anti-wipe:** nenhum `adb uninstall`, `pm clear`, `connected*AndroidTest`
  contra o launcher. Instalações: só `adb install -r` no `.test` do lab.
- **Zero edição de produção:** nenhuma alteração em `app/src/main/**`,
  nativos ou pacotes. Código novo só em `app/src/androidTest/**`
  (`T03TextIntegrityTest.kt`) e `docs/especialista/whisper/testes/scripts/`.
- **Zero publicação / git write:** nenhum commit/push; HEAD `4bf079e`
  inalterado; WIP alheio preservado (191 entradas em `git status --porcelain`
  no fim, contra o início documentado em `00-prevoo/git-status.txt`).
- **T01/T02 intactas:** evidências só em `evidencias/T03/`; manifesto próprio
  `manifestos/MANIFESTO-T03.sha256`.
- **Ausência de log ≠ evidência + zero fallback silencioso:** todo passo
  registra `effectiveBackendKind()` e `native_params`; vereditos só por
  comparação de conteúdo; `so_sha16` constante no CSV.
- **Sem tabelas manuais:** todas geradas pelo analisador.
- **Sem áudio real:** só fixtures provisionadas (`F-*`, `c1_75s.pcm`).
- WIP (fim): 191 entradas, HEAD `4bf079e1060b1c0e49fba5853d0bb0e275731186`.

## 9. Pendências e sugestões para a próxima rodada

- T04 (microfones): chunk definitivo ao vivo (DEF-WCPP-005 segue aberto),
  overflow de scroll com fixture longa (limitação S11 aqui), `recreate()`
  durante ao vivo, e o fluxo Onnx RT em produção (P03 mostrou engine
  divergente).
- Considerar `clearOutput()` no botão LIMPAR, sessão para rotas vivas e nome
  de arquivo visível (correções fora desta campanha, que só diagnostica).

## 10. Arquivos produzidos nesta rodada

- Relatório (este) + `benchmarks/BENCH-WHISPER-T03-TEXTO.md` + `.csv`.
- `defeitos/DEF-WCPP-002.md` (atualizada) + `DEF-WCPP-007..010.md` (novas) +
  `defeitos/INDICE-DEFEITOS.md` (+ seção T03).
- `evidencias/T03/` (`00-prevoo/`, `celulas/s01..s11/` + `p03-producao/`,
  `INDEX.md`, `tabela-35-gerada.md`, `t03_ledger.jsonl`, `t03_execucao.json`).
- `scripts/t03_driver.py`, `t03_analisar.py`, `t03_errata_t02_35.py`,
  `t03_manifesto.ps1`, `spec-t03-*.json`.
- `manifestos/MANIFESTO-T03.sha256` + `INDEX.md` da campanha (+ linha T03).
