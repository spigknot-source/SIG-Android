# Plano de Testes e Diagnóstico — Whisper local do SIG Android

> Autor: especialista/orquestrador. Executor: agente de IA que roda cada rodada por ADB.
> Objetivo desta campanha: **testar e diagnosticar** (não corrigir) a transcrição local do SIG Android,
> primeiro no `Whisper.cpp` e depois no `Onnx RT`, até que todos os modelos — inclusive os de menor
> qualidade — tenham comportamento conhecido, medido e documentado. As correções virão em campanha
> própria, guiadas pelo catálogo de defeitos produzido aqui.
>
> **Revisão 2 (25/11/2026):** incorpora as diligências do `PLANO_MESTRE_MICROFONE_VERMELHO.md`
> (campanha `microfones`) — ver §3 (regras 10–11), §5 (`F-LIVE-C5`) e §6.4. Nada do plano de origem
> foi descartado; as metas dele entram com os números originais. Vigência: da **T03** em diante
> (nota ao fim da §7).

---

## 1. Escopo

| Item | Dentro do escopo | Fora do escopo (nesta campanha) |
|---|---|---|
| Motores | `Whisper.cpp` (Fase A) e `Onnx RT` (Fase B) | provedores remotos (REST/WebSocket) |
| Hardware Whisper.cpp | CPU, GPU Vulkan, GPU OpenCL | — |
| Hardware Onnx RT | CPU, NPU (HTP), GPU (se exposto na UI) | — |
| Modelos Whisper.cpp | `tiny`, `base`, `small`, `v3Turbo` (todos, inclusive `tiny`) | modelos importados de terceiros |
| Modelos Onnx RT | `tiny`, `base`, `small`, `turbo` e variantes NPU | export/reconversão de modelo |
| Rotas | arquivo pronto, microfone branco (grava → transcreve), microfone vermelho (ao vivo) | — |
| Produto | diagnóstico, medição, reprodução de bugs | **alterar código de produção** |

**Regra central:** nesta campanha o executor **não corrige código de produção** (`app/src/main/**`).
Ele pode criar código de teste (`app/src/androidTest/**`, `app/src/whisperlab/**` somente se
indispensável para injeção e documentado) e scripts de host. Todo defeito vira uma ficha
`DEF-*` com reprodução, evidência e hipótese de causa apontando arquivo:linha.

---

## 2. Aparelho e ambiente

- Aparelho de teste: **PJA110 / SM8550 (OnePlus 11, Android 13/15, Adreno 740, Hexagon v73)**.
- Transporte oficial: `adb connect 100.114.88.45:5555`, serial `100.114.88.45:5555`.
  - Se o mesmo aparelho também aparecer por USB (`1164a04`), o USB pode ser usado **apenas** para
    transferências grandes (> 50 MB), porque o ADB por Wi-Fi já truncou leituras grandes. Registrar.
- Root (Magisk) disponível: permitido para provisionar arquivos nos sandboxes do app e para
  `drop_caches` nos testes de frio. Proibido para alterar sistema, SELinux ou partições.
- O usuário **não vai tocar no celular**: tudo é feito por ADB (`am`, `input`, `uiautomator`,
  `am instrument`, `run-as`, `su -c`).
- CPH2747 (OnePlus 15, `100.108.27.64`) **não é usado** nesta campanha (reservado a Granite/NPU).

### Pacotes
| Pacote | Papel |
|---|---|
| `br.gov.sp.pcsp.launcher` | app de produção (UI real, verificação de comportamento do usuário) |
| `br.gov.sp.pcsp.whisperlab` | flavor de laboratório (injeção de mídia/PCM, telemetria JSONL, runners) |
| `br.gov.sp.pcsp.whisperlab.test` | APK de instrumentação dos runners |

> O laboratório carrega `files/whisperlab-libs/libsig_whisper.so` — instalar o APK **não** troca essa
> lib. Toda célula deve registrar o SHA-256 da `.so` efetivamente carregada (produção v15:
> `e937ed6b0737cd5c2ca123a19817e21b74846f43517c25f035de94af4f9e0723`).

---

## 3. Regras invioláveis (valem para todas as rodadas)

1. **Anti-wipe:** nunca `adb uninstall`, `pm clear` ou `connectedDebugAndroidTest`/`connectedAndroidTest`
   contra `br.gov.sp.pcsp.launcher`. Instalação do launcher só com `adb install -r`. Se der
   `INSTALL_FAILED_UPDATE_INCOMPATIBLE`, **parar** e reportar.
2. **Sem correção de produção:** nenhuma edição em `app/src/main/**`, `app/src/main/cpp/**`,
   `NativeDependencyManager.kt`, pacotes nativos ou ZIPs do R2.
3. **Sem publicação:** não publicar nada no R2/GitHub, não assinar release, não commitar, não dar push.
4. **WIP alheio preservado:** registrar `git status --porcelain` + hash dos arquivos modificados no
   início e no fim; o diff final só pode conter arquivos de teste/scripts/documentos da campanha.
5. **Downloads:** autorizados apenas os modelos oficiais do R2 que o próprio app baixaria
   (`models/whisper/*.bin`, pacotes ORT/NPU oficiais na Fase B), baixados no PC e enviados por ADB.
   Conferir tamanho e SHA-256. Nada de terceiros.
6. **Dados:** sem áudio de produção/ocorrência real. Usar fixtures sintéticas ou de domínio público.
   Áudio (`.wav`/`.pcm`) **fora do git** (em `C:\Temp\sig-whisper-testes\`), versionando só
   manifesto + referência textual.
7. **Ausência de log não é evidência:** antes de concluir que algo não ocorreu, provar que o
   instrumento captaria o evento.
8. **Relatório obrigatório** ao fim de toda rodada (ver §8). Rodada sem relatório = rodada não feita.
9. **Parar ao fim da rodada** e aguardar a revisão do especialista; não iniciar a rodada seguinte.
10. **Zero troca silenciosa de motor/hardware.** Toda célula prova que o motor e o hardware
    *efetivamente executados* são os pedidos (§6.1: backend efetivo, não o selecionado na UI).
    Fallback silencioso NPU→CPU, GPU→CPU ou ORT→CPP é `FAIL` da célula e ficha `DEF-*` — nunca
    "passou porque terminou" (regra herdada de `PLANO_MESTRE_MICROFONE_VERMELHO.md` §4.3).
11. **Dado não medido é `NAO_MEDIDO`, nunca estimado.** Proibido preencher métrica por inferência,
    média de outra célula, "deve ser parecido" ou leitura de projeto. Complementa a regra 7:
    ausência de evento só vale como evidência depois de provar que o instrumento captaria (§6.4.6).

---

## 4. Estrutura de documentos

Raiz: `D:\Projetos\SIG\docs\especialista\whisper\testes\`

| Subpasta | Conteúdo | Quem escreve | Nome |
|---|---|---|---|
| `planos/` | este plano e revisões do plano | especialista | `PLANO-TESTES-WHISPER.md` |
| `prompts/` | prompt de cada rodada | especialista | `PROMPT-WHISPER-TESTES-T<NN>.md` |
| `revisoes/` | parecer do especialista sobre cada rodada | especialista | `REVISAO-WHISPER-TESTES-T<NN>.md` |
| `relatorios/` | relatório detalhado de cada rodada | executor | `RELATORIO-WHISPER-TESTES-T<NN>.md` |
| `evidencias/T<NN>/` | JSONL, logcat filtrado, screenshots, dumps de UI, `hip-*.txt`, JSON por célula | executor | livre, com `INDEX.md` |
| `benchmarks/` | tabelas consolidadas de velocidade/qualidade | executor | `BENCH-WHISPER-T<NN>-<tema>.md` (+ `.csv`) |
| `defeitos/` | uma ficha por defeito + índice | executor (especialista revisa) | `DEF-<MOTOR>-<NNN>.md`, `INDICE-DEFEITOS.md` |
| `fixtures/` | manifesto e referências das fixtures (sem áudio) | executor | `MANIFESTO-FIXTURES.md`, `ref-*.txt` |
| `scripts/` | scripts de host da campanha | executor | `t<NN>_*.py` / `*.ps1` |
| `manifestos/` | SHA-256 dos artefatos entregues por rodada | executor | `MANIFESTO-T<NN>.sha256` |
| `checklists/` | checklists de pré-voo/fechamento | especialista/executor | `CHECKLIST-*.md` |
| `handoffs/` | handoff entre sessões | ambos | `HANDOFF-*.md` |

`INDEX.md` na raiz lista o estado de cada rodada.

---

## 5. Fixtures de áudio

Todas em PT-BR, 16 kHz mono PCM16, com transcrição de referência e **palavras-marcadoras únicas**
(ex.: “código ALFA-SETE”, “protocolo BRAVO-TRÊS”) para provar de qual fixture veio o texto exibido.

| ID | Duração | Uso |
|---|---|---|
| `F-CURTO` | 10–15 s | velocidade em áudio curto, smoke, oráculo de texto |
| `F-LONGO` | ~5 min (300 s ± 10 s) | velocidade em áudio longo, estabilidade |
| `F-PAR-A` / `F-PAR-B` | 8–12 s cada, conteúdos totalmente diferentes | oráculo de texto em sequência (A → B) |
| `F-SILENCIO` | 10 s de silêncio digital + 10 s de ruído leve | alucinação/no-speech |
| `F-LIVE-C1..C4` | fixtures da campanha `microfones` (75 s, 60 s, ruído, parada) | microfone vermelho: fala contínua, pausas curtas, ruído, parada no meio da frase |
| `F-LIVE-C5` | **120 s de fala contínua**, sem pausa > 700 ms, com marcador **no início e na última frase** | deriva de fila em 90 s+ (§6.4.4) e oráculo de cauda (§6.4.5). **Novo, a criar na T04:** `C1` tem 75 s — apenas ~8 janelas de 9 s do perfil `C2`, insuficiente para os 90 s contínuos exigidos pelo plano de origem e para uma parada com cauda longa |

Origem preferida: o mesmo gerador PT-BR usado na campanha `microfones` (R02); fala humana só de
domínio público com licença registrada. Manifesto com SHA-256, duração exata, sample rate e origem.

---

## 6. Métricas e oráculos

### 6.1 Velocidade (arquivo pronto)
- `t_load_ms` — carga/inicialização do modelo (frio e quente separados).
- `t_transcribe_ms` — do disparo até o texto final disponível (sem a carga).
- `t_total_ms` — clique → texto final.
- `RTF = t_transcribe / duração_áudio` (e `x tempo real = 1/RTF`).
- Frio = após `am force-stop` + `drop_caches` (root); quente = repetição imediata.
- Repetições: curto N=5 (+1 aquecimento descartado); longo N=3; combos com RTF > 2 no longo: N=1
  com teto de 45 min por célula (registrar `TIMEOUT` se exceder).
- Recursos: PSS pico (`dumpsys meminfo`), temperatura bateria/CPU início/fim, nível de bateria,
  threads efetivas, `beam`/`best_of`/Flash Attention efetivos, backend efetivo (não o pedido).

### 6.2 Qualidade
- WER e CER contra a referência (normalização: minúsculas, sem pontuação, números por extenso).
- Contagem de alucinação: palavras inexistentes na referência em `F-SILENCIO`; loops de repetição.

### 6.3 Oráculo de integridade do texto (bug relatado pelo usuário)
Em toda célula, comparar **cinco fontes** do texto:
1. texto visível na tela (`live_transcript_text`, via `uiautomator dump`/runner);
2. texto do arquivo de saída salvo (`output_file_name` / pasta de saída);
3. texto do resultado nativo/log da sessão (JSONL do lab, `terminal_text`);
4. conteúdo copiado pela ação Copiar (clipboard);
5. `resumo_text` (modelo/hardware/duração) e `status`.

Veredito por célula: `OK` (todas coerentes e da fixture certa), `STALE` (texto de execução anterior),
`MISTURA` (trechos de duas execuções), `TRUNCADO`, `DUPLICADO`, `VAZIO`, `RESUMO_ERRADO`
(resumo de outro modelo/geração), `ARQUIVO≠TELA`, `CLIPBOARD≠TELA`.

### 6.4 Diligências do microfone vermelho (incorporadas do `PLANO_MESTRE_MICROFONE_VERMELHO.md`)

> **Nada foi descartado.** As seis linhas de meta, os critérios de rejeição e as quatro frentes de
> teste do plano de origem entram aqui com os **números originais**. O que muda é só o papel: lá as
> metas gateiam uma campanha que **altera código**; aqui elas **classificam medição** (§1). Toda
> célula ao vivo recebe uma classe:
>
> - **`DENTRO`** — medido, dentro da meta.
> - **`FORA`** — medido, fora da meta → abre/atualiza ficha `DEF-*`. Nunca "motor reprovado": o
>   veredito de produto (recalibrar, recuar para `C1`) pertence à campanha de correção.
> - **`NAO_MEDIDO`** — instrumento ausente ou não capturou (§6.4.6). Proibido estimar (regra 11).

#### 6.4.1 Metas e critérios de rejeição (tabela do plano de origem, íntegra)

| Métrica | Meta — motores rápidos (ORT NPU, ORT CPU `tiny/base`, CPP `tiny/base`/Vulkan) | Meta — motores pesados (CPU `small`/`v3Turbo`) | Critério de rejeição (plano de origem) |
|---|---|---|---|
| **TTFT (`first_visible_ms`)** | ≤ 3,0 s após onset da fala | ≤ 5,0 s (ou ≤ `B0`) | Piorar > 500 ms vs `B0` |
| **Intervalo entre atualizações (`Δ_ui`) em fala contínua** | **p50 ≤ 2,5 s / p95 ≤ 4,0 s** | **p50 ≤ 4,5 s / p95 ≤ 7,5 s** | `p95 > 8 s` em motor rápido, ou ganho < 40% sobre `B0` |
| **Atraso (`lag`) e fila** | `lag p95 ≤ 4,0 s`; `indexHighWatermark ≤ 2`; deriva ≈ 0 | `lag` limitado (sem crescimento monotônico); `indexHighWatermark ≤ 3` | Fila crescendo continuamente em 90 s, ou spool acumulado pós-stop |
| **Qualidade final (WER)** | ΔWER ≤ +1,0 pp vs `B0` | ΔWER ≤ +1,0 pp vs `B0` | ΔWER > +2,0 pp vs `B0`, ou duplicações/cortes sistemáticos |
| **Integridade na parada** | **0% perda da última frase**; `stop_finalize_ms` ≤ 3,0 s | **0% perda da última frase**; `stop_finalize_ms` ≤ 6,0 s | Qualquer perda da cauda em parada normal, ou travamento > 10 s |
| **Estabilidade e balanço PCM** | `isBalanced() == true`; 0 reescritas de `COMMITTED`; **churn < 25%** | Idem | Reescrita de texto confirmado, `isBalanced() == false`, ou ANR/jank |

As duas colunas de comparação com `B0` exigem uma **`B0` medida nesta campanha**, porque o `B0` do
plano de origem é "o comportamento até a R01" e não necessariamente o do APK instalado (`1.519`).
→ A T04 mede `B0` primeiro (§6.4.7) e só então calcula os deltas.

#### 6.4.2 Instrumentos e campos (`WhisperActivity`, `LivePreviewPolicy`, `LivePcmPipeline`)

| Métrica do plano de origem | Campo/registro que a materializa | Onde nasce | Nota |
|---|---|---|---|
| TTFT `first_visible_ms` | `first_partial_ms` | `WhisperActivity.kt:6764` | âncora = `liveMicStartedAt` (clique em Gravar) |
| Onset da fala | `first_speech_ms` | `:6226`, `:6938` | mesma âncora; usado para separar política de VAD de custo do motor |
| `lag` | `mono` da publicação − instante da última amostra da janela | derivado do JSONL (`LiveEventIdentity.kt:89`) | ver §6.4.6 |
| `Δ_ui` | diferenças de `mono` entre publicações | derivado do JSONL | `clock_preview_end` com `outcome:"ok"` + janelas definitivas |
| `indexHighWatermark` | `idx_peak` | `:6762` | pico da fila de janelas no job |
| spool pós-stop | `spool_peak` + `lossVisible()` | `:6762`, `:6645` | bytes |
| `isBalanced()` | `balanced` | `:6597`, `:6644` | processado == ok + silêncio + falha |
| `stop_finalize_ms` | `stop_finalize_ms` | `:5640-5646` | pedido de parar → pipeline encerrado |
| `churn` | oscilação de `text_len` entre publicações do mesmo `open_start` | derivado do JSONL | método declarado em §6.4.6 |
| disjuntor da prévia | `preview_failures`, `outcome`, `ema_preview_ms` | `:7193-7231`, `LivePreviewPolicy.kt:341` | abre em `MAX_PREVIEW_FAILURES=3`; histerese em `emaPreviewMs` |
| perfil VAD | `strategy_desc` | `:6005`, `:6609` | §6.4.3 |

#### 6.4.3 Passo 0 de toda célula ao vivo: qual perfil VAD o APK instalado usa

Todo tempo ao vivo depende da estratégia VAD em vigor. **O campo `strategy` do JSONL não serve**:
`B0`, `C1`, `C2` e `C2_700` são a mesma classe e o log grava `"strategy":"vadsegment"` para todos
(`WhisperActivity.kt:6002`). O perfil sai de **`strategy_desc`** (`:6005`, `:6609`), produzido por
`LiveVadSegmenter.kt:61-68`:

| Perfil | Assinatura em `strategy_desc` | Origem |
|---|---|---|
| `B0` | `max=15000ms` + `corte=3000ms` | baseline até a R01 (congelamento de até 15 s) |
| `C1` | `max=8000ms` + `corte=1000ms` | padrão da R02 |
| `C2` | `max=9000ms` + `corte=1000ms` | padrão da R03 — **valor em HEAD** (`WhisperActivity.kt:7572`) |
| `C2_700` | `max=9000ms` + `corte=700ms` | célula de sensibilidade da R05 |

**Não assumir que o APK instalado usa o perfil do HEAD do repositório.** Provar pelo log; sem essa
linha a célula é `NAO_MEDIDO` e os tempos não são comparáveis entre rodadas.

#### 6.4.4 Oráculos novos (todos obrigatórios nas células ao vivo)

**(a) Oráculo da cauda — `Parar` × `Cancelar`.** A parada normal usa dreno + `flush()`; o
cancelamento descarta. Vereditos:

| Ação | Veredito esperado | Vereditos de falha |
|---|---|---|
| `Parar` no meio da frase | `CAUDA_OK` — último marcador da fixture presente, uma única vez | `CAUDA_PERDIDA` (ausente), `CAUDA_PARCIAL` (cortada ao meio), `CAUDA_DUPLICADA` |
| `Cancelar` | `CAUDA_DESCARTADA` — sem vazamento: spool libera, contadores zeram, próxima sessão começa limpa | vazamento de texto/spool na sessão seguinte |

Condições duras nas duas: `balanced == true`, `perdidas == 0` e `spool_peak` que não cresce após o
stop. Qualquer violação é `FAIL` + ficha `DEF-*`. Esta é a diligência nº 1 do plano de origem
("perda de até 15 s ao parar no meio de uma frase").

**(b) Integridade da UI confirmado × revisável.** 0 reescritas de trecho `COMMITTED` ao longo da
sessão; distinção visual mantida (`COMMITTED` `#FFB8F7FF` normal × `REVIEWABLE+DRAFT` `#88B8F7FF`
itálico); **rolagem manual preservada** (rolar para cima durante a transcrição e confirmar que a
atualização do sufixo não puxa a tela de volta); **cópia e compartilhamento em texto limpo** (sem
resíduo de rascunho, sem duplicação, idêntico à tela).

**(c) Deriva de fila em fala contínua.** 90 s contínuos (usar `F-LIVE-C5`) sem crescimento
monotônico de `idx_peak`/`spool_peak`, com deriva ≈ 0 ao final.

**(d) Disjuntor com histerese.** Sob carga, a prévia deve se auto-limitar (`ema_preview_ms`,
`preview_failures`, `SkipReason`) **sem travar o commit definitivo**: medir quantas prévias foram
descartadas e provar que as janelas definitivas continuaram saindo.

**(e) Paridade ORT no ao vivo** (T09): repasse de `LiveSegmentTime` ao `LiveTextCommitter`
(`WhisperOrtRoute.kt:443` → `WhisperOrtLiveSegments.paraLiveSegmentTime`), streaming de tokens
intra-decode (`WhisperOrtGenerator.generate`), isolamento de `previewCancelled` no worker de prévia
e telemetria equivalente à do `Whisper.cpp`.

**(f) Três relógios do cartão** (`DEF-WCPP-003`): reconciliar "Ao vivo" (captura), "Total de áudio
transcrito" (`okSamples`) e "Tempo de processamento" (`liveDecodeWallMsTotal`) em cada célula,
registrando a razão `captura/processado` e se a eficiência exibida corresponde a `1/RTF`.

#### 6.4.5 Limites de medição — e como medir mesmo assim

Nenhuma métrica do §6.4.1 é dispensada; estas notas existem para que o número publicado seja
honesto e reprodutível.

1. **`churn` não é gravado diretamente** (o log guarda `text_len`, não o texto da prévia).
   Método obrigatório: amostragem de `live_transcript_text` por `uiautomator dump` a **1 Hz**
   durante a célula, com a cadência e o custo declarados; `churn` = caracteres reescritos ÷
   caracteres publicados. Se a amostragem não for possível, a célula leva `churn = NAO_MEDIDO`
   e **a célula não é classificada como `DENTRO`** por falta desse item.
2. **`Δ_ui` mede publicação, não pixel.** Entre publicar e renderizar há coalescer (~180 ms) e fila
   de UI; o relatório declara que `Δ_ui` é intervalo de publicação (limite superior do real).
3. **ΔWER em ponto percentual é sensível em fixture curta** (`F-CURTO` ≈ 30–40 palavras → 1 pp ≈
   0,3–0,4 palavra). Publicar **os dois**: ΔWER em pp (como pede a meta) **e** contagem absoluta de
   palavras erradas/trocadas, para que 1 pp não seja lido como 1 palavra. Foi o que a T01 mostrou:
   WER 0,526 do `base` vinha de um único marcador (`ALFA-SETE` → `façete`).
4. **`first_partial_ms` é dominado pela 1ª janela** (teto 2 s / silêncio 600 ms em todos os perfis).
   Publicar também `first_partial_ms − first_speech_ms`, que é a parcela atribuível ao motor.
5. **`idx_peak`/`spool_peak` não comparam entre perfis com `maxSegmentMs` diferente** (`B0` 15 s ×
   `C2` 9 s). Registrar sempre o perfil (§6.4.3) na mesma linha da tabela.
6. **Cor e itálico não saem no `uiautomator dump`.** A distinção visual exige screenshot em
   `evidencias/` ou leitura de spans pelo runner do lab; capturar e linkar.
7. **Backend efetivo do ORT** não é observável na Fase A; provar na T08 pelo log do EP.

#### 6.4.6 Matriz de perfis `B0`/`C1`/`C2`/`C2_700` (comparação do plano de origem)

O plano de origem compara `B0` × `C1` × `C2` × `C2_700`. Isso é **medível sem tocar produção**,
porque o flavor de laboratório seleciona o perfil em runtime
(`WhisperLabSeams.liveStrategySpec()` → `LiveStrategyProfiles.named()`, `WhisperActivity.kt:5984`).
Portanto entra como bateria da **T04** (Whisper.cpp) e da **T09** (Onnx RT), com a mesma fixture e o
mesmo modelo em cada linha, uma linha por perfil. Se o APK de produção não expuser a seleção, a
célula roda no lab e a divergência é registrada no relatório.

#### 6.4.7 Baseline `B0` desta campanha

Antes de qualquer delta do §6.4.1, a T04 mede a `B0` no aparelho (perfil identificado em §6.4.3,
`F-LIVE-C1` e `F-LIVE-C5`, GPU Vulkan e CPU, `tiny`/`base`/`small`) e publica em
`benchmarks/BENCH-T04-LIVE-B0.md`. Os deltas de `Δ_ui`, `lag`, WER, `stop_finalize_ms` e
`indexHighWatermark` são calculados **contra essa** `B0`, não contra a do plano de origem.

---

## 7. Rodadas

### Fase A — Whisper.cpp

| Rodada | Tema | Saídas principais | Critério de saída |
|---|---|---|---|
| **T01** | Abertura, provisionamento completo, fixtures, harness automatizado, **matriz smoke** (4 modelos × 3 hardwares × `F-CURTO`) com oráculo de texto, e **sonda inicial do bug de texto** | relatório, harness reutilizável, `BENCH-T01-SMOKE`, primeiras fichas `DEF-WCPP-*` | harness roda sem mão humana; 12 células com veredito; rotas recusadas explicadas |
| **T02** | **Benchmark de velocidade** completo (arquivo pronto): 4 modelos × 3 hardwares × {curto, longo} × {frio, quente}, perfis `padrão do produto` e `rápido (beam=1,best_of=1)`; varredura de threads na CPU (2/4/6/8) | `BENCH-T02-VELOCIDADE.md/.csv`, ranking por hardware, recomendação de default por modelo | todas as células medidas ou com motivo de recusa/timeout; RTF e WER por célula |
| **T03** | **Integridade do texto exibido** (bateria profunda): sequências A→B, troca de modelo/hardware/idioma entre execuções, Limpar/Colar/Copiar/Compartilhar, exportar vs. tela, branco ↔ vermelho ↔ arquivo, cancelar no meio, rotação/recriação da Activity, background/foreground, morte de processo com job em andamento, reabrir tela com job concluído; **integridade da UI de §6.4.4(b)**: 0 reescritas de `COMMITTED`, distinção visual, rolagem manual preservada, cópia/compartilhamento em texto limpo | `DEF-WCPP-*` reproduzíveis com taxa de reprodução, matriz de cenários | cada cenário executado ≥ 3× com veredito do oráculo |
| **T04** | **Microfone branco e microfone vermelho** no Whisper.cpp: todos os modelos (inclusive `tiny`), CPU e GPU, fixtures C1–C5, falso `pipeline-rejected` no Parar, cancelamento, sessão longa (5 min), parâmetros ao vivo (beam/best_of efetivos), qualidade × latência; **passo 0 = perfil VAD** (§6.4.3); **baseline `B0`** (§6.4.7) e **matriz de perfis** (§6.4.6); bateria completa de §6.4.1 (`first_partial_ms`, `first_speech_ms`, `lag`, `Δ_ui`, `churn`, `idx_peak`, `spool_peak`, `balanced`, `perdidas`, `stop_finalize_ms`); **oráculo da cauda** em `F-LIVE-C4`/`F-LIVE-C5` e contraste `Parar` × `Cancelar` (§6.4.4a); **disjuntor com histerese** (§6.4.4d); **deriva de fila em 120 s contínuos** (§6.4.4c); **três relógios do cartão** (§6.4.4f); zero troca silenciosa de motor/hardware (regra 10) | `BENCH-T04-LIVE`, `BENCH-T04-LIVE-B0`, fichas DEF | métricas `Δ_ui`, `lag`, fila, WER, `stop_finalize_ms` por modelo × hardware, cada célula classificada em `DENTRO`/`FORA`/`NAO_MEDIDO` |
| **T05** | **Robustez e ciclo de vida**: 20 sessões seguidas (vazamento de memória/handles), troca rápida de motor/modelo, modelo ausente/corrompido/truncado, armazenamento baixo simulado, OOM do `v3Turbo` em GPU, **corrida térmica de 3–5 min** (duração do plano de origem), `F-SILENCIO` (alucinação); **sob estresse térmico/OOM a falha tem de ser explícita e diagnosticável — troca oculta de hardware/motor é `FAIL` (regra 10)** | fichas DEF, curva de memória e temperatura | todas as falhas classificadas |
| **T06** | **Consolidação Whisper.cpp**: índice priorizado de defeitos (severidade × frequência), matriz final modelo × hardware (velocidade, qualidade, estabilidade), recomendação de defaults e roteiro de correções | `CONSOLIDACAO-FASE-A.md` | aprovado pelo especialista |

### Fase B — Onnx RT

| Rodada | Tema |
|---|---|
| **T07** | Diagnóstico do bloqueio **“Instale ou ative `<modelo>` no Onnx RT pelo fluxo de arquivo antes de gravar”** mesmo com modelo baixado (`WhisperActivity.kt:4798-4807`, `WhisperOrtPackageFlow.estado`), inventário real dos pacotes ORT/NPU, provisionamento oficial e prova de cada estado do fluxo |
| **T08** | Benchmark de velocidade Onnx RT (mesmo protocolo da T02) por modelo × CPU/NPU, **acrescido da prova do backend efetivo por célula** (EP realmente escolhido em runtime: CPU EP × HTP/NPU), sem fallback silencioso (regra 10) |
| **T09** | Integridade do texto + microfone branco + microfone vermelho no Onnx RT (mesmos protocolos de T03/T04 **mais** a bateria de §6.4, incluindo a matriz de perfis §6.4.6) e a **paridade do ao vivo no ORT** de §6.4.4(e): `LiveSegmentTime`, streaming de tokens intra-decode, isolamento de `previewCancelled`, telemetria equivalente |
| **T10** | Consolidação final das duas fases: catálogo único de defeitos e plano de correção priorizado, **com a tabela de conformidade §6.4.1** (Motor × Hardware × Modelo × classe `DENTRO`/`FORA`/`NAO_MEDIDO`) |

O especialista pode dividir, fundir ou reordenar rodadas conforme os resultados.

> **Vigência da revisão 2:** as adições de §3 (regras 10–11), §5 (`F-LIVE-C5`), §6.4 e das linhas
> T03–T10 valem **da T03 em diante**. T01 e T02 foram executada/estão em execução com o plano
> anterior e **não retroagem**; o que elas não cobrirem entra como `NAO_MEDIDO` na revisão da rodada
> e é coberto na rodada seguinte. `F-LIVE-C5` precisa existir antes da T04.

---

## 8. Relatório obrigatório (todas as rodadas)

`relatorios/RELATORIO-WHISPER-TESTES-T<NN>.md`, com no mínimo:

1. Resumo executivo (5–10 linhas) e veredito da rodada.
2. Estado inicial e final do aparelho (pacotes, versão, SHA do APK, SHA da `.so`, modelos com tamanho/SHA, bateria/temperatura, armazenamento livre).
3. O que foi executado, célula por célula, com status `PASS`/`FAIL`/`RECUSADO`/`TIMEOUT`/`BLOQUEADO` e motivo.
4. Tabelas de métricas (e link para `benchmarks/`), com a classe `DENTRO`/`FORA`/`NAO_MEDIDO` de §6.4.1 nas células ao vivo e o **perfil VAD** (§6.4.3) em cada linha.
5. Achados: lista de `DEF-*` novos/atualizados com severidade e link para a ficha.
6. Comandos executados relevantes e exit codes (builds, instalações, instrumentações).
7. Desvios do prompt e por quê.
8. Confirmações: anti-wipe, zero alteração de produção, zero publicação, WIP alheio preservado.
9. Pendências e sugestões para a próxima rodada.
10. Lista de todos os arquivos produzidos (com caminho) + `manifestos/MANIFESTO-T<NN>.sha256`.

### Ficha de defeito (`defeitos/DEF-<MOTOR>-<NNN>.md`)
ID · título · severidade (`S1` bloqueia uso, `S2` resultado errado, `S3` degradação, `S4` cosmético)
· motor/modelo/hardware/rota · passos de reprodução por ADB · taxa de reprodução (x/N) · resultado
esperado × obtido · evidências (caminhos) · hipótese de causa com arquivo:linha · rodada em que
foi visto. **Sem correção.**

---

## 9. Defeitos já conhecidos (semente do catálogo)

| ID | Resumo | Origem |
|---|---|---|
| `DEF-WCPP-001` | Parar normal do microfone vermelho termina como “parcial — pipeline recusou leitura” (`readerReason=pipeline-rejected`) | screenshot CPH2747 24/11 16:57; `LiveTranscriptionCoordinator.kt:171-173` + `LivePcmPipeline.kt:275` |
| `DEF-WCPP-002` | Texto exibido possivelmente não corresponde à transcrição recém-feita (relato do usuário) | relato; investigar em T01 (sonda) e T03 |
| `DEF-WCPP-003` | Cartão do ao vivo mostra “Tempo de processamento” (soma de decode) ao lado de “Ao vivo 21,6 s” (captura) sem explicar a diferença — leitura ambígua | `WhisperActivity.kt:6740-6752`, `WhisperResumo.kt` |
| `DEF-WCPP-004` | `tiny` com `beam=5/best_of=5` produz texto PT de baixa qualidade no ao vivo | screenshot CPH2747; medir em T02/T04 |
| `DEF-WCPP-005` | Chunk definitivo do Whisper.cpp CPU `base` ao vivo com RTF ≈ 1 (encoder 30 s fixo; `audio_ctx` desligado no definitivo por loops) | campanha `microfones` R05/R06b |
| `DEF-ORT-001` | “Instale ou ative `<modelo>` no Onnx RT pelo fluxo de arquivo antes de gravar” mesmo com modelo baixado | relato; `WhisperActivity.kt:4804-4807` |
| `DEF-WCPP-006` *(a confirmar na T04)* | Parada no meio da frase descarta a cauda pendente no `LiveVadSegmenter` (até 15 s) porque `stopLiveMicTranscription()` aciona `liveStopRequest` (cancelamento) em vez de dreno + `flush()` | `PLANO_MESTRE_MICROFONE_VERMELHO.md` §2; confirmar taxas em T04 (§6.4.4a) |
| `DEF-ORT-002` *(a confirmar na T09)* | `WhisperOrtRoute.prepareLive` não repassa `LiveSegmentTime` ao `LiveTextCommitter` e não tem paridade de telemetria/reparo com o `Whisper.cpp` | `PLANO_MESTRE_MICROFONE_VERMELHO.md` §2; confirmar em T09 (§6.4.4e) |
