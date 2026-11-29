# Granite Lab — E7 R25: candidato congelado, adaptador de produção e pacote de prontidão (só PC)

Você é o executor Granite STT. **Antes de começar, crie a to-do list nativa do Harness (`todo_write`)**, com uma tarefa por trilha mais a entrega. Atualize a lista à medida que concluir cada etapa, sem editar retroativamente. Esta é uma rodada longa e autônoma. Grave checkpoints em `saidas/` com o comando executado, o resultado, a primeira falha e o próximo passo. Se uma trilha travar, registre o motivo e siga com as independentes.

**F10 · revisão `20261123.09` · tentativa `E7-R25-20261123`.** Leia o [parecer R24](<D:/Projetos/SIG/docs/especialista/granite/pareceres/PARECER-E7-R24-20261123.md>). Parta de uma cópia isolada do código final R24 em `D:/Projetos/granite-lab/build/E7-R25-resultados-20261123/host/`, sempre com raiz de execução nova.

**Restrições desta sessão:**
- **Só PC. Zero ADB real, inclusive leitura. Nenhum binário `adb` real pode ser resolvido ou executado.** Também não há janela, trava física, reserva, launch, forward, contenção nem retirada reais.
- Não peça autorização. Não faça `verify`, rebuild ou troca de APK, CPU REF, F01, C86, E6 R26, F2, SIG nem publicação.
- Preserve os snapshots e selos R14–R24. A única exceção é a divergência R17 já registrada (esperado `13b39d12ef617035843dae71746bb930805eda339e601c5f137a4b0504a48b86`, atual `971f7b131166d56ae61b166de9be78db231599d196c48cdadee5d4a2a1815f62`).
- Subprocessos: apenas o Bash local do dublê ou executáveis-stub criados por você em temporário, e cada um verificado por caminho resolvido.

## Trilha 1 — candidato congelado e matriz integral selada

- Congele uma árvore candidata única, `host-rc/`, com fecho de dependências explícito. Liste todos os módulos importados pelo `main`, `cell`, `reentrada` e pelo dublê, cada um com caminho e SHA. Recuse qualquer import de árvores de rodadas antigas fora desse fecho. Prove a reexecução determinística a partir de uma cópia limpa.
- Rode a **matriz integral** pelo mesmo `main` e sele os brutos de cada cenário: A, B, C1/C2, D, E, F, G, H1/H2, I1/I2, J, K, L, M, N1, N2, O, P, Q, Q2, R, S, T, as quatro bordas H1 e as sondas R23→R24. O caso de comparações locais (“limites”) não conta como integração.
- Inclua os cenários do parecer:
  - `fsync` da autoridade falhando, seguido de nova `cell`;
  - `fsync` da confirmação falhando antes e depois de a linha ficar visível;
  - queda do host no meio do H1 seguida de nova `cell`;
  - A nominal seguido de nova `cell`.

  Em todos, conte os efeitos na borda do adaptador: `am start`, push, publicação, `rm` e `force-stop`.
- Torne explícito o duplo estado **decisão da execução × releitura** (por exemplo, `closure_execucao` e `fecho_reaberto`) e defina a semântica do `rc` quando a execução fechou mas a releitura dá `indeterminado`. Proíba que o relatório afirme `closure` se a releitura discordar. A próxima `cell` continua bloqueada.

## Trilha 2 — adaptador de transporte de produção (código e testes, sem aparelho)

- Implemente o adaptador que, em campo, chamaria `adb -s <serial>`. Ele precisa:
  1. resolver o executável apenas por caminho absoluto pinado (nunca por `PATH`);
  2. gravar a entrada **durável** (append + `flush` + `fsync`) antes de criar o processo filho;
  3. ter `seq` contíguo, `tipo`, operação, nonce, tentativa e ID de sessão, e um cabeçalho de sessão que distinga arquivo novo de arquivo truncado. Arquivo de 0 byte ou cortado na fronteira de linha deve virar `ilegivel`/`ambigua`, não `sem entrada`;
  4. receber o timeout pelo saldo real, sem piso, e encerrar o filho local ao estourar;
  5. registrar `rc`, stdout e stderr enquadrados e o retorno, separados da entrada.
- Aplique uma **allowlist por modo**: `leitura` só admite os comandos da Trilha 3, enquanto `celula` admite o conjunto atual. Qualquer comando fora da lista é recusado antes do registro e antes do processo filho.
- Teste com um **executável-stub** criado em temporário (por exemplo, um `.py` ou `.cmd` local que só ecoa respostas do dublê). Intercepte `subprocess` e prove que nenhum caminho fora da raiz temporária foi executado e que o nome `adb` real nunca foi resolvido. Cubra:
  - queda entre o registro e o spawn;
  - spawn que falha;
  - timeout;
  - filho que não morre;
  - `fsync` falho;
  - trilha truncada.
- Ligue o adaptador ao `main` por injeção, sem alterar o contrato do dublê. Mostre que A e D/G produzem a mesma trilha triestado com o stub. Deixe declarado o limite: `force-stop` é por pacote, a trava só exclui processos cooperantes e não existe atomicidade.

## Trilha 3 — ferramenta de medição somente leitura (proposta executável apenas com ordem futura)

- Crie um comando separado, `medir-leitura`, com tipo próprio de autorização (`leitura`), distinto do de `cell`. Ele precisa recusar sem esse documento, sem janela, sem trava ou sem endpoint e serial exatos. Nesta sessão, apenas contra o dublê.
- Liste **comando por comando** o que seria lido: `date +%s%3N`, `/proc/uptime`, `boot_id`, `getprop` de chaves fixas (modelo, SoC, ABI), bateria (nível, temperatura, AC), `loadavg`, `MemAvailable`, presença do pacote e `pidof`, além da listagem enquadrada dos pais do destino. Nada de `am`, `pm`, `rm`, `push`, `setprop`, `settings`, `cmd`, `run-as` com escrita ou `force-stop`.
- Para cada comando, informe o custo esperado, o enquadramento, o RC por operação, o orçamento total (alvo ≤60 s, amostras ≤5 s) e o critério de abortar.
- Ensaie no dublê: as amostras ACQ ≥20 s no mesmo boot, o cálculo de largura do offset e da quantização, e a recusa por boot trocado, RC≠0 e intersecção vazia.
- Produza `PROPOSTA-LEITURA.json`: cada comando exato, o que cada leitura mediria, o que nunca concluiria e os riscos. Ela deve vir acompanhada de um modelo de ato de autorização **não assinado**, para o Gustavo decidir.

## Trilha 4 — pacote operacional e procedimento humano

- Escreva um runbook curto para uma futura sonda neural única, que só poderia acontecer depois de duas ordens separadas (leitura e neural). Ele deve cobrir:
  - pré-condições, sequência e limites (1 janela, 2 pré-voos, 1 reserva, 1 COLD, `runs=1`, ≤3 forwards, ≤180 s, 0 verify/warm/retry);
  - critérios de aborto;
  - o que fazer **por um humano** com um processo órfão após a queda do host, sem recuperação automática;
  - como reportar `indeterminado`.
- Preserve os pins: OnePlus 15 CPH2747/SM8850/arm64-v8a, APK `e6r23/12` SHA `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4`, pacote `br.gov.sp.pcsp.granitelab.e2r17`, ORT 1.29.0/QAIRT v81, H1-8 `pt_br_1550`, T400→T400→T200 (400/400/129 frames, pad 0/0/71), HTP estrito sem fallback, projetor CPU, editor `int8b-blk128` CPU/6 threads, `PRESERVE`, 3 reparos desligados e 6 escopos CTC.
- Preserve o ambiente de pré-voo e de H1: AC estável, bateria >50%, ≤36 °C com Δ≤0,3 °C, carga ≤12, MemAvailable ≥5.242.880 KiB antes e ≥1.048.576 KiB durante, VmHWM ≤3.145.728 KiB.
- Separe o que a sonda poderia afirmar (rota, cronologia, contenção, retirada) do que não poderia (qualidade agregada, promoção, F01).

## Trilha 5 — revisão adversarial

Peça uma segunda passada somente leitura, se houver outro agente disponível, sem bloquear a entrega. O foco é:
- comandos fora da allowlist;
- caminhos para `adb` real;
- releitura que aceite trilha truncada;
- divergência entre execução e releitura;
- matriz verde sem bruto.

Documente os contraexemplos encontrados e corrija-os.

## Entrega

**Relatório obrigatório, mesmo em bloqueio:** `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R25-RELATORIO.md`. Abra com:
- o estado de cada trilha;
- a matriz integral selada;
- a trilha do adaptador com o stub;
- a lista exata de comandos da medição proposta;
- **zero operações reais e zero resolução de `adb` real**.

Registre também: F10.01/.02 parciais; F10.03–.08 não executadas; fonte→build parcial; `config_id` não congelado; F01 fora de escopo.

Em `D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R25/`, entregue:
- `E7-R25-report.json`;
- `E7-R25-report-validation.txt`;
- `E7-R25-GATES.json`;
- `E7-R25-SHA256.txt`;
- mapa `alegação→cenário→bruto→hash→decisão`;
- `PROPOSTA-LEITURA.json`;
- o modelo de autorização não assinado.

Valide com o [schema v3](<D:/Projetos/SIG/docs/especialista/granite/ferramentas/SCHEMA-RELATORIO-FASE-v3.json>), usando `Draft202012Validator` + `FormatChecker`. No selo: JSON primeiro, caminhos resolvidos e únicos, brutos e dependências cobertos, e o relatório Markdown incluído. `prompts/` e `relatorios/` ficam sem subpastas. **Devolva para parecer. PC verde não autoriza campo; a proposta de leitura só roda com ordem escrita nova.**
