# Granite Lab — E7 R88: executar portão A no OnePlus 15 e restituir controle + acc0

Primeiro crie `todo_write`: conferir insumos locais e nova autorização; pré-voo e prova inicial de custódia; instalar candidato R84, grafo `acc4`, WAVs e plano; executar portão A (2 células, mesmo PID); coletar recibos; restituir controle + `acc0` e provar SHAs finais; selar. **F10 · tentativa `E7-R88-20261128` · esta ordem não é autorização de acesso.** A autorização da R87 **não vale aqui**. Antes de qualquer ADB, inclusive leitura, exija **nova confirmação escrita de Gustavo** com janela exclusiva vigente no OnePlus 15 CPH2747 `100.108.27.64:5555`, autorizando expressamente: (1) instalar o APK candidato R84, (2) aplicar o grafo `acc4`, os 2 WAVs e o plano de portão A com nonce fresco, (3) executar o portão A (P4 desligado) e (4) restituir o APK controle e o grafo `acc0` pelos SHAs exatos da tabela ao final, mesmo em aborto. Sem ela, entregue `bloqueada_em_recurso` sem ADB. Leia o [parecer R87](<../pareceres/PARECER-E7-R87-20261128.md>), o [parecer R85](<../pareceres/PARECER-E7-R85-20261128.md>) e a [Matriz A](<../evidencias/E7-R85/E7-R85-MATRIZ-A.md>).

**Não recompilar.** **Portão B / P4 bloqueado** (passar A não autoriza B). Sem F01, sem terceiro WAV, sem retry automático, sem tocar no Whisper (`100.114.88.45:5555`) nem no SIG de produção, sem mover ou substituir `.data`.

## 1. Pins exatos (fonte única: [pins R85](<../evidencias/E7-R85/pins-R85.json>))

Conferir fisicamente tamanho e SHA-256 completo de todos os insumos locais antes da janela; qualquer divergência bloqueia.

| Papel | Origem local | Bytes | SHA-256 |
|---|---|---:|---|
| APK candidato R84 (instalar) | [E7-R84-candidato.apk](<D:/Projetos/granite-lab/build/E7-R84-resultados-20261127/E7-R84-candidato.apk>) | 11.284.967 | `d2d83758a80dfbe9d7f5fdb4ebb0367770565994366c703d2ae8f7a7658932a7` |
| Grafo `acc4` (aplicar) | [editor-int8b-blk128-acc4.onnx](<D:/Projetos/granite-lab/build/E7-R85-resultados-20261128/host/editor-int8b-blk128-acc4.onnx>) | 2.227.877 | `68669a578d4c8f35c37f2c7638beb432eb94a11094f76a6f5b7594de40085c68` |
| WAV 1 (`de_de_1512`) | [de_de_1512.wav](<D:/Projetos/granite-lab/build/E7-R85-resultados-20261128/host/e7r85-in/de_de_1512.wav>) | 896.684 | `b62e125cef56813cbd2d3b42e6d67cf00b6b69289c372f2f0427d9102b468de4` |
| WAV 2 (`de_de_1520`) | [de_de_1520.wav](<D:/Projetos/granite-lab/build/E7-R85-resultados-20261128/host/e7r85-in/de_de_1520.wav>) | 875.564 | `6cfefe38a813e191e81338639990e05d4aa24be8efbd70297b0605f40951de64` |
| `.data` (intocado no aparelho) | [data R42](<D:/Projetos/granite-lab/build/E7-R42-resultados-20261125/host/modelos/granite-4.1-nar-llm-int8b-blk128.onnx.data>) | 1.657.409.536 | `9e7102e306fc91026ffd180c13e2a0bc027cfec1870a6cfb00c0dc1427090ce2` |
| APK controle `e6r23/12` (restituir) | [backup R23](<D:/Projetos/granite-lab/build/E6-R23-resultados-20261121/host/apk-instalado-r23.apk>) | 11.195.563 | `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4` |
| Grafo `acc0` (restituir) | [original R42](<D:/Projetos/granite-lab/build/E7-R42-resultados-20261125/host/modelos/editor-int8b-blk128.onnx>) | 2.221.414 | `6bbefb7bf8c7b1ee018f4f1bde69c0c86efd4b61bb1b729a25e5ae567ed9ec60` |

## 2. Preparo local, pré-voo e instalação

1. **Plano fresco (no PC):** derive o plano da R88 a partir de [e7r85-a01-portao-A.json](<../evidencias/E7-R85/e7r85-a01-portao-A.json>) trocando apenas `batch_id` (`e7r88-a01`), `nonce` fresco (`E7-R88-20261128-e7r88-a01`), `id` das 2 tarefas (`e7r88-a01-01`, `e7r88-a01-02`) e caminhos relativos `wav` conforme o staging no aparelho. Valide no PC sem chaves JSON duplicadas, com `portao_a_explicito=true` estrito, rotas efetivas idênticas sem flag duplicada, 2 itens `type="job"` com `runs=1` inteiro, `pipeline_t400=false`, `pipeline_projector_intra_op=null` e `exigir_purga_release=true`.
2. **Trava e pré-voo:** adquira exclusivamente `D:/Projetos/granite-lab/build/.travas-e7/aparelho-100_108_27_64_5555.lock` sem tomar trava alheia; use só `-s 100.108.27.64:5555`. Confirme `CPH2747`, `pidof br.gov.sp.pcsp.granitelab.e2r17` vazio, sem carga concorrente em primeiro plano, e estado inicial remoto em **controle + `acc0`** (por `pm path` + `stat` + `sha256sum`) com `.data` presente (`1657409536` B). Se divergir, pare sem escrever.
3. **Gate de escrita e disparo:** `AC powered: true` (`BATTERY_PLUGGED_AC=1`; USB/wireless nunca contam) e `temperature` ≤ 360 no `dumpsys battery`, lido imediatamente antes de cada escrita e antes do disparo. Espera passiva até 30 min (leitura a cada ≥5 min); não alterar carga, tela, `stayon` nem processos.
4. **Instalar R84 + `acc4` + insumos:** `install -r` do APK candidato R84 (sem `-d`, sem desinstalar/limpar dados) e provar novo `pm path` + tamanho + SHA (`d2d83758…32a7`). Aplicar `acc4` na raiz externa (`/sdcard/Android/data/br.gov.sp.pcsp.granitelab.e2r17/files/granite_nar_models/granite-4.1-nar-llm-int8b-blk128.onnx`) via staging no mesmo FS + SHA staged + `mv` atômico + `chmod 644` unitário (sem `-R`) e provar SHA destino (`68669a57…085c68`). Enviar os 2 WAVs e o plano fresco, conferindo os dois SHAs dos WAVs no aparelho.

## 3. Execução do Portão A e critérios

1. Com gate AC+térmica aprovado, dispare o Lab uma única vez com o plano `e7r88-a01`. **Sem retry, sem terceira célula.** Aguarde a conclusão terminal gravada pelo app e colete recibos, métricas de memória/tempo, logs do lote e `dumpsys battery` pós-execução.
2. Critérios de aprovação do portão A (2/2 células no **mesmo PID**, `status=done`, zero abortos):
   - `release_heap.applied=true` nas duas células, com `VmRSS`/`Pss_Anon` antes/depois válidos e `VmHWM` cumulativo no PID (`≤ 2935808 KiB` triagem; `> 3145728 KiB` violação do teto duro);
   - identidade cruzada válida por célula (`batch_id`, `nonce`, célula, `pid`, `proc_starttime`, token observado no `release`);
   - bateria pós `≤ 36,0 °C` e `AC powered: true`.
3. Qualquer aborto, teto excedido, identidade inválida ou falta de prova deve ser reportado honestamente, sem retry.

## 4. Restituição obrigatória (mesmo se A abortar)

Após coletar todos os artefatos de A, passe o gate AC+térmica (com espera passiva se necessário) e restitua **controle (`f4bc3435…391f4`)** via `install -r` e **`acc0` (`6bbefb7b…9ec60`)** via staging no mesmo FS + `mv` atômico + `chmod 644` unitário. Re-resolva `pm path` e caminho do grafo e **comprove os dois SHAs finais no aparelho**. Não toque em `.data` nem em planos/recibos antigos de outras rodadas. Libere somente a própria trava, inclusive em aborto.

## 5. Entrega

- Brutos em `D:/Projetos/granite-lab/build/E7-R88-resultados-20261128/`;
- Relatório em `docs/especialista/granite/relatorios/E7-R88-RELATORIO.md`;
- Evidências em `docs/especialista/granite/evidencias/E7-R88/`: autorização nova, trava, conferência local, plano `e7r88-a01` + validação sem duplicatas, provas remotas (inicial, pós-instalação R84+`acc4`, execução/recibos de A, bateria pré/pós e restituição final controle+`acc0`), comandos com RC, `E7-R88-report.json` (schema v3 + `FormatChecker`, positivo e negativo `bloqueada_para_campo`) e manifesto `E7-R88-SHA256.txt` com JSON na primeira linha e Markdown coberto.

Entregue mesmo se bloqueada. UTF-8 estrito. **Compilado ≠ testado com dublês ≠ medido no Android.** Passar A não autoriza B/P4.
