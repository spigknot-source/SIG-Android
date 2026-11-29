# E7 R94 — portão B (P4) executado no OnePlus 15 com o candidato R92: 2/2 células, mesmo PID, sobreposição nativa real e paridade bit a bit contra a R88

**28/11/2026 · F10 · tentativa `E7-R94-20261128` · status `concluida_para_revisao`.** Um único disparo, **2/2 células no mesmo PID 15370**, `status=ok`, **57/57 critérios do portão B**, texto e CTC **idênticos** à R88 nas duas células. Controle `e6r23/12` + `acc0` **restituídos e provados por SHA** ao final. **Compilado ≠ testado com dublês ≠ medido no Android.** Este relatório mede; **não promove P4**, não abre F01, E8/E9 e não muda a base do Lab.

## A. Ordem, autorização e custódia da janela

- Ordem: `docs/especialista/granite/prompts/PROMPT-GRANITE-E7-R94-20261128.md`; pareceres lidos: [R93](<../../pareceres/PARECER-E7-R93-20261128.md>), [R92](<../../pareceres/PARECER-E7-R92-20261128.md>), [R88](<../../pareceres/PARECER-E7-R88-20261128.md>).
- **Autorização nova escrita, obtida antes de qualquer ADB:** resposta literal de Gustavo à pergunta explícita — **"Autorizo os 4 itens - janela agora -> 20:15"** — cobrindo (1) instalar R92, (2) aplicar `acc4` + 2 WAVs + plano `e7r94-b01`, (3) executar o portão B (2 células `runs=1`, mesmo PID, sem retry) e (4) restituir controle + `acc0` pelos SHAs exatos, mesmo em aborto. Evidência: [autorizacao-janela-E7-R94.txt](autorizacao-janela-E7-R94.txt).
- **Trava própria** criada por `CreateNew` às 19:32:57 (`aparelho-100_108_27_64_5555.lock`, token `840a353b…b065`, expira 20:15), **nenhuma trava alheia tomada**, liberada após a selagem. Todo `adb` usou `-s 100.108.27.64:5555`; o Whisper `100.114.88.45:5555` foi apenas enumerado em `adb devices` e **nunca tocado**.
- Limites respeitados: **sem recompilar**, sem F01, sem promoção de P4, sem terceiro WAV, sem retry, sem mexer em `.data`, sem apagar recibos de outras rodadas, sem tocar no SIG de produção.

## B. Insumos locais: 7/7 pins conferidos por tamanho **e** SHA-256

| Papel | Bytes | SHA-256 | Veredito |
|---|---:|---|---|
| APK candidato R92 | 11.296.987 | `ce0063d6…0e5ee2` | **OK** |
| Grafo `acc4` | 2.227.877 | `68669a57…085c68` | **OK** |
| WAV `de_de_1512` | 896.684 | `b62e125c…82b8de4` | **OK** |
| WAV `de_de_1520` | 875.564 | `6cfefe38…951de64` | **OK** |
| `.data` (intocado) | 1.657.409.536 | `9e7102e3…7090ce2` | **OK** |
| APK controle `e6r23/12` | 11.195.563 | `f4bc3435…391f4` | **OK** |
| Grafo `acc0` | 2.221.414 | `6bbefb7b…9ec60` | **OK** |

Bruto: [conferencia-local-R94-pins.txt](conferencia-local-R94-pins.txt) (`DIVERGENTES=0`).

**Plano fresco `e7r94-b01`:** derivado de `e7r92-b01-portao-B.json` trocando **apenas** `batch_id`, `nonce` (`E7-R94-20261128-e7r94-b01`), os dois `id` e os dois caminhos `wav` (`e7r94/in/…`) — provado por comparação canônica contra a origem. **3.966 B**, `937fa722…a51f60`. Validação sem duplicatas: `portao_b_explicito=true` estrito, **sem** `portao_a_explicito`, rotas efetivas idênticas, 2 itens `type=job` com `runs=1` inteiro, `pipeline_t400=true`, `pipeline_projector_intra_op=1`, `exigir_purga_release=true` → RC 0, `RESULTADO=APROVADO`. Evidências: [plano](e7r94-b01-portao-B.json) · [validação](e7r94-validacao-plano.txt) · [validador](validar-plano-R94.py).

## C. Pré-voo e custódia inicial (somente leitura)

`CPH2747`, `get-state=device`, `pidof` vazio (RC 1 esperado), `pm path` resolvido. Estado remoto inicial: controle **`11195563 f4bc3435…391f4`** + `acc0` **`2221414 6bbefb7b…9ec60`** + `.data` **1.657.409.536 B**; nenhum `.staging*`; recibos antigos (e7r88/e7r91/e7r93…) presentes. Bateria `AC powered: true`, `27,0 °C`, nível 100. Bruto: [preflight-R94.txt](preflight-R94.txt).

## D. Gate de escrita: AC + térmica + launcher + `pidof` (espera passiva, sem tocar carga/tela/`stayon`/processos)

- 19:33:33 — AC true, 27,0 °C, `pidof` vazio, topo **Nubank** (aparelho em uso) → **gate fechado**.
- 19:38:34 — AC true, 26,4 °C, `pidof` vazio, topo **`com.android.launcher/.Launcher`** (home real; **mesmo string que a R93 aceitou** em `gate08b-top.txt`; `br.gov.sp.pcsp.launcher/*` é o app SIG e seria bloqueio) → **gate aberto**.
- Todas as escritas de G01–G11 com `AC powered: true` e **26,3–27,2 °C** lidos **imediatamente antes de cada uma**; o disparo com **26,5 °C**. Bruto: [gates-E7-R94.txt](gates-E7-R94.txt), [wait-R94.txt](wait-R94.txt).

## E. Instalação e insumos (com prova remota em cada passo)

`install -r` do R92 ("Success") → novo `pm path` + **11.296.987 B `ce0063d6…0e5ee2`**. `acc4` por **staging no mesmo FS** (`.staging-acc4-E7-R94.tmp`, SHA `68669a57…085c68`) + **`mv` atômico** + **`chmod 644` unitário** → destino **2.227.877 B `68669a57…085c68`**. WAVs **`b62e125c…`** / **`6cfefe38…`** e plano **3.966 B `937fa722…`** com SHA remoto igual ao local. `.staging` ausente após o `mv`; `.data` intocado. Brutos: [install-R92.txt](install-R92.txt) · [pos-apk-sha-R92.txt](pos-apk-sha-R92.txt) · [staged-acc4-sha.txt](staged-acc4-sha.txt) · [mv-acc4-dest.txt](mv-acc4-dest.txt) · [device-wav1-sha.txt](device-wav1-sha.txt) · [device-wav2-sha.txt](device-wav2-sha.txt) · [device-plan-sha.txt](device-plan-sha.txt).

## F. Salvaguarda pré-disparo (a condição que invalidou a R93) e disparo único

[pre-trigger-identity.txt](pre-trigger-identity.txt), 19:40:23, **imediatamente antes** do `am start`, com gate recém-aprovado:

```
PM_PATH=/data/app/~~vWn-N4ac3S1VA1UPa6Uc7A==/…/base.apk
11296987  ce0063d6fef19d35ccd8e3e4c719239babaaedf572e09d1062dc0a23180e5ee2   (= pin)
GRAFO_BYTES=2227877   68669a578d4c8f35c37f2c7638beb432eb94a11094f76a6f5b7594de40085c68 (= pin)
DATA_BYTES=1657409536
```

Arquivamento dos stale (`start` R93 119 B, `progress` 96 B, `receipts` 90.062 B) e remoção **apenas** do heartbeat `progress`; `am force-stop` → `pidof` vazio; **um único** `am start -S` RC 0 → **PID 15370**, `start.json` nonce `E7-R94-20261128-e7r94-b01`, batch `e7r94-b01`. Sem retry e sem terceira célula.

## G. Portão B — 57/57 critérios (2/2 células, mesmo PID 15370)

| Critério da ordem | Célula 01 (`de_de_1512`) | Célula 02 (`de_de_1520`) |
|---|---|---|
| `status=ok`, `reason` vazio, sem aborto | **ok** | **ok** |
| `progress=done 2/2` no mesmo PID | **done 2/2 · PID 15370** | **done 2/2 · PID 15370** |
| `portao_b_explicito=true` | true | true |
| `identidade_ok=true` / `herdado=false` | true / false | true / false |
| `token == release_token == release_heap.token` | igual | igual |
| `release_heap.applied=true` | true | true |
| `VmRSS` / `Pss_Anon` pré→pós (KiB) | 2.431.332 → 314.056 / 2.281.419 → 164.155 | 2.427.708 → 345.964 / 2.299.373 → 217.349 |
| `VmHWM` cumulativo ≤ 2.935.808 (teto duro 3.145.728) | **2.733.344** | **2.733.344** |
| `p4_gate.ok` / `cold_ok` | true / true | true / true |
| `p4_passagem_motivo` começa em `passa:` (**não** `noop_legitimo`) | `passa:1ms` | `passa:1ms` |
| `pipeline_t400` / `pipeline_projector_intra_op` | true / 1 | true / 1 |
| `pipeline_overlap_count` / `enc` / `proj` / `llm` intervals | 4 / 4 / 4 / 5 | 3 / 3 / 3 / 5 |
| `pipeline_cauda` / trechos não-cauda | **-1** / **5** | **4** / **4** |
| texto `text.sha256` = R88 | `e063789c…d9d5` **idêntico** | `931e34c5…1782` **idêntico** |
| `ctc_ids` = R88 (10 entradas: chunk/scope/count/sha) | **idêntico** | **idêntico** |
| bateria pós ≤ 36,0 °C e `AC powered: true` | 26,8 °C / true | 26,8 °C / true |

**Sobreposição nativa real comprovada nas duas células** (`enc`/`proj` > 0, `p4_gate` `passa:`); **paridade bit a bit** com a R88 nas duas células, sem nenhuma divergência de texto ou CTC. Medição observada (uma passagem fria por clipe, **sem warm**, sem repetição): célula 01 `job_total` **12.602 ms** (`total` 11.816 ms, primeiro texto 7.121 ms) para 28,0 s de áudio; célula 02 **13.267 ms** (`total` 12.731 ms, primeiro texto 8.494 ms) para 27,4 s. Esses números são **medição única desta rodada**, não ganho agregado nem autorização de promoção.

Brutos: [recibos do lote](e6r1-bench-receipts-e7r94.jsonl) · [análise](analise-R94.txt) · [análise JSON](analise-R94.json) · [progress terminal](exec-progress-final.txt) · [env](e6r1-bench-env.json) · [log](e6r1-bench-log.txt) · [logcat](logcat-host.txt).

## H. Restituição obrigatória (mesmo com B aprovado) e estado final

`install -r` do controle → novo `pm path` + **11.195.563 B `f4bc3435…391f4`**; `acc0` por staging (`6bbefb7b…9ec60`) + `mv` atômico + `chmod 644` → **2.221.414 B `6bbefb7b…9ec60`**, `-rw-r--r--`. Estado final verificado: `.staging*` ausente, `.data` **1.657.409.536 B** intacto, `e6r1-bench-receipts.jsonl` preservado (nada apagado), bateria **`AC powered: true` 27,2 °C**, topo `com.android.launcher/.Launcher`. Trava própria liberada. Brutos: [restore-apk-install.txt](restore-apk-install.txt) · [pos-apk-sha.txt](pos-apk-sha.txt) · [restore-grafo-staged.txt](restore-grafo-staged.txt) · [restore-grafo-mv.txt](restore-grafo-mv.txt) · [pos-models-check.txt](pos-models-check.txt) · [pos-battery.txt](pos-battery.txt).

## I. Desvios declarados (nenhum altera o resultado medido)

1. **Falso aborto no G05:** o checador do próprio script sinalizou "DIVERGENTE" por uma regex de tamanho mal montada e saiu com RC 4 **depois** do `push` do WAV 1. **Nenhum segundo push foi feito**; a prova foi refeita por leitura (`896.684 B`, `b62e125c…`) e confere com o pin.
2. **Primeira prova de identidade pré-disparo falhou por quoting do PowerShell** (`PM_PATH` vazio) → **abortou sem disparar**, como a ordem exige; bruto preservado em [pre-trigger-identity-tentativa1-falha-quoting.txt](pre-trigger-identity-tentativa1-falha-quoting.txt). A prova válida é a de 19:40:23.
3. **Primeiro passe da análise** rodou antes do pull do heartbeat `progress` e marcou 2 falsas falhas (`progress`); após o pull, **57/57**. As duas execuções estão registradas em `comandos-RCs-E7-R94.txt` (itens 36–37).
4. `pipeline_resumo.release_heap_applied` saiu `null` nas duas células (é o valor no instante do resumo, antes do release da própria célula); a prova autoritativa de purga é `release_heap.applied=true` + `release_gate {exigida:true, ok:true, vmhwm_kb:2733344}`, ambas verdes.
5. `thermal_before_c`/`thermal_after_c` dos recibos trazem **valor bruto de zona térmica** (`95`), não °C — a temperatura autoritativa é a da bateria (26,8 °C no pós-execução), como já ocorria na R91.

## J. Limites, o que este resultado autoriza e o que não autoriza

- **Autoriza afirmar:** o candidato R92, com `P1+acc4` e P4 ligado (`pipeline_t400=true`, `pipeline_projector_intra_op=1`), executou o portão B em **2/2 células no mesmo PID**, com **sobreposição nativa real** (`passa:`, `enc`/`proj`/`llm` > 0), **purga de release aplicada e VmHWM cumulativo dentro da triagem**, e **paridade bit a bit de texto e CTC** com a R88 nos dois clipes.
- **Não autoriza:** promoção de P4, ganho de velocidade agregado, F01, E8/E9, release de APK, nem extensão a outros clipes. Amostra: **um disparo, duas passagens frias, 2 clipes de 28,0 s e 27,4 s**. Sem warm, sem repetição, sem terceiro WAV.
- Estado do Lab: **`P1+acc4` segue a base**; aparelho em **controle + `acc0`**; P7 arquivada; portão A segue homologado (R88). O parecer decide sobre a homologação do portão B.

## K. Artefatos

- Brutos: `D:/Projetos/granite-lab/build/E7-R94-resultados-20261128/` (inclui `host/` com derivador, validador do plano, analisador, validador do relatório e selador do manifesto).
- Evidências: `docs/especialista/granite/evidencias/E7-R94/` — autorização, trava, conferência dos 7 pins, plano + validação, pré-voo, gates, instalação/insumos, `pre-trigger-identity.txt`, execução/recibos/análise/paridade, baterias, restituição, `comandos-RCs-E7-R94.txt`, [E7-R94-report.json](E7-R94-report.json) (schema v3) e [E7-R94-SHA256.txt](E7-R94-SHA256.txt) (formato estrito, `report.json` na 1ª linha, inclui este relatório).
