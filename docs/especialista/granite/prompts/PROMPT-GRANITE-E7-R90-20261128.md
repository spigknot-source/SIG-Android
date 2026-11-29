# Granite Lab — E7 R90: corrigir admissão do portão B e fechar falso verde de no-op no PC

Primeiro crie `todo_write`: copiar árvore R89; escrever testes RED para os 3 bloqueios; implementar admissão separada do portão B, catálogo fechado de no-op estrutural e contagem pura; rodar JVM + build; atualizar plano/pins/verificador B e suíte negativa; selar. **F10 · tentativa `E7-R90-20261128` · SOMENTE PC, ZERO ADB.** Nenhum comando `adb` (nem `adb devices`), nenhuma instalação, nenhuma trava de aparelho, nenhum acesso ao OnePlus 15 ou ao Whisper. Leia o [parecer R89](<../pareceres/PARECER-E7-R89-20261128.md>).

## 1. Base e preservação

- Partir da árvore R89 (`D:/Projetos/granite-lab/build/E7-R89-resultados-20261128/lab-isolado/`), copiando para `D:/Projetos/granite-lab/build/E7-R90-resultados-20261128/lab-isolado/` **sem modificar** os diretórios R84–R89 nem o SIG de produção.
- Preservar intactos: `GraniteEncoderTuning.kt`, `.so` ORT/JNI (`f1caf544…7a32c`, `2483a05b…0c6e`), o contrato do **portão A** homologado na R88 (todos os testes R81/R83/R84 verdes), e as correções já aceitas no motor P4 (`awaitFutureComPrazo`, `pipelineEncIntervalos`/`pipelineProjIntervalos`, `sobreposicaoPuraMs`).
- **Portão B continua bloqueado para campo** nesta rodada (não instalar o APK gerado).

## 2. Três bloqueios obrigatórios a fechar (TDD: RED → GREEN)

1. **Admissão explícita e separada para o portão B (`portao_b_explicito`):**
   - Criar seletor global booleano estrito `portao_b_explicito: true` no plano B, **mutuamente exclusivo** com `portao_a_explicito: true` (se ambos forem `true` ou tipo inválido, abortar antes da primeira carga; proibir duplicar qualquer das duas flags dentro da rota).
   - No modo B, aplicar a mesma disciplina fail-closed da admissão A (2 `job`s `runs=1` inteiro, IDs/batch/nonce `[A-Za-z0-9_.-]+`, PID/starttime válidos, rotas efetivas idênticas, 2 WAVs validados por SHA antes da primeira carga, `exigir_purga_release=true`, `tail_first_acoustic=true`, `strict=true`, `PRESERVE`, `editor_cpu_intra_op=6`), exigindo **`pipeline_t400=true`** e **`pipeline_projector_intra_op` inteiro em `{1, 2}`** (plano E7 §4.1).
   - O modo A (`portao_a_explicito: true`) permanece idêntico, rejeitando `pipeline_t400=true` e `pipeline_projector_intra_op != null`.
   - Na execução do lote B (`loopPortaoA` ou loop compartilhado), falhar a célula/lote se `p4_gate.ok == false` (inclusive na última célula).
2. **Fechar o atalho de falso verde no contrato de no-op curto (`GraniteE6R1Bench.kt` / `GraniteT400PipelineGate.kt`):**
   - **Proibido** converter `!pipelineEfetivo` (`pipeline_nao_efetivo`) ou `pipelinePrefetch.length() == 0` (`sem_prefetch`) em `NoOpLegitimo` (verde) quando `pipelineRequested=true`.
   - Restringir `NoOpLegitimo` a um **catálogo fechado** de motivos estruturais de inelegibilidade do áudio emitidos pelo motor (ex.: áudio curto sem par de trechos T400 elegíveis, `frames_zero`, `trechos_insuficientes_p4`, etc.). Qualquer outro motivo (incluindo `sem_prefetch`, `pipeline_nao_efetivo` ou ausência de motivo com `pipelineRequested=true`) deve resultar em **`Falha`**.
   - Extrair a classificação (`classificarPassagemP4(...)`) como função pura compartilhada usada pela bancada e pelos testes.
3. **Contagem pura sem envelope legado + testes no caminho real:**
   - Remover `pipelineAcIv` (envelope legado) de `acCountPassagem`: usar apenas os intervalos nativos puros (`pipelineEncIv` e `pipelineProjIv`).
   - Escrever testes RED contra a base R89 provando: (a) plano B com `portao_a_explicito=true` falha na admissão real; (b) `pipelineRequested=true` com `prefetch=0` ou `!pipelineEfetivo` hoje gera falso verde; (c) `pipelineEncIv=0, pipelineProjIv=0, pipelineAcIv>0` hoje satisfaz `acCount>0`.
   - Escrever testes GREEN exercendo a **admissão real** com o JSON real de `e7r90-b01-portao-B.json` (`portao_b_explicito: true`), rejeição de `portao_a_explicito + portao_b_explicito` simultâneos, rejeição de `pipeline_projector_intra_op` fora de `{1, 2}`, falha na segunda célula quando `p4_gate.ok=false`, e reprovação de `sem_prefetch`/`pipeline_nao_efetivo`.

## 3. Build, pacote operacional B e entrega

- Gerar `E7-R90-candidato.apk` em `D:/Projetos/granite-lab/build/E7-R90-resultados-20261128/` com auditoria das 3 `.so` (ORT/JNI byte a byte vs pins R85). **Não instalar.**
- Atualizar o plano seco `e7r90-b01-portao-B.json` (com `portao_b_explicito: true`, sem `portao_a_explicito`, `pipeline_t400=true`, `pipeline_projector_intra_op=1`, nonce seco), `pins-R90.json` e `verificar-plano-R90.py` (rejeitando `portao_a_explicito` no plano B, chaves duplicadas, pins divergentes e grafias A/B da errata R83), rodando a suíte negativa.
- Entregar brutos em `D:/Projetos/granite-lab/build/E7-R90-resultados-20261128/`, relatório em `docs/especialista/granite/relatorios/E7-R90-RELATORIO.md`, evidências em `docs/especialista/granite/evidencias/E7-R90/` (diff, XMLs RED/GREEN, pacote operacional, `E7-R90-report.json` schema v3 + `FormatChecker` positivo e negativo `bloqueada_para_campo`, manifesto `E7-R90-SHA256.txt` com JSON na primeira linha e Markdown + pacote operacional cobertos).

UTF-8 estrito. **Compilado ≠ testado com dublês ≠ medido no Android.** Portão B segue bloqueado para campo.
