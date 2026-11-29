# E7 R76 — bateria `dev` 82 clipes `P1+acc0` × `P1+acc4`: ABORTADA no L1 por VmHWM

**27/11/2026 · F10 · tentativa `E7-R76-20261126` · status `bloqueada_em_recurso`.**
Plano selado [E7-R76-plano.json](<../evidencias/E7-R76/E7-R76-plano.json>) (`SHA-256 b171f6a9…`, 82 clips, 10 meio-lotes).
Campo 01:56–02:20 no OnePlus 15 CPH2747 (`100.108.27.64:5555`), AC ligado a janela toda.
**Decisão: plano atual (N células por processo) REPROVADO no portão de memória — não avançar à F01 nem repetir lotes sem nova ordem.**

## 1. Tabela de decisão

| Critério (§2/§3 da ordem) | Resultado | Portão |
|---|---|---|
| 82/82 pares válidos | **NÃO — 0 pares** (aborto no 1º meio-lote) | — |
| `VmHWM ≤ 2.935.808 KiB` em todos os lotes | **NÃO — max 3.414.392 KiB** (L1-acc0, 16/17 células acima da triagem) | **aborta (§2)** |
| Sem regressão WER/CER (IC95 sup. ≤ +0,5 pp) | **não medido** (F01 exige pares; nenhum par produzido) | — |
| Sem regressão em números/negações | **não avaliado** | — |
| Custódia dupla + restauro | **OK** (apk/onnx/data conferidos; controle restaurado) | passou |

## 2. O que executou

- **L1-acc0** (17 `de_de_*`, 257,16 s de áudio): 17/17 `status ok`, PID único 7701, 300,6 s de lote (soma `job_total` 294,0 s; mediana 16,4 s/célula), `first_text` frio mediana 11.432 ms (`runs=1`, sem passada quente).
- **VmHWM por célula (monotônico no processo):** 2.524.024 (cel 01) → 3.252.144 (cel 02) → 3.311.544 (cel 03–11) → **3.414.392** (cel 12–17). Teto 3.145.728 e triagem 2.935.808 estourados a partir da cel 02.
- **L1-acc4 … L5: não disparados** (aborto obrigatório imediato + restauro).
- **Ambiente L1:** antes 33,8 °C / AC ligado / 97 % / `loadavg` 8,28 (cooldown prévio 39,0 → 33,9 °C, ~15 min tela apagada); depois 36,4 °C / Lab em foco / `loadavg` 11,81. Mesmo sem o aborto, o próximo meio-lote exigiria novo cooldown.
- **WER/CER global e por idioma + bootstrap:** não executados — `score-set`/`bootstrap` exigem `dev82_control.json` + `dev82_candidate.json` pareados; só existem 17 textos `acc0` sem contraparte.

## 3. Divergências literais

Não computáveis: nenhum par `P1+acc4` × `P1+acc0` foi produzido (ver [E7-R76-DIVERGENCIAS.md](<../evidencias/E7-R76/E7-R76-DIVERGENCIAS.md>)). Nenhuma conclusão sobre números, negações ou nomes próprios.

## 4. Custódia dupla (antes/durante/depois)

- **APK:** base atual `f4bc3435…` (controle `e6r23/12`, backup+pull) → candidato `f6f3d4b8…` instalado e reconferido via `pull`+hash (11.215.119 B) → controle `f4bc3435…` restaurado com `sha_ok` (via `sha256sum` no aparelho ou `pull`+hash).
- **`.onnx`:** original `6bbefb7b…` (2.221.414 B, SHA no aparelho) + backup no PC; `acc4` `68669a57…` (2.227.877 B) validado no PC em 2 cópias — **nunca chegou ao aparelho** (a única troca executada, L1-acc0, re-aplicou o original). Restaurado e reconferido ao fim.
- **`.data`:** `9e7102e3…` (1.657.409.536 B), SHA completo antes e depois — intacto. Nunca tocado pelo runner (só `push` do `.onnx` + `stat` do `.data`).
- **Staging:** 82/82 WAVs (`e7r76/in`, 36,5 MB) com SHA-256 completo conferido no destino, 0 divergentes.

## 5. Recomendação

1. **Não repetir este plano.** O gargalo é estrutural do lote: 17 células num processo acumulam `VmHWM` (R74, com 1 célula/processo, teve max 2.750.340).
2. **Nova ordem necessária**, ex.: 1 processo por WAV (PID fresco por célula — a cel 01 isolada ficou em 2.524.024, dentro da triagem) ou lotes menores, com re-aprovação e nova janela de 60–80 min.
3. Nenhuma variante promovida; E8/E9, F01, Whisper e SIG de produção intocados. Trava exclusiva removida ao fim do selo.
