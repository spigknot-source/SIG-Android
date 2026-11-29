# Granite Lab — E7 R94: reexecutar portão B (P4) com candidato R92 no OnePlus 15 (com prova de SHA pré-disparo) e restituir controle + acc0

Primeiro crie `todo_write`: conferir insumos locais e nova autorização; pré-voo e custódia inicial; instalar R92 + `acc4` + WAVs + plano B fresco; re-provar SHAs remotos de R92 e `acc4` imediatamente antes do `am start` e disparar portão B (2 células, mesmo PID); coletar recibos e comparar texto/CTC com R88; restituir controle + `acc0` e provar SHAs finais; selar relatório, comandos/RCs completos e manifesto estrito. **F10 · tentativa `E7-R94-20261128` · esta ordem não é autorização de acesso.** Nenhuma autorização anterior vale aqui. Antes de qualquer ADB, inclusive leitura, exija **nova confirmação escrita de Gustavo** com janela exclusiva vigente no OnePlus 15 CPH2747 `100.108.27.64:5555`, autorizando expressamente: (1) instalar o APK candidato R92, (2) aplicar `acc4`, os 2 WAVs e o plano de portão B com nonce fresco, (3) executar o portão B (`pipeline_t400=true`, `pipeline_projector_intra_op=1`, 2 células `runs=1`, mesmo PID, sem retry) e (4) restituir o APK controle e o grafo `acc0` pelos SHAs exatos da tabela ao final, mesmo em aborto. Sem ela, entregue `bloqueada_em_recurso` sem ADB. Leia o [parecer R93](<../pareceres/PARECER-E7-R93-20261128.md>), o [parecer R92](<../pareceres/PARECER-E7-R92-20261128.md>) e o [parecer R88](<../pareceres/PARECER-E7-R88-20261128.md>).

**Não recompilar.** Sem F01, sem promoção de P4, sem terceiro WAV, sem retry automático, sem tocar no Whisper (`100.114.88.45:5555`) nem no SIG de produção, sem mover ou substituir `.data`.

## 1. Pins exatos (fonte única: [pins-R92.json](<../evidencias/E7-R92/pins-R92.json>))

Conferir fisicamente tamanho e SHA-256 completo de todos os 7 insumos locais antes da janela; qualquer divergência bloqueia.

| Papel | Origem local | Bytes | SHA-256 |
|---|---|---:|---|
| APK candidato R92 (instalar) | [E7-R92-candidato.apk](<D:/Projetos/granite-lab/build/E7-R92-resultados-20261128/E7-R92-candidato.apk>) | 11.296.987 | `ce0063d6fef19d35ccd8e3e4c719239babaaedf572e09d1062dc0a23180e5ee2` |
| Grafo `acc4` (aplicar) | [editor-int8b-blk128-acc4.onnx](<D:/Projetos/granite-lab/build/E7-R92-resultados-20261128/host/editor-int8b-blk128-acc4.onnx>) | 2.227.877 | `68669a578d4c8f35c37f2c7638beb432eb94a11094f76a6f5b7594de40085c68` |
| WAV 1 (`de_de_1512`) | [de_de_1512.wav](<D:/Projetos/granite-lab/build/E7-R92-resultados-20261128/host/e7r92-in/de_de_1512.wav>) | 896.684 | `b62e125cef56813cbd2d3b42e6d67cf00b6b69289c372f2f0427d9102b468de4` |
| WAV 2 (`de_de_1520`) | [de_de_1520.wav](<D:/Projetos/granite-lab/build/E7-R92-resultados-20261128/host/e7r92-in/de_de_1520.wav>) | 875.564 | `6cfefe38a813e191e81338639990e05d4aa24be8efbd70297b0605f40951de64` |
| `.data` (intocado no aparelho) | [data R42](<D:/Projetos/granite-lab/build/E7-R42-resultados-20261125/host/modelos/granite-4.1-nar-llm-int8b-blk128.onnx.data>) | 1.657.409.536 | `9e7102e306fc91026ffd180c13e2a0bc027cfec1870a6cfb00c0dc1427090ce2` |
| APK controle `e6r23/12` (restituir) | [backup R23](<D:/Projetos/granite-lab/build/E6-R23-resultados-20261121/host/apk-instalado-r23.apk>) | 11.195.563 | `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4` |
| Grafo `acc0` (restituir) | [original R42](<D:/Projetos/granite-lab/build/E7-R42-resultados-20261125/host/modelos/editor-int8b-blk128.onnx>) | 2.221.414 | `6bbefb7bf8c7b1ee018f4f1bde69c0c86efd4b61bb1b729a25e5ae567ed9ec60` |

## 2. Preparo local, pré-voo e instalação

1. **Plano fresco (no PC):** derive o plano da R94 a partir de [e7r92-b01-portao-B.json](<../evidencias/E7-R92/e7r92-b01-portao-B.json>) trocando apenas `batch_id` (`e7r94-b01`), `nonce` fresco (`E7-R94-20261128-e7r94-b01`), `id` das 2 tarefas (`e7r94-b01-01`, `e7r94-b01-02`) e caminhos relativos `wav` (`e7r94/in/…`). Valide no PC sem chaves JSON duplicadas, com `portao_b_explicito=true` estrito, **sem** `portao_a_explicito`, rotas efetivas idênticas sem flags, 2 itens `type=job` com `runs=1` inteiro, `pipeline_t400=true`, `pipeline_projector_intra_op=1` e `exigir_purga_release=true`.
2. **Trava e pré-voo:** adquira exclusivamente `D:/Projetos/granite-lab/build/.travas-e7/aparelho-100_108_27_64_5555.lock` sem tomar trava alheia; use **sempre** `-s 100.108.27.64:5555` em cada comando `adb`. Confirme `CPH2747`, launcher no topo, `pidof br.gov.sp.pcsp.granitelab.e2r17` vazio, e estado inicial remoto em **controle + `acc0`** (por `pm path` + `stat` + `sha256sum`) com `.data` presente (`1657409536` B). Se divergir, pare sem escrever.
3. **Gate de escrita e disparo:** `AC powered: true` (`BATTERY_PLUGGED_AC=1`; USB/wireless nunca contam) e `temperature` ≤ 360 no `dumpsys battery`, lido imediatamente antes de cada escrita e antes do disparo. Espera passiva até 30 min (leitura a cada ≥5 min); não alterar carga, tela, `stayon` nem processos.
4. **Instalar R92 + `acc4` + insumos:** `install -r` do APK candidato R92 (sem `-d`, sem desinstalar/limpar dados) e provar novo `pm path` + tamanho + SHA (`ce0063d6…0e5ee2`). Aplicar `acc4` na raiz externa (`/sdcard/Android/data/br.gov.sp.pcsp.granitelab.e2r17/files/granite_nar_models/granite-4.1-nar-llm-int8b-blk128.onnx`) via staging no mesmo FS + SHA staged + `mv` atômico + `chmod 644` unitário (sem `-R`) e provar SHA destino (`68669a57…085c68`). Enviar os 2 WAVs e o plano fresco `e7r94-b01`, conferindo os dois SHAs dos WAVs e o SHA do plano no aparelho.

## 3. Salvaguarda pré-disparo (obrigatória após R93) e execução do Portão B

1. **Prova de identidade imediatamente antes do `am start`:** depois de passar o gate AC+térmica+launcher+`pidof` vazio (especialmente após qualquer espera), re-resolva `pm path` e execute `stat` + `sha256sum` do APK (`ce0063d6…0e5ee2`) e do grafo (`68669a57…085c68`) **no passo imediatamente anterior ao `am start`**, salvando a prova em `evidencias/E7-R94/pre-trigger-identity.txt`. **Se qualquer um dos dois divergir, aborte imediatamente sem disparar** (e restitua controle + `acc0`).
2. Arquive eventuais arquivos stale (sem apagar recibos de outras rodadas; remova apenas o heartbeat `progress` por higiene se necessário) e dispare o Lab uma única vez com o plano `e7r94-b01`. **Sem retry, sem terceira célula.** Aguarde a conclusão terminal gravada pelo app e colete recibos, `env`, `log`, `logcat` e `dumpsys battery` pós-execução.
3. Critérios de aprovação do portão B (2/2 células no **mesmo PID**, `progress=done 2/2`, `status=ok`, zero abortos):
   - `portao_b_explicito=true`, `identidade_ok=true`, `herdado=false`, `token == release_token == release_heap.token`;
   - `release_heap.applied=true` nas duas células, `VmRSS`/`Pss_Anon` pré→pós válidos e `VmHWM` cumulativo no PID (`≤ 2.935.808 KiB` triagem; `> 3.145.728 KiB` violação do teto duro);
   - **Sobreposição nativa real comprovada nas duas células:** `p4_gate.ok=true`, `p4_gate.cold_ok=true`, `p4_passagem_motivo` iniciando em `passa:` (**não** `noop_legitimo`), `pipeline_t400=true`, `pipeline_projector_intra_op=1`, `pipeline_overlap_count > 0`, `pipeline_enc_intervals > 0`, `pipeline_proj_intervals > 0`, `pipeline_llm_intervals > 0` (célula 01 com `pipeline_cauda=-1` / 5 trechos não-cauda; célula 02 com `pipeline_cauda=4` / 4 trechos não-cauda);
   - **Paridade contra a R88 (P1+acc4, P4 off):** comparar texto final (`text.sha256`) e `ctc_ids` das duas células contra os recibos da R88 (`de_de_1512`: `e063789c…d9d5`; `de_de_1520`: `931e34c5…1782`), reportando exatamente se houve paridade bit a bit ou qualquer divergência;
   - bateria pós `≤ 36,0 °C` e `AC powered: true`.
4. Qualquer aborto, timeout terminal, teto excedido, falta de sobreposição ou divergência deve ser reportado honestamente, sem retry.

## 4. Restituição obrigatória (mesmo se B abortar)

Após coletar todos os artefatos de B, passe o gate AC+térmica (com espera passiva se necessário) e restitua **controle (`f4bc3435…391f4`)** via `install -r` e **`acc0` (`6bbefb7b…9ec60`)** via staging no mesmo FS + `mv` atômico + `chmod 644` unitário. Re-resolva `pm path` e caminho do grafo e **comprove os dois SHAs finais no aparelho**. Não toque em `.data` nem em recibos antigos de outras rodadas. Libere somente a própria trava, inclusive em aborto.

## 5. Entrega

- Brutos em `D:/Projetos/granite-lab/build/E7-R94-resultados-20261128/`;
- Relatório em `docs/especialista/granite/relatorios/E7-R94-RELATORIO.md`;
- Evidências em `docs/especialista/granite/evidencias/E7-R94/`: autorização nova, trava, conferência local dos 7 pins, plano `e7r94-b01` + validação sem duplicatas, `pre-trigger-identity.txt`, provas remotas (inicial, pós-instalação R92+`acc4`, execução/recibos/paridade de B, bateria pré/pós e restituição final controle+`acc0`), **`comandos-RCs-E7-R94.txt` completo até o último comando executado (incluindo G01–G11 e restituição)**, `E7-R94-report.json` (schema v3 + `FormatChecker`, positivo e negativo `bloqueada_para_campo`) e manifesto `E7-R94-SHA256.txt` **estritamente no formato `<64-hex>  <caminho>` em todas as linhas**, com `evidencias/E7-R94/E7-R94-report.json` na **primeira linha** (sem objeto JSON literal) e incluindo obrigatoriamente `relatorios/E7-R94-RELATORIO.md`.

Entregue mesmo se bloqueada. UTF-8 estrito. **Compilado ≠ testado com dublês ≠ medido no Android.** Passar o portão B não promove P4 nem libera F01 ou E8/E9.
