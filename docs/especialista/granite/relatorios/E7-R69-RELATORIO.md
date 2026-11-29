# E7 R69 — piloto de campo A×P1 (cauda T200 primeiro) no OnePlus 15

**26/11/2026 · F10 · tentativa `E7-R69-20261126` · status: concluída para revisão.**
Ordem: [PROMPT-GRANITE-E7-R69-20261126.md](../prompts/PROMPT-GRANITE-E7-R69-20261126.md) ·
Base: [parecer R68](../pareceres/PARECER-E7-R68-20261126.md) · [plano E7 §4](../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L52-L76).
Plano selado: [E7-R69-plano.json](../evidencias/E7-R69/E7-R69-plano.json) (`af9679…`).

## 1. Decisão

| Critério | Exigido | Obtido | Veredito |
|---|---|---|---|
| Paridade de texto (8 runs) | `e268a466…` exato | `e268a466c78d3466346ec81290aeff59330973765db53b782c788ac05fb6643b` nos 8 | **passa** |
| Paridade CTC por trecho (0..6) A×P1 | exata, frio+quente, 2 pares | idêntica nos 4 confrontos (ditado por chave `trecho:escopo`) | **passa** |
| Geometria dos trechos | assinatura `2219bbb8…` | 7 trechos byte-idênticos nos 8 runs (ver §5); função geradora R43 não arquivada | **passa por igualdade direta** |
| Invariantes P1 | `tail=true`, `ordem=a6,0,1,2,3,4,5,e6`, `editor_opens=1`, `todos_ok`, 7 trechos, `mono`, zero enc×llm | todos confirmados nos 4 runs P1 | **passa** |
| Invariantes A | `tail=false`, `editor_opens=2` | confirmados nos 4 runs A | **passa** |
| Ganho quente (mediana dos pares) | ≥4,5 s, mesma direção | **+6,29 s** (+5,21 s p1; +7,38 s p2) | **passa** |
| Ciclo completo (frio+quente) | não pior | P1 melhor nos 2 pares (−14,6 s p1; −18,1 s p2) | **passa** |
| VmHWM (triagem) | ≤2.935.808 KiB todo o ciclo | máx **2.507.528 KiB** (folga ~425 MiB) | **passa** |
| Portão de memória | abortar se faltar VmHWM ou >3.145.728 | 4/4 com prova, sem aborto | **passa** |
| Trade-off `first_text` | reportar, sem juízo próprio | quente +3,24 s (p1) / +2,40 s (p2); frio −0,28 s / +0,82 s | **para o Gustavo** |

**Classificação: GO TÉCNICO do P1 atingido no piloto** (mediana quente +6,3 s, paridade exata, VmHWM com folga).
Promoção, uso em campo e o trade-off de primeiro texto são **decisão do Gustavo** — este relatório não os declara aceitáveis.
E8/E9 seguem fora; nenhuma variante promovida sem parecer.

## 2. Tabela completa (4 células × frio/quente)

| Bloco | Par | Braço | Frio total (ms) | Quente total (ms) | Frio `first_text` (ms) | Quente `first_text` (ms) | Frio `job→1ºchunk` (ms) | Quente `job→1ºchunk` (ms) | `editor_opens` f/q | VmHWM (KiB) | PSS (KiB) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| r69-p1-a | p1 | A | 38.639,2 | 38.444,9 | 11.208 | 11.178 | 11.824,3 | 50.523,9 | 2 / 2 | 2.488.404 | 1.868.395 |
| r69-p1-p1 | p1 | P1 | 29.226,7 | 33.235,0 | 10.926 | 14.414 | 11.381,8 | 44.186,3 | 1 / 1 | 2.464.504 | 2.060.877 |
| r69-p2-p1 | p2 | P1 | 34.116,5 | 33.905,3 | 14.414 | 15.042 | 14.894,1 | 49.755,4 | 1 / 1 | 2.425.356 | 2.023.262 |
| r69-p2-a | p2 | A | 44.829,1 | 41.282,6 | 13.594 | 12.642 | 14.147,7 | 58.130,9 | 2 / 2 | 2.507.528 | 1.852.610 |

Deltas P1−A (negativo = P1 mais rápido): frio −9.412,5 (p1) / −10.712,7 (p2);
quente **−5.209,9 (p1) / −7.377,3 (p2)** → mediana **−6.293,6 ms**.
Dispersão: quente range 2.167 ms; frio range 1.300 ms (A-p2 ~15% mais lento que A-p1: ruído térmico/frequência, mesma direção).
`job_to_first_nonblank_chunk_ms` do run quente conta do início do job (inclui o run frio): comparar A×P1, não contra totais do run.
Tempos: [E7-R69-TEMPOS.csv](../evidencias/E7-R69/E7-R69-TEMPOS.csv) · paridade: [E7-R69-PARIDADE.csv](../evidencias/E7-R69/E7-R69-PARIDADE.csv).

## 3. Ambiente e condução

| Bloco | `temp_antes` (°C) | `temp_depois` (°C) | Δ intra-par | AC | Foco (depois) |
|---|---|---|---|---|---|
| r69-p1-a | 32,8 | 33,8 | — | T/T | Lab |
| r69-p1-p1 | 33,8 | 35,3 | 1,0 ✓ | T/T | Lab |
| r69-p2-p1 | 35,3 | 36,7 | — | T/T | Lab |
| r69-p2-a (recuperação) | 34,6 | 35,2 | 0,7 ✓ | T/T | Lab |

`r69-p2-a` bloqueado por térmica na 1ª passada (36,7 °C, `bloqueado_termico`, sem medição);
cooldown com tela apagada ~10 min → 34,7 °C; reinstalado o candidato (`f6f3d4b8…` reconferido),
disparado com nonce novo (célula `r69-p2-a-2`) e controle restaurado em seguida.
Pré-despacho da recuperação com Nubank em primeiro plano (aparelho do usuário);
job executado com Lab em foco (`force-stop` + `start -W`).
Bateria 85→99%, `thermal_status` 0, load 6–11, `MemAvailable` 4,6–6,1 GB.
Whisper PJA110 preservado (serial pinado em todos os comandos).

## 4. Custódia do `base.apk`

- Antes: controle `e6r23/12` instalado — `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4` (11.195.563 B), backup puxado para `build/E7-R69-resultados-20261126/host/`.
- Durante: candidato `E7-R68-candidato.apk` — `f6f3d4b880df782dd6461860b83ace066a145ca8c50aa31eaebc0cda4afdc251` (11.215.119 B), SHA reconferido no aparelho após cada `install`.
- Depois: controle `e6r23/12` reinstalado e `sha256sum` reconferido no aparelho **duas vezes**
  (pós-focal e pós-recuperação): `f4bc3435…391f4`. Sem recompilação. Trava cooperativa removida ao fim.

## 5. Paridade (nota honesta sobre a assinatura)

Texto raw/normalizado `e268a466…`, 538 chars, 7 trechos / 640.000 amostras / 0 lacunas nos 8 runs;
`ctc_ids` por trecho (`trecho:escopo` → SHA) idênticos A×P1 nos 4 confrontos;
geometria dos chunks **byte-idêntica** nos 8 (todos os campos menos `at_ms`/`text`).
A função geradora da assinatura `2219bbb8030fffdc` (R43) **não está arquivada**:
N variantes (texto/geometria/ms/invariants) não a reproduziram — a igualdade geométrica acima é a prova direta,
não o re-cálculo do hash opaco. Sem relaxamento: nenhum item de paridade divergiu.

## 6. Artefatos

Plano selado, CSVs, [report.json](../evidencias/E7-R69/E7-R69-report.json) (schema v3 +
`Draft202012Validator` + `FormatChecker`, positivo e negativo `bloqueada_para_campo`),
[brutos](../evidencias/E7-R69/brutos/) (recibos/logs/progress/env, planos+nonces, scripts, execuções) e
[manifesto](../evidencias/E7-R69/E7-R69-SHA256.txt) com o report na 1ª linha.
Brutos e APK: `D:/Projetos/granite-lab/build/E7-R69-resultados-20261126/`.
