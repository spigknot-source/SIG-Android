# Granite E7 R42 — o editor CPU residente não paga, e o corte HTP aponta para o sufixo

**25/11/2026 · F10 · tentativa `E7-R42-20261125` · status: parcial (coleta física concluída; residência no recorte bloqueada por invariante do runner).** Janela confirmada pelo Gustavo; OnePlus 15 CPH2747 com AC, trava cooperativa exclusiva e o APK `e6r23/12` com SHA conferido. 8 processos, 2 WAVs consecutivos cada, pares espelhados A→B e B→A. [Parecer R41](<../pareceres/PARECER-E7-R41-20261125.md>) · [Ordem R42](<../prompts/PROMPT-GRANITE-E7-R42-20261125.md>) · [Tempos](<../evidencias/E7-R42/E7-R42-TEMPOS.csv>) · [Paridade](<../evidencias/E7-R42/E7-R42-PARIDADE.csv>) · [Preparação HTP](<../evidencias/E7-R42/E7-R42-HTP.json>)

## 0. Abertura — abertura vs. cálculo, ganho líquido e corte HTP

| Pergunta | Resposta |
|---|---|
| **Quanto era abertura vs. cálculo?** | A abertura do editor custa **5.884,5 ms** (média de 4 blocos do curto) e **5.846,3 ms por abertura** no recorte (2 aberturas por célula, 11.692,5 ms somados). No curto, ela é **56,6%** do `total_ms` frio médio de 10.398 ms. O cálculo do editor por trecho fica em **~2,0 s** no curto e **~3,6 s** no recorte. |
| **Ganho líquido do editor residente** | **Não há.** Mediana pareada do segundo WAV no curto: **−2,41%** (par 1: **−6,57%**; par 2: **+1,75%**). A triagem exige **≥20%** e ganho na mesma direção nos dois pares. **Reprovado nos dois critérios.** |
| **Memória** | Pico `VmHWM` **2.333 MiB** no curto — dentro do teto de 3 GiB, com folga. |
| **Existe corte HTP justificável?** | **Não nesta forma.** O corte 7\|8 remove só **18%** do corpo do editor; o sufixo (blocos 8–39) ainda responde por **3.486,5 ms de 4.321,8 ms**. Recomendação: **nenhuma prova focal** no aparelho. |
| **Medido / estimado / bloqueado** | Medido: tempos do curto, paridade, replay CPU do corte. Estimado: nada. Bloqueado: residência no recorte de 40 s (invariante do runner) e perfil por nó do editor no aparelho. |

## 1. Portão — fechado em janela confirmada

| Item | Verificação |
|---|---|
| Janela | Confirmada explicitamente pelo Gustavo nesta sessão antes de qualquer leitura de estado. |
| Aparelho | OnePlus 15 CPH2747 `100.108.27.64:5555`, único alvo tocado; o PJA110 (Whisper) não foi usado. |
| AC | `AC powered: true` em **todos** os 8 blocos. O primeiro portão acusou `false` e a coleta só começou depois de o Gustavo ligar o carregador. |
| APK | `e6r23/12`, pacote `br.gov.sp.pcsp.granitelab.e2r17`, SHA `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4` — **idêntico** ao da R41, conferido no aparelho. |
| Insumos | Recorte de 40 s SHA `2da798ea…` e curto SHA `97680cde…`, ambos conferidos **no destino**. |
| Trava cooperativa | `build/.travas-e7/aparelho-100_108_27_64_5555.lock` adquirida em modo exclusivo (`CreateNew`); liberada apenas a própria. |
| Não feito | Sem reinstalação, sem troca de modelos, sem fechar apps do usuário, sem tocar no SIG, sem editor HTP no aparelho. |

**Ressalva de exclusividade.** O fluxo de bancada foi exclusivo, mas o aparelho **não** estava ocioso: `loadavg` ficou em ~7–8 durante toda a coleta. Registrado como condição de ambiente, não como falha de portão.

## 2. Ensaio CPU residente — desenho e o erro que custou orçamento

**Desenho correto (o que foi executado).** 8 processos: 2 entradas × 2 pares espelhados × 2 braços. Cada processo roda **uma célula com `runs=2`**, isto é, **dois WAVs consecutivos no mesmo processo** — o primeiro paga a abertura, o segundo mede a residência. A **única** diferença entre A e B é a política de vida do editor na troca T400→T200:

| Braço | `editor_close_on_swap` | Efeito |
|---|---|---|
| **A** (controle H1 da R41) | `true` | o editor fecha na troca T400→T200 e reabre antes do `llm.run` |
| **B** (candidato) | `false` | a **mesma** sessão do editor atravessa a troca |

Precisão, threads, política de junção, projetor CPU, geometria 8 s/2 s e `PRESERVE` são idênticos nos dois braços.

**Erro de desenho, declarado.** O primeiro despacho replicou o padrão de **4 células por bloco** da R41 e ainda usou `runs=1` no braço A. Isso gastou **28 transcrições** contra o teto de 16 **sem produzir a comparação pareada do segundo arquivo**. O lote foi interrompido, **preservado** em `logs/invalido-desenho-runs1/` e o driver corrigido; o Gustavo autorizou refazer com o desenho correto. O adendo está registrado em `execucao-e7r42.json` (`teto_original` 16, `gasto_antes_do_adendo` 28, `teto_estendido` 44).

## 3. Tempo — o curto não tem troca de bucket

| Bloco | Braço | Par | `cold` (1º WAV) | `warm` (2º WAV) | abertura do editor | `VmHWM` |
|---|---|---|---:|---:|---:|---:|
| f0-p1-a | A | 1 | 10.807 ms | 2.614 ms | 5.843 ms | 2.292 MiB |
| f0-p1-b | B | 1 | 10.643 ms | 2.786 ms | 5.974 ms | 2.323 MiB |
| f0-p2-b | B | 2 | 9.637 ms | 2.758 ms | 5.524 ms | 2.333 MiB |
| f0-p2-a | A | 2 | 10.506 ms | 2.807 ms | 6.197 ms | 2.320 MiB |

**Ganho pareado do segundo WAV (A − B):** par 1 **−6,57%**, par 2 **+1,75%**; mediana **−2,41%**. Sinais opostos, muito abaixo dos 20%.

**Causa raiz do resultado nulo.** O curto de 5,16 s produz **1 trecho** e **1 abertura de encoder T400** — **não há troca de bucket**. A residência do editor só poderia economizar na troca T400→T200, que nessa entrada não acontece. O ganho medido é ruído de processo, não efeito do braço.

**Onde o tempo está (curto).** Abertura do editor **5.884,5 ms** contra `total_ms` frio médio de 10.398 ms: **56,6%** é abertura. O cálculo do editor por trecho fica em ~2,0 s. Ou seja, **a abertura domina o arquivo curto**, e é exatamente ela que a residência entre WAVs não evita — o segundo WAV já a paga uma vez por processo.

## 4. Recorte de 40 s — bloqueado por invariante do runner

O braço A mediu normalmente (2 blocos, `cold` 39.167/39.828 ms, `warm` 39.843/40.213 ms, **2 aberturas de editor** e 1 fechamento por célula — a troca T400→T200 existe e é observável). O braço B **abortou nos dois pares** no segundo WAV:

```
IllegalStateException: sonda de heap T200 com sessão ainda aberta
```

**Causa raiz.** `lab_t200_heap_mode=PURGE_ALL` faz o motor sondar o heap na troca T400→T200, e `sondarHeapNaTroca` tem uma guarda explícita: `check(... && (!editorDeveEstarFechado || !editorResidente))`. Com `editor_close_on_swap=false` o editor **está** residente na troca, a guarda dispara e a tentativa morre. **Não é ruído nem falha de bancada: é um invariante do runner incompatível com a hipótese.**

**O que isso significa.** Medir a residência no recorte exige um APK com a sonda de heap desligada nessa troca. A ordem condiciona APK experimental a **concordância explícita** além da janela, que não foi dada para isso. Portanto o recorte fica **bloqueado**, não "inconclusivo por falta de amostras".

## 5. Preparação HTP — o corte existe, mas remove pouco

**Fronteira escolhida: fim do bloco 7 / início do bloco 8.** O editor tem 40 blocos uniformes (7 `MatMulNBits` cada) e 9.138 nós. A fronteira tem **3 tensores**, todos **fp16**:

| Tensor | Shape | Origem |
|---|---|---|
| `/language_model/model/layers.0/self_attn/Unsqueeze_6_output_0` | `[1,1,89,128]` | constante de RoPE do bloco 0 |
| `/language_model/model/layers.0/self_attn/Unsqueeze_7_output_0` | `[1,1,89,128]` | constante de RoPE do bloco 0 |
| `/language_model/model/layers.7/Add_1_output_0` | `[1,89,2048]` | estado do bloco 7 |

**Grafos congelados** (`onnx.checker` por caminho, 0 erros):

| Grafo | Nós | Inicializadores | Bytes | SHA-256 |
|---|---:|---:|---:|---|
| `editor-prefixo-bloco8.onnx` | 1.858 | 128 | 445.818 | `4cf0d2735f60399f0768bffcc88df1eed7f43d9316e8e666504f830819f8f307` |
| `editor-sufixo-bloco8.onnx` | 7.280 | 515 | 1.776.137 | `c2c174ca5f28f0e93b2027561f2dc62fe1799cbaf7df3fb6145e74b62fe8c560` |

**Replay CPU no host (S89 congelado, `pt_br_1552`, S=89).** O corte **preserva a saída**: **16/16 IDs finais idênticos**, margem top-2 mínima 6,3847 (integral) contra 6,3855 (corte), delta máximo de margem 0,0120. A divergência numérica (`max|Δlogit|` 0,0215, L2 7,27) vem da fronteira em **fp16** e **não** alterou IDs nem texto.

**Custo por segmento (host x86, 6 threads, mínimo de 3 execuções):**

| Segmento | Abertura | `run` (mediana) |
|---|---:|---:|
| Integral | 9.836,8 ms | 4.321,8 ms |
| **Prefixo** (blocos 0–7) | **597,6 ms** | **765,9 ms** |
| **Sufixo** (blocos 8–39) | **1.126,8 ms** | **3.486,5 ms** |

**Orçamento que o HTP teria de bater.** A abertura cai de 9.836,8 ms para 597,6 + 1.126,8 ms — uma economia real de **8,1 s por sessão**. Mas o `run` só cai de 4.321,8 para 765,9 ms no prefixo: **o sufixo CPU continua com 3.486,5 ms, 80,7% do corpo**. Um HTP que cobrisse só o prefixo pagaria a ponte (3 tensores fp16, sem conversão) para remover **19,3%** do corpo.

**Não recomendado ensaiar no aparelho.** Faltam três coisas para a recomendação: (a) perfil por nó do editor **no aparelho** — a fronteira 7\|8 foi escolhida por simetria de blocos, não por parcela de custo medida; (b) a **forma T400 maior**, não capturada nesta rodada; (c) a prova de placement estrito com `disable_cpu_ep_fallback=1` e perfil por nó. Sem (a), escolher o segmento seria fabricar estimativa.

## 6. Decisão

| Pergunta | Resposta |
|---|---|
| Ganho ≥20% na mediana pareada do 2º WAV (40 s) | **Não medido** — braço B bloqueado por invariante do runner |
| Ganho na mesma direção nos dois pares (curto) | **Não** (−6,57% e +1,75%) |
| Reuso comprovado | **Não no recorte**; no curto o reuso existe mas não há troca de bucket para economizar |
| Pico RSS ≤3 GiB | **Sim** (2.333 MiB no curto) |
| Paridade nos controles | **Sim** — mesmo SHA de texto e de CTC no 1º e 2º WAV nos 4 blocos válidos do curto |
| Triagem do CPU | **Reprovada** — encerrar a hipótese de residência nesta geometria |
| Triagem HTP | **Nenhuma prova focal recomendada** — o corte remove 18% do corpo |

**Encerrar a hipótese de residência do editor.** O componente que o perfil aponta é o **corpo do editor por trecho** (blocos 8–39, 3.486,5 ms de 4.321,8 ms), não a reabertura. Não se volta ao 4-bit por memória: a [E4 R1](<../pareceres/PARECER-E4-R1-20261120.md>) não qualificou velocidade e encontrou corrupção de número.

**Não confundir:** resultados **descritivos** de bancada na configuração medida; não são aceite de produto. E8 exige decisão e ordem próprias; E9 permanece fora.

## 7. Custódia

- **Preservado:** R39, R40 e R41 intactos; referência F01 e fila de escuta não alteradas; nenhum modelo trocado.
- **Preservado como evidência:** o lote inválido do primeiro despacho em `logs/invalido-desenho-runs1/` (28 transcrições), com o adendo de orçamento registrado.
- **Entregue em `evidencias/E7-R42/`:** `E7-R42-TEMPOS.csv` (8 blocos), `E7-R42-PARIDADE.csv` (8 blocos), `E7-R42-HTP.json` (fronteira, hashes, replay e orçamento), `E7-R42-report.json` validado em schema v3 (`Draft202012Validator` + `FormatChecker`, **0 erros**), `E7-R42-report-validation.txt`, `E7-R42-SHA256.txt` (**74 arquivos, report JSON na primeira linha**, 74/74 reconferidos, cobertura total da árvore) e `logs/` com o driver, o portão, a execução, os recibos dos 8 blocos e o lote inválido preservado.
- **Limitações:** aparelho com `loadavg` ~7–8; tempos do corte são de host x86 e **não** comparáveis ao `total_ms` do aparelho; a captura congelada é S89/T400; a fronteira em fp16 introduz divergência numérica sem alterar IDs ou texto.

## 8. Evidências

[Relatório JSON](<../evidencias/E7-R42/E7-R42-report.json>) · [Tempos](<../evidencias/E7-R42/E7-R42-TEMPOS.csv>) · [Paridade](<../evidencias/E7-R42/E7-R42-PARIDADE.csv>) · [Preparação HTP](<../evidencias/E7-R42/E7-R42-HTP.json>) · [Validação schema v3](<../evidencias/E7-R42/E7-R42-report-validation.txt>) · [Manifesto](<../evidencias/E7-R42/E7-R42-SHA256.txt>) · [Driver](<../evidencias/E7-R42/logs/rodar_r42.py>) · [Portão](<../evidencias/E7-R42/logs/prep-e7r42.json>) · [Execução](<../evidencias/E7-R42/logs/execucao-e7r42.json>)

Devolvido para parecer.
