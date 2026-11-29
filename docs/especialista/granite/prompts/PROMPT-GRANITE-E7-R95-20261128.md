# Granite Lab — E7 R95: piloto A/B pareado P4 off × P4 on (candidato R92 + acc4) no OnePlus 15

Primeiro crie `todo_write`: conferir insumos e nova autorização; pré-voo e custódia inicial; instalar R92 + `acc4` + WAVs; derivar e validar 4 planos; executar os lotes L1–L4 (A, B, B, A) em PIDs frescos com prova de identidade antes de cada `am start`; analisar tempo e paridade; restituir controle + `acc0`; selar. **F10 · tentativa `E7-R95-20261128` · esta ordem não é autorização de acesso.** Antes de qualquer ADB, inclusive leitura, exija **nova confirmação escrita de Gustavo** com janela exclusiva no OnePlus 15 CPH2747 `100.108.27.64:5555`, autorizando expressamente: (1) instalar o APK R92, (2) aplicar `acc4`, os 2 WAVs e os 4 planos com nonces frescos, (3) executar os 4 lotes (2 células `runs=1` por lote, um PID novo por lote, sem retry) e (4) restituir controle + `acc0` pelos SHAs da tabela ao final, mesmo em aborto. Sem ela, entregue `bloqueada_em_recurso` sem ADB. Leia o [parecer R94](<../pareceres/PARECER-E7-R94-20261128.md>).

**Não recompilar.** Sem F01, sem promoção de P4, sem terceiro WAV, sem retry, sem tocar no Whisper (`100.114.88.45:5555`) nem no SIG de produção, sem mover ou substituir `.data`.

## 1. Pins (fonte única: [pins-R92.json](<../evidencias/E7-R92/pins-R92.json>))

Os 7 insumos são os mesmos da [ordem R94](<PROMPT-GRANITE-E7-R94-20261128.md>): R92 `11.296.987 B ce0063d6…0e5ee2`, `acc4` `2.227.877 B 68669a57…085c68`, `de_de_1512` `896.684 B b62e125c…`, `de_de_1520` `875.564 B 6cfefe38…`, `.data` `1.657.409.536 B 9e7102e3…`, controle `11.195.563 B f4bc3435…391f4` e `acc0` `2.221.414 B 6bbefb7b…9ec60`. Conferir tamanho e SHA-256 completo antes da janela.

## 2. Planos (no PC, sem duplicatas)

- **Braço A (P4 off):** derivar de [e7r88-a01-portao-A.json](<../evidencias/E7-R88/e7r88-a01-portao-A.json>). Mantém `portao_a_explicito=true`, `pipeline_t400=false` e `pipeline_projector_intra_op=null`.
- **Braço B (P4 on):** derivar de [e7r94-b01-portao-B.json](<../evidencias/E7-R94/e7r94-b01-portao-B.json>). Mantém `portao_b_explicito=true`, `pipeline_t400=true` e `pipeline_projector_intra_op=1`.
- Lotes `e7r95-l1` (A), `e7r95-l2` (B), `e7r95-l3` (B) e `e7r95-l4` (A). Troque apenas `batch_id`, `nonce` (`E7-R95-20261128-e7r95-lN`), os dois `id` e os caminhos `wav` (`e7r95/in/…`). Prove, por comparação canônica, que as rotas de A e B diferem **somente** em `pipeline_t400`, `pipeline_projector_intra_op` e `label`. Qualquer outra diferença bloqueia.

## 3. Janela

1. Trava própria em `D:/Projetos/granite-lab/build/.travas-e7/aparelho-100_108_27_64_5555.lock`, sempre `-s 100.108.27.64:5555`. Pré-voo: `CPH2747`, launcher no topo, `pidof` vazio, estado inicial **controle + `acc0`** por `pm path` + `stat` + `sha256sum`, `.data` presente. Se divergir, pare sem escrever.
2. Gate antes de cada escrita: `AC powered: true` e `temperature` ≤ 360. **Antes de cada lote**, exija também bateria ≤ 340 (34,0 °C), com espera passiva de até 30 min por lote, sem alterar carga, tela, `stayon` ou processos.
3. Instale R92, aplique `acc4` (staging no mesmo FS + `mv` + `chmod 644`) e envie os WAVs, provando cada SHA remoto.
4. **Para cada lote, na ordem L1 → L2 → L3 → L4:** envie o plano do lote e confira o SHA no aparelho; arquive o `start`/`progress` anteriores sem apagar recibos; registre `lote-N-pre-trigger-identity.txt` com o SHA do APK R92 e do `acc4` **imediatamente antes** do `am start -S`; dispare uma vez; aguarde `done 2/2` ou aborto terminal; colete recibos, `env`, `log` e bateria. Se um lote abortar, **pare a sequência**: não rode os lotes seguintes e vá à restituição.

## 4. Análise e critério de decisão

Por clipe, compare `cold.total_ms`, `job_total_ms`, `first_text_ms`, `stages_ms.editor` e as aberturas de sessão nos pares (L1, L2) e (L4, L3), com delta = A − B.

- **Validade:** 4/4 lotes com `done 2/2` e `status=ok`; cada lote em PID próprio; `release_heap.applied=true` e `VmHWM` ≤ 2.935.808 KiB em todos; nos lotes B, `p4_gate.ok=true` com `passa:`; nos lotes A, `p4_gate.requested=false`.
- **Paridade:** `text.sha256` e `ctc_ids` iguais nos 4 lotes para cada clipe e iguais à R88/R94 (`e063789c…`, `931e34c5…`).
- **Sinal de ganho (triagem, não promoção):** para os **dois** clipes, delta de `cold.total_ms` ≥ 1.000 ms nos **dois** pares, com mesmo sinal. Reporte também a mediana e os deltas individuais, sem somar componentes nem extrapolar para 40 s.
- Reporte honestamente qualquer falha, inversão de sinal ou dispersão maior que o delta.

## 5. Restituição e entrega

Restituição obrigatória, mesmo em aborto: controle `f4bc3435…391f4` via `install -r` e `acc0` `6bbefb7b…9ec60` via staging + `mv` + `chmod 644`, com os dois SHAs finais provados no aparelho. Libere só a própria trava.

Brutos em `D:/Projetos/granite-lab/build/E7-R95-resultados-20261128/`, relatório em `docs/especialista/granite/relatorios/E7-R95-RELATORIO.md` (**links relativos ao próprio relatório**) e evidências em `docs/especialista/granite/evidencias/E7-R95/`: autorização, trava, 7 pins, 4 planos e prova de diferença de rota, 4 provas de identidade pré-disparo, recibos/logs por lote, tabela A/B por clipe e par, paridade, baterias, restituição, `comandos-RCs-E7-R95.txt` completo, `E7-R95-report.json` (schema v3 + `FormatChecker`, positivo e negativo `bloqueada_para_campo`) e `E7-R95-SHA256.txt` no formato estrito `<64-hex>  <caminho>`, com o report JSON na primeira linha e o relatório Markdown incluído.

Entregue mesmo se bloqueada. UTF-8 estrito. **Compilado ≠ testado com dublês ≠ medido no Android.** Um sinal de ganho não promove P4: a decisão é de Gustavo.
