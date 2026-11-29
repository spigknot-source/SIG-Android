# PROMPT — O1-R1 · Recusa visível, ativação no microfone, `HYBRID` sem troca silenciosa e hardware real

Você é o **executor** da campanha de correção do Whisper no SIG Android. Esta é a
**primeira rodada que altera código**. Leia antes: [PLANO-CORRECAO-O1](../planos/PLANO-CORRECAO-O1.md)
(regras §4 valem integralmente), [revisão T10-B](../revisoes/REVISAO-WHISPER-TESTES-T10-B.md),
[DEF-ORT-008](../defeitos/DEF-ORT-008.md), [DEF-ORT-001](../defeitos/DEF-ORT-001.md),
[DEF-ORT-003](../defeitos/DEF-ORT-003.md), [DEF-ORT-006](../defeitos/DEF-ORT-006.md) e as fichas
O1 da [adenda R2](../relatorios/ADENDA-PLANO-CORRECAO-T10-R2.md). O usuário não toca no aparelho.

## 0. Limites (resumo do plano §4 — em conflito, vale o plano)

- Só estas 4 fichas. Nada de O1-R2/R3, O2 ou O3 nesta rodada (não zerar a memória de falhas da HTP; não mexer em qualidade, silêncio, VAD, defaults).
- Baseline do WIP: antes de tocar qualquer arquivo, copie-o para `evidencias/O1-R1/baseline/` com SHA-256 e capture `git-status-antes.txt`. Patch próprio contra essa cópia. Sem stage/commit/stash/push/publicação. Não reverter nem reformatar código alheio.
- Aparelho: só `adb -s 100.114.88.45:5555`, só `whisperlab`/`.test`, só `adb install -r`. Proibido `uninstall`, `pm clear`, `connected*AndroidTest`, qualquer ação no `br.gov.sp.pcsp.launcher`. CPH2747 proibido.
- Regra de negócio nova em **seam puro** testável (arquivo próprio, KDoc, linha no `MODULE-MAP.md`); a Activity só chama.

## A. Pré-voo

1. `git-status-antes.txt` (`git status --porcelain -uall`, 1 linha por entrada), baseline dos arquivos a tocar, JDK 21 conferido.
2. Rodar `:app:testDebugUnitTest` **antes** de qualquer edição e arquivar o resultado (linha de base: quais testes já falham por WIP alheio, se algum).
3. No PJA110, somente leitura: versão/SHA do `whisperlab` instalado, `files/ort-model/active`, `shared_prefs/whisper.xml`, `shared_prefs/whisper_ort_htp.xml` (esperado: `falhas:whisper-large-v3-turbo|… = 3`), dono de `files/`, bateria/térmica. Arquivar em `evidencias/O1-R1/00-prevoo/`.

## B. Correções (ordem: 008 → 001 → 003 → 006), cada uma em TDD

Para cada ficha: (1) teste unitário novo que **falha** no código atual — arquivar a saída RED; (2) correção mínima; (3) GREEN + caso negativo + fronteira; (4) nenhum teste existente pode passar a falhar.

### B1. `DEF-ORT-008` — o vermelho não pode engolir o motivo da recusa (S2)

- **Causa provada:** `WhisperActivity.kt:5894-5897` grava `"Erro no modelo: $reason"` e chama `stopLiveMicTranscription()`, cujo ramo sem snapshot (`:5658-5660`) sobrescreve com “Transcrição ao vivo finalizada.”.
- **Contrato GREEN:** quando o job ao vivo termina com `outcome=ERROR` na fase de carga, o status visível final contém o motivo de `live_load_refused` (texto do motor, sem truncar), e **nunca** “finalizada” para uma sessão que não chegou a `model_ready`. Recusa por cancelamento (`supersededOnRefusal`) continua como cancelada. Término normal continua com o status de sucesso atual.
- **Seam sugerido:** função pura que decide o texto final do status a partir de (fase, desfecho, motivo, snapshot presente) — p.ex. em `LiveTerminalPolicy.kt` ou arquivo novo — com teste cobrindo: erro de carga (RED hoje), cancelamento durante carga, término com snapshot, término sem snapshot após sucesso.
- **Bônus obrigatório e barato:** quando a recusa vier de `WhisperOrtHtpRota` (“hardware NPU indisponível”), incluir no motivo o `Motivo` da admissão já calculado (`motivoIndisponivel` / `decisao.motivo`, p.ex. `FALHAS_CONSECUTIVAS`). **Não** alterar a regra da memória de falhas (é O2).

### B2. `DEF-ORT-001` — microfone oferece ativar/baixar como o arquivo já oferece (S1)

- **Causa provada:** branco (`WhisperActivity.kt:4804-4807`) só escreve “Instale ou ative…”; vermelho (`:5318-5325`) não pré-checa o pacote e cai na recusa de `prepareLive`. O fluxo de arquivo (`:2288-2296`) já distingue `temVersaoInstalada` → `oferecerAtivarModeloOrt` vs `oferecerDownloadModeloOrt`.
- **Contrato GREEN:** branco **e** vermelho, com o pacote do modelo pedido instalado porém inativo, oferecem **ativar** (sem redownload) e, aceito, iniciam a gravação na mesma seleção; sem versão instalada, oferecem **baixar**; pacote `Invalido` mostra o motivo nomeado. A decisão (Pronto / instalado-inativo / ausente / inválido → ação) vai para um seam puro único usado por arquivo, branco e vermelho, com teste da tabela inteira.
- Recusar o diálogo mantém o estado e a mensagem clara; nenhuma ativação ou download automático.

### B3. `DEF-ORT-003` — `HYBRID` em modelo menor nunca vira CPU às escondidas (S2)

- **Causa provada:** `WhisperSelectors.effectiveParaModelo` converte `HYBRID → CPU` em `tiny`/`base`/`small` (`~:102-107`); `ROTA_INVALIDA` (`~:134-136`) só aparece em `choiceParaModelo`; `hardwareDoJob` (`WhisperActivity.kt:1749-1756`) usa a conversão.
- **Contrato GREEN (decisão do especialista):** com `HYBRID` salvo e modelo menor, o job (arquivo, branco e vermelho) **não inicia** em CPU sozinho: mostra recusa explícita “NPU→CPU não existe para `<modelo>`” com a escolha **explícita** entre CPU e NPU (quando o pacote NPU do modelo estiver pronto); a escolha do usuário é a que vale e pode ser gravada como nova preferência **somente** por essa ação. `v3Turbo` + `HYBRID` continua válido e inalterado. Nenhuma regravação silenciosa da preferência.
- Testes: tabela modelo × preferência × pacote NPU pronto/ausente → (rota efetiva | recusa com opções), incluindo `turbo+HYBRID` (válido), `tiny+HYBRID` (recusa), `tiny+NPU` sem pacote (comportamento atual preservado e nomeado), `CPU` (inalterado).

### B4. `DEF-ORT-006` — cartão mostra o hardware **efetivo** do recibo (S3)

- **Causa provada:** `WhisperActivity.kt:5365` passa `"Onnx RT / ${hardware.label} (pedido)"`; `WhisperResumo.hardwareDe` (`:65-83`) não reconhece e devolve “indisponível”; o efetivo existe no recibo (`WhisperOrtRoute.kt:~432`, `live ort-rota efetiva=`).
- **Contrato GREEN:** no vermelho, branco e arquivo ORT, o cartão mostra o hardware **efetivo** do recibo do job atual (`CPU`, `NPU (HTP FP16)`, `NPU (HTP W8A16)`, `NPU→CPU`); se houver chunks em rotas distintas, mostrar a composição (sem esconder fallback); “indisponível” só quando de fato não há recibo, nunca por rótulo não reconhecido. O pedido pode aparecer como complemento (“pedido NPU”), nunca no lugar do efetivo.
- Testes em `WhisperResumoTest` (ou novo): todos os rótulos ORT efetivos, composição multirrota, ausência real de recibo, rótulos WCPP atuais inalterados.

## C. Build, instalação e prova no aparelho

1. Os **6 gates** do plano verdes na árvore final; arquivar stdout e exit code de cada um. Falha de gate por WIP alheio preexistente (provada pela linha de base do pré-voo) é registrada, não “consertada” em código alheio.
2. Instalar o lab novo: `adb -s 100.114.88.45:5555 install -r` do APK `-PwhisperLab=true`; registrar SHA antes/depois e confirmar que o `launcher` ficou intacto (SHA e `lastUpdateTime`). Se o runner `.test` precisar mudar, criar arquivo novo `O1R1*Test.kt` (não editar runners históricos) e reinstalar só o `.test`.
3. **Células GREEN** (RED = evidência selada da T10-B, citar caminho; usar os runners T09b/T10-B existentes quando servirem):

| Célula | Condição | RED (T10-B) | GREEN exigido |
|---|---|---|---|
| G1 | vermelho, `tiny` instalado e inativo | `b2-tela-inativo` (“Transcrição ao vivo finalizada.”) | oferta de ativar visível; após aceitar, `Gravando` + `model_ready` + recibo |
| G2 | branco, `tiny` instalado e inativo | `b2-tela-inativo` (só texto) | oferta de ativar; após aceitar, gravação com recibo |
| G3 | vermelho, `v3Turbo` NPU com memória de falhas = 3 (estado atual do lab, **não zerar**) | `b3-turbo-npu-c4-*` | status visível com o motivo (“hardware NPU indisponível … FALHAS_CONSECUTIVAS”), nunca “finalizada” |
| G4 | vermelho e branco, `HYBRID` + `tiny` | `b2-hyb-tiny` (grava sem aviso) | recusa explícita com escolha CPU/NPU; sem job CPU automático; pref intacta até a escolha |
| G5 | vermelho, `base` NPU C4 | `b1-s08-tripla` vermelho (“Hardware: indisponível”) | cartão `NPU (HTP FP16)` igual ao recibo dos chunks |
| G6 | regressão: arquivo `base` CPU A→B (S01) e vermelho `base` CPU | `b1-s01-base-cpu` (OK) | continua OK, cartão `CPU` |

   Para cada célula: JSONL da sessão **puxado e arquivado** (não só o JSON do runner), `uiautomator dump` do status final, logcat filtrado incluindo tags `WhisperOrtHtp`/`WhisperOrtRoute`, `run_id` novo por tentativa.
4. Ao final, restaurar `active` e prefs ao estado do pré-voo pelo fluxo suportado e provar. `whisper_ort_htp.xml` **não** é alterado.

## D. Entregáveis

- Código + testes novos; `MODULE-MAP.md` atualizado para seams novos.
- `evidencias/O1-R1/`: `00-prevoo/`, `baseline/` (cópias + SHA), `patch-proprio.diff` (contra a baseline), `red/` (saídas dos testes falhando antes da correção), `gates/` (6 saídas + exit codes), `aparelho/` (G1–G6), `git-status-antes.txt`, `git-status-depois.txt`, `o1r1-ledger.jsonl`, `o1r1-checks.txt` (sem `check(..., True, ...)`), `INDEX.md`.
- `relatorios/RELATORIO-WHISPER-CORRECAO-O1-R1.md` com os **10 itens do §8**, em `## 1.` a `## 10.`:
  1. Resumo executivo e veredito por ficha (`CORRIGIDA_NO_LAB` / `PARCIAL` / `NAO_CORRIGIDA`).
  2. Estado inicial e final do aparelho e do lab (APKs/SHAs, `active`, prefs, memória HTP, térmica, armazenamento).
  3. O que foi executado, ficha a ficha e célula a célula (G1–G6), com status e motivo.
  4. Tabela RED → GREEN por ficha (teste, assert, saída antes/depois) e tabela das células de aparelho.
  5. Achados: fichas atualizadas, efeitos colaterais, defeito novo se surgir (com severidade e ficha nova; não editar fichas seladas).
  6. Comandos e exit codes reais (gates, builds, instalação, instrumentações).
  7. Desvios do prompt e por quê.
  8. Confirmações: anti-wipe, launcher intacto, zero publicação, WIP alheio preservado (diff da baseline), sem commit.
  9. Pendências para O1-R2 e para O2 (incluindo o que ficou de memória de falhas da HTP).
  10. Lista de arquivos produzidos + `manifestos/MANIFESTO-O1-R1.sha256` (re-hash após todas as gravações, validado 100 %).

**Pare ao entregar a O1-R1** e aguarde a revisão. Não iniciar O1-R2, não mexer em defaults, não instalar nada no launcher e não publicar.
