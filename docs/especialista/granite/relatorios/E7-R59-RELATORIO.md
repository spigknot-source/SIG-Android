# Granite E7 R59 — forward isolado com 3 réplicas diagnósticas (campo executado)

**26/11/2026 · F10 · tentativa `E7-R59-20261125` · status: medida para revisão (campo executado, 3 blocos).**
Ordem: [PROMPT-GRANITE-E7-R59-20261125.md](../prompts/PROMPT-GRANITE-E7-R59-20261125.md) ·
[parecer R58](../pareceres/PARECER-E7-R58-20261125.md) ·
[relatório R58](E7-R58-RELATORIO.md).
Raiz nova `D:/Projetos/granite-lab/build/E7-R59-resultados-20261125/` (isolado + planos/recibos/env/start/progresso + 3 logcats host + backup controle + SHA).
APK experimental instalado e devolvido ao controle; nenhum outro APK de bancada, nenhuma recompilação.

## 0. Tabela de decisão

| Pergunta da rodada | Resposta | Base |
|---|---|---|
| Réplicas com relógio isolado | **sim** — 3 blocos × 4 células, 12/12 `ok`, 3 PIDs | [diagnóstico](../evidencias/E7-R59/E7-R59-DIAGNOSTICO.md) |
| APK exato + janela exclusiva | **sim** — `985fbaac…` (11.280.971 B) + CPH2747 em foco/AC | [portão](../evidencias/E7-R59/E7-R59-PORTAO.json) |
| Paridade por digest | **ok nas 3** — S89 `2a46161d…`, S130 `33d97f7a…` | recibos B1/B2/B3 |
| `VmHWM`/fonte | **ok** — teto respeitado, AC, 20,7–21,8 °C, delta ≤0,1 | recibos + preflights |
| Triagem ≥8% no `run` limpo | **inconclusiva** — só B1/S89 passa (+18,3%); medianas +1,0%/+0,9% | §1 abaixo |
| Promoção de variante / WAV / ganho líquido | **nada autorizado** — ordem confunde nível×posição; sem ciclo completo | §2 |

## 1. Medição (PIDs 21236, 25577, 28204; `batch` B1/B2/B3)

Por forma e bloco completo, `100 × (BASIC − EXTENDED) / BASIC` sobre **`run_ms`**:

| Bloco | S89 BASIC | S89 EXT | Δ S89 | S130 EXT | S130 BASIC | Δ S130 |
|---|---|---|---|---|---|---|
| B1 | 1177 | 962 | **+18,3%** | 1518 | 1532 | +0,9% |
| B2 | 1035 | 1047 | −1,2% | 1546 | 1543 | −0,2% |
| B3 | 986 | 976 | +1,0% | 1515 | 1618 | +6,4% |

- S89: mediana **+1,0%**, mín–máx −1,2%…+18,3%. Abertura 2774/2677 (B1), 2521/2599 (B2), 2500/2612 (B3); pós-run `mater` 19/17, 18/18, 26/17, `fechar` 0.
- S130: mediana **+0,9%**, mín–máx −0,2%…+6,4%. Abertura 2574/2583 (B1), 2575/2571 (B2), 2566/2590 (B3); pós-run `mater` 24/26, 27/25, 24/27, `fechar` 0.
- R57 não entra: relógio composto antigo. Comparação com o limiar de 8% é descritiva, sem juntar formas para esconder regressão (B2 negativa nas duas formas).

## 2. Custódia e limitações

- Preservados: R58 e cadeia anterior intactos. Esta rodada acrescenta `relatorios/E7-R59-RELATORIO.md` + `evidencias/E7-R59/` (portão, diagnóstico, 3 planos/recibos/start/progresso/env, 3 preflights, `sha256sum`, 3 logcats host, JSON, validação, manifesto).
- Teto respeitado: 3 processos, 12 forwards; um PID por bloco, novo plano/`batch_id`/nonce e reserva persistente antes de cada launch; sem relançamento, substituição, aquecimento ou forward extra; saídas de cada bloco arquivadas antes do seguinte.
- Limitações: 3 réplicas não estimam dispersão com precisão; ordem fixa confunde nível com posição dentro de cada forma e não mede ciclo completo; números valem para este aparelho/sessões/temperatura, não para produto; host x86 ≠ ARM64 continua valendo para o resto da cadeia.
- **Nada aqui promove variante**: nem três blocos autorizam promoção, extrapolação para WAV ou alegação de ganho líquido. Sem nova ordem, nada mais autoriza aparelho ou APK.
- Hash instalado ao encerrar: `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4` (controle restaurado e conferido nos dois lados).

## 3. Evidências

[Portão](../evidencias/E7-R59/E7-R59-PORTAO.json) ·
[Diagnóstico](../evidencias/E7-R59/E7-R59-DIAGNOSTICO.md) ·
[Planos B1/B2/B3](../evidencias/E7-R59/E7-R59-B1-plan.json) ·
[Recibos B1](../evidencias/E7-R59/E7-R59-B1-receipts.jsonl) ·
[Recibos B2](../evidencias/E7-R59/E7-R59-B2-receipts.jsonl) ·
[Recibos B3](../evidencias/E7-R59/E7-R59-B3-receipts.jsonl) ·
[sha256sum base.apk](../evidencias/E7-R59/E7-R59-sha256sum-base-apk.txt) ·
[Relatório JSON](../evidencias/E7-R59/E7-R59-report.json) ·
[Validação](../evidencias/E7-R59/E7-R59-report-validation.txt) ·
[Manifesto](../evidencias/E7-R59/E7-R59-SHA256.txt)

## 4. Próximo passo

Devolvido para parecer. **Compilado ≠ testado com dublês ≠ medido — aqui, medido 3× por forma no relógio isolado, sem decisão de produto.**
