# Granite Lab — E7 R39: comparação CPU F2 × H1 no F01 revisado

Você é o executor Granite STT. Antes de começar, crie a lista nativa do Harness (`todo_write`) com cinco etapas: portão e reaproveitamento da R38; qualidade F01; tempo e memória; decisão; entrega. Atualize-a ao avançar.

**F10 · tentativa `E7-R39-20261124`.** A R39 retoma a comparação autorizada pelo Gustavo, sem reabrir a trilha de infraestrutura R15–R37. **Execute no OnePlus 15 CPH2747 `adb:100.108.27.64:5555` somente na janela confirmada pelo Gustavo, com o aparelho livre e conectado ao AC.** Este prompt não confirma a janela. A rodada mede a rota de transcrição por arquivo; não constrói infraestrutura.

## 0. Portão e reaproveitamento da R38

- Antes de lançar o Lab, confira AC (`dumpsys battery`), ausência de forte pressão de memória por apps em uso, e ausência de outros fluxos no aparelho. Sem janela confirmada, fora do AC, sob forte pressão ou com trava ocupada/incerta, pare e entregue o relatório em bloqueio, sem transcrição. Registre `MemAvailable`, swap e `loadavg`; não feche apps do usuário para forçar a condição.
- Adquira de forma exclusiva a trava cooperativa `D:/Projetos/granite-lab/build/.travas-e7/aparelho-100_108_27_64_5555.lock` antes de operar o Lab. Libere apenas a própria trava, inclusive em erro.
- Confira o APK instalado `br.gov.sp.pcsp.granitelab.e2r17`, `e6r23/12`, SHA-256 do `base.apk` `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4`. Se divergir, reinstale somente o APK de `D:/Projetos/granite-lab/build/E6-R23-resultados-20261121/lab/app/build/outputs/apk/debug/app-debug.apk`, depois de conferir esse mesmo hash. Sem rebuild, troca de modelos ou intervenção no SIG/outros pacotes.
- Reaproveite o FP32 em `/sdcard/Android/data/br.gov.sp.pcsp.granitelab.e2r17/files/fp32`: `t0200-fp32` (`0b278d92…`), `t0400-fp32` (`15fdec90…`), `encoder-pesos-fp32.data` (`ea1dbd5c…`). Confira presença e SHA completo contra os registros da R38; só recopie da origem `granitelab.e1r2` se ausente ou divergente, e reconfira. Consulte [portão R38](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R38/E7-R38-PORTAO.json>) e [relatório R38](<D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R38-RELATORIO.md>).
- Tela acesa, Lab em foco. Entre lotes, aguarde `dumpsys battery` indicar **≤36 °C**, até 10 min. Se não baixar, registre e prossiga somente se as demais condições estiverem seguras; marque tempos do lote como fora de condição. Antes/depois de cada lote registre temperatura da bateria, nível e AC, temperatura do `thermalservice` **em coluna separada**, estado térmico, carga, `MemAvailable` e frequência dos núcleos. Perda de AC, exclusividade ou forte pressão de memória interrompe a coleta. Em travamento, registre o erro, faça `force-stop` só do Lab e, mantido o portão, repita no máximo uma vez por lote falho. Preserve as tentativas.

## 1. Qualidade — 202 clipes, uma passada por rota

| Rota | Encoder | Projetor | Editor |
|---|---|---|---|
| CPU F2 | CPU FP32, ORT BASIC, 4 threads | CPU | `int8b-blk128` CPU, 6 threads |
| H1 | HTP estrito, sem fallback | CPU | `int8b-blk128` CPU, 6 threads |

Nas duas rotas: planejador 40 s/2 s de overlap, T200/T400, `PRESERVE`, reparos experimentais desligados. Verifique a configuração efetiva nos logs; não substitua F2 por CPU REF FP16. Referências: [E1 R2](<D:/Projetos/SIG/docs/especialista/granite/pareceres/PARECER-E1-R2-20261116.md>) e [E2 R30](<D:/Projetos/SIG/docs/especialista/granite/pareceres/PARECER-E2-R30-20261120.md>).

- Confira os 202 WAVs de `D:/Projetos/granite-lab/corpus/fleurs` contra [E7-R2-REFERENCIAS.csv](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R2/E7-R2-REFERENCIAS.csv>). Use células de um clipe no `GraniteE6R1Bench`; não improvise lote multiclipes no APK. A R38 verificou `load` do pacote de ~0,36–0,45 s; ~18 s correspondem à primeira célula do processo (ART/JIT), não ao `load` por clipe. Alterne a ordem em lotes pareados CPU→H1 e H1→CPU, com as pausas térmicas previstas.
- Registre por clipe e rota: texto final bruto, texto por trecho, buckets, fronteiras e hashes CTC. Use [avaliador F01](<D:/Projetos/SIG/docs/especialista/granite/ferramentas/F01-evaltool-20261109.py>) com `norm-v1`. Referência principal: `referencia_v2_norm` de [F01-REFERENCIA-v2.csv](<D:/Projetos/SIG/docs/especialista/granite/evidencias/F01/F01-REFERENCIA-v2.csv>); secundária para transparência: original FLEURS. Não altere as referências após ver as saídas.
- Reporte WER e CER agregados (soma dos erros / soma das unidades de referência), diferença H1 − CPU em pontos percentuais e IC de 95% por bootstrap pareado por clipe (10.000 reamostragens, semente `20261107`), clipes divergentes e erros de número e de negação nos 134 prioritários. H1 passa se o limite superior do IC for **≤ +0,5 pp em WER e em CER**, sem aumento em nenhum dos dois tipos de erro crítico. Informe faltantes por rota; não impute texto nem declare o gate dos 202 com pares incompletos. Tempos fora de condição não invalidam textos coletados e íntegros.

## 2. Tempo e memória

- Use `D:/Projetos/granite-lab/build/E6-R12-resultados-20261120/host/inputs/E6-R12-L125.wav` (125,66 s, `1724f1e7…`), `D:/Projetos/granite-lab/build/E6-R19-resultados-20261121/host/inputs/c86.wav` (86,00 s, `f50e16ba…`) e o **primeiro clipe em ordem lexicográfica por nome de WAV** entre os 20 clipes de 4–8 s do F01. Confira os hashes e grave nome + SHA completo em `E7-R39-TEMPOS.csv`.
- Para cada entrada e rota, faça **1 fria em processo novo + 3 quentes no mesmo processo**, alternando a ordem das rotas. Registre processo/PID, WAV→texto final, tempo até primeiro texto, carga, RTF, `VmHWM` (pico de RSS), PSS com momento da coleta, e temperatura inicial/final das duas fontes em campos separados. Separe produto de instrumentação e tempos elegíveis dos fora de condição.
- Compare com as metas v4: melhor rota processar 40 s em até 10 s; CPU em até 20 s; pico RSS ≤3 GiB. Distinguir aferição direta de equivalência por RTF; se a meta literal dos 40 s não for medida, diga isso. Não confunda PSS com pico de RSS.

## 3. Decisão

Abra o relatório com tabela curta: rota para arquivo curto e longo, não inferioridade de H1, ganho medido de velocidade e situação frente a 3 GiB. Se não houver evidência suficiente, marque inconclusivo; não promova integração. E8/SIG, E9/ao vivo, editor Vulkan e sonda NPU integral ficam fora.

## 4. Entrega

**Relatório obrigatório mesmo em bloqueio:** `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R39-RELATORIO.md`.

Em `D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R39/`, entregue `E7-R39-report.json` validado contra `D:/Projetos/SIG/docs/especialista/granite/ferramentas/SCHEMA-RELATORIO-FASE-v3.json` com `Draft202012Validator` + `FormatChecker`, `E7-R39-QUALIDADE.csv` (por clipe), `E7-R39-TEMPOS.csv` (por execução), `E7-R39-AMBIENTE.csv` (antes/depois por lote), logs brutos e `E7-R39-SHA256.txt`, com **`E7-R39-report.json` na primeira linha de hashes**, cobrindo relatório, JSON, CSVs e logs. Em bloqueio, registre o portão, as etapas não executadas e campos de métricas vazios, nunca zeros que pareçam resultados. Custódia simples, sem segundo selo nem negativos. Preserve R14–R38; `prompts/` e `relatorios/` sem subpastas.
