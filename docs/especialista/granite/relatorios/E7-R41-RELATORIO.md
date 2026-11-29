# Granite E7 R41 — o arquivo de 40 s medido e o parecer fechado

**25/11/2026 · F10 · tentativa `E7-R41-20261125` · status: coleta focal concluída para revisão.** Janela confirmada pelo Gustavo; OnePlus 15 CPH2747 com AC, trava cooperativa exclusiva e o APK `e6r23/12` com SHA conferido. 16 células medidas (4 blocos × 4) e a reconciliação crítica por ocorrência consolidada. [Parecer R40](<../pareceres/PARECER-E7-R40-20261125.md>) · [Ordem R41](<../prompts/PROMPT-GRANITE-E7-R41-20261125.md>) · [Tempos](<../evidencias/E7-R41/E7-R41-TEMPOS.csv>) · [Reconciliação](<../evidencias/E7-R41/E7-R41-RECONCILIACAO.csv>)

## 0. Abertura — metas medidas/não medidas, memória e decisão de candidatura

| Pergunta | Resposta |
|---|---|
| **Meta 10 s na melhor rota (arquivo de 40 s)** | **Não atingida.** Melhor rota = **H1**, mediana **26,41 s** (26,41 s de WAV→texto; mínimo 25,51 s). O CPU F2 ficou em **34,55 s** de mediana. Nenhuma rota chega perto de 10 s. |
| **Meta 20 s no CPU (arquivo de 40 s)** | **Não atingida.** CPU F2 mediana **34,55 s** (30,67–46,62 s). |
| **Meta RSS ≤3 GiB** | **H1 atinge** (pico **2,91 GiB**); **CPU F2 não atinge** (pico **4,85 GiB**, acima do teto em todas as 4 células). |
| **Sessão quente** | **Sem prova.** As 16 células registram `session open` do encoder no próprio recibo — inclusive as 3 subsequentes do mesmo PID. Não há reuso de sessão/modelo, então a série **não** é chamada de sessão quente e não serve de prova da meta. |
| **Reconciliação crítica** | **CPU 50 clipes / 63 ocorrências** (57 número + 6 negação); **H1 49 clipes / 64 ocorrências** (58 número + 6 negação). Pareado: **49 falham em ambas**, **1 só no CPU** (`ptbr-conf_1618`), **0 só no H1**. |
| **H1 permanece candidata?** | **Sim, como candidata descritiva** — melhor nas duas entradas e no pico de memória. **Não** é homologação: as metas literais de 10 s e 20 s não foram atingidas por rota alguma e a meta de sessão quente segue sem prova. E8 exige decisão e ordem próprias. |

**Memória.** Pico `VmHWM` no recorte de 40 s: **2,91 GiB (H1)** contra **4,85 GiB (CPU F2)**; no curto de 5,16 s: 2,69 GiB contra 4,55 GiB. PSS pontual pós-execução: 1,80–1,87 GiB (H1) contra 3,85–4,04 GiB (CPU F2). O teto de 3 GiB separa as rotas no arquivo de 40 s.

## 1. Portão — fechado em janela confirmada

| Item | Verificação |
|---|---|
| Janela | Confirmada explicitamente pelo Gustavo nesta sessão antes de qualquer leitura de estado. |
| Aparelho | OnePlus 15 CPH2747 `100.108.27.64:5555`, único alvo tocado; o PJA110 (Whisper) não foi usado. |
| AC | `AC powered: true` em **todas** as amostras dos 4 blocos (48/67/23/20 amostras). |
| APK | `e6r23/12`, pacote `br.gov.sp.pcsp.granitelab.e2r17`, SHA `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4` — **idêntico** ao da ordem, conferido no aparelho. |
| Insumos F2/H1 | `fp32/` (t0200/t0400 FP32 + `encoder-pesos-fp32.data`) e `cache-e5r1/` (t200c/t400 com wrapper + `.bin`) intactos da R39; nenhum modelo alterado. |
| Recorte de 40 s | Copiado para `files/e7r41/in/`, SHA `2da798ea97963cfbea8b8734a244bb2bbf0a8300eb3c78cc0ecd3498a6699abc` **conferido no destino**. |
| Trava cooperativa | `build/.travas-e7/aparelho-100_108_27_64_5555.lock` adquirida em modo exclusivo (`CreateNew`); liberada apenas a própria. |
| Não feito | Sem reinstalação, sem troca de modelos, sem fechar apps do usuário, sem tocar no SIG. |

**Ressalva de exclusividade.** O fluxo de bancada foi exclusivo, mas o aparelho **não** estava ocioso: `com.sig.harness` permaneceu em primeiro plano e o `loadavg` ficou em ~10 durante toda a coleta. Isso é registrado como condição de ambiente, não como falha de portão.

## 2. Tempo e memória — medição pareada

**Geometria efetiva (verificada nos recibos, não no plano).** `max_input_samples=128000`, `fallback_overlap_samples=32000`, trechos com `frames≤400`, buckets **T200 e T400** no recorte de 40 s e **T400** no curto; `join_policy=PRESERVE`; reparos temporais desligados; editor CPU `int8b-blk128` com 6 threads; projetor CPU. F2 FP32 ORT BASIC 4 threads (`backend=CPU`); H1 estrito (`backend=NPU (QNN HTP)`, `session.disable_cpu_ep_fallback=1`, sem `accelerated_rejected` em nenhuma célula). O arquivo de 40 s **não** é um trecho T2000: foi fatiado em 7 trechos pela política 8 s/2 s.

**Arranjo.** 4 blocos × 4 células (`runs=1` cada). Primeira célula sempre em **PID novo** (force-stop confirmado por `pidof` vazio antes do `am start`); as três subsequentes no mesmo processo. Ordem das rotas **alternada entre as entradas**: recorte de 40 s em H1→CPU, curto em CPU→H1.

| Entrada | Rota | PID | total_ms (4 células) | mediana | RTF mediano | VmHWM pico |
|---|---|---|---:|---:|---:|---:|
| recorte 40 s | **H1** | 11840 | 27.486 / 25.515 / 26.554 / 26.257 | **26.405 ms** | **0,660** | **2,91 GiB** |
| recorte 40 s | CPU F2 | 21458 | 30.668 / 31.553 / 37.553 / 46.616 | **34.553 ms** | 0,864 | 4,85 GiB |
| curto 5,16 s | CPU F2 | 538 | 11.977 / 12.169 / 11.699 / 11.901 | 11.939 ms | 2,314 | 4,55 GiB |
| curto 5,16 s | **H1** | 3832 | 8.989 / 10.574 / 10.073 / 10.007 | **10.040 ms** | **1,946** | 2,69 GiB |

**Tempo até o primeiro texto** (mediana): 7.014 ms (H1, 40 s) contra 8.000 ms (CPU, 40 s); 10.039 ms (H1, curto) contra 11.938 ms (CPU, curto). **Carga** separada da instrumentação: `load_ms` 121–445 ms (H1) e 128–382 ms (CPU) — a carga não explica a diferença entre rotas.

**Onde o tempo está.** No recorte de 40 s, o **editor CPU** domina: mediana **15,9 s no H1** e **19,2 s no CPU**, contra `encoder_run` de 4,0 s e 7,4 s. Trocar a rota do encoder move menos o total do que reduzir o custo do editor.

**Aquecimento preservado nos dados.** As quatro células do CPU no recorte de 40 s **degradam monotonicamente** (30,7 → 31,6 → 37,6 → 46,6 s) enquanto o H1 fica plano (27,5 → 25,5 → 26,6 → 26,3 s). A bateria subiu de 30,7 °C a 34,1 °C no bloco CPU e ficou em 30,7–31,1 °C no bloco H1. O aquecimento **não** foi removido dos dados; ele é parte do resultado.

**Térmica e ambiente, por bloco** (`dumpsys battery` e `thermalservice` lidos separadamente):

| Bloco | Bateria antes → depois | thermalservice | thermal_status | MemAvailable mín. | Amostras |
|---|---|---|---:|---:|---:|
| f0-h1 (40 s) | 30,7 → 31,1 °C | 41,5 °C | 0 | 2,97 GiB | 48 |
| f0-cpu (40 s) | 31,1 → 34,1 °C | 41,5 °C | 0 | 3,02 GiB | 67 |
| f1-cpu (curto) | 34,1 → 34,1 °C | 41,5 °C | 0 | 3,44 GiB | 23 |
| f1-h1 (curto) | 34,1 → 34,6 °C | 41,5 °C | 0 | 4,50 GiB | 20 |

Todos os blocos iniciaram com bateria **≤36 °C** (máximo 34,1 °C), sem necessidade de espera. O `thermal_*` do recibo (95 na R39) **não** foi usado como temperatura de bateria.

**Lacuna declarada.** Não há prova de reuso de sessão: cada célula abre encoder, projetor e editor. O número de aberturas do encoder é 2 no recorte de 40 s (troca T400→T200 dentro da célula) e 1 no curto. Portanto o total medido **inclui a abertura** e não representa cenário residente.

## 3. Reconciliação crítica — clipes com falha × ocorrências

Método: reaproveitados os 202 pares da R39 e a referência congelada, auditados por **ocorrência** (multiconjunto) com a heurística congelada da R39 sobre os 134 IDs prioritários. Nenhuma referência foi alterada.

| Rota | Tipo | Ocorrências com falha | Clipes com falha |
|---|---|---:|---:|
| CPU F2 | número | 57 | 46 |
| CPU F2 | negação | 6 | 5 |
| **CPU F2** | **total** | **63** | **50** |
| H1 | número | 58 | 46 |
| H1 | negação | 6 | 5 |
| **H1** | **total** | **64** | **49** |

**Pareado:** 49 clipes falham em **ambas** as rotas; **1 só no CPU** (`ptbr-conf_1618`); **0 só no H1**; 84 passam em ambas; 9 clipes ficam em `rever` (escopo de negação) nas duas rotas.

**Por classificação (falhas):** duplicação 34/34, troca de valor 9/9, omissão 7/7, negação duplicada 6/6, inserção 7 (CPU) × 8 (H1). A diferença de uma ocorrência entre rotas é a inserção de "um" em `ptbr-conf_1630`.

### 3.1 Casos preservados pela ordem

**`ptbr-conf_1618` (4.892 → 4.2).** CPU: "chegando a **4.2** metros" → **troca de valor** (falha). H1: "chegando a **4.892** metros" → **concorda**. É a única falha exclusiva do CPU e a favor do H1.

**`ptbr-test_1986` (109 → 199 + duplicação).** CPU: ano **1989 duplicado**, mas **109 preservado**. H1: ano **1989 duplicado** *e* **109 → 199** (troca de valor). A duplicação é compartilhada e **não apaga** a troca de valor: o H1 carrega corrupção adicional neste clipe, ainda que ambas as rotas falhem.

### 3.2 O que a contagem NÃO autoriza

**Não há aprovação semântica.** O empate por clipe (49 × 49 falhas compartilhadas) não absolve o critério original de *não ter mais erros de número ou negação*: **49 clipes falham o gate crítico nas duas rotas** e a maioria dos erros é de modelo, não de rota. A frase "H1 não é inferior" só se sustenta para o desfecho binário por clipe.

**Pendências preservadas.** Os 9 clipes em `rever` (escopo de negação por janela de 4 tokens) e os 15 da [fila focal de escuta](<../evidencias/E7-R40/E7-R40-FILA-ESCUTA.csv>) seguem **pendentes**; a fila foi preservada sem alteração e a referência F01 não foi tocada.

## 4. Decisão

| Pergunta | Resposta |
|---|---|
| Rota arquivo curto | **H1** (candidata; mediana 10,04 s contra 11,94 s no curto) |
| Rota arquivo longo | **H1** (candidata; mediana 26,41 s contra 34,55 s no recorte de 40 s) |
| Meta 10 s na melhor rota | **não atingida** (H1: 26,41 s) |
| Meta 20 s no CPU | **não atingida** (CPU F2: 34,55 s) |
| Meta RSS ≤3 GiB | **H1 atinge** (2,91 GiB); **CPU F2 não** (4,85 GiB) |
| Sessão quente | **sem prova** (todas as células reabrem a sessão) |
| Geometria do aceite | **8 s/2 s, T200/T400** — a única medida; 40 s/2 s segue sem prova |
| Não inferioridade no gate crítico | **sim por clipe** (0 falhas exclusivas do H1; 1 exclusiva do CPU a favor); **não** como aprovação semântica |

**H1 permanece candidata** a arquivo curto e longo com base **descritiva**: melhor nas duas entradas, pico de memória dentro do teto de 3 GiB e nenhuma falha crítica exclusiva. **A candidatura não é homologação**: as metas literais de latência não foram atingidas por rota alguma, a meta de sessão quente segue sem prova e 49 clipes falham o gate crítico nas duas rotas.

**Não confundir:** resultados **descritivos** de bancada na configuração medida; não são aceite de produto. Integração ao SIG (E8), tempo real ao vivo (E9), editor Vulkan e sonda NPU integral permanecem fora. **E8 exige decisão e ordem próprias.**

## 5. Custódia

- **Preservado:** R39 e R40 intactos (nenhum arquivo reescrito); referência F01 e fila R2 não alteradas; fila focal de 15 preservada.
- **Entregue em `evidencias/E7-R41/`:** `E7-R41-TEMPOS.csv` (16 células), `E7-R41-TELEMETRIA.csv` (158 amostras), `E7-R41-RECONCILIACAO.csv`, `E7-R41-report.json` validado em schema v3 (`Draft202012Validator` + `FormatChecker`, erros=0), `E7-R41-report-validation.txt`, `E7-R41-SHA256.txt` (report JSON na primeira linha) e `logs/` com o driver, o portão, a execução e os quatro recibos.
- **Limitações:** heurística congelada não vê compostos extensos, frações nem ordinais; escopo de negação por janela de 4 tokens; auditoria de **texto**, sem escuta de áudio nesta rodada; aparelho com `com.sig.harness` em primeiro plano e `loadavg` ~10; nenhuma extrapolação por RTF.

## 6. Evidências

[Relatório JSON](<../evidencias/E7-R41/E7-R41-report.json>) · [Tempos](<../evidencias/E7-R41/E7-R41-TEMPOS.csv>) · [Telemetria](<../evidencias/E7-R41/E7-R41-TELEMETRIA.csv>) · [Reconciliação](<../evidencias/E7-R41/E7-R41-RECONCILIACAO.csv>) · [Validação schema v3](<../evidencias/E7-R41/E7-R41-report-validation.txt>) · [Manifesto](<../evidencias/E7-R41/E7-R41-SHA256.txt>) · [Driver](<../evidencias/E7-R41/logs/rodar_r41.py>) · [Portão](<../evidencias/E7-R41/logs/prep-e7r41.json>) · [Execução](<../evidencias/E7-R41/logs/execucao-e7r41.json>)

Devolvido para parecer.
