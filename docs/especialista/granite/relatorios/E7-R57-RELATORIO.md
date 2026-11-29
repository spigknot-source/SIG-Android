# Granite E7 R57 — A/B BASIC×EXTENDED medido em campo: 4 células ok, amostra inconclusiva

**25/11/2026 · F10 · tentativa `E7-R57-20261125` · status: medida para revisão (campo executado, sem réplica).**
Ordem: [PROMPT-GRANITE-E7-R57-20261125.md](../prompts/PROMPT-GRANITE-E7-R57-20261125.md) ·
[parecer R56](../pareceres/PARECER-E7-R56-20261125.md) ·
[relatório R56](E7-R56-RELATORIO.md).
**Campo executado sob as duas autorizações desta conversa** (APK `7b02c404…` + janela exclusiva no OnePlus). Um processo, quatro células, um `sessao.run` limpo por célula, sem warmup/retry/profiling; sem mudar threads/grafo/arena/encoder/projetor/pesos/precisão; sem CPU-2F/F01/ALL/8T/A8/NPU/HTP/Vulkan/E8/E9/Whisper; sem editor HTP.

## 0. Tabela de decisão

| Pergunta da rodada | Resposta | Base |
|---|---|---|
| Preservar o controle | **feito** — backup + SHA antes, reinstalado depois, `sha256sum` arquivado | `f4bc3435…` nos dois lados |
| BASIC medido (S89 e S130) | **medido** — 1 `sessao.run` limpo por célula | runs 1676 / 2341 ms |
| EXTENDED medido (mesmo processo/ordem, único delta) | **medido** | runs 1520 / 2341 ms |
| Quatro pares publicados sem somar abertura | **publicados abaixo** | `open` ~5,5 s, `prep` 0–3 ms |
| Triagem ≥8% no `run` limpo | **ponto acima em S89 (−9,3%), 0% em S130 — inconclusiva (1 passagem/forma)** | sem dispersão/réplica |
| Paridade por digest | **ok nas duas formas** | SHAs iguais por forma |
| `VmHWM`/fonte | **ok** — teto respeitado, AC, 35,2 °C, delta 0 | recibos 0–3 |

## 1. Medição (PID 4343, `batch_id` E7-R57-20261125)

| # | Célula | `open_ms` | `prep_ms` | `run_ms` | `VmHWM` KiB | Saída SHA-256 |
|---|---|---|---|---|---|---|
| 0 | BASIC/S89 | 5469 | 1 | 1676 | 2023020 | `2a46161d…0478aa04` |
| 1 | EXTENDED/S89 | 5588 | 1 | 1520 | 2080292 | `2a46161d…0478aa04` |
| 2 | EXTENDED/S130 | 5737 | 3 | 2341 | 2194536 | `33d97f7a…025454` |
| 3 | BASIC/S130 | 5747 | 0 | 2341 | 2194536 | `33d97f7a…025454` |

`logits_shape` [1,89,100352] / [1,130,100352], `FLOAT`, finite. Detalhe integral em [diagnóstico](../evidencias/E7-R57/E7-R57-DIAGNOSTICO.md).

## 2. Custódia e limitações

- Preservados: R56 e cadeia anterior intactos. Esta rodada acrescenta `relatorios/E7-R57-RELATORIO.md` + `evidencias/E7-R57/` (portão, diagnóstico, plano/recibos/progresso/start/env, logcat do aparelho, `sha256sum`, JSON, validação, manifesto).
- Prompt: workspace `3206 B` SHA `0a0e3bae…`; anexo idêntico: **True**.
- Limitações: 1 passagem por forma = sem dispersão; números valem para este aparelho/sessão/temperatura, não para produto; host ≠ ARM64 continua valendo para o resto da cadeia.
- **Hash instalado ao encerrar: `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4`** — controle reinstalado e conferido no host e no aparelho; `sha256sum` do `base.apk` arquivado. Durante a medição o instalado era `7b02c404…` (11.261.883 B), verificado por `pm path` + SHA antes do primeiro forward.

## 3. Evidências

[Portão](../evidencias/E7-R57/E7-R57-PORTAO.json) ·
[Diagnóstico](../evidencias/E7-R57/E7-R57-DIAGNOSTICO.md) ·
[Plano](../evidencias/E7-R57/E7-R57-plan.json) ·
[Recibos](../evidencias/E7-R57/E7-R57-receipts.jsonl) ·
[Progresso](../evidencias/E7-R57/E7-R57-progress.json) ·
[Start](../evidencias/E7-R57/E7-R57-start.json) ·
[Env](../evidencias/E7-R57/E7-R57-env.json) ·
[Logcat aparelho](../evidencias/E7-R57/E7-R57-logcat-device.log) ·
[sha256sum base.apk](../evidencias/E7-R57/E7-R57-sha256sum-base-apk.txt) ·
[Relatório JSON](../evidencias/E7-R57/E7-R57-report.json) ·
[Validação](../evidencias/E7-R57/E7-R57-report-validation.txt) ·
[Manifesto](../evidencias/E7-R57/E7-R57-SHA256.txt)

## 4. Próximo passo

Repetir a matriz com réplicas (mesma ordem selada, mesmo portão) para estimar dispersão do `run` limpo por forma antes de qualquer decisão de produto; um par só não declara ganho. Sem nova ordem, nada mais autoriza aparelho ou APK.

Devolvido para parecer. **Compilado ≠ testado com dublês ≠ medido — aqui, medido uma vez por forma.**
