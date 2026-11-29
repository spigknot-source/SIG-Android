# Granite Lab — E7 R38: comparação CPU × H1 no corpus F01 revisado (aparelho autorizado)

Você é o executor Granite STT. **Antes de começar, crie a lista nativa do Harness (`todo_write`)** com as quatro etapas abaixo mais a entrega, e atualize-a ao avançar. Esta rodada **mede**: o objetivo é escolher a rota de transcrição por arquivo, não construir infraestrutura.

**F10 · tentativa `E7-R38-20261124`.** **Autorização:** o Gustavo autorizou nesta sessão (24/11/2026) o uso do **OnePlus 15 CPH2747 `adb:100.108.27.64:5555`** para esta comparação. A autorização vale só para o Granite Lab já instalado. A trilha de ordem formal das R15–R37 está encerrada: não use o portão, a instalação nem o consumo de vaga daquelas rodadas.

## Regras de bancada

- **APK:** use somente o Granite Lab `e6r23/12`, pacote `br.gov.sp.pcsp.granitelab.e2r17`, SHA `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4`. Confira o SHA do `base.apk` instalado; se divergir, reinstale **apenas** `D:/Projetos/granite-lab/build/E6-R23-resultados-20261121/lab/app/build/outputs/apk/debug/app-debug.apk` depois de conferir o mesmo SHA. Não faça rebuild, não troque modelos e não toque no app SIG nem em outros pacotes.
- **Uso exclusivo do aparelho:** antes de começar, confirme que nenhum outro fluxo (Smart, NPU, Whisper) está usando o aparelho. Se existir a trava cooperativa `D:/Projetos/granite-lab/build/.travas-e7/aparelho-100_108_27_64_5555.lock` em uso por outro processo, pare e reporte. Durante a rodada, mantenha uma trava sua nesse mesmo arquivo e libere-a ao terminar.
- **Ambiente:** AC conectado e tela acesa com o Lab em foco. Antes de cada lote, espere a bateria ficar em **≤ 36 °C** (até 10 min; se não baixar, registre e siga). Registre por lote: temperatura, `loadavg`, `MemAvailable`, estado térmico e frequência dos núcleos, antes e depois. **Um lote quente não invalida o texto**, só marca o tempo daquele lote como fora de condição.
- **Sem execução às cegas:** se o Lab travar ou um lote falhar, registre o erro, faça `force-stop` **só do pacote do Lab** e siga para o próximo lote. Não repita indefinidamente: no máximo **uma** repetição por lote falho.

## As duas rotas

| Rota | Encoder | Projetor | Editor | Origem |
|---|---|---|---|---|
| **CPU (F2)** | CPU, FP32, ORT BASIC, 4 threads | CPU | `int8b-blk128`, CPU, 6 threads | [Parecer E1 R2](<D:/Projetos/SIG/docs/especialista/granite/pareceres/PARECER-E1-R2-20261116.md>) |
| **H1** | HTP estrito, sem fallback | CPU | `int8b-blk128`, CPU, 6 threads | [Parecer E2 R30](<D:/Projetos/SIG/docs/especialista/granite/pareceres/PARECER-E2-R30-20261120.md>) |

Nas duas rotas: planejador de 40 s com 2 s de overlap, buckets T200/T400, junção `PRESERVE` e reparos experimentais desligados. Use os perfis exatamente como aceitos nesses pareceres e registre a configuração efetiva lida dos logs do Lab. **Não use o CPU REF FP16**: ele custa cerca de 93 s por trecho T400 ([E7 R3](<D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R3-RELATORIO.md#L196>)) e não é a rota CPU candidata.

## 1. Qualidade: os 202 clipes F01

- **Entrada:** os 202 WAVs em `D:/Projetos/granite-lab/corpus/fleurs` (confira o SHA de cada um contra [E7-R2-REFERENCIAS.csv](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R2/E7-R2-REFERENCIAS.csv>)).
- Uma passada por rota, em **lotes de vários clipes no mesmo processo**: o carregamento do pacote custa cerca de 18 s e não deve ser pago por clipe. Alterne a ordem das rotas entre lotes (CPU→H1, depois H1→CPU).
- Guarde, por clipe e rota: o texto bruto final, os textos por trecho, os buckets usados, as fronteiras e os hashes CTC.
- **Avaliação:** use o avaliador oficial [F01-evaltool-20261109.py](<D:/Projetos/SIG/docs/especialista/granite/ferramentas/F01-evaltool-20261109.py>) com `norm-v1`.
  - **Referência principal:** coluna `referencia_v2_norm` de [F01-REFERENCIA-v2.csv](<D:/Projetos/SIG/docs/especialista/granite/evidencias/F01/F01-REFERENCIA-v2.csv>), que é o FLEURS com 39 correções por escuta humana.
  - **Referência secundária,** só para transparência: o texto FLEURS original.
- **Reporte:**
  - WER e CER por rota, agregados;
  - a diferença H1 − CPU com intervalo de confiança por bootstrap pareado por clipe (10.000 reamostragens, semente 20261107);
  - os clipes em que os textos das duas rotas diferem;
  - os erros em números e negações nos 134 clipes prioritários.
- **Critério:** H1 é **não inferior** se o limite superior do IC de (H1 − CPU) ficar ≤ **+0,5 pp** em WER **e** em CER, e se H1 não tiver mais erros de número ou negação que o CPU.

## 2. Tempo e memória

- **Entradas:** os arquivos longos já usados na bancada — `E6-R12-L125.wav` (125,66 s, em `D:/Projetos/granite-lab/build/E6-R12-resultados-20261120/host/inputs/`) e `c86.wav` (86 s, em `D:/Projetos/granite-lab/build/E6-R19-resultados-20261121/host/inputs/`) — e um clipe curto de até 8 s do F01. Confira e registre o SHA.
- Para cada entrada e rota: **1 execução fria** (processo novo) e **3 quentes** (mesmo processo), alternando a ordem das rotas.
- **Métricas:**
  - tempo do WAV ao texto final;
  - tempo até o primeiro texto;
  - tempo de carga separado;
  - RTF;
  - VmHWM e PSS;
  - temperatura no início e no fim.
- Separe o tempo do caminho de produto do tempo de instrumentação.
- **Metas do plano v4:** 40 s de áudio em até 10 s na melhor rota e até 20 s só em CPU; pico de RSS até 3 GiB. Diga se cada rota atinge cada meta.

## 3. Decisão

Responda numa tabela curta:
- qual rota fica para **arquivo curto** e qual para **arquivo longo**;
- se H1 é não inferior;
- quanto mais rápida é a rota escolhida;
- se ela cabe em 3 GiB.

Rota inconclusiva fica registrada como tal. **Não integre nada ao SIG**: isso é a E8, com outra ordem.

## 4. Entrega

**Relatório obrigatório, mesmo em bloqueio:** `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R38-RELATORIO.md`. Abra com a tabela de decisão e os números da qualidade e do tempo.

Em `D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R38/`, entregue:
- `E7-R38-report.json`, validado no [schema v3](<D:/Projetos/SIG/docs/especialista/granite/ferramentas/SCHEMA-RELATORIO-FASE-v3.json>) com `FormatChecker`;
- `E7-R38-QUALIDADE.csv`: por clipe, os textos das duas rotas, WER e CER;
- `E7-R38-TEMPOS.csv`: por execução, os tempos e a memória;
- `E7-R38-AMBIENTE.csv`: por lote, as condições do aparelho;
- `E7-R38-SHA256.txt`: o manifesto dos arquivos acima e dos logs brutos.

Basta uma custódia simples: manifesto SHA-256 e schema v3; não é preciso segundo selo nem negativos. `prompts/` e `relatorios/` ficam sem subpastas.

Registre o que ficou fora: tempo real ao vivo (E9), integração ao SIG (E8), editor Vulkan e a sonda NPU integral.
