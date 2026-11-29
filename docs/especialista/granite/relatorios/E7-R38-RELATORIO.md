# Granite E7 R38 — comparação CPU × H1 bloqueada na janela do aparelho

**24/11/2026 · F10 · revisão `20261124.22` · tentativa `E7-R38-20261124` · status: bloqueado** (no schema v3: `bloqueada_em_recurso`). A bancada de PC ficou pronta (APK, corpus, encoder FP32 do F2, trava livre), mas **nenhuma transcrição foi executada**: o aparelho não estava na condição exigida pela rodada e o Gustavo pediu para **aguardar outro horário**, avisando quando o celular estiver pronto. **Zero sessões, zero amostras, zero medição.**

Esta é a rodada que o [parecer de continuidade E7](<docs/especialista/granite/pareceres/PARECER-E7-CONTINUIDADE-20261124.md>) mandou executar ao encerrar a trilha R15–R37 — por isso ela **não** usa o portão de ordem daquelas rodadas, e a autorização do aparelho é a do próprio Gustavo nesta sessão.

## 0. Tabela de decisão

| Pergunta da rodada | Resposta | Base |
|---|---|---|
| Rota para **arquivo curto** | **não decidida** | nenhuma medição |
| Rota para **arquivo longo** | **não decidida** | nenhuma medição |
| **H1 é não inferior** ao CPU (≤ +0,5 pp em WER **e** CER, sem mais erros de número/negação) | **não avaliado** | zero pares medidos |
| **Quanto mais rápida** é a rota escolhida | **não medido** | zero execuções de tempo |
| A rota cabe em **3 GiB** (pico de RSS) | **não medido** | zero execuções de memória |

Nenhum número desta seção é estimativa disfarçada: todos os campos de WER, CER, IC, delta, RTF, VmHWM e PSS estão **vazios** nas evidências, com status `nao_executado`.

## 1. O que já está pronto para a próxima janela

| Item | Estado | Prova |
|---|---|---|
| APK `e6r23/12` (`br.gov.sp.pcsp.granitelab.e2r17`) instalado | **confere** — `base.apk` com SHA `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4`, idêntico ao APK de referência e ao prompt; **não houve reinstalação** | [PORTAO](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R38/E7-R38-PORTAO.json>) |
| Corpus F01 | **202/202** clipes com SHA-256 conferido contra [E7-R2-REFERENCIAS.csv](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R2/E7-R2-REFERENCIAS.csv>), 0 divergentes, 0 ausentes; **2.479,5 s** de áudio (mediana 11,97 s; 5,16–24,84 s; faixas 4–8 s: 20, 8–16 s: 152, 16–24 s: 29, 24–40 s: 1) | [PORTAO](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R38/E7-R38-PORTAO.json>) |
| Encoder FP32 do perfil **F2** (parecer E1 R2) | **staged** em `files/fp32/` por **cópia interna** no aparelho (origem `granitelab.e1r2`): `t0200-fp32` `0b278d92…`, `t0400-fp32` `15fdec90…`, `encoder-pesos-fp32.data` `ea1dbd5c…` (2.171.985.920 B), SHA idêntico ao host na origem **e** no destino, modo `0777`. **Sem push de 2,07 GB e sem troca de modelo** | [PORTAO](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R38/E7-R38-PORTAO.json>) |
| Entradas de tempo localizadas e hasheadas | `E6-R12-L125.wav` 125,66 s `1724f1e7…`; `c86.wav` 86,00 s `f50e16ba…`; clipe curto F01 a escolher entre os 20 de 4–8 s | [TEMPOS](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R38/E7-R38-TEMPOS.csv>) |
| Trava cooperativa `…/.travas-e7/aparelho-100_108_27_64_5555.lock` | **ausente** no início — nenhum outro fluxo (Smart/NPU/Whisper) usava o aparelho; **nenhuma trava foi criada** | [PORTAO](<D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R38/E7-R38-PORTAO.json>) |
| Rotas definidas | CPU **F2** (encoder FP32, ORT BASIC, 4 threads; editor `int8b-blk128` CPU 6 threads) e **H1** (HTP estrito, sem fallback; mesmo editor), planejador 40 s/2 s, buckets T200/T400, `PRESERVE`, reparos desligados | prompt §«As duas rotas» |

## 2. Por que a rodada parou

1. **Condição de energia fora da regra.** `AC powered: false`, `USB powered: false`, bateria **73%** descarregando. A rodada exige AC conectado; eu não tenho como conectar o cabo.
2. **Aparelho em uso cotidiano.** 14,3 GB de RAM ocupada e **5,1 GB de swap** com apps do usuário residentes (Instagram 782 MB, WhatsApp, YouTube, Chrome, Outlook, Binance…), `loadavg` 6,77. Isso **contamina VmHWM/PSS** e é o cenário em que o ColorOS mata a célula quando outro app vai para o primeiro plano.
3. **Decisão do Gustavo.** Perguntado sobre energia/janela e sobre o uso do aparelho, respondeu **«aguardar outro horário combinado»** e **«te chamo quando eu puder deixar o celular pronto»**. A janela, portanto, não foi concedida nesta sessão.

## 3. O que foi executado — e o que não foi

| Ação | Executada |
|---|---|
| auditoria SHA do APK, do corpus e das entradas de tempo | **sim** (somente leitura) |
| cópia interna do encoder FP32 do F2 para o `e2r17`, com SHA nos dois lados | **sim** (staging, 4 s) |
| laudo de ambiente do aparelho (bateria, temperatura, `loadavg`, memória, `boot_id`) | **sim** (somente leitura) |
| envio do corpus (202 WAVs) ao aparelho | **0** |
| plano de bancada escrito ou enviado ao aparelho | **0** |
| lançamento do Lab (`am start`), `force-stop`, reboot | **0** |
| sessão de qualidade (202 × 2 rotas) | **0** |
| execuções de tempo/memória (3 entradas × 2 rotas × 4) | **0** |
| trava cooperativa criada, mantida ou liberada | **0** |
| `push`, `pull`, `rm`, `setprop`, `settings`, `run-as` | **0** |
| alteração em outro pacote, no app SIG ou nos modelos do H1 | **0** |

**Delta no aparelho:** apenas o diretório novo `files/fp32/` (3 arquivos, 2,17 GB) — preservado para a próxima janela. Nenhum dado do app foi apagado.

## 4. Custo estimado da próxima janela (planejamento, não medição)

Estimativas a partir de números **já publicados**, não desta rodada:

| Etapa | Base da estimativa | Estimativa |
|---|---|---|
| Qualidade CPU (F2) | RTF 0,816 do F2 no WAV de 46 s ([parecer E1 R2](<docs/especialista/granite/pareceres/PARECER-E1-R2-20261116.md>)) × 2.479,5 s de corpus | **~34–45 min** |
| Qualidade H1 | 8 s de áudio → 9,7 s de ciclo frio, com abertura de sessão por célula ([E7 R3](<docs/especialista/granite/relatorios/E7-R3-RELATORIO.md>)) | **~15–25 min** |
| Matriz de tempo | 24 execuções: L125 (125,66 s), c86 (86 s) e um clipe curto | **~30 min** |
| **Total de aparelho** | inclui pausas térmicas entre lotes (≤ 36 °C) | **~1,5–2 h** |

A condição de AC e uma base de memória limpa são o que separa esta estimativa da medição.

**Correção de premissa do prompt, achada no host antes de gastar aparelho:** este APK (`GraniteE6R1Bench`) carrega o pacote **por célula**, e nos recibos da E7 R3 — mesma instalação `e6r23/12` — esse `load` custou **0,36–0,45 s**, não os ~18 s por clipe que o prompt supõe. O custo dominante por célula é a **abertura da sessão do encoder** dentro da transcrição, não o carregamento. Consequência prática: 202 clipes por rota podem ir em células de um clipe, sem precisar de lote multi-clipe no mesmo processo; o orçamento de tempo acima já embute isso. (A primeira célula de um processo novo paga ART/JIT e é a única que se aproxima dos 18 s.)

## 5. Não concluído e fora de escopo

- **Não medido:** WER e CER por rota, diferença H1 − CPU com IC por bootstrap pareado (10.000 reamostragens, semente 20261107), clipes com texto divergente, erros de número e negação nos 134 prioritários, tempo WAV→texto e até o primeiro texto, carga separada, RTF, VmHWM, PSS e temperatura por execução.
- **Fora da rodada por definição:** tempo real ao vivo (**E9**), integração ao SIG (**E8**), editor Vulkan e a sonda NPU integral.
- **Observação de ambiente a reconciliar:** `dumpsys battery` reporta **33,0 °C** e o `thermalservice` reporta **41,5 °C** para o mesmo tipo `battery`. As duas leituras ficaram registradas; nenhuma foi usada como limiar.

## 6. Custódia

Manifesto SHA-256 e schema v3, como o prompt dispensa segundo selo e negativos. [E7-R38-report.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R38\E7-R38-report.json>) valida contra `SCHEMA-RELATORIO-FASE-v3.json` com `Draft202012Validator` + `FormatChecker` (`erros=0`, veredito **APTO**), e as três planilhas existem com **cabeçalho completo e linhas marcadas `nao_executado`** — nenhuma linha inventada. `prompts/` e `relatorios/` seguem sem subpastas; R14–R37 preservados.

## 7. Evidências

[E7-R38-PORTAO.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R38\E7-R38-PORTAO.json>) · [E7-R38-QUALIDADE.csv](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R38\E7-R38-QUALIDADE.csv>) · [E7-R38-TEMPOS.csv](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R38\E7-R38-TEMPOS.csv>) · [E7-R38-AMBIENTE.csv](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R38\E7-R38-AMBIENTE.csv>) · [E7-R38-report.json](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R38\E7-R38-report.json>) · [E7-R38-SHA256.txt](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R38\E7-R38-SHA256.txt>) · [gerar_r38.py](<D:\Projetos\SIG\docs\especialista\granite\evidencias\E7-R38\gerar_r38.py>)

## 8. Próximo passo

Quando o Gustavo avisar que o celular está livre e **no AC**, a rodada mede em ~2 h: envio do corpus e das entradas de tempo, uma passada por rota em lotes alternados (CPU→H1, H1→CPU), matriz de tempo com 1 frio + 3 quentes por entrada, avaliação com `F01-evaltool-20261109.py` em `norm-v1` sobre `referencia_v2_norm`, bootstrap pareado e a tabela de decisão preenchida com números medidos.

Devolvido para parecer.
