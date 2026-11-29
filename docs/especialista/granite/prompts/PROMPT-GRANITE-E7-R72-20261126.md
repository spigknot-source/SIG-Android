# Granite Lab — E7 R72: medição diagnóstica P2 micro ARM64 (`accuracy_level` 0..4 + `acc9`) no OnePlus 15

> **PRÉ-REQUISITO OBRIGATÓRIO:** só execute esta ordem após aprovação explícita de Gustavo do APK diagnóstico `E7-R71-p2-micro.apk` (`SHA-256 6cb55d1cdda9315de277b660c137d94a85ba11819c9e9b8b9198bce5f4a234be`, `11.232.759 B`) e confirmação de janela exclusiva no OnePlus 15 CPH2747 (`100.108.27.64:5555`). Nunca toque no PJA110 do Whisper.

Primeiro crie `todo_write`: validar pinos/trava/ambiente, fazer backup do `base.apk` e instalar `E7-R71-p2-micro.apk`, transferir `p2-micro-input/` e executar `p2_micro` (controle `acc9` + 30 células), puxar recibo e 30 saídas `.f16`, restaurar controle `e6r23/12`, confrontar saídas ARM64 contra os 4 emuladores NumPy da R70 e selar o pacote. **F10 · tentativa `E7-R72-20261126` · diagnóstico focal ARM64 de P2 (UTF-8 em todos os `.md`/`.json`/`.csv`).** Base: [parecer R71](<../pareceres/PARECER-E7-R71-20261126.md>), [contrato micro ARM64](<../evidencias/E7-R70/E7-R70-MICRO-ARM64.md>) e [plano E7 §4.1](<../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L56-L67>).

## 1. Pinos, custódia do aparelho e pré-checagens

- **Aparelho:** OnePlus 15 CPH2747 (`100.108.27.64:5555`), trava exclusiva `D:/Projetos/granite-lab/build/.travas-e7/aparelho-100_108_27_64_5555.lock`.
- **Backup e restauração obrigatórios:** fazer backup + `sha256sum` do `base.apk` atual antes de instalar; ao final (inclusive em erro ou aborto), reinstalar o controle `e6r23/12` (`11.195.563 B`, SHA `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4`) e confirmar `sha256sum` pós-restauração no dispositivo.
- **APK único (proibido recompilar):** `D:/Projetos/granite-lab/build/E7-R71-resultados-20261126/E7-R71-p2-micro.apk`, conferindo SHA `6cb55d1cdda9315de277b660c137d94a85ba11819c9e9b8b9198bce5f4a234be` no PC e no `base.apk` pós-`adb install`.
- **Condições ambientais:** AC ligado, Lab em foco, bateria ≤36 °C antes do disparo; registrar temperatura e bateria antes e depois.
- **Entradas pinadas:** `D:/Projetos/granite-lab/build/E7-R71-resultados-20261126/p2-micro-input/` (15 `.onnx` `acc0..4` + `acc9` + 6 `.f16` + `p2-micro-input-manifest.json`), conferidas por SHA-256 pelo próprio runner no aparelho.

## 2. Execução focal no ORT 1.29.0 ARM64 e análise de assinatura no PC

1. **Execução no aparelho (`kind = p2_micro`, PID fresco via `am force-stop`):**
   - Rodar o controle negativo `acc9` e as 30 células (3 ops `q_proj`/`gate_proj`/`down_proj` × `M=89`/`M=130` × `accuracy_level 0..4`), cada uma em sessão ORT dedicada (`CPUExecutionProvider`, `BASIC_OPT`, 6T), 3 warmup + 10 medidas.
   - Puxar `p2-micro-receipt.json`, `p2-micro-progress.jsonl` e os 30 arquivos `.f16` de saída para `D:/Projetos/granite-lab/build/E7-R72-resultados-20261126/device-out/`.
   - Limpar diretório temporário de entrada/saída no aparelho após puxar e conferir os hashes, e restaurar `e6r23/12`.
2. **Análise de assinatura numérica no PC (contra os 4 emuladores NumPy da R70):**
   - Para cada uma das 30 células, comparar o `.f16` produzido pelo ORT 1.29.0 ARM64 contra os 4 emuladores da R70 (`FP32`, `INT8-even`, `INT8-away`, `FP16`) calculando `max_abs`, `rmse` e `rel_fro`.
   - **Controle positivo (`acc0`):** confirmar que `acc0` no ARM64 casa com o emulador `FP32` na mesma ordem do host (`rel_fro ~ 1e-5`, 1–2 LSBs FP16). Se não casar, abortar veredito de kernel e diagnosticar o emulador.
   - **Controle negativo (`acc9`):** confirmar rejeição explícita ao abrir a sessão (exceção registrada, nunca fallback silencioso).
   - **Determinismo intra-célula:** confirmar que as 10 medidas de cada célula têm o mesmo SHA-256 de saída.

## 3. Critério de decisão (contrato R70, sem relaxamento)

- **GO do micro P2:** existe pelo menos um `accuracy_level` N ∈ `{1, 2, 3, 4}` que, **nas 6 células** (`3 ops × M89/M130`): (a) casa com emulador distinto de `FP32` (`INT8` ou `FP16`, distância de `FP32` coerente com `~6,5e-3` para INT8 ou `~8e-4` para FP16) **e** (b) reduz o tempo mediano **≥1,5×** contra `acc0` tanto em `M=89` quanto em `M=130`.
- **NO-GO / Encerramento de P2 com prova:** nenhum nível N cumpre (a) + (b) nas 6 células (ou todos caem no mesmo caminho FP32/mesmo tempo). Nesse caso, registrar explicitamente que **P2 encerra com prova no ORT 1.29.0 ARM64** e **P5 (fusão `gate_proj + up_proj`) sobe de prioridade** conforme o plano E7 §4.1.

## 4. Entregáveis e selos

- Relatório obrigatório (UTF-8): `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R72-RELATORIO.md` (tabela de decisão, controle negativo `acc9`, controle positivo `acc0`, tabela completa das 30 células com mediana ms, speedup vs `acc0`, `rel_fro` contra os 4 emuladores e caminho identificado, custódia do `base.apk` antes/depois e veredito claro GO ou encerramento de P2).
- Evidências (UTF-8): `D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R72/` (`E7-R72-RESULTADOS.csv`, `p2-micro-receipt.json`, logs/exit codes reais, `E7-R72-report.json`, validação `Draft202012Validator` + `FormatChecker` com positivo e negativo `bloqueada_para_campo`, e manifesto `E7-R72-SHA256.txt` com `evidencias/E7-R72/E7-R72-report.json` na 1ª linha e Markdown coberto).
- Brutos: `D:/Projetos/granite-lab/build/E7-R72-resultados-20261126/`.
- Não abrir E8/E9, não promover variante sem parecer, não tocar em F01/Whisper/SIG de produção.
