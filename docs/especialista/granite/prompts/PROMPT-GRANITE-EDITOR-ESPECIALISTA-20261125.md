# Briefing para especialista — como reduzir o tempo do editor Granite NAR no OnePlus 15

## 1. Missão

Você é um especialista em inferência on-device (ONNX Runtime CPU, Qualcomm HTP/QNN, quantização e memória Android). Sua tarefa: **diagnosticar onde está o tempo do editor LLM do Granite 4.1 NAR e propor o caminho mais barato para transcrever um arquivo de 40 s em menos tempo, sem estourar 3 GiB de pico RSS e sem regressão de qualidade.**

Não precisa escrever código de produção. Entregue: diagnóstico, hipóteses ordenadas por custo/benefício, experimentos de falsificação (o que medir, com que critério de parada) e riscos. Seja quantitativo: cite os números abaixo e diga o que cada medição prova ou deixa em aberto.

**Restrição de escopo:** o controle de qualidade e o teto de memória são eliminatórios. Qualquer proposta que mude backend, precisão, grafos, sessão ou texto precisa dizer como passa nos gates da seção 5.

## 2. Sistema e estado atual

- Dispositivo: **OnePlus 15 CPH2747** (Snapdragon 8 Elite / SM8850, arm64-v8a). APK Lab `e6r23/12`, pacote `br.gov.sp.pcsp.granitelab.e2r17`, `base.apk` SHA-256 `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4`. ORT **1.29.0**, QAIRT **v81**.
- Rota H1 (controle atual e candidata): encoder **HTP estrito** (`session.disable_cpu_ep_fallback=1`, sem fallback), projetor **CPU**, editor **CPU `int8b-blk128`, 6 threads**, parser `candidato`, `join_policy=PRESERVE`, reparos temporais desligados.
- Geometria medida e aprovada para comparação: **janelas internas de 8 s com 2 s de overlap** (`max_input_samples=128000`, `fallback_overlap_samples=32000`, `min_owner=96000`, `lookback=32000`), buckets **T200/T400**. O arquivo de 40 s é fatiado em trechos (7 trechos no recorte de teste); **não existe trecho T2000 nesta configuração**. Não proponha "janela de 40 s" como se fosse um único forward do editor.
- Metas do plano v4 (não atingidas): 40 s de áudio em **≤10 s** na melhor rota; **≤20 s** só em CPU; pico RSS **≤3 GiB** (3072 MiB = 3 145 728 KiB). E8 (integração ao SIG) e E9 (tempo real) estão fora.

## 3. Como o pipeline funciona (o que o editor recebe e devolve)

Fluxo por trecho, no `GraniteNarEngine` (caminhos na seção 7):

1. **Front-end:** WAV 16 kHz mono → STFT/mel (N_FFT=512, HOP=160, N_MELS=80, STACK=2, INPUT_DIM=160).
2. **Encoder (HTP):** forma estática `T_FIXED=2000`; `MAX_CHUNK_SECONDS = 2000·2·160/16000 = 40 s` (teto do export, não da rota). Buckets instalados nesta rota: **T200 e T400**.
3. **CTC do encoder:** `encoder_bpe_logits` → `collapseLogits` (argmax + unique_consecutive + remove blank; blank=100257, vocabulário 100352). Gera `ctcTokens`, `realFrames`, `validBpe`.
4. **Projetor (CPU):** `multilayer_features` [1,bucket,4096] → `audio_embeds` [bucket,2048].
5. **Interleave + embedding lookup:** `validAudio = realFrames/5`; `slots = buildSlots(ctcTokens, BLANK)`; **`S = validAudio + slots`**. Monta `inputs_embeds` (float32) de `S·2048` floats: os `validAudio` vetores de áudio divididos por 12 (`EMBEDDING_MULTIPLIER=12.0`), depois os embeddings de texto dos slots no offset `validAudio`. `position_ids = [0..S-1]`.
6. **Editor (o gargalo):** `llm.run({inputs_embeds:[1,S,2048], position_ids:[1,S]} → {logits:[1,S,100352]})`. **S aqui é o comprimento NAR do trecho (≈ dezenas, ex. S=89 na âncora), não T do encoder.**
7. **Saída:** `collapseLogits(logits, textFrames=S−validAudio, frameOffset=validAudio)` — **só a fatia textual `[validAudio, S)` vai ao CTC final**; depois `decodeByteLevel`. Os logits das posições de áudio são computados e descartados.

Modelo do editor em uso (`GraniteNarLlm`, linhas 421–544 do Engine):
- `OITO_BITS` (`int8b-blk128`, o atual): 1 657 409 536 B; `FLOAT` (fp16): 3 263 500 288 B; `QUATRO_BITS`: 841 617 408 B. 2-bit foi medido e reprovado (0/82 textos idênticos, CER 0,79).
- Grafo integral (relatado na R42 a partir do ONNX): **40 blocos uniformes, 7 `MatMulNBits` por bloco, 9 138 nós**. HIDDEN=2048, VOCAB_SIZE=100352.
- Sessão única `llmSession` + `llmPara()`/`fecharLlmEditor()` com identidade de sessão (`llmSessaoSeq`) e `memMarker` antes/depois de abrir/fechar. Abertura tardia: imediatamente antes do primeiro `llm.run` do trecho, depois de encoder/projetor copiados e fechados. Política de vida na troca de bucket em `GraniteEditorSwap` (53 linhas, regra pura): braço A fecha o editor na descida T400→T200 e na subida T200→T400, reabrindo a mesma variante antes do `llm.run`; braço B1 mantém a sessão viva nas duas direções. Purges: `lab_t200_heap_mode` (`PURGE_ALL` / omitido=sem sonda / `CONTROL`) e `lab_t400_heap_mode` (`PURGE_CLOSE_EDITOR` / `PURGE_KEEP_EDITOR`).

## 4. Tempos e memória medidos (não estime — parta daqui)

Notação: "41 415 ms" = 41,4 s. Pico = `VmHWM` do processo; PSS é amostra pontual, não pico.

**R41 — H1 × CPU F2 no recorte de 40 s** (7 trechos, 640 000 amostras; 1ª célula em PID novo + 3 subsequentes; todas reabrem sessões):
| Entrada | H1 mediana / pico | CPU F2 mediana / pico |
|---|---|---|
| Arquivo 40 s | 26 405 ms (células 27 486 / 25 515 / 26 554 / 26 257) / **2,91 GiB** | 34 553 ms / 4,85 GiB |
| Clipe 5,16 s | 10 040 ms / 2,69 GiB | 11 939 ms / 4,55 GiB |
Etapa do editor (mediana no recorte): **H1 ≈15,9 s vs `encoder_run` ≈4,0 s**; CPU ≈19,2 s vs 7,4 s. Ou seja, **o editor é ~4× o encoder no H1**. Carga (`load_ms`) 121–445 ms no H1: não explica a diferença entre rotas. Série CPU degradou 30,7→46,6 s com bateria 30,7→34,1 °C; H1 ficou plano (27,5→25,5→26,6→26,3 s) — ordem dos braços e aparelho não ocioso impedem atribuição causal única.

**R43 — residência do editor (recorte 40 s, 3 braços, 2 pares espelhados, 2 WAVs por processo):**
| Braço | 2º WAV p1 | 2º WAV p2 | Pico p1 / p2 |
|---|---|---|---|
| A (fecha editor + purges) | 41 415 ms | 41 769 ms | 2 492,6 / 2 453,7 MiB (passa) |
| B0 (sem sonda/purge T200, fecha editor) | 42 149 ms (−1,8% vs A) | 41 906 ms (−0,3%) | 3 046,6 / 2 820,7 MiB |
| B1 (sem sonda T200 + **editor residente**) | **30 200 ms (+27,1%)** | **29 909 ms (+28,4%)** | **3 435,1 / 3 422,1 MiB (reprova: +363/+350 MiB sobre 3 GiB)** |
Mediana do ganho B1×A no 2º WAV: **+27,7%**; ciclo dos 2 WAVs (`job_total_ms`, do pré-load ao pós-release): **+22,9% / +22,0%** — sem penalidade no ciclo. B0 prova que o ganho vem da **residência**, não de remover a purga. Editor (quente p1): A 26 548 ms → B1 14 650 ms; primeiro texto do quente: 11 951 ms → 6 419 ms. Encoder/run, CTC e projetor não mudam entre braços. Abertura do editor: B1 **1 abertura / 0 fechamentos** (sessão 2 atravessa tudo) vs A/B0 **4 aberturas / 3 fechamentos**.
Causa da reprova: em B1 o pico sobe **+979 MiB num único salto** ao abrir o encoder T200 com o editor residente (log p1: RSS 2 246→3 402 MiB, `VmHWM` 2 514→3 517 MiB), e o RSS volta a passar de 3 GiB ao abrir o T400 no 2º WAV mesmo com `PURGE_KEEP_EDITOR`. **Não basta corrigir só a descida.** Paridade nos 12 WAVs: mesmo SHA de texto (`e268a466…`), CTC (`2f835924…`) e geometria (7 trechos, 0 lacunas, 538 chars) — paridade de bancada no recorte, não qualificação do corpus.

**R42 — corte CPU 7|8 no host x86 (6 threads, mínimo de 3; não comparável ao `total_ms` do aparelho):** integral abertura 9 837 ms / run 4 322 ms; prefixo (blocos 0–7) 598 / 766 ms; **sufixo (blocos 8–39) 1 127 / 3 487 ms = 80,7% do corpo**. Fronteira com 3 tensores fp16 (2× RoPE `[1,1,89,128]` + estado `[1,89,2048]`). Replay S89 (`pt_br_1552`) preservou 16/16 IDs (`max|Δlogit|` 0,0215, L2 7,27, Δmargem 0,012) — divergência da fronteira fp16 não trocou IDs **neste caso**. Conclusão da rodada: prefixo remove no máximo ~18% do run; **nenhum ensaio no aparelho recomendado**.

## 5. Gates que sua proposta precisa respeitar

- **Qualidade agregada:** WER micro 27,44% CPU vs 27,33% H1; CER 23,54% vs 23,55% (norm-v1, 202 clipes, bootstrap pareado 10 000, semente 20261107; margem +0,5 pp em WER **e** CER). Não use empate agregado como aprovação semântica.
- **Erros críticos (heurística congelada + auditoria por ocorrência nos 134 prioritários):** CPU 50 clipes / 63 ocorrências (57 número + 6 negação); H1 49 / 64 (58 + 6). Casos que sua proposta não pode piorar: `ptbr-conf_1618` (CPU troca 4.892→4.2; H1 preserva) e `ptbr-test_1986` (ambas duplicam 1989; H1 troca 109→199). Fila de 15 clipes pendente de escuta (escopos de negação, equivalências compostas, valores ambíguos). Referência congelada `F01-REFERENCIA-v2.csv`.
- **Memória:** pico `VmHWM` de execução completa ≤3 GiB; PSS não vale como pico; pico de execução interrompida não vale como prova.
- **Comportamento:** HTP estrito sem fallback silencioso; sem trocar precisão/threads/política silenciosamente; sem manter dois encoders abertos; NAR bidirecional preservado (sem KV-cache causal).

## 6. O que já foi tentado (não repita sem tese nova)

- **6 threads no editor CPU:** ganho residente ~15–26% (E2 R21/R22/R23); já é o controle. 4 threads não ganhou.
- **Editor int4:** −908/−866 MiB de pico no C86 duplo, mas WER micro +0,63 pp (IC95 superior +2,51 pp), corrupção 1978→"8" e velocidade não demonstrada (E4 R1).
- **Residência integral (B1):** tempo passa (+27,7%), memória reprova (+350 MiB) — R43.
- **Prefixo HTP 0–7:** só ~18% do run; S75 já mostrou troca de vencedor vinda do prefixo HTP (348 vs 42236, uma palavra) — E2 R13/R20.
- **Cabeça:** F06 validou seleção de hiddens textuais antes da projeção em FP32 no PC, mas A×B1 no Android reprovou numericamente (cabeça A FP16 vs B1 FP32) e a cabeça densa FP32 no aparelho não mostrou ganho de produto (CPU 8 374→7 603 ms parede, compute 832→641 ms, leitura+dequant ~3,5 s dominando; Vulkan 10 724→8 011 ms mas ainda mais lento que CPU). MNN/Vulkan seguem com gate próprio em aberto — não assuma runtime disponível.

## 7. Arquivos para ler (nesta ordem)

Código (snapshot do APK medido — `D:/Projetos/granite-lab/build/E6-R23-resultados-20261121/lab/`):
1. `granite-core/.../GraniteNarEngine.kt` — `GraniteNarLlm` (linhas 421–544: variantes/pesos), constantes (603–615: VOCAB/HIDDEN/BLANK/T_FIXED), `llmPara`/`fecharLlmEditor` (1734–1794), sonda de heap na troca (1618–1676), fecha-antes-do-encoder na subida (2513–2541), pipeline por trecho 2590–2870 (encoder→CTC→projetor→interleave→`inputs_embeds`/`posIds`→`llm.run`→fatia textual→`collapseLogits`→decode).
2. `granite-core/.../GraniteEditorSwap.kt` — regra pura de 53 linhas (única variável da R43).
3. `granite-core/.../GraniteEditorRoute.kt` — infra de prefixo/sufixo (H0/Y, fronteiras 3/7, capacidade 89), usada pelos controles HTP.
4. `granite-core/.../GraniteNarCtc.kt` + `GraniteNarInterleave.kt` + `GraniteBucketSwap.kt` + `GraniteEncoderTuning.kt` (perfis) + `GraniteEditorArena.kt` + `GraniteE2R13EditorBridge.kt`.
5. `app/.../GraniteE6R1Bench.kt` — aplicação da rota e `load` (506–513: `lab_t200_heap_mode` opcional→`null`; 736–752 idem no caminho `jobs`), `job_total_ms`/`release` (644–659).
Evidências (`D:/Projetos/SIG/docs/especialista/granite/`):
6. `evidencias/E7-R43/E7-R43-TEMPOS.csv`, `E7-R43-PARIDADE.csv`, `E7-R43-LEDGER.json`, `E7-R43-CONTRATO.json`, `logs/r43-p1-b1/e6r1-bench-log.txt` (marcadores `antes/fim_abrir_encoder`, `t400_swap_heap`, sessões), `relatorios/E7-R43-RELATORIO.md`, `pareceres/PARECER-E7-R43-20261125.md`.
7. `evidencias/E7-R42/E7-R42-HTP.json` (fronteira, hashes, replay, orçamento), `relatorios/E7-R42-RELATORIO.md`.
8. `evidencias/E7-R41/E7-R41-TEMPOS.csv`, `relatorios/E7-R41-RELATORIO.md` (linha de base H1×CPU).
9. `evidencias/E7-R40/E7-R40-REVISAO-CRITICA.csv` (571 ocorrências), `E7-R40-FILA-ESCUTA.csv`, `evidencias/F01/F01-REFERENCIA-v2.csv`.
10. Histórico: `pareceres/PARECER-E2-R13/R20/R23-*.md` (threads + prefixo HTP), `PARECER-E4-R1-*.md` (int4), `pareceres/PARECER-F06-R23/R24-*.md` (cabeça densa/Vulkan).

## 8. O que entregar

1. **Diagnóstico (máx. 10 linhas):** quanto do tempo é abertura vs `run`, corpo vs cabeça, fixo-por-trecho vs função de S; se o gargalo é computação, banda de pesos ou cópia; por que B1 acelerou e estourou.
2. **Hipóteses ordenadas** (máx. 4, cada uma com: mecanismo, ganho esperado em ms no 2º WAV de 40 s, efeito esperado no pico, o que pode quebrar qualidade/memória). Separe CPU (ex.: residência parcial/granular, arena, threads/bloqueio, kernels dequant, projeção só das linhas textuais **com prova de que reduz a MatMul executada**, reuso entre trechos do mesmo WAV) de NPU (ex.: qual segmento teria orçamento líquido após abertura+ponte+sufixo, forma de cobertura, risco fp16 na fronteira). Respeite: NAR bidirecional (sem reuso causal entre posições), batch=1, S pequeno por trecho.
3. **Plano de medição mais barato primeiro:** para cada hipótese, os 2–3 marcadores/recibos que a falsificam (ex.: identidade de sessão, contadores open/close, `memMarker` por fase, forma/ordem da fatia, vencedores por linha + margem top-2, IDs/CTC/texto, `VmHWM` por bloco), e o critério numérico de parada (ex.: "se o sufixo continuar >X% do run, parar o ramo HTP").
4. **Riscos e não-metas:** o que você explicitamente não faria (e por quê), e que dado adicional pediria (perfil por-op no aparelho? ORT profiling? logs QNN? dumps de fronteira?).

Seja específico: "otimizar o editor" não é resposta; "fatiar X antes de Y, economizando ~Z ms por trecho porque W, verificado por V" é.
