# E7 R71 — runner focal ARM64 de P2 (`p2_micro`, 15 micros + acc9) e sondagem offline de P3

**26/11/2026 · F10 · tentativa `E7-R71-20261126` · status: concluída para revisão.**
Ordem: [PROMPT-GRANITE-E7-R71-20261126.md](../prompts/PROMPT-GRANITE-E7-R71-20261126.md) ·
Base: [parecer R70](../pareceres/PARECER-E7-R70-20261126.md) ·
[contrato micro ARM64](../evidencias/E7-R70/E7-R70-MICRO-ARM64.md) ·
[plano E7 §4.1](../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L56-L67).
**Só PC, zero ADB: sem instalação, sem execução no aparelho, sem pedido de janela.**
`compilado ≠ medido no Android`; `host x86 ≠ ARM64 pinado`. R43–R70, controle
`e6r23/12`, F01, Whisper e SIG de produção preservados. Todos os `.md`/`.json`/`.csv` em UTF-8.

## 1. Decisão

| Pergunta da rodada | Resposta | Base |
|---|---|---|
| Controle negativo `acc9` | **sim** — do `acc1` q_proj, idêntico exceto `accuracy_level=9` (4 260 188 B, SHA `9d661480…`) | §2 |
| Runner focal `p2_micro` isolado | **sim** — `kind=p2_micro`, 15 micros × M89/M130 = 30 células + acc9, 1 sessão ORT por célula (`CPU`, 6T, `BASIC_OPT`), 3 warmup + 10 medidas, SHA + `.f16` da 1ª medida | §3 |
| Fluxo de transcrição intocado | **sim** — `NarEngine`/`EncoderTuning`/`TailFirstPlan` byte-idênticos a E7-R68 | [DIFF](../evidencias/E7-R71/E7-R71-DIFF.txt) |
| Testes JVM | **sim** — 15 novos + 29/29 `:app:`; 26/26 P1 verdes; 1 falha do core é pré-existente (R68) | [TESTES](../evidencias/E7-R71/E7-R71-TESTES-JVM.txt) |
| APK diagnóstico selado (3 `.so`) | **sim** — `E7-R71-p2-micro.apk` (11 232 759 B, SHA `6cb55d1c…`), pins ORT/JNI conferem | [AUDITORIA](../evidencias/E7-R71/E7-R71-AUDITORIA-SO.txt) |
| Sondagem offline P3 (PC) | **feita** — VERBOSE sem `prepack`; `disable_prepacking` inócuo (paridade bit a bit); nada serializado; pergunta ARM64 selada | [SONDAGEM](../evidencias/E7-R71/E7-R71-P3-SONDAGEM.md) |
| Classificação | **runner P2 pronto p/ micro ARM64; P3 com pergunta fechada p/ 1.29.0** | §6 |

## 2. Controle negativo `acc9` (brutos em `D:/Projetos/granite-lab/build/E7-R71-resultados-20261126/p2-micros-extra/`)

- `language_model__model__layers.6__self_attn__q_proj__MatMul_Q8__acc9.onnx`
  (4 260 188 B, SHA-256 `9d661480d3d139e4f3c82bfa648163e34bfcc9773ae1b4bb1599bf6172c48457`),
  gerado do `acc1` (SHA `c49e7d2b…`) com a única troca `accuracy_level: 1 → 9`
  (`K=2048 N=2048 bits=8 block_size=128` mantidos; `p2-micros-extra-manifest.json`
  registra base e SHAs). `E7-R70-…/p2-micros/` intacto.
- Entrada do runner empacotada em `p2-micro-input/`: 15 `.onnx` + `acc9` +
  6 `.f16` raw (payloads FP16 extraídos dos `A_*.npy`, SHAs `3fa784c8…`,
  `ad6b2898…`, `35c344a5…`, `f6da5827…`, `85782996…`, `882d498d…` conferindo com
  o `p2-manifest.json`) + `p2-micro-input-manifest.json` (16 SHAs de arquivo +
  6 SHAs de payload, formas e `accuracy`) + `p2-micro-plan.json` de exemplo.

## 3. Runner focal `p2_micro` (fontes em `lab-p2-micro/`)

- Novos: `GraniteP2MicroBench.kt` (bench: valida SHAs, abre 1 sessão
  `CPUExecutionProvider`/`BASIC_OPT`/6T por célula, `acc9` deve **falhar ao abrir**
  com a exceção exata registrada, 3 warmup + 10 medidas em
  `elapsedRealtimeNanos`, mediana, SHA-256 da saída FP16 com igualdade entre as
  10 medidas, `.f16` bruto da 1ª medida em `p2-micro-out/`, recibo
  `p2-micro-receipt.json` + `p2-micro-progress.jsonl`),
  `GraniteP2MicroSupport.kt` (suporte puro JVM: manifesto, SHA-256,
  mediana, payload FP16/`.npy` sem dependência externa, validação, esqueleto do
  recibo), `GraniteP2MicroTest.kt` (15 testes: manifesto/entradas, SHA,
  mediana/invariantes, recibo com rejeição `acc9` e não-determinismo);
  modificado só `GraniteLabActivity.kt` (fiação `p2-micro-plan.json` /
  extra `p2_micro_bench`).
- DIFF contra `E7-R68-…/lab-isolado/`: **fluxo de transcrição idêntico**
  (`GraniteNarEngine` SHA `e4158c62…`, `GraniteEncoderTuning` SHA `33cc31c9…`,
  `GraniteTailFirstPlan` SHA `1c1c8ade…` conferem); 3 novos + 1 modificado, 0 removidos.

## 4. Testes JVM e build

- `:app:testDebugUnitTest` **BUILD SUCCESSFUL**: 29/29 (15 `GraniteP2MicroTest` +
  7 `E6R23Bridge` + 3 `BenchCacheChecks` + 4 `E6CancelRetry`), 0 falhas.
- P1 `GraniteTailFirst*Test`: **26/26** (`Plan` 11 + `Telemetry` 4 + `Trace` 11).
- `:granite-core` completo: 247 testes, 1 falha **pré-existente**
  (`E2R13EditorBridgeTest`, `../../host/capturas-e5` ausente — idêntica na base
  R68; nenhum arquivo do core tocado, sem regressão).
- `:app:assembleDebug` **BUILD SUCCESSFUL** sem ADB; APK copiado para
  `E7-R71-p2-micro.apk` (11 232 759 B, SHA-256
  `6cb55d1cdda9315de277b660c137d94a85ba11819c9e9b8b9198bce5f4a234be`).
- Auditoria física (`auditar_so_r71.py`, exit 0): **exatamente 3 `.so`**
  (`libgranite_lab_heap.so` 5 272 B SHA `dc80d207…`,
  `libonnxruntime.so` SHA `f1caf5448b86fb5ab6584f26c219786dc3c807d20b2bc02667782c2dd3c7a32c`,
  `libonnxruntime4j_jni.so` SHA `2483a05bd68484eb6f68cca5e4ff505184d0fb94cc576ef59592cfe072bc0c6e`
  — o pin JNI do prompt trazia 62 hex (`…ef592c…`, sem `59`); o valor de 64 hex
  acima confere **byte a byte com o APK R68**, tratando-se de typo da ordem).

## 5. Sondagem offline de P3 ([detalhe](../evidencias/E7-R71/E7-R71-P3-SONDAGEM.md), ORT host 1.25.1, `down_proj__acc0`, M89)

1. **Padrão** (`BASIC_OPT`, 6T): `open+1run` 0,081 s, saída `[1,89,2048]`
   SHA `532430200a1b5f1d…`; `config_options: {}`; 0 menções a `prepack`;
   todos os nós em `CPUExecutionProvider`; kernel declara
   `Falling back to using unpacked compute mode … de-quantized to fp32 …
   MLAS doesn't have an optimized quantized kernel`.
2. **`session.disable_prepacking=1`**: chave registrada no log, **saída bit a
   bit idêntica** (paridade `True`); log inalterado (0 `prepack`) — inócua no host.
3. **`save_external_prepacked…=1` + `optimized_model_filepath`**: chave
   registrada; `p3-otimizado.onnx` escrito (8 520 148 B, +147 B) com
   **1 nó + 2 inicializadores byte-idênticos**; nenhum prepack externo em disco.
- **Conclusão honesta**: o host opera em fallback unpacked — nada há para
  desabilitar/serializar aqui. Pergunta exata para o **1.29.0 ARM64** (com este
  runner, no OnePlus 15): o VERBOSE mostra `prepack`/`packed` em vez do
  `Falling back … unpacked`? `disable_prepacking` muda log/`open+1º run`? o
  `save_external…` materializa pesos? Só o aparelho decide P3.

## 6. Próximo passo

Devolvido para parecer como **runner P2 selado** (micro ARM64 com janela/APK
próprios: 30 células + controle `acc9`, critério do contrato R70) e **P3 com
pergunta fechada para o 1.29.0**. `compilado ≠ medido no Android`;
`host x86 ≠ ARM64 pinado`. E8/E9 seguem fora; nada promovido sem parecer.

## 7. Artefatos

[report.json](../evidencias/E7-R71/E7-R71-report.json) (schema v3 + validação
positivo/negativo) ·
[manifesto](../evidencias/E7-R71/E7-R71-SHA256.txt) (`report.json` na 1ª linha,
Markdown coberto) · [logs](../evidencias/E7-R71/logs/) (comandos + exit codes reais).
Brutos e APK: `D:/Projetos/granite-lab/build/E7-R71-resultados-20261126/`.
