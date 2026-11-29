# RELATÓRIO — Whisper.cpp · Rodada **T04** (microfones branco e vermelho)

> Todas as tabelas de métricas deste relatório foram **geradas diretamente dos
> JSONs/JSONL/logcat pelo script analisador** (`scripts/t04_analisar.py` →
> `benchmarks/` + `evidencias/T04/tabelas-resumo.md`), nunca digitadas à mão
> (regras 6–7 do prompt T04). Dado não medido = `NAO_MEDIDO` (regra 11).

## 1. Resumo executivo e veredito

**Veredito da rodada: FORA dos tetos do plano em quase todas as células ao vivo
(medido, não estimado).** O produto transcreve (texto íntegro, cauda preservada,
0 perdas de amostra em 95 reps), mas não nos ritmos que o §6.4.1 exige: TTFT,
Δ_ui, lag p95 e `stop_finalize` estouram os tetos mesmo nos motores rápidos
(`tiny`/Vulkan), e o chunk definitivo `base`/CPU não acompanha o tempo real
(RTF≈1 por janela, fila até `idx_peak` 10 no C5). O branco (arquivo) está
DENTRO do esperado para a rota: RTF 0,2–1,9 conforme o modelo, WER 0,1–0,4,
`clipboard==tela` em 22/22.

Achados novos com ficha: **DEF-WCPP-011** (reparo revisa COMMITTED, 47/95 reps)
e **DEF-WCPP-012** (turbo ao vivo: RTF≈10–15×, 33 `main_stall`, PSS 2,3 GB;
2 censuras). Atualizadas com números: **001** (13/17 meio-fala), **003**
(relógios reconciliados), **004** (WER branco+vermelho), **005** (base/CPU
provado; janelas curtas degradam 10× vs B0), **009** (sem re-teste de export).

**STOP ao fim da T04**: nenhum commit, nenhuma publicação; aguardar revisão
antes da T05 (regra §E).

## 2. Estado inicial e final do aparelho e do repo

Pré-voo em `evidencias/T04/00-prevoo/` (pré-condições, bateria/térmica, git,
lib, modelos, fixtures, WIP+HEAD; `git-status.txt` + `git-head.txt` antes/depois):

- PJA110 / SM8550, serial fixo `100.114.88.45:5555`; CPH2747 **não usado**.
- Bateria 100 % (carregando), bateria 29,0 °C, skin 30,4 °C; `thermal_status=0`.
- `libsig_whisper.so` v15 (`e937ed6b…0723`) no lab; pacotes lab/teste instalados;
  launcher 1.519 **presente e não tocado**.
- Modelos `tiny`/`base`/`small`/`v3Turbo` íntegros (tamanhos conferidos no aparelho).
- Fixtures de arquivo + PCM (`c1_75s.pcm` = `F-LIVE-C1`, `F-LIVE-C2..C5`,
  `F-LONGO`) com SHA conferidos no sandbox.
- Passo 0: **perfil VAD padrão do APK = C2** (`strategy_desc`
  `max=9000ms/corte=1000ms`; `strategy="vadsegment"` inútil) —
  `evidencias/T04/00-prevoo/passo0/`.
- `F-LIVE-C5` criada nesta rodada: 121,005 s, 16 kHz mono PCM16,
  marcadores `ECHO-DOIS`/`ZULU-OITO`, 0 pausas > 700 ms
  (`silencedetect=-40dB:d=0.7`, 0 eventos), SHA WAV `979cf490…`, PCM `d8c33a2c…`.
- Saneamento T03 (sem reexecutar): relatório S05 `OK=6`→`9`;
  `DEF-WCPP-002` `1 061`→`937` comparações (312+312+313, JSON real).
- WIP alheio preservado; HEAD `4bf079e` inalterado (nenhum commit).

Estado final: idem (bateria 100 %, aparelho íntegro; `git-status` final no
pré-voo). Nenhum wipe, nenhum `uninstall`/`clear` no launcher, nenhum teste no
pacote de produção.

## 3. Cobertura por célula/bloco (§5 + §6.4.7)

117 reps em 73 run_ids (95 live + 22 branco), todas COMPLETA salvo 2 censuras
documentadas (BLOQUEADO: `v-turbo-vk-c1`, `v-turbo-cpu-c4`; parciais preservadas):

| Bloco | Células | Reps | Estado |
|---|---|---:|---|
| 1. Baseline B0 (tiny/base/small × CPU/Vulkan × C1/C5) | 12 | 21 | COMPLETA (APK1 12/12 arquivada em `superseded-b0-apk1/` + re-run limpo 12/12) |
| 2. Matriz VAD (base CPU/VK + small VK × C1/C2/C2_700 × C1/C5) | 18 | 18 | COMPLETA (C2 = default do produto, provado por `strategy_desc`) |
| 3. Matriz principal vermelho (C1/C2/C3/C5, tiny/base/small, CPU/Vulkan, produto) | 22 | 39 | COMPLETA |
| 3b. v3Turbo (C4 VK/CPU + C1 VK) | 3 | 2 | 1 COMPLETA (`v-turbo-vk-c4`), 2 BLOQUEADO (teto; DEF-WCPP-012) |
| 4a. Oráculo da cauda (C4 ×5 + C5 mid-frase ×2 + VAD ×5) | 12 | 22 | COMPLETA |
| 4b. CANCEL (2 sessões) | 1 | 2 | COMPLETA (sessão 1 `cancelado` × sessão 2 `sucesso`) |
| 4c. SCROLL (overflow real C5) | 1 | 1 | COMPLETA (conteúdo 1259 > view 1204, posição preservada) |
| 4d. Disjuntor da prévia (C2/C2_700 pesadas) | — | — | medido nas células C2/C2_700 (skips + cooldown, 0 trips) |
| 4e. LONGA (F-LONGO 294 s, base-VK + tiny-CPU) | 2 | 2 | COMPLETA (`sucesso`, 37 trechos, 0 falhas) |
| 5. Branco (tiny/base/small/turbo × CPU/Vulkan × CURTO/PAR-A/PAR-B) | 11 | 22 | COMPLETA (backend efetivo provado por rep) |

C1 = `c1_75s.pcm` (75 s); C2 = `F-LIVE-C2` (34 s); C3 = `F-LIVE-C3` (60 s, ruído);
C4 = `F-LIVE-C4` (28 s, frase 3×); C5 = `F-LIVE-C5` (121 s).

## 4. Caixa branca por perfil VAD (§6.4.2; números por modelo em §8.9/vad benches)

Perfis provados por `strategy_desc` em 100 % das reps (`strategy` ignorada por
ser inútil). Mediana por perfil (todas as reps, `BENCH-WHISPER-T04-LIVE.csv`):

- **B0** (`max=15000/corte=3000`): publicações espaçadas (Δ_ui p50 10–23 s);
  fila estável em motores rápidos (`idx_peak` 1–3); dreno 2–75 s conforme o motor.
- **C1** (`8000/1000`): janelas curtas; base/CPU explode a fila (`idx_peak` 8–10,
  stop 133–171 s no C5); tiny/VK acompanha.
- **C2** (`9000/1000`, default): comportamento intermediário; prévia ligada
  (skips `near_max_segment`/`cooldown`/`rtf_high` sob carga; breaker nunca abriu).
- **C2_700** (`9000/700`): indistinguível de C2 nas medianas (Δ_ui/lag/stop
  dentro de ±10 %); sem ganho mensurável do corte menor nesta matriz.

## 5. Variações de `audio_ctx` e threads — NAO_MEDIDO honesto

O terminal traz `native params` (`threads=`/`best_of=`/`beam=`), mas **não**
o `audio_ctx` efetivo por janela (só o default no `attemptRequest`, logcat).
Como a rota arquivo do lab não registrou `attemptRequest` capturável em todas
as reps (logcat pós-célula filtrado não inclui a linha em 100 % dos casos),
`audio_ctx` efetivo = **NAO_MEDIDO** nesta rodada. `threads` pedidas vs efetivas:
registradas no JSON por rep (ver `.csv`, colunas omitidas no MD por brevidade —
detalhe no JSON de cada rep).

## 6. Oráculo da cauda (§6.4.4a) — Parar preserva; 0 perdas de pipeline

45 verificações com marcador (C4/C5): **31 CAUDA_OK + 14 CAUDA_TROCA, 0
CAUDA_PERDIDA/DUPLICADA/PARCIAL por corte de pipeline.**

- `CAUDA_TROCA` (14, todas `base` no C5 + `tiny` no C4): o áudio final FOI
  transcrito (`balanced=true`, `perdidas=0`, palavras-âncora presentes), mas o
  modelo trocou o marcador (`zulu oito` → `Codeguzol 8`; C4 `tiny` com WER≥1,65
  nunca acerta `som alto`). É erro de reconhecimento, não perda de cauda.
- Parar no meio da frase final (13/17 `cauda-*`) acusa o rótulo falso do
  DEF-WCPP-001, **sem perda de amostra** (ver §8.2).

## 7. Disjuntor da prévia (§6.4.4d)

Em células C2/C2_700 pesadas (`cauda-base-vk-c5`, `v-small-vk-c5`,
`vad-base-cpu-c5-*`): a política auto-limita por skips
(`near_max_segment`, `cooldown`, `rtf_high`, `min_new_speech` — dezenas por rep),
1–2 prévias chegam ao fim (`outcome=ok`, `preview_failures` máx 0), e os chunks
definitivos fluem sem interrupção (18/18 em C5). **O breaker (falhas≥3) nunca
precisou abrir** — sob esta carga, o throttle preventivo bastou. Falta observar
um trip real (exigiria carga ≥ turbo-C1, censurada).

## 8. Relógios e cartões (§6.4.4f; DEF-WCPP-003 §7)

Reconciliados por rep (`captura_ms/audio_ms/proc_ms/eficiencia` no CSV):
`eficiência ≈ áudio/decode` em 100 % (inverso do RTF do §6.1) e
`captura ≥ áudio ≥ decode` sem inversões. Cartão × status: mesma contradição da
T01/T03 quando há `pipeline-rejected` (status `parcial` × cartão `Concluído`,
13/17 cauda).

## 9. Matrizes por modelo (vermelho ao vivo; medianas no BENCH B0 + LIVE)

Resumo por modelo (C1/C5, todos os perfis; detalhe por célula no
`BENCH-WHISPER-T04-LIVE.md`):

- `tiny`: TTFT 3,4–8,7 s; Δ_ui p50 2,7–15,5 s; stop 2–133 s (CPU C1);
  WER C1 ≈ 1,2 / C5 ≈ 0,24; Vulkan ≈ CPU em qualidade.
- `base`: TTFT 5,3–11 s; Δ_ui p50 8,8–23 s; stop 14–171 s; idx até 10 (C5,
  janelas curtas); WER C1 ≈ 1,15 / C5 ≈ 0,14–0,23.
- `small`: TTFT 11–29 s; Δ_ui p50 15–58 s; stop 26–282 s; idx até 6;
  WER C1 ≈ 1,0 / C5 ≈ 0,07 (melhor qualidade absoluta, pior latência).
- `v3Turbo`: C4 VK 418 s p/ 28 s (RTF≈15×, TTFT 68 s, stop 379 s, PSS 2,3 GB);
  C1 VK e C4 CPU censuradas (teto; DEF-WCPP-012).

**Branco** (`BENCH-WHISPER-T04-BRANCO.md`): RTF mediano tiny 0,25–0,29 ·
base 0,46–0,53 · small 1,16–1,79 · turbo/VK 6,34; WER tiny 0,105–0,4 ·
base 0,37–0,4 · small 0,19–0,21 · turbo 0,105; `clipboard==tela` 22/22;
resumo (modelo/hw/áudio/proc/eficiência) coerente em 22/22.

## 10. Desvios, censuras e incidentes de instrumento (honestidade de campo)

1. **Processo `.test` obsoleto reaproveitado** (2×): `am instrument` entregue a
   processo das 14h00, célula sem 1ª amostra por 15–20 min. Vacina: `force-stop`
   duplo (lab+`.test`) por célula + watchdog de despacho (240 s p/ parcial da
   rep 1 + 1 retry) — `scripts/t04_driver.py`.
2. **Watchdog com `ls` casava sempre** (mensagem de erro contém o nome):
   trocado por `test -f … && echo SIM` após mascarar 1 FALHA como COMPLETA
   (`b0-tiny-vk-c5` com JSON obsoleto). Vacinas: limpeza total por tag
   (rep idempotente no runner + `rm -f` pré-célula no driver) + `run_status`
   só-ERRO-não-sobrescrito.
3. **Background jobs morrem entre rounds**: driver passou a rodar em foreground
   célula a célula; restante via `scripts/t04_manual.ps1` (zero adb concorrente
   durante o teste; fechamento detectado no arquivo).
4. **`am instrument` travou 5× seguidas p/ `v-turbo-cpu-c4`** (com T01/T04-manual
   despachando normalmente no meio): contornado pelo caminho manual (COMPLETA
   em 453 s). Causa não isolada; registrada.
5. **Turbo sem terminal** (`v-turbo-vk-c1` morta mid-run; `v-turbo-cpu-c4`
   parcial `Encerrando...`): BLOQUEADO com parcial preservada + guarda
   `SEM_TERMINAL` no analisador (classe NAO_MEDIDO, fora das medianas B0).
6. **B0 APK1 arquivada** (`superseded-b0-apk1/`): logcat truncado (pipe 4 KB) +
   sem PSS. Re-run limpo 12/12 com APK novo (logcat pós-célula + `pss_max_kib`).
7. **Branco VK correu em CPU** (runner não aplicava backend na rota branca):
   detectado no BENCH, 6 células refeitas com backend provado = 1.
8. **Oráculo C4 ajustado**: marcador repete 3× na fonte → `CAUDA_OK` por presença
   (DUPLICADA só vale p/ C5); refs ao vivo sem `[anotações]` no WER.
9. **`v-small-vk-c5` refeita n=1→2** (exigência de 2 reps nos rápidos).
10. OpenCL: **NAO_MEDIDO (bloqueado por DEF-WCPP-006)** — nenhuma bateria gasta.
