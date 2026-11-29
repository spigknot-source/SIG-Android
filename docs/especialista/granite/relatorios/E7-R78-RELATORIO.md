# E7 R78 — confirmação oficial F01 (202 pares, `P1+acc4` × H1 original) CONCLUÍDA para adjudicação

**27/11/2026 · F10 · tentativa `E7-R78-20261127` · 202/202 pares válidos, 1 troca `acc4`, restauração íntegra.**
Base: [PROMPT-GRANITE-E7-R78-20261127](../prompts/PROMPT-GRANITE-E7-R78-20261127.md) · [parecer R77](../pareceres/PARECER-E7-R77-20261127.md) · [plano E7 §3 e §4.1](../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L48-L63).

> **Resultado:** portões quantitativos **todos dentro** — `VmHWM` máx 2.785.856 KiB (triagem 2.935.808), IC95 superior ≤ +0,5 pp em WER e CER nos 202 e nos 134 prioritários, sem aumento heurístico de críticos. **Gate das sentinelas:** literal 0/5 (só pontuação do parser candidato) **adjudicado via `norm-v1` 5/5** — decisão final do especialista + Gustavo. Sem promoção automática; E8/E9 fora.

## 1. Execução (1 WAV por PID fresco, 207 lançamentos)

- **Plano selado** [E7-R78-plano.json](<../evidencias/E7-R78/E7-R78-plano.json>) (`4cb8b0a9…`, 207 singletons: 5 sentinelas `P1+acc0` + 202 F01 `P1+acc4`). Adaptação: F01/R39 são 100% pt-BR → 5 sentinelas pt-BR diversas.
- **Custódia:** `E7-R68-candidato.apk` (`f6f3d4b8…`) instalado e conferido; `.onnx` partiu de `acc0` (`6bbefb7b…`); **1 troca única** para `acc4` (`68669a57…`); `.data` (`9e7102e3…`) intacto antes/depois; ao fim, `.onnx` original + controle `e6r23/12` (`f4bc3435…`) restaurados (`sha_ok`), trava removida.
- **Staging:** 202/202 SHAs conferidos no destino antes do 1º disparo.
- **Janela:** 3 retomadas por `skip` determinístico após kills de round (sem perda: recibos persistidos por clipe); 7 cooldowns tela-apagada até ≤34 °C; 1 queda de ADB Wi-Fi reconectada (`connect`, sem tocar no aparelho); 1 interferência (WhatsApp) liberada pelo usuário no início.
- **Completude:** `runs/F*/acc4/*/receipt.json` = **202** (+ 5 `SENT/acc0`); `runs` com `exec.json` por clipe; `VmHWM` presente em 202/202.

## 2. Métricas oficiais (`norm-v1`, 202 pares)

| Conjunto | WER micro | CER micro |
|---|---|---|
| H1 original (R39) | 0,27334 | 0,23550 |
| `P1+acc4` (R78) | 0,27138 | 0,23559 |
| Δ (pp) | **−0,197** | **+0,009** |
| IC95 10.000/`20261107` | **[−0,475, +0,065]** | **[−0,173, +0,180]** |

134 prioritários: WER Δ −0,252 pp IC95 [−0,628, +0,095]; CER Δ +0,090 pp IC95 [−0,160, +0,316]. **4/4 IC95 superiores ≤ +0,5 pp.**

## 3. Críticos (ocorrência/tipo, heurístico + adjudicação pendente)

- **Números:** 50 ocorrências ref; H1 ok 38; `acc4` ok 38 → **sem aumento, sem ganho**.
- **Negações:** 53 ocorrências; 53/53 em ambos → **zero erro nos dois**.
- **Nomes próprios/entidades:** sem NER humano (lacuna herdada do corpus); [divergências literais](<../evidencias/E7-R78/E7-R78-DIVERGENCIAS.md>) (201/202 divergentes literais, quase todas pontuação) para adjudicação item a item.
- [E7-R78-CRITICOS.csv](<../evidencias/E7-R78/E7-R78-CRITICOS.csv>): por clipe (`num/neg ok` H1 × acc4 + `IGUAL/DIVERGE`).

## 4. Desempenho (202 `P1+acc4`)

- `job_total`: soma 2.317.853,8 ms · mediana 10.920,9 ms.
- `llm.open`: soma 891.577 ms · mediana 3.412,5 ms. `llm.run`: soma 350.726 ms · mediana 1.621,5 ms.
- `VmHWM`: mín 2.360.984 · máx 2.785.856 KiB (146 MiB abaixo da triagem; 353 MiB abaixo do teto).

## 5. Sentinelas (gate adjudicado)

- Literal: 0/5 (só `,`/`.`/espaço do `parser_variant=candidato` vs H1 original) → [diff](<../evidencias/E7-R78/E7-R78-SENTINELAS-DIFF.txt>).
- `norm-v1` oficial: **5/5 idênticas** → [E7-R78-SENTINELAS-NORM.json](<../evidencias/E7-R78/E7-R78-SENTINELAS-NORM.json>).
- P1-“idêntica” (§4.1) vale em `norm-v1`, não no literal — adjudicação registrada.

## 6. Entregáveis e selo

- Evidências: `evidencias/E7-R78/` (plano+sha, 202-RESULTADOS, CRITICOS, DIVERGENCIAS, scores 202/134, bootstraps 202/134, sets control/candidate/paired 202/134, SENTINELAS-*, execucao parcial+final, device-sha) + brutos em `granite-lab/build/E7-R78-resultados-20261127/`.
- [E7-R78-report.json](<../evidencias/E7-R78/E7-R78-report.json>) 1ª linha do [manifesto](<../evidencias/E7-R78/E7-R78-SHA256.txt>); validação `Draft202012Validator` + `FormatChecker` (positivo zero erros; negativo `bloqueada_para_campo` rejeitado); UTF-8 estrito.
- **Decisão final (especialista + Gustavo):** critérios formais cumpridos no quantitativo; pêndencia é aceitar o gate das sentinelas em `norm-v1`. Sem promoção de variante, sem E8/E9, sem tocar F01/Whisper/SIG de produção.
