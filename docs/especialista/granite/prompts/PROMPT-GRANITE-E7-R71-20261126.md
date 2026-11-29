# Granite Lab — E7 R71: build PC do runner focal ARM64 de P2 + sondagem offline de P3 (zero ADB)

Primeiro crie `todo_write`: criar o micrografo controle negativo `acc9`, implementar o runner focal `p2_micro` isolado sobre a base P1 (`E7-R68`), validar em JVM e compilar o APK diagnóstico selado (3 `.so`), executar a sondagem offline de P3 em log `VERBOSE` no PC e selar o pacote. **F10 · tentativa `E7-R71-20261126` · só PC, zero ADB, sem instalação, sem execução no aparelho e sem pedido de janela.** Base: [parecer R70](<../pareceres/PARECER-E7-R70-20261126.md>), [contrato micro ARM64](<../evidencias/E7-R70/E7-R70-MICRO-ARM64.md>) e [plano E7 §4.1](<../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L56-L67>). Preserve R43–R70, controle `e6r23/12`, F01, Whisper e SIG de produção. Gravar todos os `.md`/`.json`/`.csv` em **UTF-8**.

## 1. Runner focal ARM64 de P2 (build limpo sobre a árvore `E7-R68`, zero mistura)

- **Base de trabalho isolada:** copiar `D:/Projetos/granite-lab/build/E7-R68-resultados-20261126/lab-isolado/` (só leitura) → `D:/Projetos/granite-lab/build/E7-R71-resultados-20261126/lab-p2-micro/`. **Não** alterar o fluxo de transcrição (`GraniteNarEngine.kt`, `GraniteEncoderTuning.kt`, `GraniteTailFirstPlan.kt` devem permanecer byte-idênticos a `E7-R68`).
- **Micrografo controle negativo (`acc9`):** gerar 1 ONNX adicional (`language_model__model__layers.6__self_attn__q_proj__MatMul_Q8__acc9.onnx`) idêntico ao `acc1` mas com `accuracy_level=9`, gravando em `D:/Projetos/granite-lab/build/E7-R71-resultados-20261126/p2-micros-extra/` com SHA-256 (preservar `E7-R70-resultados-20261126/p2-micros/` intacto).
- **Entrypoint diagnóstico isolado (`kind = p2_micro` no bench do Lab):**
  - Recebe diretório de entrada com os 15 micros `acc0..4`, o controle negativo `acc9` e os 6 tensores `A_*.npy` (ou `.f16` raw acompanhados de manifesto JSON com forma/SHA-256 — escolher formato simples e sem dependência externa, validando SHA-256 de cada arquivo antes de rodar).
  - Para o controle negativo `acc9`: tenta abrir a sessão ORT em `CPUExecutionProvider` (`intra_op = 6`, `BASIC_OPT`) e registra obrigatoriamente se falhou ao abrir (mensagem exata da exceção) ou se abriu indevidamente.
  - Para cada um dos 15 micros × 2 formas (`M=89`, `M=130` → 30 células): abre 1 sessão ORT (`CPUExecutionProvider`, `intra_op = 6`, `BASIC_OPT`), executa **3 warmup + 10 medidas** (aquecimento declarado como parte do protocolo), grava os 10 tempos em ms (`elapsedRealtimeNanos` / `System.nanoTime`), a mediana, o SHA-256 da saída FP16 (conferindo igualdade entre as 10 medidas) e **salva o tensor de saída FP16 bruto da 1ª medida** em arquivo para comparação exata no PC contra os 4 emuladores NumPy da R70 (`FP32`, `INT8-even`, `INT8-away`, `FP16`). Fecha a sessão antes de abrir a seguinte.
  - Grava recibo estruturado `p2-micro-receipt.json` + progresso.
- **Testes JVM obrigatórios:**
  - Testes unitários do leitor de entradas/manifesto, validação de SHA-256, cálculo de mediana/invariantes e gravação do recibo `p2-micro-receipt.json` (incluindo cenário de rejeição do controle negativo `acc9` e detecção de não-determinismo entre medidas).
  - Manter verdes os 26 testes P1 (`GraniteTailFirst*Test`) e todos os testes de `:app:testDebugUnitTest`.
- **Build local e auditoria física do APK:**
  - Compilar `:app:assembleDebug` sem ADB; copiar para `D:/Projetos/granite-lab/build/E7-R71-resultados-20261126/E7-R71-p2-micro.apk` com SHA-256.
  - Auditar o APK por script real: exigir **exatamente 3 `.so`** (`libgranite_lab_heap.so`, `libonnxruntime.so` pinado `f1caf5448b86fb5ab6584f26c219786dc3c807d20b2bc02667782c2dd3c7a32c`, `libonnxruntime4j_jni.so` pinado `2483a05bd68484eb6f68cca5e4ff505184d0fb94cc576ef59592cfe072bc0c6e`).
  - Gerar `E7-R71-DIFF.txt` contra `E7-R68-resultados-20261126/lab-isolado/` provando que o fluxo de transcrição não foi tocado.

## 2. Sondagem offline de P3 no PC (diagnóstico de prepack em `MatMulNBits`)

- **Escopo:** apenas diagnóstico no PC (sem alterar o APK P2 acima e sem extrapolar x86 para ARM64).
- Usar o micrografo `down_proj__acc0.onnx` (da R70) e o ORT host com `log_severity_level = 0` (`VERBOSE`) para testar 3 configurações de `SessionOptions`:
  1. Padrão (`BASIC_OPT`, 6T); observar no log `VERBOSE` se há prepack de `MatMulNBits`.
  2. `session.disable_prepacking = 1`; observar se o log `VERBOSE` muda e confirmar paridade bit a bit da saída.
  3. `session.save_external_prepacked_constant_initializers` / `optimized_model_filepath` (conforme API suportada); observar se o `MatMulNBits` serializa pesos preempacotados em disco ou se continua reempacotando na abertura.
- Registrar a conclusão honesta: o que foi observado no host x86 e qual pergunta exata precisa ser respondida no ORT 1.29.0 ARM64 (caso P3 avance para teste no aparelho).

## 3. Entregáveis e selos

- Relatório obrigatório (UTF-8): `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R71-RELATORIO.md` (tabela de decisão, diff limpo vs `E7-R68`, auditoria das 3 `.so` + SHA-256 do `E7-R71-p2-micro.apk`, resultados dos testes JVM, achados da sondagem PC de P3 e limites explícitos `compilado ≠ medido no Android` / `host x86 ≠ ARM64 pinado`).
- Evidências (UTF-8): `D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R71/` (`E7-R71-DIFF.txt`, `E7-R71-AUDITORIA-SO.txt`, `E7-R71-TESTES-JVM.txt`, `E7-R71-P3-SONDAGEM.md`, logs/exit codes reais, `E7-R71-report.json`, validação `Draft202012Validator` + `FormatChecker` com positivo e negativo `bloqueada_para_campo`, e manifesto `E7-R71-SHA256.txt` com `evidencias/E7-R71/E7-R71-report.json` na 1ª linha e Markdown coberto).
- Brutos e APK: `D:/Projetos/granite-lab/build/E7-R71-resultados-20261126/`.
- Não chamar `adb`, não instalar, não abrir E8/E9.
