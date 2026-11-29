# Granite E7 R39 — comparação CPU F2 × H1 no F01 revisado

**24/11/2026 · F10 · revisão `20261124.23` · tentativa `E7-R39-20261124` · status: concluída para revisão.** Rodada medida no OnePlus 15 CPH2747, com AC, trava cooperativa própria e o Lab `e6r23/12` com SHA conferido. 202 clipes avaliados por rota e 24 execuções de tempo/memória.

## 0. Decisão

| Pergunta | Resposta |
|---|---|
| Rota para **arquivo curto** | **H1** — RTF mediano 1.439 (H1) contra 2.602 (CPU F2) |
| Rota para **arquivo longo** | **H1** — RTF 0.703 (H1) contra 0.894 (CPU F2) |
| **H1 é não inferior** ao CPU | **sim** — Δ WER -0.109 pp (IC95 [-0.399; +0.172]), Δ CER +0.013 pp (IC95 [-0.207; +0.225]); limite superior ≤ +0,5 pp em WER: sim, em CER: sim |
| **Ganho de velocidade** medido | H1 é **1.27×** mais rápido no L125 e **1.81×** no clipe curto (razão de RTF mediano). No curto o RTF passa de 1 porque a abertura de sessão domina: em tempo absoluto 6.7 s, 7.4 s, 9.5 s (H1) contra 13.4 s, 13.5 s, 13.0 s (CPU) |
| Cabe em **3 GiB** | pico de VmHWM em todas as células: CPU F2 4.86 GiB, H1 2.78 GiB — meta v4 = 3 GiB |

## 1. Qualidade — 202 clipes, norm-v1

| Métrica | CPU F2 | H1 | Δ (H1 − CPU) | IC95 do Δ |
|---|---:|---:|---:|---|
| WER (micro) | 27.44% | 27.33% | -0.109 pp | [-0.399; +0.172] |
| CER (micro) | 23.54% | 23.55% | +0.013 pp | [-0.207; +0.225] |

- **Clipes avaliados:** 202/202 no CPU F2 e 202/202 no H1; faltantes CPU: 0, H1: 0.
- **Bootstrap pareado:** 10.000 reamostragens, semente `20261107`, por clipe. `bootstrap.ok` = WER True / CER True.
- **Textos divergentes:** 48 clipes. As referências ([F01-REFERENCIA-v2.csv](<docs/especialista/granite/evidencias/F01/F01-REFERENCIA-v2.csv>), coluna `referencia_v2_norm`) não foram alteradas depois das saídas.
- **Números:** CPU 23/108 clipes; H1 23/108. **Negações:** CPU 0/42; H1 0/42.

Clipes com texto diferente entre as rotas:

| clipe | WER CPU | WER H1 |
|---|---:|---:|
| `ptbr-conf_1511` | 37.50% | 37.50% |
| `ptbr-conf_1514` | 30.00% | 30.00% |
| `ptbr-conf_1519` | 29.03% | 29.03% |
| `ptbr-conf_1520` | 25.81% | 25.81% |
| `ptbr-conf_1534` | 22.73% | 13.64% |
| `ptbr-conf_1538` | 34.62% | 34.62% |
| `ptbr-conf_1553` | 27.78% | 27.78% |
| `ptbr-conf_1556` | 34.62% | 42.31% |
| `ptbr-conf_1557` | 22.73% | 22.73% |
| `ptbr-conf_1561` | 18.75% | 12.50% |
| `ptbr-conf_1566` | 30.00% | 25.00% |
| `ptbr-conf_1584` | 26.09% | 21.74% |
| `ptbr-conf_1595` | 36.00% | 36.00% |
| `ptbr-conf_1597` | 28.57% | 28.57% |
| `ptbr-conf_1601` | 22.22% | 22.22% |
| `ptbr-conf_1616` | 36.67% | 36.67% |
| `ptbr-conf_1618` | 43.48% | 43.48% |
| `ptbr-conf_1620` | 22.22% | 19.44% |
| `ptbr-conf_1624` | 38.89% | 33.33% |
| `ptbr-conf_1625` | 47.06% | 41.18% |

## 2. Tempo e memória

| Entrada | Rota | Frio | Quentes | RTF mediano | VmHWM | PSS (fim) | Temp. início→fim |
|---|---|---:|---|---:|---:|---:|---|
| `E6-R12-L125.wav` | CPU F2 | 108.65 s | 105.41 s, 112.29 s, 119.36 s | 0.894 | 4.86 GiB | 4595 MiB | 35.9→40.6 °C |
| `E6-R12-L125.wav` | H1 | 87.56 s | 87.23 s, 88.31 s, 93.38 s | 0.703 | 2.47 GiB | 2247 MiB | 36.0→— °C |
| `c86.wav` | CPU F2 | 68.77 s | 66.99 s, 69.86 s, 68.49 s | 0.796 | 4.83 GiB | 4750 MiB | 35.7→38.5 °C |
| `c86.wav` | H1 | 56.30 s | 56.04 s, 56.32 s, 60.97 s | 0.655 | 2.63 GiB | 2233 MiB | 37.5→39.1 °C |
| `ptbr-conf_1515.wav` | CPU F2 | 11.97 s | 13.43 s, 13.46 s, 12.99 s | 2.602 | 4.66 GiB | 4586 MiB | 36.0→36.3 °C |
| `ptbr-conf_1515.wav` | H1 | 10.29 s | 6.69 s, 7.42 s, 9.55 s | 1.439 | 2.78 GiB | 2065 MiB | 36.0→36.6 °C |

**Metas do plano v4:**

- 40 s de áudio em até 10 s na melhor rota: por equivalência de RTF (0.703 no H1) → 28.1 s; **a meta literal não foi medida** (as entradas longas medidas foram 125,66 s e 86,00 s).
- 40 s de áudio em até 20 s só em CPU: por RTF (0.894) → 35.8 s.
- Pico de RSS ≤ 3 GiB: CPU 4.86 GiB, H1 2.47 GiB.

## 3. Bancada e condições

- **Despacho:** 30 lotes de qualidade (células de um clipe no `GraniteE6R1Bench`), ordem alternada CPU→H1 / H1→CPU; `force-stop` só do Lab entre lotes; no máximo uma repetição por lote falho.
- **Rotas efetivas (lidas dos recibos):** CPU `CPU` e H1 `NPU (QNN HTP)`.
- **Térmica:** 30 de 30 lotes começaram acima de 36 °C (aparelho em carga contínua); esses lotes estão marcados `dentro_de_condicao=False` — o texto segue válido, o tempo é que fica fora de condição.
- **Ambiente:** AC conectado durante a medição; `MemAvailable` e swap registrados antes e depois de cada lote em `E7-R39-AMBIENTE.csv`, com a temperatura do `thermalservice` em coluna separada da de `dumpsys battery`.

## 4. O que não foi concluído e o que está fora

- Meta **literal** de 40 s/10 s e 40 s/20 s: não medida; a avaliação é por equivalência de RTF.
- PSS é **amostra pontual** no fim da célula, não pico; o pico reportado é VmHWM.
- Os **134 clipes prioritários** do prompt não têm definição no repositório; os erros de número e negação foram reportados sobre os conjuntos derivados das referências (com número e com negação), declarados no CSV.
- **Fora de escopo:** integração ao SIG (E8), tempo real ao vivo (E9), editor Vulkan e sonda NPU integral.

## 5. Custódia

Manifesto SHA-256 com o **report JSON na primeira linha**, cobrindo relatório, JSON, CSVs e logs brutos; custódia simples, sem segundo selo nem negativos, como a ordem dispensa. R14–R38 preservados; `prompts/` e `relatorios/` sem subpastas.

## 6. Evidências

[E7-R39-report.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R39\E7-R39-report.json>) · [E7-R39-QUALIDADE.csv](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R39\E7-R39-QUALIDADE.csv>) · [E7-R39-TEMPOS.csv](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R39\E7-R39-TEMPOS.csv>) · [E7-R39-AMBIENTE.csv](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R39\E7-R39-AMBIENTE.csv>) · [E7-R39-SHA256.txt](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R39\E7-R39-SHA256.txt>) · [logs](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R39\logs>)

Devolvido para parecer.
