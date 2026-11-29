# ÍNDICE DE DEFEITOS — campanha `whisper/testes`

Catálogo único da campanha. **Nada aqui é corrigido nesta campanha** — o plano
(`planos/PLANO-TESTES-WHISPER.md` §1) separa diagnóstico de correção.

Severidade: **S1** bloqueia uso · **S2** resultado errado · **S3** degradação ·
**S4** cosmético.

| ID | Título | Sev. | Motor | Estado | Visto em | Ficha |
|---|---|---|---|---|---|---|
| `DEF-WCPP-001` | Parar normal do microfone vermelho termina como “parcial — pipeline recusou leitura” | S2 | Whisper.cpp | confirmado (código + lab) | semente · **T01** · **T04** (13/17 meio-fala, 0/73 EOF) | [DEF-WCPP-001.md](DEF-WCPP-001.md) |
| `DEF-WCPP-002` | Texto exibido possivelmente não é o da transcrição recém-feita | S2 | Whisper.cpp | **caracterizado na T03** (97 passos; o que reproduz 3/3 e o que não é bug) | relato · **T01** · **T03** | [DEF-WCPP-002.md](DEF-WCPP-002.md) |
| `DEF-WCPP-003` | Cartão do ao vivo mostra “Tempo de processamento” ao lado de “Ao vivo N s” sem explicar a diferença | S3 | Whisper.cpp | confirmado (código) | semente · **T01** · **T04** (95 reps, relógios consistentes) | [DEF-WCPP-003.md](DEF-WCPP-003.md) |
| `DEF-WCPP-004` | `tiny`/`base` produzem texto PT-BR de baixa qualidade | S3 | Whisper.cpp | **medido (WER/CER)** | semente · **T01** · **T04** (branco+vermelho) | [DEF-WCPP-004.md](DEF-WCPP-004.md) |
| `DEF-WCPP-005` | Chunk definitivo do CPU `base` no ao vivo com RTF ≈ 1 | S3 | Whisper.cpp | confirmado (R05/R06b) · **provado no ao vivo (T04)** | microfones R05/R06b · **T01** (contraste) · **T04** (provado no ao vivo) | [DEF-WCPP-005.md](DEF-WCPP-005.md) |
| `DEF-WCPP-006` | ANR `MainThread worked timeout` da ColorOS mata o processo do lab em células OpenCL | S3 | Whisper.cpp | **confirmado 5/5** (3 curtas + 2 longas) | **T02** | [DEF-WCPP-006.md](DEF-WCPP-006.md) |
| `DEF-ORT-001` | “Instale ou ative `<modelo>` no Onnx RT pelo fluxo de arquivo antes de gravar” | S1 | Onnx RT | **provado — causa raiz dupla** (ort-model separado dos ggml + `active` único que bloqueia branco/vermelho mesmo com o modelo instalado) · branco 4/4, troca IDENTIDADE 3/3+default, Pronto 4/4 | relato · **T07** (Tabs. 1–5, smoke 8/8) | [DEF-ORT-001.md](DEF-ORT-001.md) |
| `DEF-ORT-002` | `files/` do whisperlab pertence a root → provisão ORT oficial aborta com "espaço insuficiente" fictício | S2 | Onnx RT (provisão) | **provado e reparado no sandbox** (`chown` numérico 10534:10534 + `chmod 771`; 4 ORT falharam 0–1 ms, 3 passaram pós-reparo + turbo no retry) | **T07** | [DEF-ORT-002.md](DEF-ORT-002.md) |
| `DEF-WCPP-007` | LIMPAR limpa só a View; sessão/status/resumo sobrevivem e o Export entrega o texto anterior | S2 | Whisper.cpp | **confirmado 3/3** (`EXPORT_STALE`) | **T03** S04 | [DEF-WCPP-007.md](DEF-WCPP-007.md) |
| `DEF-WCPP-008` | Pós-`recreate()`: texto órfão sem sessão, com Export morto porém visível | S3 | Whisper.cpp | **confirmado 3/3** (`ARQUIVO≠TELA`) | T01 S7 · **T03** S06A | [DEF-WCPP-008.md](DEF-WCPP-008.md) |
| `DEF-WCPP-009` | Rotas ao vivo (vermelho/branco) sem sessão de arquivo: Export morre ou entrega arquivo obsoleto | S3 | Whisper.cpp | **confirmado 3/3** (`EXPORT≠TELA`/`ARQUIVO≠TELA`) | **T03** S08/S09 · **T04** (branco 22/22 coerente, sem re-teste de export) | [DEF-WCPP-009.md](DEF-WCPP-009.md) |
| `DEF-WCPP-010` | `output_file_name` oculto após o sucesso (ponto cego de verificação) | S4 | Whisper.cpp | **confirmado** (todos os passos pós-sucesso) | T01 obs. · **T03** | [DEF-WCPP-010.md](DEF-WCPP-010.md) |
| `DEF-WCPP-011` | Reparo de região retida reescreve trecho COMMITTED no ao vivo | S2 | Whisper.cpp | **aberto** — 47/95 reps (T03 S10 tinha 0/937) | **T04** | [DEF-WCPP-011.md](DEF-WCPP-011.md) |
| `DEF-WCPP-012` | `v3Turbo` ao vivo trava a main (main_stall) e não termina janela longa | S2 | Whisper.cpp | **aberto** — C4 VK medida (RTF≈15×, PSS 2,3 GB); C1 VK e C4 CPU censuradas | **T04** | [DEF-WCPP-012.md](DEF-WCPP-012.md) |
| `DEF-WCPP-013` | Modelo ausente/vazio/truncado/corrompido sem erro explícito (arquivo estaciona em “Mídia selecionada.”, live em “tiny pronto.”) | S2 | Whisper.cpp | **aberto** — 16/16, sem crash/ANR, restore 16/16 SHA OK | **T05** | [DEF-WCPP-013.md](DEF-WCPP-013.md) |
| `DEF-WCPP-014` | Alucinação sistemática em silêncio puro (todo modelo retorna rótulo de som: tiny `[MÚSICA]`, base `[MÚSICA DE FUNDO]`, small `[Som de fio]`, turbo `...`) | S3 | Whisper.cpp | **aberto** — 28/28 reps não-vazias, 4 modelos × CPU/Vulkan × 3 rotas | **T05** | [DEF-WCPP-014.md](DEF-WCPP-014.md) |

| `DEF-ORT-003` | Pedido `HYBRID` (`NPU→CPU`) em modelo menor cai para `CPU` no despacho sem recusa (`ROTA_INVALIDA` nunca surfada) | S2 | Onnx RT (roteamento) | **provado em runtime 2/2** (controle `tiny`×`HYBRID`: `rota_efetiva=CPU`, `fallback=true`, `SUCCESS` com mesmo `texto_sha` do `CPU`; `motivo_rota=admitido`) | **T08** (controle negativo) | [DEF-ORT-003.md](DEF-ORT-003.md) |

## Atualizações da T02

| ID | O que a T02 acrescentou |
|---|---|
| `DEF-WCPP-004` | **Quantificado**: `base` tem WER **0,526** no curto (pior dos quatro) e **0/6** de reconhecimento do marcador — ouve `ALFA-SETE` como `façete`. No **longo** inverte: WER 0,094, o melhor. Curto e longo têm **conteúdo diferente**, então a diferença não é só de duração. |
| `DEF-WCPP-002` | **Sem nova evidência de defeito**: o oráculo de 5 fontes ficou `OK` em **176/218** registros; os 42 restantes são `MARCADOR_AUSENTE` (26, todos `base` — erro de reconhecimento, não texto stale) e `VAZIO` (16, todos recusa/bloqueio). **Nenhum** `STALE`, `MISTURA` ou `ARQUIVO≠TELA` no caminho normal. |
| `DEF-WCPP-005` | **Não remedido** — a matriz da T02 é de arquivo pronto; o chunk definitivo ao vivo é escopo da T04. |
| `DEF-WCPP-006` | **Novo.** 5 ANRs, duas assinaturas de stack; a mais informativa mostra a main presa em `HardwareRenderer.nSyncAndDrawFrame` (contenção de GPU entre inferência OpenCL e compositor). Agravo: célula longa rodou 31,7 min e morreu **sem gravar amostra**. |

## Atualizações da T03

| ID | O que a T03 acrescentou |
|---|---|
| `DEF-WCPP-002` | **Caracterizado**: 97 passos, 70 `OK`; o caminho normal (A→B, troca de modelo/backend/idioma, bg/fg, morte e reabertura, arquivo↔live) **não** mistura texto. O que reproduz 3/3: retenção de clipboard (cancel/Limpar/restart), `EXPORT_STALE` pós-Limpar, `ARQUIVO≠TELA` pós-`recreate()`, `EXPORT≠TELA`/`ARQUIVO≠TELA` nas rotas vivas sem sessão. Negativos: sem `STALE`/`MISTURA`/`TRUNCADO`/`DUPLICADO`, sem callback tardio, 0 reescritas COMMITTED, sem `SCROLL_PUXADO`. |
| `DEF-WCPP-007` | **Novo.** LIMPAR limpa só a View; `lastSession`/status/resumo sobrevivem; Exportar entrega o texto anterior 3/3. |
| `DEF-WCPP-008` | **Novo** (T01 S7 confirmado 3/3 na S06A). Pós-`recreate()`: tela restaurada sem sessão; Copiar/Compartilhar OK, Exportar morto com botão visível. |
| `DEF-WCPP-009` | **Novo.** Rotas vermelho/branco sem sessão de arquivo: Export morre em silêncio ou entrega arquivo de job anterior 3/3. |
| `DEF-WCPP-010` | **Novo** (observação T01 promovida). `output_file_name` oculto após o sucesso em 100% dos passos; ponto cego de auditoria. |

## Atualizações da T04

| ID | O que a T04 acrescentou |
|---|---|
| `DEF-WCPP-001` | **Quantificado**: 13/17 (76 %) das paradas no meio da fala exibem o rótulo falso; 0/73 no EOF. Contradição cartão × status reproduzida. |
| `DEF-WCPP-003` | **Três relógios reconciliados em 95 reps**: eficiência = áudio/decode em 100 %; rótulos seguem ambíguos. |
| `DEF-WCPP-004` | **Branco**: tiny 0,105 · base 0,368 · small 0,211 · turbo 0,105. **Vermelho**: C1 WER≈1–1,3 (todos; ref desalinhada, ver nota T05); C5 tiny 0,24 / base 0,14 / small 0,07. |
| `DEF-WCPP-005` | **Provado no ao vivo**: base/CPU precisa de ~6,5 s de decode por janela; em C5, janelas curtas (C1/C2/C2_700) degradam 10× vs B0 (idx 10, stop 150–171 s). |
| `DEF-WCPP-009` | **Sem re-teste de export** (fora do escopo do runner); branco 22/22 com tela/clipboard/resumo coerentes. |
| `DEF-WCPP-011` | **Nova.** Reescritas COMMITTED em 47/95 reps (vs 0/937 na T03 S10): reparo de região retida + dreno final. |
| `DEF-WCPP-012` | **Nova.** Turbo ao vivo: RTF≈10–15×, 33 main_stall, PSS 2,3 GB; C1 VK e C4 CPU censuradas (teto do plano). |

## Atualizações da T05

| ID | O que a T05 acrescentou |
|---|---|
| `DEF-WCPP-013` | **Nova.** M1–M4 × arquivo/vermelho × CPU/Vulkan (16/16): sem crash/ANR/tombstone; arquivo estaciona em `Mídia selecionada.`, live em `tiny pronto.` (só o diálogo de download sinaliza); `isComplete` só-tamanho (`DownloadFileStorage.kt:8`) nunca valida conteúdo; restore 16/16 SHA OK. |
| `DEF-WCPP-014` | **Nova.** `F-SILENCIO` 28/28 reps não-vazias (4 modelos × CPU/Vulkan × arquivo/branco/vermelho): rótulo fixo por modelo; sem clássicos (`Obrigado` etc.); BRANCO rep2 = 2× rep1 (acúmulo; dialoga com `DEF-002/007`). |

## Atualizações da T07

| ID | O que a T07 acrescentou |
|---|---|
| `DEF-ORT-001` | **Provado (causa raiz dupla):** (A) `ort-model/` separado dos `ggml-*.bin` — branco 4/4 bloqueia com ggml presente e `ort-model` ausente; (B) `active` único por modelo — troca 3/3 + default retorna `Invalido(IDENTIDADE)` mesmo com `temVersaoInstalada=true` + `temPacote=true` (arquivo oferece ATIVAR, branco bloqueia, vermelho exige preparo via arquivo). `Pronto` 4/4, N1–N4 4/4 + recuperação 100 %, smoke arquivo 8/8 sem fallback (WER 0,211–0,368, Nref=19; VAD N/A em arquivo). Sem `DEF-ORT-003`: `temPacote×estado` é desenho (ponteiro `active` vs identidade), `ModeloNaoSuportado` nunca observado, zero fallback. |
| `DEF-ORT-002` | **Novo (S2).** `files/` root-owned abortava a provisão oficial dos 4 ORT com "espaço insuficiente" fictício (0–1 ms, 660 GB livres); reparo `chown 10534:10534 + chmod 771`; 3 passaram no retry + turbo no 2º retry (1× `SocketTimeout` transitório). |

## Atualizações da T08

| ID | O que a T08 acrescentou |
|---|---|
| `DEF-ORT-003` | **Novo (S2).** Controle `tiny`×`HYBRID`: o despacho converte `HYBRID→CPU` em silêncio (`effectiveParaModelo`, sem log) e transcreve com `SUCCESS`; `ROTA_INVALIDA` só existe no menu (opção desabilitada), nunca no despacho. Sem correção de código; tela com `HYBRID` herdado fica para a T09 (`tela=NAO_MEDIDO` aqui). |

## Atualizações da T09 (revisão; sem reexecução dos Blocos 2–5)

| ID | O que a T09/revisão acrescentou |
|---|---|
| `DEF-ORT-003` | Escopo corrigido: `v3Turbo × HYBRID` no ao vivo **honrou** `NPU→CPU` (`htp-cpu` em 100 % dos chunks; o `0/0/0` era bug do contador). `DEF-ORT-003` trata de **modelos menores** (`tiny`/`base`/`small`) herdando `HYBRID` — não testado na T09 (Bloco 1 falhou; `tela=NAO_MEDIDO`). |
| `DEF-WCPP-001/011` | **Não reproduzem no ORT** (107/107 `perdidas=0`, 0 reescritas `COMMITTED`). |
| `DEF-ORT-002` | Fechada como **`NAO_REPRODUZIDO NO LAB`** (paridade T09 §5.5). |

## Atualizações da T09b (em curso)

| ID | O que a T09b acrescentou |
|---|---|
| `DEF-ORT-001` | **Revalidado na tela (gatilho B):** com os 4 pacotes instalados não há bloqueio (`Pronto`/`Gravando` 3/3 por mic); branco com modelo inativo repete o bloqueio `Instale ou ative…` (2/3 modelos). |
| `DEF-ORT-003` | **Reproduzido no ORT, escopo arquivo:** `tiny`/`base`/`small` × `HYBRID` (arquivo) → `rota_efetiva=CPU` silenciosa com recibo (`b8-s01-hyb{tiny,base,small}-r1`). Na tela branca **não há conversão observável** (bloqueio por pacote inativo ou gravação; HYBRID ignorado). |
| `DEF-ORT-004` | **Novo (S2).** Loop determinístico `tiny × CPU × F-PAR-B` (444 palavras, WER 27,75 vs NPU 0,562 na T09). **Reproduzido no ORT 2/2 na T09b** (`b8-s01-tinycpu-r1/r2`, texto idêntico). |
| `DEF-ORT-005` | **Novo (S2, rascunho):** `v3Turbo × CPU` ao vivo com fila monotônica (`lag` p95 ~100 s, `stop` ~96 s). Insumo da T10 (sem célula T09b). |
| `DEF-ORT-006` | **Nova (S3/UI).** `Hardware: indisponível` no cartão-resumo ao vivo em 100 % das rotas ORT medidas (T09 `b4-turbo-hybrid-c5-r1` + T09b `b6-*` CPU/NPU; motor com recibo, só o rótulo mente). |
| `DEF-ORT-007` | **Candidato (S2, a confirmar na T10):** live NPU do `v3Turbo` não inicia em fixture longa (C1 75 s: 2× `sem Ouvindo` no host + 1 DEF + 1 check C4 lido no aparelho, pulls pendentes — aparelho caiu), enquanto C4 (28 s) transcreveu com fallback silencioso para CPU (recibo `cpu`, sem HTP). Base NPU abre normal nas mesmas condições. |
| `DEF-WCPP-007` | **Parcial no ORT** (S04: tela limpa + clip sentinela + novo job OK; resumo/export pós-limpar não medidos no runner — gap de instrumento). |
| `DEF-WCPP-008` | **Parcial no ORT** (S06 `v3Turbo` CPU: tela restaurada pós-`recreate`, job sobreviveu ao background/foreground; `lastSession`/Export pós-recreate e o `background` com job LONGO (freezer) sem prova nova — mesma barreira da T09). |
| `DEF-WCPP-009/010` | **Não revalidados no ORT** (S08/S09: texto íntegro por rota 3/3; `lastSession`/export/output_file_name não medidos no runner — gap de instrumento). |
| `DEF-WCPP-014` | **Reproduz no ORT** (Bloco 9: 28/28 não-vazio, textura própria — loops/frases vs rótulos de som; `base` loop 1 183 determinístico, `small` CPU >> NPU, `tiny` ver CPU loop vs NPU frase). |

## Observações que ainda NÃO são ficha

Registradas para não se perderem; só viram `DEF-*` quando reproduzidas com
evidência própria.

| Observação | Por que não é ficha ainda | Onde investigar |
|---|---|---|
| Células Vulkan falharam com `failed to attach` antes de rodar (2 de 2 na 1ª passagem) | é falha de **instrumentação/host**, não do produto; foi retentada | T01 §Desvios |
| `WhisperLabFixtureProvider` existia em código mas **não** estava registrado em manifesto algum → a rota de arquivo do lab morria com `No content provider` | é infraestrutura de **laboratório**, não comportamento de produção | corrigido em `app/src/whisperlab/AndroidManifest.xml` (T01) |
| Eficiência do cartão (`transcrito/decode`) é o inverso do RTF do plano (`t_transcribe/duração`) | definição de produto, não bug | T06 |
| **O produto libera o modelo ao fim de cada job** (`WhisperActivity.kt:3068`), então não existe "quente" no sentido de reuso de contexto: 218/218 repetições da T02 recarregaram | é **decisão de produto** (liberar memória), não defeito; o custo é a recarga de 190–3 010 ms por job | T06 (avaliar se vale manter o contexto entre jobs) |
| **`threads=8` é clampado para 7** (`threads_capacity=7`, `threads_avail_cpus=7`) | é **capacidade do aparelho**, não defeito; a T02 rotula `CLAMP` com o número efetivo | T06 (avaliar se a UI deve mostrar o efetivo) |
| **`tiny` satura em 4 threads** (6 e 8 threads pioram: 2 691 → 3 009 → 3 201 ms) | é característica do modelo pequeno, não bug | T06 (default de threads por modelo) |
