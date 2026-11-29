# E7 R91 — portão B executado no OnePlus 15: aborto frio sem_prefetch, texto 1512 íntegro, controle+acc0 restituídos

**28/11/2026 · F10 · tentativa `E7-R91-20261128` · campo no OnePlus 15 CPH2747 `100.108.27.64:5555`, disparo único, sem retry, com restituição obrigatória. UTF-8 estrito.**
Ordem: [PROMPT-GRANITE-E7-R91-20261128](../prompts/PROMPT-GRANITE-E7-R91-20261128.md) · Base: [parecer R90](../pareceres/PARECER-E7-R90-20261128.md) (candidato PC aceito) + [parecer R88](../pareceres/PARECER-E7-R88-20261128.md) (portão A homologado, base de paridade).

> **Resultado:** portão B **REPROVADO no Android, sem retry por ordem**. Disparo único COLD (PID 6634) com plano `e7r91-b01` abortou na célula 01 (`p4_gate_cold:noop_nao_estrutural:sem_prefetch`, 1/2, célula 02 não iniciou). Texto final do clipe 1512 **idêntico à R88** (`e063789c…d9d5`, 279 chars; CTC com prefixos idênticos); célula 1520 sem medida. Aparelho **restituído a controle + `acc0`** com SHAs finais provados e `.data` intacto. Nenhuma promoção de P4, sem F01, sem E8/E9.
> Compilado ≠ testado com dublês ≠ medido no Android. Passar o portão B não promove P4 nem libera F01 ou E8/E9.

## A. Decisão e custódia

| Item | Esperado | Obtido |
|---|---|---|
| Autorização nova + janela exclusiva | antes de qualquer ADB | **OK** ([autorizacao](../evidencias/E7-R91/autorizacao-janela-E7-R91.txt), 4 itens + restituição mesmo em aborto) |
| Trava exclusiva | adquirir/liberar a própria | **OK** (`aparelho-100_108_27_64_5555.lock`, liberada ao fim) |
| Pré-voo inicial | controle + `acc0`, pidof vazio | **OK** (APK 11195563 `f4bc3435…391f4`, grafo 2221414 `6bbefb7b…9ec60`, `.data` 1657409536 B, CPH2747) |
| Gate AC+térmica | AC true, temp ≤360 antes de cada escrita/disparo | **OK após espera** (inicial AC false/323 bloqueou; após conexão AC true 311→312→311→299, 30.0 °C pós) |
| 7 pins locais | tamanho + SHA completos | **7/7 OK** |
| Plano `e7r91-b01` | derivado de `e7r90`, sem duplicatas, B estrito | **OK** (SHA `CFCB2586…bDCED`, sem duplicatas, rotas idênticas, 2×job runs=1 int, t400 true intra_op 1 purga true) |
| Instalação R90 + `acc4` | `install -r` sem `-d`, staging+mv+chmod644 | **OK** (R90 11295911 `3ca8fe38…e156`; `acc4` 2227877 `68669a57…085c68`) |
| WAVs + plano no aparelho | SHAs conferidos | **OK** (1512 `b62e…`, 1520 `6cfe…`, plano `CFCB…`) |
| Disparo | único, sem retry | **OK** (COLD PID 6634, `Status: ok`) |
| Portão B 2/2 mesmo PID | done 2/2, ok, sobreposição real | **REPROVADO** (aborted 1/2, failed, overlap 0) |
| Restituição | controle + `acc0` SHAs finais | **OK** (controle 11195563 `f4bc3435…`, `acc0` 2221414 `6bbefb7b…`, `.data` 1657409536, sem staging) |

Whisper `100.114.88.45:5555` nunca tocado (apenas listado em `devices`). Nenhum `rm -rf` em recibos de outras rodadas; apenas o heartbeat `progress` removido por higiene após arquivamento do `start`.

## B. Execução do portão B (1/2, aborto frio)

- `start.json`: nonce fresco `E7-R91-20261128-e7r91-b01`, batch `e7r91-b01`.
- `progress` terminal: `{"batch_id":"e7r91-b01","phase":"tasks","state":"aborted","done":1,"total":2,"motivo":"p4_gate_cold:noop_nao_estrutural:sem_prefetch","parou_em":"e7r91-b01-01","nao_iniciou":"e7r91-b01-02"}`.
- Recibo `e7r91-b01-01` (PID 6634, `proc_starttime 5373426`): `status failed`, `reason p4_gate_cold:noop_nao_estrutural:sem_prefetch`; `p4_gate {requested true, ok false, overlap 0, llm 0, acoustic 0, enc 0, proj 0, cold_ok false, cold_motivo sem_prefetch, warm_ok true (sem_warm)}`; `pipeline_t400 true`, `pipeline_projector_intra_op 1`, `pipeline_prefetched_chunks 0`, `pipeline_overlap_count 0`, `p4_passagem_motivo noop_nao_estrutural:sem_prefetch`, `p4_passagem_ok false`.
- Critérios exigidos e não atendidos: `progress=done 2/2` (obteve aborted 1/2), `status=ok` (failed), `p4_gate.ok=true` (false), `p4_gate.cold_ok=true` (false), `passa:` (obteve `noop_nao_estrutural`), `overlap/enc/proj/llm > 0` (todos 0). Sem retry, sem terceira célula, por ordem.
- Memória da célula (não decisiva diante do gate): `release ok true`, `applied true`, `token==release_token`, `identidade_ok true`, `herdado false`, `VmHWM 2671408 KiB` (abaixo da triagem 2935808 e do teto 3145728).

## C. Paridade contra R88 (P1+acc4, P4 off)

- Texto 1512 (`de_de_1512`): R91 `cold.text.sha256 e063789c…d9d5` (279 chars) = R88 `e7r88-a01-01` — **PARIDADE bit a bit**.
- CTC 1512: chunks 0/1/2 encoder+final com prefixos idênticos (`530d7f99…`, `d3e3d72a…`, `04852105…`); nenhuma divergência nos prefixos comparados.
- Texto/CTC 1520: **sem medida** (célula 02 não iniciou por aborto na 01).
- Bateria pós: `30.0 °C` (`temperature 300`), `AC powered: true`, nível 83 — dentro de `≤36,0 °C` + AC.

## D. Restituição e selo

- Controle: `install -r` do backup R23, caminho re-resolvido, `11195563 B f4bc3435…391f4` provado no aparelho.
- Grafo `acc0`: staging no mesmo FS + SHA staged + `mv` atômico + `chmod 644` unitário, destino `2221414 B 6bbefb7b…9ec60`, `.staging*` ausente, `.data` `1657409536 B` intacto.
- Brutos em `D:/Projetos/granite-lab/build/E7-R91-resultados-20261128/`; evidências em `docs/especialista/granite/evidencias/E7-R91/` ([report](../evidencias/E7-R91/E7-R91-report.json) schema v3 + FormatChecker, positivo 0 erros e negativo `bloqueada_para_campo` 1 erro; [manifesto](../evidencias/E7-R91/E7-R91-SHA256.txt) com JSON na primeira linha).
- Limites: P4 segue sem promoção; sem F01; `P1+acc4` segue base do Lab; P7 arquivada; E8/E9 fora. Próximo passo: investigar no PC o caminho de prefetch frio do pipeline T400 (`sem_prefetch` na célula 01) antes de nova ordem de campo, com novo candidato e nova autorização.
