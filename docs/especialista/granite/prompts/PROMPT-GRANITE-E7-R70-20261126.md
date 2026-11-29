# Granite Lab — E7 R70: preparação PC de P2 (micrografos `accuracy_level` 0..4 + emuladores NumPy) e portão de papel P8(a)

Primeiro crie `todo_write`: gerar micrografos determinísticos P2 a partir do ONNX pinado, implementar e validar emuladores NumPy (FP32/INT8/FP16), executar o portão de papel P8(a) com os `.bin` reais dos wrappers HTP e selar o pacote. **F10 · tentativa `E7-R70-20261126` · só PC, zero ADB, sem build Android, sem instalação e sem pedido de janela.** Base: [parecer R69](<../pareceres/PARECER-E7-R69-20261126.md>), [plano E7 §4](<../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L52-L76>) e [análise independente §4 e §7 P8(a)](<../PROMPT-DESENVOLVIMENTO-EDITOR-GRANITE-20261126.txt>). Preserve R43–R69, controle `e6r23/12`, F01, Whisper e SIG de produção.

## 1. Pacote PC de P2 — micrografos `accuracy_level` 0..4 + emuladores de assinatura numérica

1. **Extração determinística de 3 operadores `MatMulNBits` reais do editor pinado** (`.onnx` `6bbefb7bf8c7b1ee018f4f1bde69c0c86efd4b61bb1b729a25e5ae567ed9ec60` + `.data` `9e7102e306fc91026ffd180c13e2a0bc027cfec1870a6cfb00c0dc1427090ce2`):
   - Extrair UM operador real por grupo da camada 6: `q_proj` (`2048×2048`), `gate_proj` (`2048×4096`) e `down_proj` (`4096×2048`), preservando `B` (`UINT8`, forma `[N, K/128, 128]`), `scales` (`FP16`, forma `[N, K/128]`), `bits=8`, `block_size=128` e ausência de `zero_points`/`bias` (conferir formas reais no ONNX).
   - Para cada um dos 3 operadores, gerar **5 variantes ONNX** idênticas exceto `accuracy_level` em `{0, 1, 2, 3, 4}` (total 15 micrografos; no nível 0, omitir o atributo ou fixar `0` conforme o original — registrar qual foi usado).
   - Gerar entradas `A` (`FP16`, `[1, M, K]`) determinísticas (seed fixa `20261126`, distribuição normal escalada realista documentada) para `M = 89` e `M = 130` (3 tensores por M, ou 1 por K único `2048`/`4096`). Gravar em `D:/Projetos/granite-lab/build/E7-R70-resultados-20261126/p2-micros/` com manifesto SHA-256.
2. **Emuladores de referência em NumPy (observável de despacho para o ARM64 futuro):**
   - **(i) Emulador FP32:** desquantiza `B` com zero point implícito `128` (confirmar contra o contrato R60) e `scales` por bloco de 128, GEMM em `float64`/`float32`, arredonda para `FP16`.
   - **(ii) Emulador INT8 por bloco (2 convenções):** quantiza `A` por linha e por bloco de 128 em `K` (`escala = max(|a|)/127`, simétrica), acumula em `int32` com `(B - 128)`, aplica escalas; implementar **as duas convenções de arredondamento** (`half-even` e `half-away-from-zero`) e salvar ambas as referências.
   - **(iii) Emulador FP16:** acumulação em `FP16`.
   - **Verificação de separabilidade no PC:** calcular a distância (`max_abs`, `rmse`, `rel_fro`) entre os próprios emuladores (FP32 vs INT8-even vs INT8-away vs FP16) e confirmar que a assinatura numérica separa FP32 de INT8/FP16 por ordens de grandeza. Rodar um teste de sanidade no ORT host x86 **somente** para verificar que os 15 ONNX abrem e que o nível 0 bate com o emulador FP32 (sem extrapolar resultado x86 para ARM64).
3. **Desenho do runner focal ARM64 (contrato, sem compilar APK ainda):**
   - Especificar o protocolo da medição diagnóstica futura no ORT 1.29.0 ARM64 (controle positivo nível 0 ≈ emulador FP32; controle negativo de rejeição explícita se nível não suportado; N execuções com aquecimento declarado; critério de avanço: assinatura distinta de FP32 + queda ≥1,5× em `M=89` e `M=130`).

## 2. Portão barato de papel P8(a) — vazão de importação de contexto HTP

- Medir em disco o tamanho exato em bytes dos `.bin` / contextos embutidos dos wrappers HTP existentes (`wrapper-t200c.onnx`, `wrapper-t400.onnx` e seus `.bin`/contextos no Lab ou snapshots selados).
- Cruzando com os tempos de abertura medidos na campanha (T400 `1.574 ms` frio; T200 `2.202 ms`; e os eventos `session/open` de encoder nos logs da R43/R69), calcular a vazão efetiva (MB/s) de importação de contexto HTP no SM8850 e extrapolar o tempo de abertura para um editor W8 (~1,66 GB de pesos, faixa de overhead de contexto 1,0×–1,5×).
- Registrar conclusão honesta: se a projeção ultrapassar ~2–3 s, explicitar que editor HTP só faria sentido residente (competindo com o teto de 3 GiB), e indicar se P8 deve seguir para o portão (b) ou ser encerrado no papel.

## 3. Entregáveis e selos

- Relatório obrigatório: `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R70-RELATORIO.md` (tabela de decisão, inventário dos 15 micrografos + entradas, matriz de separabilidade dos emuladores NumPy, sanidade host do nível 0 vs emulador FP32, cálculo e veredito do portão P8(a), e plano do próximo passo).
- Evidências: `D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R70/` (tabela de separabilidade CSV/MD, conta P8(a) MD, contrato do micro ARM64, logs/exit codes reais, `E7-R70-report.json`, validação `Draft202012Validator` + `FormatChecker` com positivo e negativo `bloqueada_para_campo`, e manifesto `E7-R70-SHA256.txt` com `evidencias/E7-R70/E7-R70-report.json` na 1ª linha e Markdown coberto).
- Brutos e micrografos: `D:/Projetos/granite-lab/build/E7-R70-resultados-20261126/`.
- **Host x86 ≠ ARM64 pinado.** Não declarar ganho nem suporte de kernel a partir do host; não chamar `adb`, não compilar APK, não abrir E8/E9.
