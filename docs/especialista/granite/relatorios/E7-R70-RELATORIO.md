# E7 R70 — pacote PC de P2 (micrografos `accuracy_level` 0..4 + emuladores) e portão de papel P8(a)

**26/11/2026 · F10 · tentativa `E7-R70-20261126` · status: concluída para revisão.**
Ordem: [PROMPT-GRANITE-E7-R70-20261126.md](../prompts/PROMPT-GRANITE-E7-R70-20261126.md) ·
Base: [parecer R69](../pareceres/PARECER-E7-R69-20261126.md) · [plano E7 §4](../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L52-L76) ·
[análise independente §4 e §7 P8(a)](../PROMPT-DESENVOLVIMENTO-EDITOR-GRANITE-20261126.txt).
**Só PC: zero ADB, sem build Android, sem instalação.** Host x86 ≠ ARM64 pinado.

## 1. Decisão

| Pergunta da rodada | Resposta | Base |
|---|---|---|
| 3 operadores reais extraídos (camada 6) | **sim** — q/gate/down, formas/B/scales conferidos | §2 |
| 15 micrografos acc 0..4 | **sim** — nível 0 com atributo omitido (igual ao original) | §2 |
| Entradas determinísticas M89/M130 | **sim** — 6 `A` FP16 seed 20261126 + SHAs | §2 |
| Emuladores NumPy + separabilidade | **sim** — FP32×INT8 `rel~6,5e-3` vs FP32×FP16 `rel~8e-4` (≈9×, ~1 ordem) | §3 |
| Sanidade host (wiring + controle +) | **sim** — 15/15 abrem; nível 0 ≈ FP32 em 1–2 LSBs | §4 |
| Contrato micro ARM64 | **selado** — controles +/− e critério ≥1,5× | [E7-R70-MICRO-ARM64.md](../evidencias/E7-R70/E7-R70-MICRO-ARM64.md) |
| Portão de papel P8(a) | **NÃO passa** — 2,0–4,2 s projetados vs teto ~2–3 s | §5 |
| Classificação | **pacote P2 pronto p/ micro ARM64; P8 recomendado encerrar no papel** | §6 |

## 2. Inventário (brutos em `D:/Projetos/granite-lab/build/E7-R70-resultados-20261126/p2-micros/`)

Operadores (grafo `6bbefb7b…` + dados `9e7102e3…`, `bits=8`, `block_size=128`, 3 entradas, sem `accuracy_level`):

| Operador | K×N | B (UINT8) | scales (FP16) |
|---|---|---|---|
| `layers.6/self_attn/q_proj/MatMul_Q8` | 2048×2048 | `[2048,16,128]` SHA `3a0b7b29…` | `[2048,16]` SHA `934bc99a…` |
| `layers.6/mlp/gate_proj/MatMul_Q8` | 2048×4096 | `[4096,16,128]` SHA `f61f97d8…` | `[4096,16]` SHA `517309ac…` |
| `layers.6/mlp/down_proj/MatMul_Q8` | 4096×2048 | `[2048,32,128]` SHA `62186ec1…` | `[2048,32]` SHA `5358abdb…` |

15 micros `…__acc{0..4}.onnx` (`A [1,M,K]` simbólico, FP16): acc0 **24 B menor** (atributo omitido, prova observável).
6 entradas `A_{q,gate,down}_M{89,130}_seed20261126.npy` (`standard_normal((1,M,K)).astype(fp16)*0.5`, ordem fixa q89/q130/gate89/gate130/down89/down130).
Manifesto: `p2-manifest.json` (alvos, micros, entradas com SHAs).

## 3. Separabilidade dos emuladores ([CSV](../evidencias/E7-R70/E7-R70-SEPARABILIDADE.csv) · [MD](../evidencias/E7-R70/E7-R70-SEPARABILIDADE.md))

| Par | `rel_fro` (6 células) | Leitura |
|---|---|---|
| FP32 vs INT8 (even/away) | 6,4–6,5e-3 | assinatura INT8 |
| FP32 vs FP16 | 7,2–9,4e-4 | assinatura FP16 |
| even vs away | 2,1–2,6e-4 | **indistinguível** (abaixo do ruído FP16) |

Separação INT8↔FP16 de **≈9× (~1 ordem), consistente nas 6 células** — suficiente como observável de despacho
(um nível que despache INT8 aparece a ~6,5e-3 do FP32; FP16 a ~8e-4). Ressalva honesta: não são "ordens de grandeza"
no plural; `max_abs` sobrepõe; convenção de arredondamento não se distingue nesta escala.
Zero point implícito 128 confirmado contra o contrato R60 (3 entradas, B UINT8, sem `zero_points`).

## 4. Sanidade host ORT 1.25.1 x86 ([log](../evidencias/E7-R70/logs/host_sanity.log))

- **15/15 micros abrem** em `CPUExecutionProvider` (inclui acc1..4; host aceita a faixa — o pinado valida 0–4 por string).
- **Controle positivo:** nível 0 (omitido) ≈ emulador FP32 nas 6 células: `max_abs ≤ 9,8e-4` (1–2 LSBs FP16), `rel_fro ~ 1e-5`.
- **Limite:** host não prova ganho, paridade ou kernel ARM64; só wiring + correção do emulador.

## 5. Portão de papel P8(a) ([conta](../evidencias/E7-R70/E7-R70-P8A.md))

- `.bin` medidos (selado E2-R3 `cache-info.json`): T400 **1.303.038.648 B**, T200c **1.301.854.904 B** (wrappers 851/855 B).
- Vazão: citadas 828 (T400/1574 ms) / 591 (T200/2202 ms) MB/s; observada R43/R69 (8 eventos `session/open`): **645–773 MB/s**.
- Extrapolação editor W8 (1.657.409.536 B × 1,0–1,5): **2,0 s** (canto extremo-otimista) a **4,2 s**; meio 2,45–3,68 s.
- **Veredito: NÃO passa** — só o canto extremo toca 2,0 s; o resto excede ~2–3 s. Editor HTP só faria sentido
  **residente**, competindo com o teto de 3 GiB (E2 R14: 3,93 GiB em JIT). Escala linear favorece o HTP (real tende a pior).

## 6. Próximo passo

Devolvido para parecer como **pacote P2 pronto** (micro ARM64 com janela/APK próprios) e **P8(a) reprovado**
(recomendação: encerrar P8 no papel; (b)–(d) só com decisão aceitando residência).
E8/E9 seguem fora; nenhuma variante promovida sem parecer. R43–R69, controle `e6r23/12`, F01, Whisper e SIG intactos.

## 7. Artefatos

[report.json](../evidencias/E7-R70/E7-R70-report.json) (schema v3 + validação positivo/negativo) ·
[manifesto](../evidencias/E7-R70/E7-R70-SHA256.txt) (report na 1ª linha, Markdown coberto) ·
[logs](../evidencias/E7-R70/logs/E7-R70-LOGS.md) (comandos + exit codes reais).
Brutos e micros: `D:/Projetos/granite-lab/build/E7-R70-resultados-20261126/`.
