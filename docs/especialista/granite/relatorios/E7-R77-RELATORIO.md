# E7 R77 — bateria de qualidade `dev` 82 clipes (`P1+acc0` × `P1+acc4`), 1 WAV por PID fresco

**F10 · tentativa `E7-R77-20261127` · 164/164 PIDs frescos · `concluida_para_revisao` (triagem dev PASSOU, sem promoção).**
Plano selado `9262c1b97b57268511ab772e4ce21a929b43f9923c7b8aa8f0b88018028ddf51` antes do 1º disparo.
Base: [parecer R76](<../pareceres/PARECER-E7-R76-20261127.md>) e [plano E7 §3 e §4.1](<../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L49-L63>).
Ordem: [PROMPT-GRANITE-E7-R77-20261127](<../prompts/PROMPT-GRANITE-E7-R77-20261127.md>).

## 1. Decisão

Triagem dev **PASSOU** nos dois portões, mas **NÃO aprova qualidade**: `82/82` pares válidos, `VmHWM ≤ 2.935.808` em todos, WER IC95 superior `+0,39pp` e CER `+0,30pp` (corte `≤+0,5pp`), sem regressão sistemática em números/negações/nomes. **Aprovação final exige F01 confirmação (202 pares)** — nunca declarar aprovado por este split. Não abrir E8/E9, não promover variante, não tocar F01/Whisper/SIG de produção.

## 2. Pinos e custódia

- Aparelho OnePlus 15 CPH2747 (`100.108.27.64:5555`), trava `build/.travas-e7/aparelho-100_108_27_64_5555.lock`, AC com 2 quedas físicas (restaurado e retomado), bateria 91–100%, tela apagada nos cooldowns.
- APK: controle `e6r23/12` `f4bc3435…` 11.195.563 B (backup + pull); candidato `E7-R68` `f6f3d4b8…` 11.215.119 B instalado e reconferido no aparelho; ao fim (e nos 2 abortos) controle restaurado `sha_ok`.
- `.onnx`: original `6bbefb7b…` 2.221.414 B e `.data` `9e7102e3…` 1.657.409.536 B conferidos; `acc4` `68669a57…` 2.227.877 B com 10 trocas (`force-stop` + push só `.onnx` + `sha256sum` + `stat`); `.data` nunca tocado.
- Corpus: 82 clipes `desenvolvimento_calibracao` 1.139,54 s, staging `e7r76/in` 82/82 SHA reconferidos.

## 3. Matriz executada (5 lotes AB/BA, 1 WAV/PID)

L1 `acc0→acc4` (17+17), L2 `acc4→acc0` (17+17), L3 `acc0→acc4` (16+16), L4 `acc4→acc0` (16+16), L5 `acc0→acc4` (16+16). Cada clipe: PID fresco (`force-stop`), `runs=1`, rota P1 da R74 (`tail_first_acoustic`, `BASIC/6T`, `PRESERVE`), recibo persistido em `runs/<lote>/<braço>/<clip_id>/` para retomada limpa. 89 skips na retomada final, 0 repetições.

## 4. Portões por clipe

- `VmHWM` efetivo do recibo: min 2.274.120, **max 2.896.880 KiB**; 164/164 na triagem, 0 acima do teto 3.145.728. Contorno validado (R76 estourou 3.252.144 na `cel 02` pelo `release()` sem `M_PURGE`).
- Bateria `dumpsys`: `>36,0 °C` pausa com tela apagada até `≤34,0 °C` (7+ cooldowns, ex. 38,4→33,7); 2 `bloqueado_ac` por queda do carregador, ambos restaurados e retomados.

## 5. Qualidade F01 `norm-v1` (82 pares)

- `score-set`: control WER 0,29342 (642/2188) CER 0,24007 (2678/11155); candidate WER 0,29296 (641/2188) CER 0,24007 (2678/11155). Por idioma (WER ctrl→cand): `de_de` 0,28729→0,29006; `en_us` 0,29854→0,30097; `es_419` 0,28598→0,28220; `fr_fr` 0,26781→0,26044; `pt_br` 0,32359→0,32777. S/D/I e CER por idioma em `E7-R77-score-*.json`.
- `bootstrap --reps 10000 --seed 20261107`: WER delta −0,00046 IC95 [−0,00469,+0,00392] (sup +0,39pp); CER delta 0,0 [−0,00316,+0,00297] (sup +0,30pp). Critério `IC95 superior ≤+0,5pp`: **passou** nos dois.
- Divergências (`E7-R77-DIVERGENCIAS.md`): 48 idênticos, 34 divergentes (14 só pontuação/espaço, 13 NUMERO, 4 NEGACAO, 3 ambos). Números preservados (1400/2010/8%, 36/116, 13th/24th); negações preservadas; `acc4` recupera `24th`/`24o` contra `-fourth`/`o lugar` do `acc0`. Sem regressão sistemática.

## 6. Desempenho (82 clipes por braço)

`job_total_ms` soma/mediana: `acc0` 1.284.546,9/15.547,4; `acc4` 1.205.496,5/14.636,4 (−79 s no total). `llm.open` soma/mediana: `acc0` 421.075/5.610 vs `acc4` 523.336/6.544 (abertura mais lenta). `llm.run` soma/mediana: `acc0` 385.114/4.070 vs `acc4` 194.518/2.148 (~47% mais rápido no run). `VmHWM` max: `acc0` 2.687.384, `acc4` 2.896.880.

## 7. Entregas e selo

Evidências `evidencias/E7-R77/`: plano, `DEV82-RESULTADOS.csv`, `DIVERGENCIAS.md`, `dev82_*.json`, scores e bootstraps F01, `report.json`, validação `Draft202012Validator`+`FormatChecker` (positivo 0 erros, negativo rejeitado), manifesto `E7-R77-SHA256.txt` com `report.json` na 1ª linha. Brutos `build/E7-R77-resultados-20261127/` (`runs/<lote>/<braço>/<clip_id>/`, `host/execucao-e7r77.json`, planos por PID). Trava a remover após o selo.

## 8. Próximo

F01 confirmação 202 pares congelados vs H1 original (mesmo bootstrap/corte, sem aumento de críticos por ocorrência e tipo). Sem E8/E9, sem promoção por este split.
