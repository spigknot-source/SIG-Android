# E7 R88 — portão A aprovado 2/2 no Android; controle + acc0 restituídos e comprovados

**28/11/2026 · F10 · tentativa `E7-R88-20261128` · UTF-8 estrito.**
Ordem: [PROMPT-GRANITE-E7-R88-20261128](../prompts/PROMPT-GRANITE-E7-R88-20261128.md) ·
Base: [parecer R87](../pareceres/PARECER-E7-R87-20261128.md) + [parecer R85](../pareceres/PARECER-E7-R85-20261128.md) + [Matriz A](../evidencias/E7-R85/E7-R85-MATRIZ-A.md).
Preservados intactos: originais R84/R85/R87, Whisper, SIG de produção, `.data`,
planos/recibos de outras rodadas (só o heartbeat `progress` foi removido por higiene e regenerado).

> **Resultado:** com nova janela exclusiva autorizada por escrito por Gustavo
> (a R87 **não** foi reutilizada), a leitura inicial confirmou custódia de controle
> (`e6r23/12`) + `acc0`. Todos os 11 gates passaram (AC true, 32,2–33,2 °C).
> Instalado o candidato R84 + grafo `acc4` + 2 WAVs + plano `e7r88-a01` (nonce fresco),
> o portão A foi executado **uma única vez**: 2/2 células no mesmo PID 494,
> `release_heap.applied=true` nas duas, VmHWM cumulativo 2790040 KiB (dentro da
> triagem), identidade cruzada válida, bateria 32,5 °C com AC true, zero abortos.
> **PORTÃO A APROVADO.** A restituição obrigatória devolveu controle + `acc0`
> com os dois SHAs comprovados no destino, mesmo com A aprovado. Status
> **`concluida_para_revisao`**. Passar A **não** autoriza B/P4.
> **Compilado ≠ testado com dublês ≠ medido no Android.** Esta rodada mediu A no Android.

## A. Tabela de decisão

| Item | Verificador | Resultado |
|---|---|---|
| Autorização e trava | nova confirmação escrita + lock próprio sem tomar trava alheia | **OK** ("Autorizo a R88 agora" ~09:04:47; lock 09:05:03 −03:00; só serial exato) |
| Fontes locais | bytes + SHA-256 completos dos 7 pins | **CONFEREM** (R84 `d2d8…`, acc4 `6866…`, WAVs `b62e…`/`6cfe…`, `.data` `9e71…`, controle `f4bc…`, acc0 `6bbe…`) |
| Plano | derivado do R85, validação sem duplicatas, P4 off | **OK** (`e7r88-a01`, nonce `E7-R88-20261128-e7r88-a01`, rotas idênticas, `runs=1`) |
| Estado inicial remoto | `pm path` + `stat` + `sha256sum` + `.data` presente | **controle + acc0** (11195563 `f4bc…`, 2221414 `6bbe…`, `.data` 1657409536 B) |
| Gates térmicos/AC | `dumpsys battery` AC true + ≤ 36,0 °C antes de cada escrita e do disparo | **11/11 PASSAM** (322–332; espera passiva nunca necessária) |
| Instalação R84+acc4 | `install -r` + staging mesmo FS + `mv` + `chmod` unitário | **OK** (11284967 `d2d8…`; 2227877 `6866…`; WAVs/planos conferidos no aparelho) |
| Portão A (2 células) | mesmo PID, `status`, `applied`, VmHWM, identidade, bateria | **APROVADO 2/2** (PID 494; applied true; HWM 2790040 triagem OK; identidade ok; 32,5 °C AC) |
| Restituição final | `install -r` controle + staging/`mv` acc0, SHAs re-resolvidos | **RESTAURADO** (controle `f4bc…` + acc0 `6bbe…`; `.data` intacto; trava liberada) |
| Portão B / P4 | passar A não autoriza B | **BLOQUEADO** (sem F01, sem terceiro WAV, sem retry) |

## B. Base, isolamento e pins

- Pins R85 (fonte única, SHAs completos, 7/7 conferidos no PC antes de qualquer ADB):
  R84 `d2d83758…32a7` (11284967 B); acc4 `68669a57…085c68` (2227877 B);
  WAV 1512 `b62e125c…468de4` (896684 B); WAV 1520 `6cfefe38…de64` (875564 B);
  `.data` `9e7102e3…0ce2` (1657409536 B); controle `f4bc3435…391f4` (11195563 B);
  acc0 `6bbefb7b…9ec60` (2221414 B).
- Plano `e7r88-a01` derivado do `e7r85-a01-portao-A.json` trocando só `batch_id`,
  `nonce`, `id`s e `wav` (`e7r88/in/…`); validado (`validar-plano-R88.py` RC 0):
  sem chaves duplicadas, `portao_a_explicito=true` estrito, rotas efetivas idênticas
  sem flag duplicada, 2× `type=job` com `runs=1` inteiro, `pipeline_t400=false`,
  `pipeline_projector_intra_op=null`, `exigir_purga_release=true`.
- Nenhuma recompilação; nenhum Gradle; suítes JVM da R84 valem sem reexecução.
- Somente `-s 100.108.27.64:5555`; Whisper e produção jamais chamados.

## C. Autorização, janela e trava

- Nova confirmação escrita de Gustavo ("Autorizo a R88 agora", ~09:04:47 −03:00)
  obtida **antes de qualquer ADB**, inclusive leitura; cobre expressamente instalar
  R84, aplicar acc4+WAVs+plano, executar A (P4 desligado) e restituir controle+acc0
  pelos SHAs exatos mesmo em aborto.
- Operador `lead(E7-R88)`; janela 28/11/2026 ~09:05–09:30 −03:00; sem dados alheios
  (só o alvo autorizado; recibos de outras rodadas apenas lidos/filtrados por `batch_id`).
- Trava `build/.travas-e7/aparelho-100_108_27_64_5555.lock`: ausente antes (livre),
  adquirida 09:05:03 −03:00, **liberada ao fechar** (somente a própria — §H).

## D. Provas remotas: custódia inicial, pós-instalação e restituição

- Modelo `CPH2747`; `top` = launcher (sem carga concorrente); `pidof` vazio (RC 1).
- Inicial: APK 11195563 + `f4bc…` (controle); grafo 2221414 + `6bbe…` (acc0);
  18 arquivos em `granite_nar_models/`; `.data` 1657409536 B; bateria AC true 331.
- `install -r` R84 → Success; novo `pm path` (hash do caminho muda no reinstall —
  esperado); APK 11284967 + `d2d8…`. acc4 via staging mesmo FS (SHA staged `6866…`)
  + `mv` atômico + `chmod 644` unitário → destino 2227877 + `6866…` (root:root 644,
  legível; SHA comprova conteúdo); staging residual ausente.
- `mkdir e7r88/in` via shell + `0777` (run-as cai no namespace privado e não serve;
  precedente E7-R72). WAVs: 896684 `b62e…` e 875564 `6cfe…` conferidos no aparelho.
  Plano remoto 4098 B `75e9ef…` = local.
- Achado: arquivos stale `e7r82-a01` de 27/11 no aparelho (plano 4144 B root +
  start/progress/receipts do app, progress `done 2/2`). O plano stale foi substituído
  pelo push autorizado; start/progress/receipts foram arquivados por pull sem mutação
  e só o heartbeat `progress` foi removido (higiene precedida; regenerado pela corrida).
  Recibos acumulam por desenho do app (dedupe por `batch_id` + célula).
- Restituição: `install -r` controle → Success, APK final 11195563 + `f4bc…` no
  `pm path` re-resolvido; acc0 staged 2221414 + `6bbe…` → destino idêntico via
  `mv` + `chmod 644` unitário; 18 arquivos, staging ausente, `.data` intacto;
  bateria final AC true 332; trava liberada.

## E. Execução do portão A (disparo único, sem retry)

- Gate G08 (AC true 322) → `rm -f progress` (higiene) + `am force-stop` (RC 0) +
  `am start -S -n br.gov.sp.pcsp.granitelab.e2r17/br.gov.sp.pcsp.launcher.GraniteLabActivity`
  (RC 0) → PID novo **494**; `start.json` com o nonce fresco (guarda passou).
- Polls: `tasks running 0/2` → `tasks done 2/2`, sempre PID 494.
- Célula `e7r88-a01-01`: kind `celled`, status `ok`, PID 494, `proc_starttime` 4582422,
  token `e7r88-a01/…/e7r88-a01-01/494/4582422` = `release_token`, `identidade_ok=true`,
  `release_heap.applied=true` (229,4 ms; rss 2518124→403624; pss_anon 2340089→227917),
  `mem_after vmhwm_kb=2790040` (triagem ≤2935808 OK; teto ≤3145728 OK),
  WAV 896684 `b62e…`=declarado, `release_gate ok`, P4 `requested:false`,
  bateria 32,5 °C com AC true, fronteira ok. `herdado=false`, zero abortos.
- Célula `e7r88-a01-02`: idem (235,8 ms; rss 2347784→314576; pss_anon 2198867→165455;
  mesmo HWM cumulativo 2790040; WAV 875564 `6cfe…`; 32,5 °C AC true).
- `env` (497 B) + `log` (71403 B) + logcat do host (2337143 B) coletados;
  bateria pós-exec AC true 331.
- Vocabulário honesto: o app grava `kind=celled` + `status=ok` (precedente R82);
  a ordem pede `done` — atendido como conclusão terminal registrada pelo app
  (progress `done 2/2`, `release_gate ok`, `identidade_ok true` nas duas).

## F. Térmica e janela (11 gates, todos passam)

- Pré 331 → G01b 326 → G02 326 → G03 326 → G04 324 → G05 324 → G06 324 → G07 324
  → G08 322 → pós-exec 331 → G09 332 → G10 332 → G11 332 → final 332.
- Sempre `AC powered: true`, USB/wireless false, level 100. Espera passiva de 30 min
  preparada mas nunca necessária; nada foi alterado no aparelho (carga/tela/processos).

## G. Saídas executadas (comandos e resultados)

1. Conferência local 7/7 RC 0 (+ job SHA `.data` RC 0); autorização R88 gravada.
2. Trava adquirida 09:05:03 −03:00 (RC 0); `adb devices` → CPH2747+PJA110 (RC 0).
3. Pré-voo: model CPH2747, top launcher, pidof vazio RC 1, controle+acc0+`.data` (RC 0), bateria 331 (RC 0).
4. `install -r` sem `-s` → RC 1 "more than one device" (SEM EFEITO); refeito com `-s` + gate → Success (RC 0); APK 11284967 `d2d8…` (RC 0).
5. `push` acc4 → staged 2227877 `6866…` (RC 0); `mv`+`chmod 644` → destino idêntico, sem residual (RC 0/RC 1 esperado).
6. `mkdir e7r88/in` + `0777` (RC 0); `push` WAVs → 896684 `b62e…` + 875564 `6cfe…` (RC 0).
7. `push` plano → 4098 `75e9ef…` = local (RC 0); stale e7r82 arquivado por pull (RC 0).
8. Trigger: force-stop + `am start -S` (RC 0) → PID 494 + nonce fresco (RC 0).
9. Polls até `done 2/2` (RC 0); pulls receipts/env/log (RC 0); bateria pós 331 (RC 0).
10. Análise das 2 células: mesmo PID, applied true, HWM 2790040, identidade ok, 32,5 °C AC (RC 0).
11. Restituição: `install -r` controle → 11195563 `f4bc…` (RC 0); `push`+`mv` acc0 → 2221414 `6bbe…` (RC 0); `.data` intacto; bateria 332 (RC 0); trava liberada (RC 0).

## H. Entrega e manifesto

- Brutos: `D:/Projetos/granite-lab/build/E7-R88-resultados-20261128/`
  (pré, gates 01–11, instalação, execução A com recibos/env/log/logcat, restituição,
  validadores `validar-plano-R88.py`, `build/validar-report-R88.py`, análise das células).
- Evidências `evidencias/E7-R88/`: `autorizacao-janela-E7-R88.txt`,
  `prova-trava-E7-R88.txt`, `conferencia-local-E7-R88.txt`,
  `e7r88-a01-portao-A.json` + `e7r88-validacao-plano.txt` + `validar-plano-R88.py`,
  `remoto-pre-pos-E7-R88.txt`, `comandos-RCs-E7-R88.txt`, `E7-R88-report.json`
  (schema v3, `Draft202012Validator` + `FormatChecker`: 0 erros positivo;
  negativo `bloqueada_para_campo` 1 erro, fora do enum) e `E7-R88-SHA256.txt`
  (hash do JSON na primeira linha; este Markdown coberto).
- Trava própria **liberada** ao fechar (ausente após); nada além da própria foi tocado.
- Limitações: vocabulario `celled/ok` vs `done` (§E); stale e7r82 tratado (§D);
  install sem `-s` refeito (§G.4); run-as inútil p/ files externo (§D); `.onnx`
  final root:root 644 (SHA comprova); sem F01/promocao/texto além dos recibos.
  **Próximo passo exige nova ordem + nova autorização. B/P4 seguem bloqueados.**
