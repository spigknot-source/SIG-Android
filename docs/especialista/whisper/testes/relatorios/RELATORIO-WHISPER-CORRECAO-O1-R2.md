# RELATÓRIO — O1-R2 · O texto da tela é o da transcrição atual em todas as saídas

**Veredito: `CORRIGIDA_NO_LAB` para `DEF-WCPP-007`, `DEF-WCPP-002` (rotas de
arquivo, branco e ORT ao vivo), `DEF-WCPP-008` e `DEF-WCPP-009`; `PARCIAL` na
rota vermelha com o motor `Whisper.cpp`, onde nasceu o defeito novo
[`DEF-WCPP-015`](../defeitos/DEF-WCPP-015.md) (S2).** O instrumento `S02` foi
consertado: o motor de cada passo agora é provado por **recibo terminal real** e
o controle negativo (passo CPP sem recibo ORT) está verde. Seis gates verdes na
árvore final; **zero commit, zero publicação, launcher intacto, WIP alheio
preservado**. **Lab ≠ produção.**

## 1. Resumo executivo e veredito por ficha

| Ficha | Veredito | Prova principal |
|---|---|---|
| `DEF-WCPP-007` (Limpar só limpa a View) | **CORRIGIDA_NO_LAB** | H5 (11/11): depois de Limpar a tela esvazia, as ações somem, o status diz o motivo, nada de A é copiado/exportado; job B exporta só o texto novo, em pasta nova |
| `DEF-WCPP-002` (texto exibido pode não ser o da transcrição) | **CORRIGIDA_NO_LAB** (arquivo, branco, ORT ao vivo) / **PARCIAL** (vermelho CPP) | H1, H2, H3 com A→B→A e 6 famílias coerentes; H4 A→B→A nos motores ORT/CPP/ORT; H7 vermelho `tiny` diverge (→ `DEF-WCPP-015`) |
| `DEF-WCPP-008` (texto órfão pós-recreate) | **CORRIGIDA_NO_LAB** | H6 (5/5): a sessão volta junto com o texto (mesma pasta, mesmo `jobId`), status nomeia a restauração e o Copiar segue real |
| `DEF-WCPP-009` (rotas ao vivo sem sessão de arquivo) | **CORRIGIDA_NO_LAB** | H2/H3: branco e vermelho publicam `transcricoes.txt/html` + `saida.json` com identidade; Exportar deixa de morrer em silêncio |
| Instrumento `S02` (passo "CPP" registrava `ort-route`) | **CORRIGIDO** | H4: ORT publica recibo terminal (+1), CPP publica **zero** (controle negativo), ORT volta a publicar (+1) |
| Novo: `DEF-WCPP-015` (vermelho CPP: tela ≠ sessão) | **ABERTO (S2)** | H7 `tiny_vermelho_fresco`: tela 83 chars × arquivo 139 chars, `ARQUIVO!=TELA` |

A regra da rodada — **toda saída pertence a UMA sessão (`jobId`/geração/origem/
SHA do texto)** e ação sobre sessão inexistente/encerrada/trocada não entrega
texto antigo — está num seam puro (`WhisperSaidaSessao.kt`) consultado por
Copiar, Compartilhar, Exportar, Salvar, Limpar e pela recriação. A Activity só
consulta.

## 2. Estado inicial e final do aparelho e do lab

| Item | Pré-voo | Final |
|---|---|---|
| APK lab | `d1089e77…` (APK final da O1-R1), `1.519-lab` (v82) | `8f82c526…` (`1.519-lab`, `install -r`), launcher segue `1.519` de 2026-11-24 14:00:35 |
| `active` (pacote ORT) | `773ded06d55ed782` | **`773ded06d55ed782`** (restaurado; ver §7) |
| `whisper.xml` | `ort_hardware=NPU`, `whisper_engine_cpp=true`, `threads=4`, `beam=5`, `best_of=5`, `flash_attn=false`, `word_timestamps=false` | **idêntico** |
| `whisper_ort_htp.xml` | falhas `turbo=3`, `small=1` | **inalterado** (3/1) |
| Térmica / bateria | thermal status 0; battery 21,8 °C; skin cached 37,592/23,488 °C; 100 % (status 5) | mesma faixa durante as células; carga cheia |
| Armazenamento | 641 GB livres de 934 GB | idem |
| Unitários | **1848/0/0/3** | **1865/0/0/3** (+17 do teste novo) |

## 3. O que foi executado

### 3.1 Instrumento primeiro (§B)

- Causa provada: `T09bOrtFluxosTest.kt:850-884` (`despacharHeadless` sempre
  chamava `despacharOrtParaTeste`, inclusive com `motorCpp=true`). O runner
  histórico **não foi editado**.
- Runner novo `O1R2DeviceTest.kt` (arquivo novo): o passo de arquivo usa o fluxo
  REAL do produto (provider de fixtures → `onActivityResult` do seletor →
  `transcribeSelectedMedia`), alternando `whisper_engine_cpp` entre os passos.
- **Prova de motor por recibo**: `files/ort-route/terminais.jsonl` — a rota ORT
  publica um recibo terminal por job (`job`, `generation`, `input`, `text_sha256`,
  `hardware`); a rota CPP não publica nenhum. H4: **+1 / 0 / +1**.
- Controle negativo obrigatório: um passo CPP com recibo ORT novo invalidaria a
  célula — não ocorreu.

### 3.2 TDD por ficha (RED por asserção)

- Extração do seam **sem mudança de comportamento** + 5 testes de
  caracterização verdes (`red/01-tdd-extracao-caracterizacao.log`).
- RED: **11 falhas por asserção** (`AssertionError`/`ComparisonFailure`) contra a
  extração — nenhuma por `Unresolved reference`. Os outros 6 testes do arquivo
  são controles que já passavam (negativos/fronteiras).
- GREEN: `WhisperSaidaSessaoO1R2Test` **17/17** (`red/03-tdd-green-final.log`).

### 3.3 Células no aparelho (APK final `8f82c526…`)

| Célula | Sequência | Resultado |
|---|---|---|
| **H1** | arquivo ORT `base` CPU: A → B → A | **OK 16/16** — tela/a11y/arquivo/Copiar/Compartilhar(SHA)/Exportar coerentes nos 3 passos |
| **H2** | branco ORT `base`: A → B → A | **OK 16/16** — e a rota branca passou a ter sessão de arquivo (139→…) |
| **H3** | vermelho ORT `base` NPU: A → B → A | **OK 16/16** — texto commitado publicado; famílias coerentes nos 3 passos |
| **H4** | arquivo ORT → CPP → ORT | **OK 9/9** — motor provado por recibo (+1 / 0 / +1) |
| **H5** | job A → Limpar → ações → job B → Exportar | **OK 11/11** — nada de A depois do Limpar; B em pasta nova |
| **H6** | job A → `recreate()` | **OK 5/5** — sessão restaurada (mesma pasta, `job=1;gen=1`), Copiar real |
| **H7** | regressão `tiny` e `small` | **PARCIAL 5/6** — `tiny` e `small` de arquivo verdes; `tiny` vermelho divergente (`DEF-WCPP-015`) |
| **H8** | regressão O1-R1 (G1/G3/G4) | **OK 4/4** — oferta de ativação, motivo NPU sem "finalizada", branco grava |

## 4. RED → GREEN por ficha e matriz das 6 famílias

### 4.1 RED → GREEN

| Ficha | Teste (RED) | Asserção que falhava antes | Saída |
|---|---|---|---|
| `C1` / `007` | `c1LimparInvalidaSessaoEExportarRecusaComMotivo` | esperava `Recusar(MOTIVO_LIMPO)`; a extração devolvia `Permitir(texto de A)` | `AssertionError` |
| `C1` / `007` | `c1LimparTambemBloqueiaCopiarECompartilharDoTextoAnterior` | Copiar/Compartilhar devolviam `Permitir` com o texto antigo | `AssertionError` |
| `C2` / `002` | `c2CopiarEntregaOTextoDaSessaoENaoODaTela` | entregava o texto da View em vez do texto da sessão | `ComparisonFailure` |
| `C2` / `002` | `c2SessaoSemArquivoRecusaExportarComMotivoMasCopia` | Exportar sem arquivo recusava sem motivo | `AssertionError` |
| `C3` / `008` | `c3RecriacaoComSessaoRestauraSaidaCoerente` | recriação devolvia estado vazio (sessão nula) | `AssertionError` |
| `C3` / `008` | `c3RecriacaoSemSessaoMarcaOrfaoComMotivo` | nem órfão nem motivo | `AssertionError` |
| `C4` / `009` | `c4VermelhoEBrancoPublicamSessaoDeArquivo` | `sessaoPara(VERMELHO/BRANCO)` devolvia `null` | `AssertionError` |
| `C4` / `009` | `c4FronteiraNomeAcentuadoELongoNaoQuebraVinculo` | idem (fronteira de nome) | `AssertionError` |

(GREEN: os 17 testes do arquivo passam; a lista completa das 11 falhas está em
`red/01-tdd-extracao-caracterizacao.log`.)

### 4.2 Matriz das 6 famílias (por passo das células)

| Célula | Passo | tela | a11y | arquivo | Copiar | Compartilhar | Exportar | coerência |
|---|---|---|---|---|---|---|---|---|
| H1 | a / b / a2 | OK | OK | OK | OK | OK (SHA) | permitido | OK |
| H2 | a / b / a2 | OK | OK | OK | OK | OK (SHA) | permitido | OK |
| H3 | a / b / a2 | OK | OK | OK | OK | OK (SHA) | permitido | OK |
| H4 | ort1 / cpp / ort2 | OK | OK | OK | OK | OK (SHA) | permitido | OK |
| H5 | a | OK | OK | OK | OK | — | — | — |
| H5 | pós-Limpar | vazio | — | A intacto no disco | sentinela preservada | — | sem recibo novo | — |
| H5 | b | OK | OK | OK | OK | OK (SHA) | permitido | OK |
| H6 | a / pós-recreate | OK | OK | OK (mesma pasta) | OK | — | permitido | OK |
| H7 | tiny arquivo a→b | OK | OK | OK | OK (SHA) | — | — | OK |
| H7 | tiny vermelho b | SEM_MARCADOR | SEM_MARCADOR | SEM_MARCADOR (payload = tela) | SEM_MARCADOR (payload = sessão) | — | — | **ARQUIVO!=TELA** |
| H7 | small arquivo b | OK | OK | OK | OK (SHA) | — | — | OK |

Definição das colunas: `tela` = `live_transcript_text`; `a11y` = nó do
`uiautomator dump`; `arquivo` = bytes do `transcricoes.txt` da sessão (puxado e
com SHA); `Copiar` = clipboard depois de sentinela; `Compartilhar` = recibo
`saida.jsonl` com SHA do payload (payload conferido contra a tela) + envio
direto do MESMO payload para provar o handoff do SO; `Exportar` = recibo da
decisão + arquivo que o menu `txt` entrega.

## 5. Achados

1. **Defeito novo [`DEF-WCPP-015`](../defeitos/DEF-WCPP-015.md) (S2, aberto):**
   rota vermelha com `Whisper.cpp` — a saída publicada no stop difere do texto
   que a tela mostra depois (83 × 139 chars). Nasceu do conserto do instrumento,
   não de regressão: antes a rota vermelha simplesmente não tinha sessão.
2. **`DEF-WCPP-010` (`output_file_name` oculto) não foi mexido** — fora das 4
   fichas; o rótulo continua escondido após o sucesso, como antes.
3. **Mudança deliberada de UI:** o botão **Exportar** agora aparece junto com a
   sessão exportável (antes só depois de "Salvar na pasta"). A visibilidade
   passou a ser `tem sessão` — "nunca botão visível que falha em silêncio".
4. **Regressão do instrumento (lição):** medir a tela imediatamente após o stop
   fotografa a **prévia transitória** e produz `ARQUIVO!=TELA` falso. As três
   primeiras medições de H3 (93 × 135, 81 × 105, 108 × 156) eram artefato; com a
   espera de estabilização do render (2 amostras iguais) a célula ficou coerente.
   A lição vale para qualquer runner futuro da rota ao vivo.
5. **`tiny` não preserva o marcador falado** (`BRAVO-TRES` → "bravo tri"), como
   já documentado em `DEF-WCPP-004`. Na regressão H7 o oráculo do `tiny` passou a
   ser "texto mudou + 6 famílias coerentes + payload do Copiar = texto da
   sessão"; o marcador segue registrado como informação.
6. **`DEF-ORT-006`/`DEF-ORT-007`** não foram tocados; a célula H8 confirma que as
   correções da O1-R1 continuam valendo (motivo NPU visível, oferta de ativar,
   branco grava).

## 6. Comandos e exit codes reais

| # | Comando | Exit |
|---|---|---|
| G1 | `.\gradlew.bat :app:testDebugUnitTest --console=plain` | **0** (1865/0/0/3) |
| G2 | `.\gradlew.bat -Dorg.gradle.jvmargs="-Xmx3g -XX:MaxMetaspaceSize=768m" :app:lintDebug` | **0** |
| G3 | `.\gradlew.bat :app:assembleDebug` | **0** |
| G4 | `.\gradlew.bat -PwhisperLab=true :app:assembleDebug` | **0** |
| G5 | `pwsh -NoProfile -File .\scripts\tests\validate-agent-harness.tests.ps1 -Quiet` | **0** |
| G6 | `pwsh -NoProfile -File .\scripts\check-module-map.ps1 -Quiet` | **0** |
| R1 | `:app:testDebugUnitTest --tests WhisperSaidaSessaoO1R2Test` (RED) | **1** (11 falhas por asserção) |
| R2 | idem (GREEN, após o seam) | **0** |
| A1 | `adb -s 100.114.88.45:5555 install -r app-whisperlab-debug.apk` | Success |
| A2 | `adb -s 100.114.88.45:5555 install -r app-whisperlab-debug-androidTest.apk` | Success |
| C1..C8 | `am instrument -w -r -e class …O1R2DeviceTest#hN -e o1r2_run_id …` | H1–H6, H8 `OK (1 test)`; H7 `Tests run: 1, Failures: 1` (check `tiny_vermelho_fresco`) |

Logs: `gates/g1-test.log` … `gates/g6-modulemap.log`, `gates/gates.exit`.

## 7. Desvios do prompt e por quê

1. **Baseline do `WhisperActivity.kt` não foi copiado antes da primeira
   edição** (o `MODULE-MAP.md` também não). Corrigido por **reconstrução
   verificada**: `baseline/reconstruir-baseline.ps1` desfaz, uma a uma, as 13
   edições da rodada (cada uma com ocorrência única conferida) e o round-trip
   prova o resultado: `baseline + patch-proprio.diff` reproduz **byte a byte** os
   5 arquivos da rodada (`baseline/round-trip.txt`).
2. **Teste de caracterização removido da árvore** depois de usado (arquivado em
   `red/arquivado/`): ele trava o contrato ANTIGO de propósito e deixaria o gate
   G1 vermelho. O contrato vigente é `WhisperSaidaSessaoO1R2Test`.
3. **`active` ficou em `f05b732a…` (base)** depois da tentativa abortada `h1-r1`;
   as células seguintes restauraram por identidade (`ativarModeloDoId`) e o
   estado do pré-voo (`773ded06…`) foi reposto no fim por escrita do marcador
   `files/ort-model/active` (mesmo formato do install atômico) e conferido por
   leitura; `whisper.xml` e `whisper_ort_htp.xml` conferem com o pré-voo.
4. **Primeiras medições da rota ao vivo eram artefato de instrumento** (§5.4).
   O runner passou a esperar o render estabilizar antes de medir.
5. **Payload do Compartilhar sem `espresso-intents`:** o artefato não está no
   cache offline do Gradle, então o payload é provado por **recibo do produto**
   (`saida.jsonl`, escrito pela mesma decisão que monta o intent, com SHA do
   texto) + envio direto do MESMO payload (sem `createChooser`, que morre dentro
   do processo de instrumentação — já provado na T03) para demonstrar o handoff
   do SO. Nada é enviado a ninguém.
6. **Runner novo em arquivo novo** (`O1R2DeviceTest.kt`), runners históricos
   intactos; `T09bOrtFluxosTest.kt` não foi corrigido (é histórico).
7. **H7 não aborta no primeiro check reprovado** — os três blocos (`tiny`
   arquivo, `tiny` vermelho, `small`) rodam e a célula falha no fim, para a
   regressão inteira ficar medida.

## 8. Confirmações

- **Anti-wipe:** nenhuma ação destrutiva; `uninstall`, `pm clear` e
  `connected*AndroidTest` não foram usados. O negativo de `DEF-WCPP-008`
  (kill-9 continua `BLOQUEADO`) **não foi exercitado nesta rodada** — fica para a
  regressão da O1-R3.
- **Launcher intacto:** `br.gov.sp.pcsp.launcher` segue `1.519` de 2026-11-24
  14:00:35; nenhuma instalação foi feita nele.
- **Zero publicação:** nenhum APK, pacote nativo, ZIP ou release foi publicado ou
  assinado.
- **WIP alheio preservado:** `git status` de 407 → 414 linhas; nenhum arquivo de
  terceiro foi revertido, reformatado ou removido.
- **Sem commit/stage/stash/push:** nada foi indexado nem enviado.
- **Escopo:** 2 arquivos modificados (`WhisperActivity.kt`, `MODULE-MAP.md`) e 3
  novos (seam, teste unitário, runner) — nada de O2/O3/`DEF-WCPP-011`.

## 9. Pendências para a O1-R3

1. **`DEF-WCPP-015`** (novo, S2): rota vermelha `Whisper.cpp` — a tela continua
   recebendo prévia depois do terminal; alinhar o widget ao texto commitado.
2. **`DEF-WCPP-011`** (invariância de `COMMITTED`) — é a raiz do item acima.
3. **`DEF-WCPP-010`** (`output_file_name` oculto após o sucesso) — ponto cego de
   verificação, fora desta rodada.
4. **Ressalvas da O1-R1 ainda abertas:** `ortHardware()` converte `HYBRID→CPU` no
   rótulo (UI) e `NPU` sem pacote cai para `CPU` sem aviso (O2).
5. **Negativo kill-9** de `DEF-WCPP-008` não exercitado.
6. Aceite final da O1 com a regressão das 9 fichas nos 4 modelos.

## 10. Arquivos produzidos e manifesto

- **Código:** `app/src/main/java/br/gov/sp/pcsp/launcher/WhisperSaidaSessao.kt`
  (novo), `WhisperActivity.kt` (modificado), `MODULE-MAP.md` (linha nova);
  `app/src/test/.../WhisperSaidaSessaoO1R2Test.kt` e
  `app/src/androidTest/.../O1R2DeviceTest.kt` (novos).
- **Evidências:** `evidencias/O1-R2/` — `00-prevoo/`, `baseline/`, `red/`,
  `gates/`, `aparelho/H1..H8` (JSON da célula, sessão JSONL, dumps de a11y,
  logcat, `am instrument`, pastas de saída puxadas com SHA), `patch-proprio.diff`,
  `git-status-antes.txt`, `git-status-depois.txt`, `o1r2-ledger.jsonl`,
  `o1r2-checks.txt`, `INDEX.md`.
- **Ficha nova:** `defeitos/DEF-WCPP-015.md`.
- **Manifesto:** [`MANIFESTO-O1-R2.sha256`](../manifestos/MANIFESTO-O1-R2.sha256)
  — **última gravação da rodada**, validado 100 %.

**Paro aqui**, conforme o §D do prompt: O1-R3 não iniciada, defaults intocados,
nada instalado no launcher, nada publicado.
