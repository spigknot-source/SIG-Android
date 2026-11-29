# E7 R93 — portão B executado no Android: REPROVADO (sem sobreposição, sem paridade, teto excedido) — F10 · E7-R93-20261128

**Status: `concluida_para_revisao` do executor; PORTÃO B REPROVADO no campo. Sem retry, sem terceira célula. Custódia restituída a controle+`acc0` e provada por SHA. Compilado ≠ testado com dublês ≠ medido no Android.**

## A. Ordem e autorização
- Ordem: `docs/especialista/granite/prompts/PROMPT-GRANITE-E7-R93-20261128.md`, tentativa `E7-R93-20261128`, F10. Sem F01, sem promoção P4, sem terceiro WAV, sem retry, sem tocar Whisper `100.114.88.45:5555` nem SIG produção, sem mover/substituir `.data`.
- Autorização nova escrita de Gustavo antes de qualquer ADB: "Autorizo tosos os itens. Oneplus 15 ja esta preparado." + "pode retomar" após interrupção — itens (1) instalar R92 `ce0063d6…0e5ee2`, (2) aplicar `acc4`+2 WAVs+plano `e7r93-b01`, (3) executar portão B, (4) restituir controle+`acc0` mesmo em aborto. Evidência: `evidencias/E7-R93/autorizacao-janela-E7-R93.txt`.

## B. Insumos locais 7/7 + plano fresco
- Pins fonte única `evidencias/E7-R92/pins-R92.json`: 11296987 `ce0063d6…0e5ee2`, 2227877 `68669a57…085c68`, 896684 `b62e…`, 875564 `6cfe…`, 1657409536 `9e7102…`, 11195563 `f4bc34…`, 2221414 `6bbefb…` — todos conferidos por tamanho+SHA.
- Plano `e7r93-b01` derivado de `e7r92-b01-portao-B.json` (batch_id, nonce `E7-R93-20261128-e7r93-b01`, ids `e7r93-b01-01/02`, wavs `e7r93/in/…`); 4092 B `20204fba…66d725`; validado sem duplicatas, `portao_b_explicito=true` estrito, sem `portao_a`, 2 jobs `runs=1`, rotas idênticas, `pipeline_t400=true`, `pipeline_projector_intra_op=1`, `exigir_purga_release=true`.

## C. Pré-voo, custódia e espera térmica
- `CPH2747`, launcher no topo e em foco na hora do disparo, `pidof` vazio (RC 1 esperado), `pm path` resolvido.
- Custódia inicial: controle `11195563 f4bc3435…391f4` + `acc0` `2221414 6bbefb7b…9ec60` + `.data` `1657409536 B` — re-provada após interrupção de ~6 h (launcher havia saído para Photos/SIG harness; térmico 401→426→371→369→301).
- Espera passiva com trava própria: térmico caiu de 42,6 °C até 27,1 °C antes de qualquer escrita; nenhum gate burlado.

## D. Instalação R92 + `acc4` + insumos (gates G01–G07, todos `AC true`, ≤30,3 °C)
- G01 `install -r` R92 RC 0 — novo `pm path`, `11296987 ce0063d6…0e5ee2` (= pin).
- G02 push `acc4` → staging RC 0 — `2227877 68669a57…085c68`; G03 `mv` atômico + `chmod 644` — destino idêntico.
- G04 `mkdir -p e7r93/in` + `chmod 777`; G05 WAV1 `896684 b62e…`; G06 WAV2 `875564 6cfe…`; G07 plano `4092 20204fba…66d725` — todos com `stat+sha256sum` remotos.
- Stale R91 arquivado por pull (`aborted p4_gate_cold:sem_prefetch`); só o heartbeat `progress` removido por higiene.

## E. Execução do portão B — disparo único, 2/2 no mesmo PID, sem retry
- G08 (`AC true`, 30,3 °C, launcher, pidof vazio): `rm progress` + `force-stop`, PID novo **29002** (`proc_starttime 8261733`), `start.json` com nonce `E7-R93-20261128-e7r93-b01`.
- Polls: `running 1/2` → `done 2/2` no mesmo PID 29002; `progress=done 2/2`, `status=ok` nas duas células, zero abortos.
- Pós: `AC true`, 30,2 °C; `env`, `log`, `logcat-host` (372131 B) e recibos coletados por `pull`.

## F. Critérios do portão B — REPROVADO (4 falhas honestas)
1. **Sem telemetria de portão/pipeline nos recibos**: as 2 células não trazem `portao_b_explicito`, `identidade_ok`, `herdado`, `release_heap`, `p4_gate`, `pipeline_*` (só `route.pipeline_t400` pedido). Logo `p4_gate.ok`, `cold_ok`, `passa:`, `overlap>0`, `enc/proj/llm>0`, `pipeline_cauda` — ausentes, não avaliáveis = **falta de sobreposição**.
2. **Sem paridade contra R88 (P1+acc4, P4 off)**:
   - `de_de_1512`: texto `98bf7995…28f9f6` (278) vs `e063789c…d9d5` (279) — DIVERGE; CTC igual nos chunks 0/1/2/4, diverge no chunk 3 final (`7133c54f…` 17 vs `c12e3e21…` 16).
   - `de_de_1520`: texto `777f49ae…26d0` (237) vs `931e34c5…782d` (239) — DIVERGE; CTC chunk 0 igual, chunk 1 final (`936265bd` 21 vs `1848cb74` 22), chunk 2 final (`7ddeed87` vs `d34b3e68`) divergem; 3/4 iguais.
3. **Teto de memória excedido**: VmHWM cumulativo célula 01 `2.494.128 KiB` (abaixo da triagem), célula 02 **`3.499.440 KiB` — acima da triagem `2.935.808` e do teto duro `3.145.728`** (+354.712 KiB). VmRSS 208148→2287660 / 2289196→1907260; Pss_Anon 47917→2130053 / 2131685→1774425 (pré→pós válidos, mas pico viola).
4. **Sem prova de purga/release**: `release_heap.applied` ausente nos recibos (schema desta build não emite `release*`/`token`), então `token==release==heap` e `M_PURGE` não comprovados.
- Bateria pós `≤36 °C` e `AC true`: OK (30,2 °C). Não salva os 4 itens acima.

## G. Restituição obrigatória — cumprida e provada
- G09 `install -r` controle RC 0 — `11195563 f4bc3435…391f4` (= pin) no caminho re-resolvido.
- G10 push `acc0` → staging `2221414 6bbefb7…9ec60`; G11 `mv` + `chmod 644` — destino idêntico; `.staging*` ausente; `.data` `1657409536 B` intacto; bateria final `AC true` 30,1 °C.
- Recibos alheios preservados (arquivo acumulado com R78/R82/R88/R91 intocado fora das 2 linhas `e7r93`). Trava própria liberada.

## H. Artefatos e próximos passos
- Brutos: `D:/Projetos/granite-lab/build/E7-R93-resultados-20261128/`; evidências `docs/especialista/granite/evidencias/E7-R93/` + `E7-R93-report.json` (schema v3, 0 erros; negativo `bloqueada_para_campo` 1 erro esperado) + `E7-R93-SHA256.txt` (JSON na 1ª linha, inclui este relatório).
- **Portão B segue NÃO homologado; P4 não promovido; sem F01/E8-E9.** O candidato R92, embora instalado por SHA correto, produziu recibos sem telemetria P4/pipeline — o parecer deve decidir se o problema é do candidato, da bancada desta build ou da rota; qualquer nova janela exige nova autorização e re-prova de custódia.
