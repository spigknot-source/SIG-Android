# E7 R73 — fechamento `acc0` FP16 nativo + editor W8 `accuracy_level=4` derivado (só PC, zero ADB)

**26/11/2026 · F10 · tentativa `E7-R73-20261126` · status: concluída para revisão.**
Ordem: [PROMPT-GRANITE-E7-R73-20261126.md](../prompts/PROMPT-GRANITE-E7-R73-20261126.md) ·
Base: [parecer R72](../pareceres/PARECER-E7-R72-20261126.md) ·
[plano E7 §4.1](../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L56-L67).
**Só PC, zero ADB: sem `adb`, sem build Android, sem instalação, sem pedido de janela.**
R43–R72, controle `e6r23/12`, F01, Whisper e SIG de produção preservados (só leitura + saídas novas da R73; `.data` pinado intacto `9e7102e3…`).
Todos os `.md`/`.json`/`.csv` em UTF-8. Brutos e `.onnx` derivado: `D:/Projetos/granite-lab/build/E7-R73-resultados-20261126/`.

## 1. Decisão

| Pergunta da rodada | Resposta | Base |
|---|---|---|
| Diagnóstico `acc0` nas 6 células | **FECHADO** — `true_FP16_FMA` escalar ao longo de `K` reproduz `Y0_ARM64` a 1,4–1,8e-3 (<< 6,5–9,0e-3 até FP32); `acc0..3` = acumulação FP16 nativa (`MlasHalfGemm`/`NEON FP16 FMLA`), não FP32 | §2, CSV |
| Razão `K=4096/K=2048` | **≈√2** — full-matrix R72 9,30/6,62e-3 = 1,40; subset R73 1,34 (`Y0`) e 1,35 (`true_FP16`) — ruído de acumulação escala com `√K` | §2 |
| Editor W8 `accuracy_level=4` derivado | **sim** — `editor-int8b-blk128-acc4.onnx` (2 227 877 B, SHA `68669a57…`), 281/281 `MatMulNBits=4`, 9138 nós / 643 inicializadores / 643 refs externas 100% iguais exceto o atributo; `.data` intacto `9e7102e3…` | §3, DIFF |
| Sanidade ORT host x86 | **sim** — `CPUExecutionProvider` `BASIC_OPT` 6T abre em 14,19 s, resolve o `.data` local, 2 entradas / 1 saída, 281 `acc4`; sem inferência pesada e sem extrapolar para ARM64 | §4 |
| APK P1 `E7-R68-candidato.apk` carrega `acc4` sem recompilar | **sim, via troca custodida do `.onnx`** — engine abre `File(dir, variante.onnx)`; registrar variante nova exigiria rebuild (vedado na R73) | §5 |
| Procedimento R74 P1+acc0 × P1+acc4 | **definido** — 2 pares AB/BA, 40 s, frio+quente, `VmHWM`, texto/vencedores/diff, com SHA antes/durante/depois e restauração; exige aprovação + janela exclusiva | §5 |
| Classificação | **diagnóstico acc0 selado; grafo acc4 pronto p/ piloto R74; P2/P5/E8/E9 inalterados; nada promovido** | §6 |

## 2. Fechamento formal do diagnóstico `acc0` (6 células, `true_FP16_FMA` no PC)

- Método (subset permitido pela ordem, `10 linhas × 128 colunas`): para cada célula, `A` (`A_<tag>_M<M>_K<K>` FP16) e `W=(B-128)*S` (FP16 exatos em FP32); referência FP32 `Yf32=(A_f64@W_f64).astype(f16)`; emulador `true_FP16_FMA` escalar `acc_{k+1}=round_f16(acc_k + a_k*w_k)` (FMA de arredondamento único por `k`, laço em `K` vetorizado no bloco `10×128`); `Y0` = `.f16` bruto `acc0` da R72; métrica `rel_fro=||X−Y||/||Y||` em f64. Saída: [DIAG](../evidencias/E7-R73/E7-R73-DIAG-ACC0.csv).
- Referência full-matrix R72 (30 células, mesmos `.f16`): `q/gate vs FP32 ≈6,61–6,63e-3`, `down vs FP32 ≈9,28–9,32e-3` (razão `9,30/6,62≈1,40 ≈ √2`). O subset R73 abaixo replica a mesma ordem de grandeza.

| op | M | K | N | subset | Y0 vs FP32 | true_FP16_FMA vs FP32 | Y0 vs true_FP16_FMA |
|---|---|---|---|---|---|---|---|
| q_proj | 89 | 2048 | 2048 | 10×128 | 6,529977e-03 | 6,425185e-03 | 1,414881e-03 |
| q_proj | 130 | 2048 | 2048 | 10×128 | 6,637010e-03 | 6,655363e-03 | 1,416220e-03 |
| gate_proj | 89 | 2048 | 4096 | 10×128 | 6,678907e-03 | 6,621367e-03 | 1,481292e-03 |
| gate_proj | 130 | 2048 | 4096 | 10×128 | 6,874283e-03 | 6,974421e-03 | 1,409705e-03 |
| down_proj | 89 | 4096 | 2048 | 10×128 | 9,039114e-03 | 9,120810e-03 | 1,717556e-03 |
| down_proj | 130 | 4096 | 2048 | 10×128 | 8,835490e-03 | 8,907173e-03 | 1,839260e-03 |

- Razões no subset: `Y0 K4096/K2048 = 8,937302e-03/6,680044e-03 = 1,3379`; `true_FP16 K4096/K2048 = 9,013992e-03/6,669084e-03 = 1,3516` (full-matrix R72 dá 1,40; ambos ≈√2=1,4142 dentro da variação do subset 10×128).
- Leitura: `Y0 vs true_FP16` (1,4–1,8e-3) é **~4–5× menor** que `Y0 vs FP32` (6,5–9,0e-3); o resíduo 1–2e-3 é a ordem da redução SIMD (`MlasHalfGemm`/NEON) contra o escalar — exatamente o fechamento previsto no parecer R72 (`6,58e-3` vs `6,63e-3`, `2,12e-3` na célula `q89`). **Controle positivo explicado: `acc0..3` no ORT 1.29.0 ARM64 é o caminho FP16 nativo, não acumulação FP32.** Sem `adb`; entradas sintéticas `seed 20261126` (não ativações da camada 6).

## 3. Derivação determinística do editor W8 `accuracy_level=4` (mesmo `.data` pinado)

- Entrada pinada (só leitura): `.onnx` `6bbefb7bf8c7b1ee018f4f1bde69c0c86efd4b61bb1b729a25e5ae567ed9ec60` (2 221 414 B) + `.data` `9e7102e306fc91026ffd180c13e2a0bc027cfec1870a6cfb00c0dc1427090ce2` (1 657 409 536 B) de `D:/Projetos/granite-lab/build/E7-R42-resultados-20261125/host/modelos/`. Carga com `load_external_data=False` (nenhum peso reescrito).
- Derivação (`host/derive_acc4.py`): fixar `accuracy_level=4` (int64) em **100% dos 281 nós `MatMulNBits`**; salvar em `editor-acc4/editor-int8b-blk128-acc4.onnx` mantendo exatamente o `external_data.location` original (`granite-4.1-nar-llm-int8b-blk128.onnx.data`, mesmos `offset`/`length`). Para checker/sanidade, **cópia** regular do `.data` na pasta de teste (o checker veta hardlink como `hardlink attack`); o original pinado não foi modificado (SHA antes=depois).
- Auditoria estrutural ([DIFF](../evidencias/E7-R73/E7-R73-DIFF-ONNX.txt)): `9138` nós totais (igual), `281/281 MatMulNBits=4` (orig `281 missing`; zero restantes), `643` inicializadores (igual), `643` refs externas (igual, location único `granite-4.1-nar-llm-int8b-blk128.onnx.data`), `2` inputs / `1` output (igual), **100% igualdade em tudo exceto `accuracy_level`**; `onnx.checker` ok com a cópia regular.
- Inventário: derivado `2 227 877 B`, SHA-256 `68669a578d4c8f35c37f2c7638beb432eb94a11094f76a6f5b7594de40085c68`; `.data` permanece `1 657 409 536 B`, SHA `9e7102e306fc91026ffd180c13e2a0bc027cfec1870a6cfb00c0dc1427090ce2`; bytes conferem com `GraniteNarLlm.OITO_BITS` (`1_657_409_536L`) e `.onnx` device (`2_221_414L`).

## 4. Sanidade no ORT host x86 (`CPUExecutionProvider`, `BASIC_OPT`)

- Abertura (`host/sanity_ort_r73.py`, ORT host `1.25.1`, 6T, `BASIC_OPT`): sessão criada em **14,19 s** com resolução do `.data` local — prova integridade do grafo + pesos externos. Sem inferência pesada; **sem extrapolação para ARM64** (kernel `1.29.0` ARM64 só será medido na R74).
- Contrato: inputs `inputs_embeds [1, sequence_length, 2048] tensor(float)`, `position_ids [1, sequence_length] tensor(int64)`; output `logits [?, sequence_length, 100352] tensor(float)`; `281 MatMulNBits` com `accuracy_level` distinto `[4]` no grafo carregado.

## 5. Auditoria do mecanismo de execução no APK P1 (`E7-R68-candidato.apk`, sem build/adb)

- APK: `D:/Projetos/granite-lab/build/E7-R68-resultados-20261126/E7-R68-candidato.apk` — **11 215 119 B**, SHA-256 `f6f3d4b880df782dd6461860b83ace066a145ca8c50aa31eaebc0cda4afdc251` (árvore limpa `lab-isolado/`, sem recompilar na R73).
- Seleção (R68 `lab-isolado`, lido sem build): `GraniteE6R1Bench.aplicarRota` chama `GraniteNarLlmSettings.select(activity, route.optString("llm_variant", "int8b-blk128"))` (l.315); `GraniteNarEngine.load` lê `GraniteNarLlmSettings.selected(context)` em `sessVariante` (ll.1936/1967); `llmPara` abre `criarSessao(dir, variante.onnx, …)` → `env.createSession(File(dir, fileName).absolutePath)` (ll.1779/1455), com `dir=packageDir=getExternalFilesDir/filesDir + "granite_nar_models"` (l.872); `arquivosComuns=[…, variante.onnx, variante.data, …]` (l.879) e `packageFiles=…+buckets` (l.890); troca de variante **fecha** a anterior (`fecharLlmEditor`, ll.1748–1808; reuso só se `llmVariante?.id==variante.id`, l.1755). Variante `OITO_BITS` (`id=int8b-blk128`, ll.485–495) define `onnx=granite-4.1-nar-llm-int8b-blk128.onnx` / `data=$onnx.data` (ll.441–444), tamanhos `2_221_414L` / `1_657_409_536L` (ll.973–974) — os mesmos pinos da R73. `GraniteNarLlmSettings` é só prefs (`selectedId/selected/select`, ll.20/28/35); o padrão é `FLOAT` (`PADRAO`, l.541).
- Resposta 1 — carrega `acc4` sem recompilar? **Sim, via troca custodida do arquivo `.onnx` no diretório de modelos** (mesmo `variant id`, mesmo `.data`): o engine resolve o grafo pelo **nome do arquivo da variante**, de modo que substituir `granite-4.1-nar-llm-int8b-blk128.onnx` pelo derivado (backup + SHA) troca o kernel sem tocar no código. **Não** via registro de variante nova (`id=int8b-blk128-acc4` exigiria editar `GraniteNarLlm.TODAS` + `TAMANHO_POR_ARQUIVO`/manifesto + rebuild — vedado na R73 e desnecessário, pois o `.data` é idêntico). Ressalva honesta: `downloadPlan/packageComplete` com manifesto publicado marcaria o `.onnx` trocado como pendente (`confereEstrito` falharia no SHA novo) — para bancada E6R1 isso não impede a abertura direta, mas exige restauração ao final para não poluir o pacote do usuário.
- Resposta 2 — procedimento exato, seguro e reversível para a **R74** (piloto `P1+acc0 × P1+acc4`, 2 pares AB/BA, 40 s, frio+quente, `VmHWM`, texto/vencedores/diff, só OnePlus 15, com aprovação + janela exclusiva; **não executar na R73**):
  1. Pré: APK P1 `f6f3d4b8…` instalado; `e6r23(12)`; `packageDir/granite_nar_models/` com o pacote íntegro; registrar `SHA-256` + `bytes` do `.onnx` original (`6bbefb7b…`, 2 221 414 B) e do `.data` (`9e7102e3…`, 1 657 409 536 B, só leitura); backup do `.onnx` original para fora do aparelho (ex.: `host/backup-r74/granite-4.1-nar-llm-int8b-blk128.onnx.orig`).
  2. Braço A (`P1+acc0`): garantir o `.onnx` original no lugar (SHA `6bbefb7b…`), matar o app (COLD), rodar a rota P1 fixada (`llm_variant=int8b-blk128`, `llm_cpu=true`, demais flags congeladas) no 40 s: 1ª execução **fria** (abre o editor, mede `open` + `run`, `editor_opens_por_wav=1`) + 2ª **quente** no mesmo processo; coletar recibo (`variant_id`, `session open/close`, `mem_marker` com `VmHWM/VmRSS/PSS`, `llm.run`, `editor_opens_por_wav`), texto/CTC/vencedores por trecho + diff de saída.
  3. Troca custodida: fechar o app; substituir **só** o `.onnx` por `editor-int8b-blk128-acc4.onnx` renomeado para `granite-4.1-nar-llm-int8b-blk128.onnx` (SHA esperado `68669a57…`, 2 227 877 B); **não tocar** no `.data` (reconferir `9e7102e3…` antes/durante/depois); registrar SHAs da troca no log.
  4. Braço B (`P1+acc4`): COLD de novo (a sessão anterior foi fechada na troca; `llmPara` abre o grafo novo no primeiro `llm.run`), repetir o mesmo 40 s frio+quente com a **mesma rota e semente**; coletar o mesmo recibo + diff contra o braço A (vencedores/IDs/CTC/texto, `run`, `open`, `VmHWM`). Espelhar em 2 pares AB/BA (ordem invertida no 2º par) para cancelar deriva térmica; AC ligado, bateria/temperatura (`≤36 °C`), `Launcher` em foco, `MemAvailable`/carga registrados como na R72.
  5. Restauração: fechar o app, repor o `.onnx` original (`6bbefb7b…`), reconferir `.data` (`9e7102e3…`), COLD de confirmação curta (pacote íntegro, `packageComplete` volta a passar), remover staging e liberar a trava. Critério de GO do piloto (a decidir na R74): ganho no `run` com `VmHWM ≤2.935.808 KiB` (teto `3.145.728 KiB`), `editor_opens_por_wav=1`, paridade de procedimento; qualidade/paridade (e F01 202 pares) continuam obrigatórias antes de qualquer promoção, pois `acc4` muda a numérica.

## 6. Veredito

**Diagnóstico `acc0` formalmente fechado nas 6 células (`true_FP16_FMA` ≈ `Y0_ARM64`, razão `√K`); grafo integral `acc4` derivado, íntegro e carregável no host; mecanismo P1 auditado e piloto R74 com procedimento custodido definido.** Nenhum kernel promovido na R73 (piloto de campo ainda exige aprovação + janela); **P2 permanece no estado da R72** (candidato `acc4` com GO técnico isolado mas veredito abortado pelos controles `acc0-3/acc9` — a R74 mede o editor integral, não redeclara o micro); **P5 não sobe; E8/E9 fora; F01/Whisper/SIG/controle `e6r23/12` preservados.**

## 7. Artefatos

[report.json](../evidencias/E7-R73/E7-R73-report.json) (schema v3 + validação positivo/negativo) ·
[manifesto](../evidencias/E7-R73/E7-R73-SHA256.txt) (`report.json` na 1ª linha, Markdown coberto) ·
[DIAG](../evidencias/E7-R73/E7-R73-DIAG-ACC0.csv) · [DIFF](../evidencias/E7-R73/E7-R73-DIFF-ONNX.txt) ·
[logs](../evidencias/E7-R73/logs/) (comandos + exit codes reais). Brutos e `.onnx` derivado: `D:/Projetos/granite-lab/build/E7-R73-resultados-20261126/` (inclui `editor-acc4/` com o `.onnx` + cópia local do `.data` só para teste).
