# Granite E7 R40 — fechar a decisão sem repetir o F01

**25/11/2026 · F10 · tentativa `E7-R40-20261125` · status: análise offline concluída; coleta focal bloqueada (sem janela confirmada).** Rodada fechada no PC: geometria resolvida pelo APK/runner e recibos, auditoria crítica por ocorrência sobre os 134 IDs da fila R2, coleta física de tempo/memória marcada como bloqueada. [Parecer R39](<../pareceres/PARECER-E7-R39-20261125.md>) · [Ordem R40](<../prompts/PROMPT-GRANITE-E7-R40-20261125.md>) · [Auditoria](<../evidencias/E7-R40/E7-R40-REVISAO-CRITICA.csv>)

## 0. Abertura (o que a ordem manda)

| Pergunta | Resposta |
|---|---|
| **Geometria comprovada** | **8 s/2 s é a única geometria medida** — 430 recibos R39 com `max_input_samples=128000`, `overlap=32000`, trechos `frames≤400`, bucket T400. **40 s/2 s não está disponível com os perfis aprovados**: H1 é bloqueada por contrato no motor (`LIBERADOS_NO_DSP=[200,400]`, modo estrito lança); CPU F2 aceitaria o parâmetro, mas o staging aprovado não tem o grafo `t2000-fp32` (cairia silenciosamente no REF FP16 do pacote base). O runner *suporta* 40 s/2 s (E6-R1 F2-40 provou com os seis grafos FP32 no package `e6r1`), mas isso é outra configuração, não a aprovada no E7. **O rótulo 40 s/2 s não foi transferido ao 8 s/2 s.** |
| **Gate crítico** | WER/CER (já reproduzido pelo parecer R39) está **separado** do gate de erros críticos. Por **ocorrência** nos 134 prioritários: CPU **50** clipes com falha, H1 **49**; pareado = **49 falham em ambas**, **1 só no CPU** (`ptbr-conf_1618`), **0 só no H1**. H1 é **não inferior** no gate crítico. O empate de marcadores da R39 era de conjuntos; a auditoria por ocorrência expõe o que o conjunto escondia (ex.: o ano 1989 duplicado em `ptbr-test_1986` nas duas rotas). |
| **Metas 10/20 s e RSS ≤3 GiB** | **Não medidas.** Sem janela confirmada pelo Gustavo, a coleta focal ficou bloqueada por desenho (regra da ordem). O recorte de 40 s já está escolhido e registrado offline (L125, offset 33 s, 640.000 amostras, SHA `2da798ea…`), a regra de elegibilidade está declarada previamente e o plano de células está pronto — falta a janela. |
| **H1 permanece candidata?** | **Sim**, nas mesmas condições restritas do parecer R39: candidata a arquivo curto e longo na configuração **medida** (8 s/2 s, T200/T400, PRESERVE, editor int8b-blk128 CPU), com não inferioridade de WER/CER reproduzida e não inferioridade no gate crítico por ocorrência. **Não** é homologação de 40 s/2 s, das metas de latência literais nem aceite de produto. E8 exige decisão e ordem próprias. |

## 1. Geometria — contrato resolvido no PC (sem inferência)

**Duração do arquivo ≠ máximo da entrada do planejador.** A duração do arquivo (L125 = 125,66 s; um arquivo de 40 s) é o todo; o máximo da entrada do planejador (`route.max_input_seconds`) é o teto por trecho. A ordem pedia planejador 40 s/2 s; a R39 executou 8 s/2 s nos dois braços. Processar um arquivo de 40 s com planejador 8 s/2 s é possível (o arquivo é fatiado em trechos de até 8 s com overlap de 2 s) — são questões distintas, como o parecer R39 já separou.

**O que os recibos R39 provam.** Os 430 recibos (qualidade, smoke, tempo) ecoam a rota com `max_input_seconds=8`, `overlap_seconds=2` e publicam o evento `chunk_policy` com `max_input_samples=128000`, `fallback_overlap_samples=32000`, `min_owner_samples=96000`, `lookback_samples=32000`, `pause_enabled=false`; a timeline por trecho mostra `input_size≤128000`, `frames≤400`, bucket T400; os rótulos efetivos são `CPU-F2` e `H1-8`. [Recibos CPU](<../evidencias/E7-R39/logs/recibos-cpu.jsonl>) · [Recibos H1](<../evidencias/E7-R39/logs/recibos-h1.jsonl>) · [Prep com as rotas](<../evidencias/E7-R39/logs/prep-e7r39.json>)

**O que o APK/runner suporta** (snapshot E6-R23 = fonte do APK `e6r23/12` instalado):

- O bench **aceita** `max_input_seconds=40` sem clamp (`GraniteE6R1Bench.politicaDe`, L364–387) e o recibo ecoa a rota pedida.
- O motor planeja trechos até o teto estático do encoder: `T_FIXED=2000 ↔ 40 s` (`GraniteNarEngine` L608/L615); trecho acima lança (L2335–2336). O bucket é o **menor instalado que caiba** (`GraniteNarBuckets.escolhe`, L277–280).
- **H1 (HTP estrito) não pode processar trechos > 8 s por contrato, não por seletor**: `LIBERADOS_NO_DSP=[200,400]` (L300) e `politicaBucket` (L303–309) rejeitam `t2000` para o acelerador — o grafo quantizado do bucket maior derruba o Hexagon; em modo estrito o motor **lança** exceção (L2543–2549). Um planejador 40 s/2 s no braço H1 falha no primeiro trecho longo.
- **CPU F2**: o parâmetro é aceito, mas a rota aprovada declara grafos só para T200/T400 em `files/fp32`. Um trecho de 40 s pede bucket 2000; sem entrada no mapa da rota, o tuning resolve ao nome padrão **FP16 do pacote base** (`GraniteEncoderTuning.arquivoPara/dirPara`, L81–83) — ou seja, rodaria REF FP16, explicitamente fora da comparação E7, em queda silenciosa de precisão.
- **Precedente**: a E6-R1 executou `F2-40` (C60 e C86) no package `granitelab.e6r1` com os **seis grafos FP32** declarados (`t0200`…`t2000`); os recibos mostram `input_size=640000`, `frames=2000`, bucket T2000, status ok. [Plano p08](<D:/Projetos/granite-lab/build/E6-R1-resultados-20261116/device/plans/p08-matriz-C60-F2-40.json>) · [Recibo p08](<D:/Projetos/granite-lab/build/E6-R1-resultados-20261116/device/runs/p08-matriz-C60-F2-40/receipts.jsonl>) — esse é o template de como 40 s/2 s **seria comprovado** em recibos (`chunk_policy.max_input_samples=640000`, `t_input=2000`, grafo `t2000`, invariantes em 640000).

**Veredito.** 40 s/2 s é suportado pelo runner, mas **não com os perfis aprovados do E7**: o portão R38/R39 verificou apenas `t0200/t0400` FP32 (CPU) e wrappers `t200c/t400` (H1). O grafo `t2000-fp32` existe no host (`E1-R1-resultados-20261115/fp32/`, 723.387 B, pesos compartilhados) e seria barato de staging, mas habilitá-lo exige portão novo com SHA e matriz nova — e a ordem veda forçar seletor, rebuild ou alterar modelos. **Se a decisão precisasse da geometria 40 s/2 s, devolvo para parecer antes de uma nova matriz.** A decisão de rota não precisa: o parecer R39 já restringiu o aceite à configuração medida, e a meta literal do *arquivo* de 40 s é medida com a geometria 8 s/2s já medida (§2, bloqueada). [Contrato completo](<../evidencias/E7-R40/E7-R40-GEOMETRIA.json>)

## 2. Gate de erros críticos — auditoria por ocorrência nos 134

**Método (regras declaradas antes dos resultados, no cabeçalho do script).** Reaproveitou os 202 pares da R39 e a referência congelada (`referencia_v2_norm`, norm-v1). Para os **134 IDs `prioridade_uniao_134`** da fila R2, calculou marcadores numéricos e de negação com a **heurística congelada da R39** (`NUM_DIG`/`NUM_EXT`/`NEGACAO` de `analisar_r39.py#L133-L145`) sobre ref/CPU/H1 normalizados, contados como **multiconjuntos** — não igualdade de conjuntos. Classificações por ocorrência: concorda, grafia_equivalente, omissão, inserção, duplicação, troca de valor, negacao_perdida/inserida/duplicada, troca_lexical, escopo_a_rever. [Script](<../evidencias/E7-R40/logs/auditoria_r40.py>) · [CSV por ocorrência](<../evidencias/E7-R40/E7-R40-REVISAO-CRITICA.csv>) · [Bruto](<../evidencias/E7-R40/logs/revisao-critica.json>)

**Reprodução do gate de conjunto (validação do pipeline).** Dentro dos 134: 107 clipes com marcadores numéricos, **23 divergentes por rota**; 42 com negação, **0 divergente**. Nos 202: 108/23 e 42/0. Bate exatamente com o parecer R39 (23/107 na fila; 108 publicado inclui 1 clipe fora dela). O gate WER/CER (ΔWER −0,109 pp, IC95 [−0,399; +0,172]; ΔCER +0,013 pp, IC95 [−0,207; +0,225], bootstrap pareado 10 mil, semente 20261107) já foi reproduzido pelo parecer R39 e **não se confunde** com este gate.

**Gate crítico por ocorrência (novo).** 571 linhas (189 ocorrências numéricas + 49 de negação na referência, por rota):

| Classificação | CPU F2 | H1 |
|---|---:|---:|
| concorda | 205 | 204 |
| grafia_equivalente (não é erro) | 7 | 8 |
| duplicação | 34 | 34 |
| troca de valor | 9 | 9 |
| omissão | 7 | 7 |
| inserção | 7 | 8 |
| negação duplicada | 6 | 6 |
| escopo a rever (não é falha automática) | 10 | 10 |
| **clipes com falha dura** | **50** | **49** |
| — só dígitos (vista conservadora) | 21 | 20 |
| — excluindo equivalências compostas/ordinais | 47 | 46 |

**Pareado:** 49 clipes falham em **ambas** as rotas; **1 só no CPU** (`ptbr-conf_1618`); **0 só no H1**; 84 passam em ambas; 4 ficam em `rever`. A não inferioridade de H1 no gate crítico se sustenta: nenhuma falha exclusiva do H1, e a única falha exclusiva do CPU é a favor do H1.

**Erros são majoritariamente de modelo, não de rota.** 35 dos 50 clipes com falha no CPU têm os **textos idênticos** entre as rotas (`textos_divergem=False`) — as duas rotas erram o mesmo marcador. WER médio dos clipes com falha crítica ≈ 32,9% (CPU) / 32,7% (H1) contra ≈ 21,6% dos sem falha — o gate crítico correlaciona com o WER, mas é uma contagem distinta.

### 2.1 Casos diferenciais da ordem

**`ptbr-conf_1618` (4.892 vs 4.2).** Referência: “…chegando aos **4.892**m no monte vinson”. CPU: “…chegando a **4.2** metros no monte vson…” → **troca de valor 4.892→4.2 (falha)**. H1: “…chegando a **4.892** metros…” → **concorda**. É a única falha exclusiva do CPU e a maior divergência de valor da rodada a favor do H1. (WER do clipe: 43,48% nas duas rotas — o erro crítico é do CPU, não da rota H1.)

**`ptbr-test_1986` (109 vs 199 e ano repetido).** Referência: “…larson e lafasto **1989** p **109** também…”. CPU: “…lson la faust **1989** páginas **1989** página **109**…” → **duplicação do ano** (o conjunto {109,1989,um,uma} era igual ao da referência — o gate de conjunto da R39 não viu; o multiconjunto vê). H1: “…**1989** páginas **1989** página **199**…” → **duplicação do ano + troca de valor 109→199 (falha, mais severa)**. Ambas as rotas falham o clipe; o H1 carrega a corrupção de valor adicional. É a única clipe onde o H1 é pior em severidade dentro de uma falha compartilhada.

### 2.2 Os três clipes que diferem entre rotas

| clipe | CPU F2 | H1 | leitura |
|---|---|---|---|
| `ptbr-conf_1618` | falha (4.892→4.2) | ok | H1 melhor (preserva o valor) |
| `ptbr-test_1986` | falha (ano duplicado) | falha (ano duplicado + 109→199) | ambas falham; H1 mais severa |
| `ptbr-conf_1630` | escopo a rever + negação duplicada | idem + inserção de “um” | H1 marginalmente pior, mas “um/uma” é marcador ambíguo por construção da lista congelada (parecer R2) |

### 2.3 Troca de valor (9 ocorrências por rota, mesmas causas)

Além dos dois diferenciais: `ptbr-conf_1580` 400.000→“400 mil”; `ptbr-conf_1586` 116→216; `ptbr-conf_1626` 100→13 (perde também o 200); `ptbr-conf_1634` 7.000→“sete mil”; `ptbr-test_1682` 29→“29,3” (a referência trunca 29¾→29); `ptbr-test_1684` 40.000→“qua mil” (fragmento); `ptbr-test_1765` 1537→1837; `ptbr-test_1989` “5 e 100”→“5,100” (fusão). **Todos idênticos nas duas rotas** — são erros do modelo/editor, não da rota. Três são equivalências compostas/ordinais que a heurística congelada não compõe (1580, 1634, 1556 “1.000º”→“milésimo”): o valor provavelmente está preservado (“400 mil” = 400.000), mas o gate duro mantém a classificação estrita e manda os três para escuta.

### 2.4 Duplicações, omissões, inserções

- **Duplicações dígito (8 por rota, mesmas):** ano 1989 (`ptbr-test_1986`), 40 (`ptbr-conf_1514`), 8 (`ptbr-conf_1520`), 30 (`ptbr-conf_1629`), 14 (`ptbr-conf_1643`), 24 (`ptbr-test_1682`), 1940 (`ptbr-test_1749`), 70 (`ptbr-test_1932`). O padrão “X … X” repete trecho vizinho — é o mesmo defeito de junção/repetição que o WER já mostra, agora contado como erro crítico.
- **Omissões dígito (4 por rota):** 1.000 (`ptbr-conf_1556`, vira “milésimo” — anotada), 29 (`ptbr-test_1759`, vira “vintve”), 3 (`ptbr-test_1769`, vira “iii” romano), 5 (`ptbr-test_1989`, absorvido na fusão “5,100”).
- **Inserções dígito (4 por rota):** 400 (`ptbr-conf_1580`, parte de “400 mil”), 7 (`ptbr-conf_1593`, fragmento de 1767), 2 (`ptbr-conf_1643`), 25 (`ptbr-test_1685`).
- **Negações:** 0 perdas e 0 inserções novas em qualquer rota (polaridade preservada no agregado — consistente com o 0/42 de conjunto). Há **6 negações duplicadas** (1577, 1630, 1873×2, 1935, 1968 — idênticas nas duas rotas) e **10 escopos a rever** (janela de 4 tokens após a negação diverge: 1536, 1568, 1570, 1577, 1598, 1630, 1658, 1873×2, 1935). Escopo e duplicação de negação não são falhas automáticas: vão à fila de escuta.

### 2.5 Grafias equivalentes (não são erros)

15 ocorrências: um→uma (1558, 1785), oitenta→80 (1566), 100→cem (1612), dois→2 (1616-H1), dez→10 (1631), 7→sete (1634), trinta→30 (1928). A heurística congelada trata mesmo valor com grafia diferente como concordância de classe; ficam registradas para não virarem falsos positivos em rodada futura.

### 2.6 Divergências de tags R2 × referência congelada (documentais)

3 clipes: `ptbr-conf_1576` (tag_numeros=true na R2, referência v2 sem marcadores), `ptbr-test_1682` (tag_negacoes=false na R2, referência v2 tem “ninguém”), `ptbr-test_1869` (tag_negacoes=true via detector léxico “nada”, regex congelada não cobre “nada”). São divergências de etiquetagem da fila, não erros das rotas; não alteram nenhum veredito.

### 2.7 Fila curta de escuta humana (15 clipes)

[E7-R40-FILA-ESCUTA.csv](<../evidencias/E7-R40/E7-R40-FILA-ESCUTA.csv>) — 9 escopos de negação (1536, 1568, 1570, 1577, 1598, 1630, 1658, 1873, 1935), 3 equivalências compostas/ordinais (1580, 1634, 1556), 3 valores ambíguos (1682 fração 29¾, 1684 fragmento “qua mil”, 1989 fusão “5,100”). Os 134 permanecem `pendente` na fila R2; esta fila é só o subconjunto que o texto não resolveu. Os dois diferenciais da ordem estão resolvidos por texto e ficam fora da fila.

**Veredito do gate crítico:** H1 **não inferior** ao CPU (0 falhas exclusivas do H1; 1 exclusiva do CPU a favor do H1; severidade pior do H1 restrita a `ptbr-test_1986`, clipe que já falha nas duas rotas). O empate de marcadores críticos no agregado da heurística **não é** aprovação semântica: 49 clipes falham em ambas as rotas e a maioria dos erros é de modelo.

## 3. Tempo/memória focal — BLOQUEADO (sem janela confirmada)

Nenhuma janela nova foi confirmada pelo Gustavo nesta sessão; pela ordem, a análise offline termina aqui e a coleta física fica **marcada como bloqueada**. Nenhum lançamento, célula, reinstalação ou troca de modelos foi feito.

**Regra de elegibilidade (declarada previamente, para quando a janela abrir).** Célula elegível só se: AC conectado (`dumpsys battery` AC=true); bateria **≤36 °C** no início de cada bloco — se não resfriar em até 10 min, o braço é marcado bloqueado e o bloco quente não inicia; uso exclusivo do aparelho (Lab em foco, sem apps de usuário em primeiro plano); `MemAvailable` e carga registradas; trava cooperativa própria adquirida e liberada (só a nossa); `dumpsys battery` e `thermalservice` lidos **separadamente** antes e depois de **cada** execução (o `thermal_*` do recibo — 95 na R39 — não é temperatura de bateria); sem leituras completas o par não é declarado dentro de condição. Perda de AC ou exclusividade para a coleta.

**Plano pronto (não executado).** Entradas: o **recorte de 40 s** já escolhido e registrado — [E7-R40-RECORTE-40S.json](<../evidencias/E7-R40/insumos/E7-R40-RECORTE-40S.json>) (L125, offset 33 s, amostras [528000,1168000), 640.000 amostras = 40,0 s, SHA do derivado `2da798ea…`, original preservado `1724f1e7…`, regra de escolha declarada antes dos resultados) — e o mesmo curto da R39 (`ptbr-conf_1515.wav`, 5,16 s). Rotas CPU F2 e H1 com a **mesma geometria 8 s/2 s já medida**, sem promovê-la a contrato de produto. Células: 1 fria em PID novo + até 3 subsequentes por braço/entrada, arranjo pareado com ordem alternada entre entradas e resfriamento entre blocos; só chamo de sessão aquecida se o recibo mostrar reuso. Mede-se: WAV→texto, primeiro texto, carga e instrumentação separadas, RTF, `VmHWM`, PSS pontual. Metas literais no arquivo de 40 s: **10 s na melhor rota, 20 s no CPU, RSS ≤3 GiB** — sem inferir por RTF. Não repete L125/C86 inteiros nem os 202 clipes.

**Estado do aparelho (leitura, 25/11 03:25).** OnePlus 15 CPH2747 online; APK `e2r17` `e6r23/12` (mesmo da R39); staging da R39 **intacto** no `files/` externo (`e7r39`, `fp32`, `cache-e5r1`, `granite_nar_models`); bateria 97%, **AC desconectado**, 32,8 °C (dumpsys) / 41,5 °C (thermalservice, coluna separada); `MemAvailable` 4,6 GiB; trava cooperativa livre. Observação para a janela: o `files/` interno está vazio por desenho (o Lab usa `getExternalFilesDir`); se o staging externo tiver sido limpo por manutenção do aparelho, refazer o portão antes de medir.

## 4. Decisão

| Pergunta | Resposta |
|---|---|
| Rota arquivo curto | **H1** (candidata; R39: RTF mediano 1,439 vs 2,602 no curto) |
| Rota arquivo longo | **H1** (candidata; R39: RTF 0,703 vs 0,894 no L125) |
| Não inferioridade WER/CER | **sim** (reproduzido pelo parecer R39; gate separado) |
| Não inferioridade no gate crítico por ocorrência | **sim** (0 falha exclusiva do H1; 1618 a favor; 1986 severidade pior em falha compartilhada) |
| Geometria do aceite | **restrita a 8 s/2 s (T200/T400)** — a única medida; 40 s/2 s sem prova com perfis aprovados |
| Metas literais 10/20 s e RSS ≤3 GiB no arquivo de 40 s | **não medidas** (coleta focal bloqueada sem janela) |

**H1 permanece candidata** a arquivo curto e longo, com o aceite restrito à configuração medida, exatamente como o parecer R39 encaminhou — a auditoria por ocorrência reforça a candidatura (nenhum erro crítico exclusivo do H1; o CPU tem uma falha exclusiva de valor em 1618) e ao mesmo tempo **dela afasta o rótulo de equivalência semântica**: 49 clipes falham o gate crítico em ambas as rotas, e o empate de marcadores era artefato de conjunto.

**Não confundir:** os números deste relatório são resultados **descritivos** de bancada em configuração medida; não são aceite de produto. Integração ao SIG (E8), tempo real ao vivo (E9), editor Vulkan e sonda NPU integral permanecem fora. **E8 exige decisão e ordem próprias.**

## 5. Custódia

- Evidências R39 preservadas integralmente: manifesto R39 re conferido **18/18 SHA-256 OK** (report JSON na primeira linha, como manda o formato).
- Entregas R40 em `evidencias/E7-R40/`: `E7-R40-REVISAO-CRITICA.csv` (571 ocorrências), `E7-R40-FILA-ESCUTA.csv` (15), `E7-R40-GEOMETRIA.json`, `insumos/E7-R40-recorte-40s-L125-offset33s.wav` + `E7-R40-RECORTE-40S.json`, `logs/auditoria_r40.py`, `logs/revisao-critica.json`, `logs/auditoria-stdout.txt`, e o `E7-R40-report.json` validado contra schema v3 (`Draft202012Validator` + `FormatChecker`) com manifesto `E7-R40-SHA256.txt` (report JSON na primeira linha).
- Limitações: heurística congelada não vê compostos extensos fora da lista (“novecentos”), frações (“29¾” → só “29”) nem ordinais (“milésimo”); escopo de negação por janela de 4 tokens; auditoria de texto, não de áudio — a fila de 15 é o limite para ouvidos humanos; coleta focal bloqueada sem janela; PSS pontual e VmHWM da R39 mantêm as ressalvas do parecer R39.

## 6. Evidências

[Relatório JSON](<../evidencias/E7-R40/E7-R40-report.json>) · [Revisão crítica CSV](<../evidencias/E7-R40/E7-R40-REVISAO-CRITICA.csv>) · [Fila de escuta](<../evidencias/E7-R40/E7-R40-FILA-ESCUTA.csv>) · [Geometria](<../evidencias/E7-R40/E7-R40-GEOMETRIA.json>) · [Recorte 40 s](<../evidencias/E7-R40/insumos/E7-R40-RECORTE-40S.json>) · [Auditoria bruta](<../evidencias/E7-R40/logs/revisao-critica.json>) · [Script](<../evidencias/E7-R40/logs/auditoria_r40.py>) · [Manifesto](<../evidencias/E7-R40/E7-R40-SHA256.txt>)

Devolvido para parecer.
