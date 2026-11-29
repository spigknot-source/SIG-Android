# E7 R72 — medicao diagnostica P2 micro ARM64 (`accuracy_level` 0..4 + `acc9`) no OnePlus 15

**26/11/2026 · F10 · tentativa `E7-R72-20261126` · status: concluída para revisão.**
Ordem: [PROMPT-GRANITE-E7-R72-20261126.md](../prompts/PROMPT-GRANITE-E7-R72-20261126.md) ·
Base: [parecer R71](../pareceres/PARECER-E7-R71-20261126.md) ·
[contrato micro ARM64](../evidencias/E7-R70/E7-R70-MICRO-ARM64.md) ·
[plano E7 §4.1](../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L56-L67).
APK unico proibido recompilar: `E7-R71-p2-micro.apk` (11.232.759 B, SHA-256 `6cb55d1cdda9315de277b660c137d94a85ba11819c9e9b8b9198bce5f4a234be`).
Aparelho exclusivo OnePlus 15 CPH2747 (`100.108.27.64:5555`); PJA110 do Whisper nunca tocado.
Todos os `.md`/`.json`/`.csv` em UTF-8. Brutos: `D:/Projetos/granite-lab/build/E7-R72-resultados-20261126/`.

## 1. Decisao

| Pergunta da rodada | Resposta | Base |
|---|---|---|
| Controle negativo `acc9` | **FALHOU** — `opened=true`, `error=null`, `control_rejected=false` (abriu indevidamente; esperado rejeicao explicita) | §2, recibo |
| Controle positivo `acc0` | **FALHOU** — `rel_fro` 6.6e-3 (q/gate) e 9.3e-3 (down) vs FP32, ~1000x acima de ~1e-5 do host; caminho INDEFINIDO | §3, CSV |
| Determinismo intra-celula | **sim** — 30/30 `ok`, `outputs_match=true`, 10 SHAs iguais por celula; pull 30/30 confere | recibo |
| N=1,2,3 | **NO** — mesmo SHA do `acc0` por celula; speedups 0.72–1.71x (so down130 passa 1.5x isolado) | §4 |
| N=4 | **parcial (a)+(b) mas NAO promovivel** — 6/6 INT8 (`int8_even_rel` 1.9–3.3e-4, `fp32_rel` 6.4–6.5e-3 coerente) e speedup 1.83–5.30x, porem controles invalidos abortam veredito | §4 |
| Classificacao | **veredito de kernel ABORTADO; P2 permanece aberto; P5 NAO sobe; nada promovido** | §6 |

## 2. Controle negativo `acc9` (deve falhar ao abrir, nunca fallback silencioso)

- Esperado (contrato R70): `accuracy_level=9` fora da faixa pinada 0–4 rejeita ao abrir a sessao com excecao registrada.
- Observado no ORT 1.29.0 ARM64 (`p2-micro-receipt.json` `control`): `attempted=true`, **`opened=true`**, `error=null`, `note=ABRIU INDEVIDAMENTE`. `summary.control_rejected=false`.
- **FALHA de controle**: hipotese de pin 0–4 por string refutada no aparelho. Sem inferencia de `acc9` (so teste de abertura); numerica de `acc9` desconhecida.
- Impacto: invalida a guarda contra fallback silencioso; veredito de kernel abortado pelo protocolo.

## 3. Controle positivo `acc0` (deve casar com FP32 ~1e-5)

- Esperado: `acc0` (atributo omitido) casa com emulador FP32 na mesma ordem do host (`rel_fro ~1e-5`, 1–2 LSBs FP16).
- Observado (CSV vs emuladores R70):
  - `down_proj` M89 `rel_fp32=9.28e-3`, M130 `9.32e-3`; `gate_proj` M89 `6.61e-3`, M130 `6.62e-3`; `q_proj` M89 `6.63e-3`, M130 `6.62e-3`.
  - Estratificacao q_proj M89 (diag): piso uniforme (~0.0088 no p99 de 0–1, ~0.02 no p99 de 1–5), pior ponto `[52,757]` ARM `-3.379` vs FP32 `-3.322` (`Δ=0.057`); medias/std quase iguais; hipotese sem-`-128` refutada (`rel=0.956`).
  - Caminho classificado INDEFINIDO: mais proximo de FP32, mas a 6–9e-3 de FP32 e FP16 e a 9–11e-3 de INT8 — terceiro path (default 0–3), nem FP32 nem INT8 nem FP16.
- **FALHA de controle**: `acc0/1/2/3` compartilham o mesmo SHA por celula (ex. q89 `e4d6d4290681`, down130 `42711ab02464`); `accuracy_level` 1–3 ignorado no ARM. Protocolo manda abortar veredito e diagnosticar (feito no `diag_acc0`).

## 4. Tabela completa das 30 celulas (ARM64 ORT 1.29.0 CPU 6T BASIC, 3 warmup + 10 medidas)

Colunas: mediana ms (10 medidas), speedup vs `acc0` da mesma `(op,M)`, `rel_fro` contra os 4 emuladores R70, melhor e caminho (`FP32` se `rel_fp32<2e-4`, `INT8` se `int8<1e-3`, `FP16` se `fp16<2e-3`, senao INDEFINIDO).

| op | M | acc | mediana ms | speedup | rel_fp32 | rel_int8even | rel_int8away | rel_fp16 | melhor | caminho |
|---|---|---|---|---|---|---|---|---|---|---|
| down_proj | 89 |  | 5.389 | 1.00x | 9.28e-03 | 1.13e-02 | 1.13e-02 | 9.32e-03 | fp32 | INDEFINIDO |
| down_proj | 89 | 1 | 4.293 | 1.26x | 9.28e-03 | 1.13e-02 | 1.13e-02 | 9.32e-03 | fp32 | INDEFINIDO |
| down_proj | 89 | 2 | 4.159 | 1.30x | 9.28e-03 | 1.13e-02 | 1.13e-02 | 9.32e-03 | fp32 | INDEFINIDO |
| down_proj | 89 | 3 | 4.401 | 1.22x | 9.28e-03 | 1.13e-02 | 1.13e-02 | 9.32e-03 | fp32 | INDEFINIDO |
| down_proj | 89 | 4 | 1.599 | 3.37x | 6.44e-03 | 2.39e-04 | 3.20e-04 | 6.50e-03 | int8_even | INT8 |
| down_proj | 130 |  | 11.786 | 1.00x | 9.32e-03 | 1.13e-02 | 1.13e-02 | 9.36e-03 | fp32 | INDEFINIDO |
| down_proj | 130 | 1 | 6.957 | 1.69x | 9.32e-03 | 1.13e-02 | 1.13e-02 | 9.36e-03 | fp32 | INDEFINIDO |
| down_proj | 130 | 2 | 6.884 | 1.71x | 9.32e-03 | 1.13e-02 | 1.13e-02 | 9.36e-03 | fp32 | INDEFINIDO |
| down_proj | 130 | 3 | 6.882 | 1.71x | 9.32e-03 | 1.13e-02 | 1.13e-02 | 9.36e-03 | fp32 | INDEFINIDO |
| down_proj | 130 | 4 | 2.224 | 5.30x | 6.47e-03 | 2.47e-04 | 3.27e-04 | 6.53e-03 | int8_even | INT8 |
| gate_proj | 89 |  | 4.427 | 1.00x | 6.61e-03 | 9.24e-03 | 9.24e-03 | 6.64e-03 | fp32 | INDEFINIDO |
| gate_proj | 89 | 1 | 4.629 | 0.96x | 6.61e-03 | 9.24e-03 | 9.24e-03 | 6.64e-03 | fp32 | INDEFINIDO |
| gate_proj | 89 | 2 | 4.458 | 0.99x | 6.61e-03 | 9.24e-03 | 9.24e-03 | 6.64e-03 | fp32 | INDEFINIDO |
| gate_proj | 89 | 3 | 6.181 | 0.72x | 6.61e-03 | 9.24e-03 | 9.24e-03 | 6.64e-03 | fp32 | INDEFINIDO |
| gate_proj | 89 | 4 | 2.303 | 1.92x | 6.47e-03 | 2.17e-04 | 2.76e-04 | 6.50e-03 | int8_even | INT8 |
| gate_proj | 130 |  | 6.251 | 1.00x | 6.62e-03 | 9.28e-03 | 9.27e-03 | 6.65e-03 | fp32 | INDEFINIDO |
| gate_proj | 130 | 1 | 6.803 | 0.92x | 6.62e-03 | 9.28e-03 | 9.27e-03 | 6.65e-03 | fp32 | INDEFINIDO |
| gate_proj | 130 | 2 | 6.887 | 0.91x | 6.62e-03 | 9.28e-03 | 9.27e-03 | 6.65e-03 | fp32 | INDEFINIDO |
| gate_proj | 130 | 3 | 6.952 | 0.90x | 6.62e-03 | 9.28e-03 | 9.27e-03 | 6.65e-03 | fp32 | INDEFINIDO |
| gate_proj | 130 | 4 | 3.417 | 1.83x | 6.51e-03 | 2.34e-04 | 3.22e-04 | 6.55e-03 | int8_even | INT8 |
| q_proj | 89 |  | 3.110 | 1.00x | 6.63e-03 | 9.24e-03 | 9.24e-03 | 6.65e-03 | fp32 | INDEFINIDO |
| q_proj | 89 | 1 | 3.491 | 0.89x | 6.63e-03 | 9.24e-03 | 9.24e-03 | 6.65e-03 | fp32 | INDEFINIDO |
| q_proj | 89 | 2 | 4.055 | 0.77x | 6.63e-03 | 9.24e-03 | 9.24e-03 | 6.65e-03 | fp32 | INDEFINIDO |
| q_proj | 89 | 3 | 3.098 | 1.00x | 6.63e-03 | 9.24e-03 | 9.24e-03 | 6.65e-03 | fp32 | INDEFINIDO |
| q_proj | 89 | 4 | 1.238 | 2.51x | 6.46e-03 | 1.97e-04 | 2.76e-04 | 6.49e-03 | int8_even | INT8 |
| q_proj | 130 |  | 4.584 | 1.00x | 6.62e-03 | 9.26e-03 | 9.26e-03 | 6.64e-03 | fp32 | INDEFINIDO |
| q_proj | 130 | 1 | 4.587 | 1.00x | 6.62e-03 | 9.26e-03 | 9.26e-03 | 6.64e-03 | fp32 | INDEFINIDO |
| q_proj | 130 | 2 | 4.985 | 0.92x | 6.62e-03 | 9.26e-03 | 9.26e-03 | 6.64e-03 | fp32 | INDEFINIDO |
| q_proj | 130 | 3 | 4.564 | 1.00x | 6.62e-03 | 9.26e-03 | 9.26e-03 | 6.64e-03 | fp32 | INDEFINIDO |
| q_proj | 130 | 4 | 1.843 | 2.49x | 6.50e-03 | 1.88e-04 | 2.78e-04 | 6.53e-03 | int8_even | INT8 |

Leituras: N=1 distinto=False speedup6=False (NO); N=2 distinto=False speedup6=False (NO); N=3 distinto=False speedup6=False (NO);
N=4 distinto=True speedup6=True (GO isolado): down89 3.37x, down130 5.30x, gate89 1.92x, gate130 1.83x, q89 2.51x, q130 2.49x; `fp32_rel` 6.4–6.5e-3 coerente com INT8, `int8_even_rel` 1.9–3.3e-4.
Unico GO tecnico e o N=4, mas **abortado pelos controles** (§2–§3).

## 5. Custodia do `base.apk` e ambiente

- Pre: `br.gov.sp.pcsp.granitelab.e2r17` = controle `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4` (11.195.563 B); `br.gov.sp.pcsp.granitelab` = `4ff8314b85939b62664cb81e15b7110f25da3fdb4bc6c57c7036d1563221a8e7` (10.874.869 B, fora do escopo e2r17, preservado).
- Pos-install (p2-micro): `6cb55d1cdda9315de277b660c137d94a85ba11819c9e9b8b9198bce5f4a234be` no `pm path` e2r17; `version=e6r23(12)`.
- Pos-restore: `f4bc3435…` conferido no `pm path` e2r17 apos `adb install -r` do controle; staging `p2-micro-input/out/plan/start/receipt/progress` removido (CLEAN); trava liberada.
- Ambiente: AC ligado, level 100, temp pre 34.0 °C pos 35.3–35.4 °C (limite 36 °C); `Launcher` em foco no disparo; `MemAvailable` ~5.0 GiB; `loadavg` ~8–9; PID fresco COLD 3088 (falha EACCES) e 8127 (ok=30 em ~3 s).
- Primeiro disparo falhou honestamente (`P2 manifesto ausente`, diretorio `root:ext_data_rw 2770` sem traversia do app); corrigido com `chmod -R 0777` + nonce fresco, sem recompilar.

## 6. Veredito

**VEREDITO ABORTADO (nem GO nem encerramento de P2): controles positivo e negativo falharam no ORT 1.29.0 ARM64, portanto o protocolo proibe declarar kernel.**
N=4 e o unico com assinatura distinta de FP32 (INT8) + queda >=1,5x nas 6 celulas, mas nao e promovivel sem resolver: (i) path default `acc0–3` (INDEFINIDO, 6–9e-3 de FP32) e (ii) abertura indevida de `acc9`.
**P2 permanece aberto** (sem prova de encerramento); **P5 (fusao `gate_proj + up_proj`) NAO sobe de prioridade** (condicao §4.1 exige P2 sem caminho — aqui ha candidato nao validavel). E8/E9 seguem fora; nenhuma variante promovida; F01/Whisper/SIG preservados.

## 7. Artefatos

[report.json](../evidencias/E7-R72/E7-R72-report.json) (schema v3 + validacao positivo/negativo) ·
[manifesto](../evidencias/E7-R72/E7-R72-SHA256.txt) (`report.json` na 1a linha, Markdown coberto) ·
[RESULTADOS](../evidencias/E7-R72/E7-R72-RESULTADOS.csv) · [recibo](../evidencias/E7-R72/p2-micro-receipt.json) ·
[logs](../evidencias/E7-R72/logs/) (comandos + exit codes reais). Brutos e APK: `D:/Projetos/granite-lab/build/E7-R72-resultados-20261126/`.
