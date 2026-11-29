# Granite Lab — E7 R74: piloto de campo P1+acc0 × P1+acc4 (editor W8 completo) no OnePlus 15

**26/11/2026 · F10 · tentativa `E7-R74-20261126` · status: concluída para revisão.**
Ordem: [PROMPT-GRANITE-E7-R74-20261126.md](../prompts/PROMPT-GRANITE-E7-R74-20261126.md) ·
Base: [parecer R73](../pareceres/PARECER-E7-R73-20261126.md) · [plano E7 §4.1](../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L56-L67).
Plano selado: [E7-R74-plano.json](../evidencias/E7-R74/E7-R74-plano.json) (`66579efc…`).
APK único proibido recompilar: `E7-R68-candidato.apk` (`f6f3d4b8…`, 11.215.119 B).
Grafo: `editor-int8b-blk128-acc4.onnx` (`68669a57…`, 2.227.877 B); `.data` pinado (`9e7102e3…`, 1.657.409.536 B).
Aparelho exclusivo OnePlus 15 CPH2747 (`100.108.27.64:5555`); PJA110 do Whisper nunca tocado.
Todos os `.md`/`.json`/`.csv` em UTF-8. Brutos: `D:/Projetos/granite-lab/build/E7-R74-resultados-20261126/`.

## 1. Decisão

| Critério | Exigido | Obtido | Veredito |
|---|---|---|---|
| Invariantes P1 nos 8 runs | `tail=true`, `ordem=a6,0,1,2,3,4,5,e6`, `editor_opens=1`, `chunk=7`, `mono=true`, `todos_ok=true`, zero enc×llm | confirmados nos 8 (4 células × frio/quente) | **passa** |
| Texto P1+acc0 (4 runs) | SHA exato `e268a466…` | `e268a466c78d3466346ec81290aeff59330973765db53b782c788ac05fb6643b` nos 4, 538 chars | **passa** |
| Queda `llm.run` quente | ≥20% mediana 2 pares, mesma direção | p1 −50,6%, p2 −48,9% (mediana −49,7%); frio −55,4%/−50,7% mesma direção | **passa** |
| `VmHWM` triagem | ≤2.935.808 KiB todo o ciclo | máx 2.750.340 KiB (folga ~180 MiB) | **passa** |
| Portão memória | abortar se faltar VmHWM ou >3.145.728 | 4/4 com prova, sem aborto | **passa** |
| `llm.open` vs ganho | open não anula ganho `llm.run` | open acc4 maior (quente +2.022 p1 / +921 p2 ms) mas total quente −5.126/−5.109 ms | **passa** |
| Determinismo acc4 | reportar | mesmo SHA `47c4ebdb…` nos 4 runs acc4 | **observado** |
| Texto acc4 vs acc0 | diff literal, sem paridade | 6/7 trechos idênticos; diverge só trecho 0 (vírgula) | **observado** |
| Vencedores/CTC | inspecionar | encoder CTC 7/7 idêntico; final CTC diverge só trecho 0 | **observado** |

**Classificação: GO TÉCNICO do piloto P2 no editor completo.**
Queda mediana de `llm.run` de ~49,7% no quente, total quente ~−5,1 s nos dois pares, `VmHWM` com folga, diff textual mínimo (1 vírgula).
Promoção, uso em campo e qualidade são **decisão do Gustavo** — este relatório não declara qualidade aprovada.
Qualidade exige F01 (202 pares, IC95 ≤ +0,5 pp). E8/E9 seguem fora; nenhuma variante promovida sem parecer.

## 2. Tabela completa (4 células × frio/quente)

| Bloco | Par | Acc | Frio total (ms) | Quente total (ms) | Frio `llm.open` (ms) | Frio `llm.run` (ms) | Quente `llm.open` (ms) | Quente `llm.run` (ms) | Frio `first_text` (ms) | Quente `first_text` (ms) | `editor_opens` f/q | VmHWM (KiB) | PSS (KiB) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| r74-p1-acc0 | p1 | acc0 | 29.010,6 | 33.207,6 | 3.600 | 13.448 | 5.383 | 14.125 | 11.185 | 14.162 | 1 / 1 | 2.438.976 | 2.029.610 |
| r74-p1-acc4 | p1 | acc4 | 20.978,3 | 28.081,7 | 3.975 | 6.001 | 7.405 | 6.977 | 9.330 | 15.491 | 1 / 1 | 2.750.340 | 2.225.636 |
| r74-p2-acc4 | p2 | acc4 | 27.081,9 | 27.993,6 | 6.797 | 6.885 | 6.905 | 7.025 | 14.446 | 15.443 | 1 / 1 | 2.625.920 | 2.230.608 |
| r74-p2-acc0-2 | p2 | acc0 | 29.575,1 | 33.102,9 | 3.628 | 13.954 | 5.984 | 13.752 | 10.713 | 14.817 | 1 / 1 | 2.393.084 | 2.035.601 |

Deltas acc4−acc0 (negativo = acc4 mais rápido):
frio `llm.run` −7.447 (p1) / −7.069 (p2); quente `llm.run` −7.148 (p1) / −6.727 (p2).
frio total −8.032 (p1) / −2.493 (p2); quente total −5.126 (p1) / −5.109 (p2) → mediana quente −5.118 ms.
`first_text` quente acc4 +1.329 (p1) / +626 (p2) ms vs acc0 (trade-off para o Gustavo); frio −1.855 (p1) / +3.733 (p2).
Tempos: [E7-R74-TEMPOS.csv](../evidencias/E7-R74/E7-R74-TEMPOS.csv).

## 3. Ambiente e condução

| Bloco | `temp_antes` (°C) | `temp_depois` (°C) | Δ intra-par | AC | Foco (amostras/durante) |
|---|---|---|---|---|---|
| r74-p1-acc0 | 33,5 | 34,5 | — | T/T | Lab 14/14 |
| r74-p1-acc4 | 34,5 | 35,4 | 1,0 ✓ | T/T | Lab 11/11 |
| r74-p2-acc4 | 35,6 | 36,3 | — | T/T | Lab 11/11 |
| r74-p2-acc0 (bloqueio) | 36,5 | — | — | T | bloqueado_termico, sem medição |
| r74-p2-acc0-2 (recuperação) | 32,8 | 33,1 | 0,3 ✓ | T/T | Lab 13/14 + 1 Melody dialog no fim |

`r74-p2-acc0` bloqueado por térmica na 1ª passada (36,5 °C, `bloqueado_termico`, sem medição);
cooldown com tela apagada ~10 min → 32,8 °C; reinstalado o candidato (`f6f3d4b8…` reconferido),
`trocar_onnx acc0` reconferido (`6bbefb7b…`), disparado com nonce novo (célula `r74-p2-acc0-2`) e controle restaurado em seguida.
Pré-despacho com Launcher em primeiro plano (aparelho do usuário);
jobs executados com Lab em foco (`force-stop` + `start -W`); ambiente_depois da recuperação com Melody DiscoveryDialog (sistema, após o `force-stop` final).
Bateria 95→100%, `thermal_status` 0, `loadavg` 8–10, `MemAvailable` 4,6–6,1 GB.
Whisper PJA110 preservado (serial pinado em todos os comandos).

## 4. Custódia dupla (`.apk` + `.onnx` + `.data`)

- Antes: controle `e6r23/12` instalado — `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4` (11.195.563 B), backup puxado para `build/E7-R74-resultados-20261126/host/backup/`.
- `.onnx`/`.data` no aparelho antes de qualquer troca: `granite-4.1-nar-llm-int8b-blk128.onnx` 2.221.414 B `6bbefb7b…`, `.data` 1.657.409.536 B `9e7102e3…`; backup do `.onnx` original puxado para `host/backup/`.
- Durante: candidato `E7-R68-candidato.apk` — `f6f3d4b880df782dd6461860b83ace066a145ca8c50aa31eaebc0cda4afdc251` (11.215.119 B), SHA reconferido no aparelho após cada `install`.
- Trocas: `am force-stop` + `push` somente do `.onnx` + `sha256sum`+`stat` no destino; acc4 `68669a57…` 2.227.877 B antes de cada célula acc4; acc0 `6bbefb7b…` antes de cada célula acc0 e ao final; `.data` nunca tocado (bytes + SHA reconferidos; `stat` a cada troca, SHA integral no início e no fim).
- Depois: `.onnx` original restaurado e `sha256sum` reconferido (`6bbefb7b…`) + `.data` `9e7102e3…`; controle `e6r23/12` reinstalado e reconferido **duas vezes** (pós-focal e pós-recuperação): `f4bc3435…`. Sem recompilação. Trava cooperativa removida ao fim.
- Nenhum bloqueio `packageComplete`: app abriu o `.onnx` acc4 sem validação de tamanho impeditiva.

## 5. Texto e vencedores (inspeção literal)

Texto raw/normalizado acc0 `e268a466…`, 538 chars, 7 trechos / 640.000 amostras / 0 lacunas nos 4 runs acc0.
Texto acc4 `47c4ebdbd7137d28587ce7785e436bb940f1ebe64d58091dbde609f6a5ca53a4`, 537 chars, determinístico nos 4 runs acc4 (cold/warm × p1/p2 mesmo SHA).
Diff palavra-a-palavra e caractere-a-caractere: `delete acc0[65:66]=','`, ratio 0,9991, nos 4 confrontos par×run.
Trechos idênticos: 6/7; divergente: 1/7 — listar literal:

- Trecho 0 diverge: acc0 `o esquiador polonês com deficiência visual, maciej creel e a guia, ana.` vs acc4 `o esquiador polonês com deficiência visual, maciej creel e a guia ana.`
- Trechos 1–6 idênticos (ver [E7-R74-TEXTO-DIFF.md](../evidencias/E7-R74/E7-R74-TEXTO-DIFF.md) para literais completos).

Encoder CTC idêntico 7/7 (prova de que o encoder não foi tocado); final CTC diverge só no trecho 0 (`17bcd27e…` vs `a4c211dc…`), demais finais idênticos.
**Nunca declarar qualidade aprovada pelo recorte de 40 s:** aprovação de qualidade exige F01 (202 pares, IC95 ≤ +0,5 pp).

## 6. Artefatos

[plano](../evidencias/E7-R74/E7-R74-plano.json) (`66579efc…`) · [tempos](../evidencias/E7-R74/E7-R74-TEMPOS.csv) · [diff texto](../evidencias/E7-R74/E7-R74-TEXTO-DIFF.md) · [report.json](../evidencias/E7-R74/E7-R74-report.json) (schema v3 + validação positivo/negativo) · [brutos](../evidencias/E7-R74/brutos/) (recibos/logs/progress/env, planos+nonces, scripts, execuções) · [manifesto](../evidencias/E7-R74/E7-R74-SHA256.txt) com o report na 1ª linha.
Brutos e APK: `D:/Projetos/granite-lab/build/E7-R74-resultados-20261126/`.
