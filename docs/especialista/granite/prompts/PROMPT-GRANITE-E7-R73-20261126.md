# Granite Lab — E7 R73: derivação PC do editor W8 `accuracy_level=4` + fechamento do diagnóstico `acc0` (zero ADB)

Primeiro crie `todo_write`: confirmar o diagnóstico `true_FP16_FMA` nas 6 células `acc0` da R72, derivar o grafo completo `editor-int8b-blk128-acc4.onnx` compartilhando o `.data` pinado, validar diff de grafo e abertura no ORT host, auditar o mecanismo de seleção do editor no APK P1 (`E7-R68`) e selar o pacote. **F10 · tentativa `E7-R73-20261126` · só PC, zero ADB, sem build Android (salvo se estritamente necessário — primeiro auditar), sem instalação e sem pedido de janela.** Base: [parecer R72](<../pareceres/PARECER-E7-R72-20261126.md>) e [plano E7 §4.1](<../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L56-L67>). Preserve R43–R72, controle `e6r23/12`, F01, Whisper e SIG de produção. Gravar todos os `.md`/`.json`/`.csv` em **UTF-8**.

## 1. Fechamento formal do diagnóstico `acc0` da R72 (6 células no PC)

- Rodar o emulador de acumulação FP16 real (`true_FP16_FMA` ao longo de `K`, com 10 linhas × 128 colunas ou completo) nas **6 células** (`q_proj`, `gate_proj`, `down_proj` × `M=89`, `M=130`) contra os `.f16` brutos de `acc0` da R72 (`D:/Projetos/granite-lab/build/E7-R72-resultados-20261126/`).
- Registrar em `E7-R73-DIAG-ACC0.csv` e no relatório a tabela das 6 células mostrando `Y0 vs FP32`, `true_FP16_FMA vs FP32`, `Y0 vs true_FP16_FMA` e a razão `K=4096 / K=2048` (`≈ √2`), fechando formalmente que `acc0..3` no ORT 1.29.0 ARM64 corresponde ao caminho FP16 nativo (`MlasHalfGemm`).

## 2. Derivação determinística do editor W8 `accuracy_level = 4` (mesmo `.data` pinado)

- **Entrada pinada (só leitura):** `.onnx` `6bbefb7bf8c7b1ee018f4f1bde69c0c86efd4b61bb1b729a25e5ae567ed9ec60` + `.data` `9e7102e306fc91026ffd180c13e2a0bc027cfec1870a6cfb00c0dc1427090ce2`.
- **Derivação:** carregar o `.onnx` sem alterar nem reescrever o arquivo externo `.data` (`load_external_data=False`), adicionar/fixar `accuracy_level = 4` (int64) em **100% dos nós `MatMulNBits`** do grafo e salvar em `D:/Projetos/granite-lab/build/E7-R73-resultados-20261126/editor-acc4/` mantendo exatamente o mesmo nome de arquivo `.data` externo referenciado pelo grafo original.
- **Auditoria estrutural obrigatória (`E7-R73-DIFF-ONNX.txt`):**
  - Contar total de nós, total de nós `MatMulNBits` (todos com `accuracy_level=4`, zero restantes sem atributo ou com outro valor), total de inicializadores e referências externas (`external_data.location`, `offset`, `length`) — exigir **100% de igualdade** em tudo exceto o atributo `accuracy_level=4` nos nós `MatMulNBits`.
  - Registrar tamanho em bytes e SHA-256 do `.onnx` derivado e confirmar que o `.data` original permanece intacto (`9e7102e3…`).
- **Sanidade no ORT host x86:** abrir o `.onnx` derivado apontando para o `.data` pinado (via cópia ou symlink/hardlink local na pasta de teste, sem modificar o original) em `CPUExecutionProvider` (`BASIC_OPT`) apenas para provar integridade do grafo e resolução de pesos externos (sem inferência pesada nem extrapolação para ARM64).

## 3. Verificação do mecanismo de execução no APK P1 (`E7-R68-candidato.apk`)

- Inspecionar `GraniteNarLlmSettings.kt` e `GraniteE6R1Bench.kt` na árvore limpa `D:/Projetos/granite-lab/build/E7-R68-resultados-20261126/lab-isolado/` para responder objetivamente:
  1. O APK já aceito `E7-R68-candidato.apk` (`SHA f6f3d4b8…`) consegue carregar o `.onnx` derivado `acc4` sem recompilação (ex.: registrando variante ou apontando caminho no diretório de modelos sob custódia com backup/restauração do `.onnx` original no aparelho)?
  2. Qual o procedimento exato, seguro e reversível (com verificação de SHA antes/durante/depois) para rodar na **E7 R74** o piloto de campo **P1+acc0 × P1+acc4** (2 pares AB/BA, 40 s, frio+quente, `VmHWM`, texto/vencedores/diff de saída) no OnePlus 15?

## 4. Entregáveis e selos

- Relatório obrigatório (UTF-8): `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R73-RELATORIO.md` (tabela de decisão, fechamento `acc0` nas 6 células, inventário e diff estrutural do `.onnx` `acc4` + SHA-256, sanidade de abertura no host, e procedimento exato de custódia/execução para a R74).
- Evidências (UTF-8): `D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R73/` (`E7-R73-DIAG-ACC0.csv`, `E7-R73-DIFF-ONNX.txt`, logs/exit codes reais, `E7-R73-report.json`, validação `Draft202012Validator` + `FormatChecker` com positivo e negativo `bloqueada_para_campo`, e manifesto `E7-R73-SHA256.txt` com `evidencias/E7-R73/E7-R73-report.json` na 1ª linha e Markdown coberto).
- Brutos e `.onnx` derivado: `D:/Projetos/granite-lab/build/E7-R73-resultados-20261126/`.
- Não chamar `adb`, não instalar, não abrir E8/E9.
