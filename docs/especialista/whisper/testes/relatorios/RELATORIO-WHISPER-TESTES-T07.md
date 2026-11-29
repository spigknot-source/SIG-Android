# RELATÓRIO — Rodada T07 · Diagnóstico do Bloqueio Onnx RT (`DEF-ORT-001`), Inventário Real e Provisionamento Oficial

**Data:** 2026-11-26 (America/Sao_Paulo) · **Executor:** agente IA executor da T07 (continuação)
**Aparelho:** PJA110 / SM8550, serial `100.114.88.45:5555` (CPH2747 apenas listado em `adb devices`, não usado) · **Transporte:** ADB Wi-Fi
**Revisão que liberou:** `revisoes/REVISAO-WHISPER-TESTES-T06.md` (Fase A encerrada)

> Este relatório segue literalmente os **10 itens numerados do §8 do plano**
> (`planos/PLANO-TESTES-WHISPER.md`). Todas as tabelas vêm dos JSONs/CSVs gerados
> pelo analisador (`scripts/t07_analisar.py` → `evidencias/T07/tabelas-t07.md`,
> `t07-checks.txt` **PASS 13/13**); nenhum número foi digitado à mão.
> Dado não medido = `NAO_MEDIDO` (regras 10–11); ausência de log ≠ evidência (regra 7).

---

## 1. Resumo executivo e veredito

**Veredito: T07 CUMPRIDA — `DEF-ORT-001` provado com causa raiz dupla, 4/4 pacotes ORT + NPU/QAIRT/nativas provisionados oficialmente, estados `Pronto`/`Invalido(IDENTIDADE)`/negativos N1–N4 e smoke 8/8 medidos; 1 ficha nova (`DEF-ORT-002` S2, ambiente); pronta para revisão antes da T08.**

- **Bloco 1 (diagnóstico, pré-provisão):** sondas 7/7 (`tiny`/`base`/`small`/`v3Turbo` + `null`/`""`→turbo legado + `"medium"`→`null`); branco 4/4 reproduz o texto exato do relato mesmo com `ggml-*.bin` presente; arquivo 4/4 abre `oferecerDownloadModeloOrt`; vermelho 4/4 recusa `nativo ORT indisponível` (nativas ainda ausentes no lab). Sem Activity flaky.
- **Bloco 2 (provisão oficial, só `whisperlab`):** nativas-v15 (20 arqs), QAIRT v1 (14), NPU float v1 (16), NPU turbo v3 (8), NPU W8A16 small v1 (13) — SHA 100 % conferidos. Os 4 ORT abortaram na 1ª passagem em 0–1 ms com "espaço insuficiente" fictício (660 GB livres) → causa provada: `files/` root-owned → reparo `chown 10534:10534 + chmod 771` → tiny/base/small OK no retry; turbo falhou 1× por `SocketTimeoutException` (rede HF, transitório) e passou no 2º retry. → **`DEF-ORT-002` (S2)**.
- **Bloco 3 (estados + smoke):** `Pronto` 4/4; troca com `active=tiny` → 3/3 `Invalido(IDENTIDADE)` mesmo com `temVersaoInstalada=true` + `temPacote=true` (arquivo oferece ATIVAR, branco bloqueia, vermelho exige preparo via arquivo) + default 1/1; negativos N1–N4 4/4 não-`Pronto` com recuperação 100 % (SHA igual ao backup); smoke arquivo 8/8 (CPU + NPU FP16/W8A16 por modelo) sem nenhum fallback, WER 0,211–0,368 (Nref=19).
- **Causa raiz dupla do `DEF-ORT-001` (provada):** (1) `ort-model/` é separado dos `ggml-*.bin` — `estado()` retorna `Ausente` mesmo com ggml presente; (2) `active` único por modelo — `IDENTIDADE` bloqueia branco/vermelho mesmo com o modelo pedido já instalado e validado em `versions/`.

## 2. Estado inicial e final do aparelho

**Inicial** (`evidencias/T07/00-prevoo/` + `01-inventario-inicial/`):

| Item | Estado inicial |
|---|---|
| Aparelho/conexão | PJA110, `100.114.88.45:5555` (`adb-connect.txt`: already connected); CPH2747 listado, não usado |
| APKs | launcher `versionName=1.519` / `versionCode=82` (`pkg-launcher.txt`); lab `1.519-lab` / 82 (`pkg-whisperlab.txt`) |
| Nativas v15 | presentes no launcher (`libonnxruntime.so`, `libonnxruntime4j_jni.so`, `libsig_whisper.so` …); ausentes no lab (só `whisperlab-libs/` com `libc++`, `libomp`, `libsig_whisper`) |
| `.so` efetiva | v15 `e937ed6b…9e0723` (plano §2; conferida em `provisao.jsonl`) |
| `ggml-*.bin` | 4 presentes nos dois pacotes (`ggml-models.txt`): tiny 77691713, base 147951465, small 487601967, turbo 1624555275 B |
| `files/ort-model/` | ausente nos dois pacotes (`ort-model.txt`: `No such file or directory`, RC=1) |
| NPU/QAIRT | ausentes nos dois pacotes (`npu-qairt.txt`: `No such file or directory`) |
| Prefs `whisper` | launcher: `whisper_engine_cpp=false`, `flash_attention=false`; lab: `cpp=true`, `beam=5`, `best_of=5`, `threads=4`, `vad_mode=none` |
| Bateria/armazenamento | nível 100 %, temp 25,3 °C (`battery.txt`); `/data` 647 GB livres (`df.txt`) |
| Git | HEAD `4bf079e1060b1c0e49fba5853d0bb0e275731186` + WIP alheio extenso (`git-status-antes.txt`) |

**Final:** mesmos APKs (launcher só lido; `install -r` só no lab/`.test`); 4 ORT `Pronto` com `active` = turbo `773ded06d55ed782` (`comandos-t07b3.txt` item 9); nativas-v15 + QAIRT v1 + NPU float v1 (tiny/base) + NPU W8A16 small v1 + NPU turbo v3 ponta-a-ponta; prefs `whisper` do lab restauradas (`hardware=null`, `threads=4`, `cpp=true`); backup `files/ort-model-backup-t07b3` removido (limpeza OK); bateria 100 %, `dataLivreMB` 658789–658790 nos gates; sem tombstone novo. Nenhum commit, publicação ou wipe.

## 3. O que foi executado, célula por célula

Legenda: `PASS` = evidência conforme o esperado · `FAIL` = divergência (abre ficha) · `RECUSADO` = rota recusou por desenho · `BLOQUEADO` = impedido por ambiente.

| Bloco | Célula(s) | Cena | Resultado |
|---|---|---|---|
| B1 | 7 sondas (`T07SONDA`) | `modeloParaPedido`: `tiny`/`base`/`small`/`v3Turbo`, `null`/`""`→turbo, `"medium"`→`null`; + `conjuntoPara` (5 arqs), `identity` (rev `ff417702`/`1846881b`/`36050c46`/`360ebcde`), `contratoDe` (FLOAT_FP16/80/CPU,NPU; turbo W8A16/128/CPU,NPU,NPU_CPU), `estado`±default, `temPacote`, `temVersaoInstalada` | **PASS** — 7/7 linhas em `logcat-bloco1.txt`; sem Activity flaky |
| B1 | branco × 4 modelos | ORT selecionado, ggml presente, `ort-model` ausente → status exato `Instale ou ative <modelo> no Onnx RT pelo fluxo de arquivo antes de gravar.` | **PASS** (reprodução do relato 4/4 — o dado que prova o defeito) |
| B1 | arquivo × 4 modelos | `F-CURTO.wav`, mesmo estado → diálogo `oferecerDownloadModeloOrt` (título `Modelo ORT não instalado`), zero fallback p/ Whisper.cpp | **PASS** 4/4 |
| B1 | vermelho × 4 modelos | mesmo estado, nativas ainda ausentes no lab → `IllegalStateException: nativo ORT indisponível no ao vivo: Dependências do SIG não instaladas.` | **PASS** 4/4 (recusa explícita, sem fallback) |
| B2 | nativas-v15 + QAIRT v1 + NPU (float/turbo/W8A16-small) | instalação oficial no lab + SHA por basename | **PASS** — 20/20, 14/14, 16/16, 8/8, 13/13 conferem (`tabelas-t07.md` Tab. 4); `ms=NAO_MEDIDO` onde o buffer rotacionou |
| B2 | ORT tiny/base/small/turbo 1ª passagem | `baixarDoModelo` → `Falhou("espaço livre insuficiente …")` em 0–1 ms com 660 GB livres | **BLOQUEADO** 4/4 (ambiente: `files/` root-owned) → `DEF-ORT-002` |
| B2 | ORT tiny/base/small retry pós-reparo | após `chown 10534:10534` + `chmod 771` em `files/` | **PASS** — OK em 23 s / 36 s / 317 s |
| B2 | ORT turbo retry 1 | `SocketTimeoutException` em `decoder_with_past` após 497 s (rede HF, transitório) | **FAIL** transitório de rede (não é defeito de produto; sem ficha) |
| B2 | ORT turbo retry 2 | mesma célula, `logcat -c` antes; adbd oscilou 2× no cliente, teste seguiu no aparelho | **PASS** — `PRONTO vk=773ded06d55ed782` |
| B3 | `pronto4de4` | ativar cada modelo → `estado()==Pronto(versionKey)` 4/4 | **PASS** |
| B3 | `trocaModeloInstalado` (+default) | `active=tiny`, pedir base/small/turbo: `temVersaoInstalada=true`, `temPacote=true`, mas `estado=Invalido(IDENTIDADE)`; default sem arg → `Invalido(IDENTIDADE)` (pede turbo) | **PASS** 3/3 + 1/1 (2º gatilho do defeito provado) |
| B3 | `negativosN1N4` | N1 `ATIVO_INVALIDO`, N2 `SEM_MARCADOR`, N3 `MARCADOR` ilegível, N4 `FINGERPRINT` → 4/4 não-`Pronto`; recuperação `Pronto(a76c7fc77498b3f2)` + `sha_igual_backup=True`; backup 6 arqs `sha_ok` | **PASS** 4/4 + recuperação 100 % |
| B3 | `smoke8Celulas` (arquivo, `F-CURTO.wav`, pt, threads=4) | 4 modelos × {CPU, NPU}; rota efetiva provada por recibo (`ort-route-…/1–8`); sem `FALLBACK_CPU` | **PASS** 8/8 |

## 4. Tabelas de métricas

Fonte: `evidencias/T07/tabelas-t07.md` (geradas por `scripts/t07_analisar.py`; `t07-checks.txt` **PASS 13/13**). Links por tabela:

- **Tab. 1 — sondas** (7 linhas: 4 rótulos + `null`/`""`→turbo + `"medium"`→`null`): mapeamento, conjunto (5 arqs), identidade, contrato (tipo/mel/rotas) e `estado`/`temPacote`/`temVersaoInstalada` — todos `Ausente`/`false` no Bloco 1.
- **Tab. 2 — branco 4/4** (`pronto=false`): texto exato por modelo — `Instale ou ative <modelo> no Onnx RT pelo fluxo de arquivo antes de gravar.`
- **Tab. 3 — contraste arquivo/vermelho 4/4** (nativo ORT indisponível, antes): `temPacote=false`, `temVersao=false`; arquivo → `oferecerDownloadModeloOrt`; vermelho → `IllegalStateException: nativo ORT indisponível no ao vivo…`.
- **Tab. 4 — provisão** (9 grupos): nativas-v15 20 arqs 148774808 B; npu-float 16 arqs 318908455 B; npu-turbo 8 arqs 987240490 B (`ms=684477`); npu-w8a16-small 13 arqs 339514050 B; ORT tiny 141693760 B (`ms_download=22808;ms_install=305`), base 255254054 B (35105/545), small 782017316 B (314413/1809), turbo 3024175970 B (665713/56252) — 5/6 conferem por grupo ORT; qairt-v1 14 arqs 147586331 B. Demais `ms=NAO_MEDIDO` (buffer rotacionou — regra 11).
- **Tab. 5 — estados**: `Pronto` 4/4 (`a76c7fc77498b3f2`, `f05b732a9354673f`, `c760dea0017aa666`, `773ded06d55ed782`); troca IDENTIDADE 3/3 (arquivo → `oferecerAtivarModeloOrt`; branco → bloqueio; vermelho → `Prepare o pacote … pela transcrição de arquivo`) + troca-default 1/1.
- **Tab. 6 — negativos N1–N4** (4/4 não-`Pronto`) + recuperação `Pronto` (`sha_igual_backup=True`) + backup 6 arqs `sha_ok`.
- **Tab. 7 — smoke 8/8** (arquivo; ref normalizada `registro do plantao de hoje ocorrencia na rua das acacias duzentos e quarenta codigo alfa sete confirmado no despacho`, Nref=19; WER minúsculas/sem pontuação/dígitos→extenso pt-BR; RTF = `t_total/12.090s`):

| modelo | hw pedido | rota efetiva | t_total_ms | RTF | WER (erros/Nref) |
|---|---|---|---|---:|---:|---|
| whisper-tiny | CPU | CPU | 2353 | 0,195 | 0,368 (7/19) |
| whisper-tiny | NPU | NPU FP16 | 1260 | 0,104 | 0,316 (6/19) |
| whisper-base | CPU | CPU | 1869 | 0,155 | 0,263 (5/19) |
| whisper-base | NPU | NPU FP16 | 1673 | 0,138 | 0,263 (5/19) |
| whisper-small | CPU | CPU | 3729 | 0,308 | 0,316 (6/19) |
| whisper-small | NPU | NPU W8A16 | 2957 | 0,245 | 0,368 (7/19) |
| whisper-large-v3-turbo | CPU | CPU | 9767 | 0,808 | 0,263 (5/19) |
| whisper-large-v3-turbo | NPU | NPU W8A16 | 2282 | 0,189 | 0,211 (4/19) |

**Classe `DENTRO`/`FORA`/`NAO_MEDIDO` (§6.4.1) e perfil VAD (§6.4.3):** o smoke T07 é **rota de arquivo** — não há classe live aplicável (`DENTRO`/`FORA` exigem célula ao vivo com B0; aqui `NAO_MEDIDO` por desenho, não por falha) e **perfil VAD é N/A em arquivo** (VAD só existe no ao vivo). Coluna `tela=NAO_MEDIDO` nas 8 células (despachador headless `despacharOrtParaTeste`, sem leitura de widget — motivo registrado no JSONL).

## 5. Achados (defeitos)

| ID | Título | Sev. | Estado após T07 | Ficha |
|---|---|---|---|---|
| `DEF-ORT-001` | `Instale ou ative <modelo> no Onnx RT pelo fluxo de arquivo antes de gravar` | S1 | **PROVADO** — causa raiz dupla (ver §1 e ficha) | [DEF-ORT-001.md](../defeitos/DEF-ORT-001.md) |
| `DEF-ORT-002` | `files/` do whisperlab pertence a root → provisionamento ORT oficial aborta com "espaço insuficiente" fictício | S2 | **NOVO** — provado e reparado no sandbox (ver ficha) | [DEF-ORT-002.md](../defeitos/DEF-ORT-002.md) |

**Por que não há `DEF-ORT-003`:** (a) `temPacote(true)` × `estado(Invalido)` na troca **não é divergência** — `temPacote` é checagem leve do ponteiro `active` (`WhisperOrtRoute.kt:297-300`), o `estado` valida a identidade do modelo pedido (`WhisperOrtPackageFlow.kt:59-75`); comportamento por desenho, provado 3/3. (b) `oferecerModeloNaoSuportado`/`ModeloNaoSuportado` **nunca observado** — o pedido desconhecido `"medium"` retornou `modelo=null` com `estadoDefault=Ausente` (Tab. 1), sem forçar turbo. (c) **Zero fallback silencioso** — smoke 8/8 sem `FALLBACK_CPU` (`t07-checks.txt`), rotas efetivas = pedidas.

## 6. Comandos executados relevantes e exit codes

- Analisador: `python docs/especialista/whisper/testes/scripts/t07_analisar.py` → exit 0, `resultado: PASS (13/13)` (`t07-checks.txt`).
- Bloco 1: instrumentação no lab + `logcat -d` → `logcat-bloco1.txt` (19 linhas: 4 contraste + 7 sondas + 2 avisos de espelho + 1 resumo + 4 branco + cabeçalho); espelhos em `filesDir` indisponíveis (EACCES/ENOENT — §7). Sem Activity flaky.
- Bloco 2 (`comandos-t07b2.txt`): `./gradlew -PwhisperLab=true :app:assembleWhisperlabDebugAndroidTest` → RC=0 final (2 falhas intermediárias em teste novo: comentário aninhado `/*`, lambda sem nome); `install -r` lab + teste → RC=0/0 (Success); `am instrument …T07OrtBloco2Test` (10 testes, 952 s) → RC=0 do adb, 6 PASS + 4 FAIL (ORT espaço-fictício); `stat -f files` → RC=0 (168918686 blocos × 4096 ≈ 661 GB); `logcat -d | Select-String T07B2` → RC=0 (22 linhas sobreviventes — buffer rotacionou); retry `#b2OrtTiny/Base/Small` → RC=0/0/0; `#b2OrtTurbo` 1ª → falha de teste (`SocketTimeoutException`, 497 s); retry `#b2OrtTurbo` → RC=0 (`PRONTO vk=773ded06d55ed782`); `ls/cat/sha256sum` de verificação → RC=0.
- Bloco 3 (`comandos-t07b3.txt`): build → RC=0 final (2 falhas intermediárias: KDoc com `main/**`, `Recibo.outcome`→`generation`); `install -r` → RC=0/0; `logcat -G 32M` → RC=0; classe cheia `T07OrtBloco3Test` OK (4 tests, 28,33 s) mas evidência parcial rotacionada → re-rodadas por método (`#pronto4de4`, `#trocaModeloInstalado`, `#negativosN1N4` OK; `#smoke8Celulas` OK 26,8 s) → RC=0 todas; `cat active` = turbo RC=0; `ls …-backup-t07b3` → RC=1 esperado (limpeza OK).
- Reparo ambiente (Bloco 2, aplicado pelo lead): `su -c 'chown 10534:10534 files files/whisperlab-libs; chmod 771 files'` + validação `mkdir/rmdir probe-ort-t07b2` → `MKDIR_OK`/`RMDIR_OK` (`reparo-files-root.txt`).

## 7. Desvios do prompt e porquê

1. **Sem Activity flaky no Bloco 1** — as 7 sondas + 4 brancos + 4 contrastes saíram na mesma passada instrumentada, sem re-tentativa de UI.
2. **`files/` root-owned reparado** — `drwxr-xr-x root root` (imagem de 2026-11-24) negava `mkdir` ao UID do app e da instrumentação; reparo com `chown` **numérico** `10534:10534` (= `u0_a534`) + `chmod 771` (padrão `no_backup` do app), sem tocar em SELinux/partições; retomada só dos 4 ORT (idempotentes).
3. **Turbo 1× `SocketTimeoutException`** em `decoder_with_past` após 497 s (rede HF, transitório) → retry com `logcat -c` antes passou; adbd oscilou 2× ("waiting for device" no cliente) com o teste seguindo no aparelho — sem impacto no resultado.
4. **Logcat rotacionou 1× por bloco** — Bloco 2: só 22 linhas `T07B2` sobreviveram (progresso verboso); Bloco 3: só a cauda sobreviveu à 1ª coleta → buffer ampliado (`logcat -G 32M`) + re-rodadas por método com extração imediata; `ms=NAO_MEDIDO` onde o tempo se perdeu (regra 11), SHAs refeitos no host.
5. **Espelhos EACCES** — escrita de `t07-bloco1-sondas.jsonl` no `filesDir` do alvo negada (`EACCES`, mesmo root-cause do item 2) e `.test` com `ENOENT`; logcat promovido a fonte primária (regra 7 respeitada: espelho ausente ≠ evidência).

## 8. Confirmações

- **Anti-wipe:** nenhum `adb uninstall`, `pm clear` ou `connectedDebugAndroidTest`/`connectedAndroidTest` contra `br.gov.sp.pcsp.launcher` (só `install -r` no `whisperlab`/`.test`).
- **Zero alteração de produção:** nenhuma edição em `app/src/main/**` (código novo só em `app/src/androidTest/**` do lab + scripts/documentos da campanha).
- **Zero publicação:** nada no R2/GitHub, nenhuma release assinada, nenhum commit/push (o `git-status-depois.txt` e o `MANIFESTO-T07.sha256` ficam com o lead, por último).
- **WIP alheio preservado:** `git-status-antes.txt` capturado antes de qualquer arquivo da T07 (HEAD `4bf079e…`, WIP listado integralmente); diff da rodada restrito a teste/scripts/documentos da campanha.

## 9. Pendências e sugestões para a próxima rodada (T08)

1. **T08 — benchmark de velocidade ORT** (mesmo protocolo da T02: 4 modelos × {CPU, NPU} × {curto, longo} × {frio, quente}) **acrescido da prova do backend/EP efetivo por célula** (CPU EP × HTP/NPU em runtime, recibo por célula) — sem fallback silencioso (regra 10); usar os pacotes `Pronto` deixados pela T07 (`active` final = turbo).
2. **T09** — integridade de texto + microfones branco/vermelho no ORT com a bateria §6.4 (matriz de perfis, paridade `LiveSegmentTime`/streaming/`previewCancelled`, telemetria equivalente).
3. **Produto (campanha de correção, não T08):** avaliar (a) ativação assistida no branco quando `temVersaoInstalada=true` (hoje só o arquivo oferece `oferecerAtivarModeloOrt`); (b) mensagem de espaço do instalador distinguir `usableSpace==0` por path inexistente de disco cheio (`DEF-ORT-002`).
4. Revalidar no início da T08: `active` ainda = turbo, SHAs dos 4 `pacote-validado.json`, gates térmico/espaço.

## 10. Lista de arquivos produzidos (+ manifesto)

**Escritos nesta rodada (conteúdo — esta entrega):**

- `docs/especialista/whisper/testes/relatorios/RELATORIO-WHISPER-TESTES-T07.md` (este arquivo)
- `docs/especialista/whisper/testes/defeitos/DEF-ORT-001.md` (atualizada: causa raiz dupla provada)
- `docs/especialista/whisper/testes/defeitos/DEF-ORT-002.md` (nova: `files/` root-owned)
- `docs/especialista/whisper/testes/defeitos/INDICE-DEFEITOS.md` (atualizado: linha `DEF-ORT-001` + linha `DEF-ORT-002` + seção T07)

**Evidências já presentes (base desta rodada, geradas pelos blocos — sem números digitados aqui):**

- `docs/especialista/whisper/testes/evidencias/T07/tabelas-t07.md` + `t07-checks.txt` (analisador, PASS 13/13)
- `docs/especialista/whisper/testes/evidencias/T07/00-prevoo/` (`git-status-antes.txt`, `adb-connect.txt`, `adb-devices.txt`, `battery.txt`, `df.txt`, `pkg-launcher.txt`, `pkg-whisperlab.txt`, `pm-path.txt`)
- `docs/especialista/whisper/testes/evidencias/T07/01-inventario-inicial/` (`files-list.txt`, `ggml-models.txt`, `nativas.txt`, `no-backup.txt`, `npu-qairt.txt`, `ort-model.txt`, `prefs-*.xml`)
- `docs/especialista/whisper/testes/evidencias/T07/02-bloco1-diagnostico/` (`logcat-bloco1.txt`)
- `docs/especialista/whisper/testes/evidencias/T07/03-inventario-pos-provisao/` (`comandos-t07b2.txt`, `reparo-files-root.txt`, `DEF-ORT-FILESDIR-ROOT-proposta.txt`, `provisao.jsonl`, `logcat-T07B2-ort-rerun.txt`)
- `docs/especialista/whisper/testes/evidencias/T07/04-bloco3-estados-e-smoke/` (`comandos-t07b3.txt`, `estados.jsonl`, `negativos.jsonl`, `smoke.jsonl`, `smoke.csv`, `logcat-t07b3-*.txt`, `thermal-pre-smoke.txt`)
- `docs/especialista/whisper/testes/scripts/t07_analisar.py` (gerador das tabelas)

**NÃO gerados nesta entrega (ficam com o lead, por último):** `evidencias/T07/INDEX.md`, `evidencias/T07/git-status-depois.txt`, `manifestos/MANIFESTO-T07.sha256`.
