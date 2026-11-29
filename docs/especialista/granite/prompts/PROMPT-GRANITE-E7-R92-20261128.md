# Granite Lab — E7 R92: corrigir ativação de P4 sem cauda T200 (`caudaAntecipada == null`) no PC

Primeiro crie `todo_write`: copiar árvore R90; escrever testes RED para P4 sem cauda T200; corrigir ativação de `pipelineAtivo` e cauda opcional em `GraniteNarEngine.kt`; rodar JVM + build; atualizar pacote operacional B e suíte negativa; selar incluindo o Markdown no manifesto. **F10 · tentativa `E7-R92-20261128` · SOMENTE PC, ZERO ADB.** Nenhum comando `adb` (nem `adb devices`), nenhuma instalação, nenhuma trava de aparelho, nenhum acesso ao OnePlus 15 ou ao Whisper. Leia o [parecer R91](<../pareceres/PARECER-E7-R91-20261128.md>).

## 1. Base e preservação

- Partir da árvore R90 (`D:/Projetos/granite-lab/build/E7-R90-resultados-20261128/lab-isolado/`), copiando para `D:/Projetos/granite-lab/build/E7-R92-resultados-20261128/lab-isolado/` **sem modificar** R84–R91 nem o SIG de produção (remover `build/`, `.gradle/`, `.kotlin/` reciclados antes do build).
- Preservar intactos: `GraniteEncoderTuning.kt`, `.so` ORT/JNI (`f1caf544…7a32c`, `2483a05b…0c6e`), o contrato do **portão A** homologado na R88, a admissão B (`portao_b_explicito`), o catálogo fechado `NOOP_LEGITIMO_ESTRUTURAL`, `awaitFutureComPrazo`, a contagem pura `acCountPassagem` e todos os testes R81–R90 verdes.
- **Portão B continua bloqueado para campo** nesta rodada (não instalar o APK gerado).

## 2. Correção cirúrgica em `GraniteNarEngine.kt` (TDD: RED → GREEN)

1. **Desacoplar `pipelineAtivo` de `caudaAntecipada != null` (`GraniteNarEngine.kt:2736`):**
   - Calcular `naoCaudaPipe` antes da decisão: se `planoP1.caudaAntecipada == null`, são todos os trechos ordenados; caso contrário, os trechos com `index != caudaAntecipada`.
   - Extrair função pura compartilhada (ex.: `GraniteT400PipelineGate.deveAtivarPipelineT400(debugPipelineT400, naoCaudaCount)`): ativa P4 quando `debugPipelineT400 == true` e `naoCaudaCount >= 2`, **independentemente de existir ou não cauda T200**.
   - Tornar `caudaIdxPipe: Int? = planoP1.caudaAntecipada` opcional dentro do bloco `if (pipelineAtivo)` e executar o bloco final da cauda antecipada (`GraniteNarEngine.kt:3239-3284`) **somente quando `caudaIdxPipe != null`** (em áudio 100 % T400 como `de_de_1512`, todos os 5 trechos rodam no laço principal com prefetch/overlap, sem erro de cauda ausente).
2. **No-op estrutural explícito quando realmente inelegível (`naoCaudaCount < 2`):**
   - Quando `debugPipelineT400 == true` e `pipelineAtivo == false` (áudio curto com `< 2` trechos não-cauda), emitir dreno/motivo estrutural explícito do catálogo (`trechos_insuficientes_p4`) e `pipeline_resumo` com `pipeline_t400: false`, distinguindo áudio curto de falha de ativação.
   - Garantir que em áudio 100 % T400 com `≥ 2` trechos (`de_de_1512`: 5 trechos, `cauda = -1`), `pipelineAtivo` seja `true` e o `pipeline_resumo` reporte `pipeline_t400: true`.
3. **Testes RED → GREEN no caminho real:**
   - RED contra a base R90 provando que um áudio de 5 trechos T400 com `caudaAntecipada == null` hoje deixa `pipelineAtivo == false`.
   - GREEN cobrindo: (a) 5 trechos T400 sem cauda (`cauda == null`) ativa P4 (`deveAtivarPipelineT400 == true`, `naoCauda.size == 5`, etapa de cauda ignorada sem `NullPointerException`); (b) 5 trechos com cauda T200 (`cauda == 4`, caso `de_de_1520`) mantém o comportamento P1+P4 com `naoCauda.size == 4` e cauda executada ao fim; (c) áudio curto com 1 trecho (`naoCaudaCount < 2`) mantém `pipelineAtivo == false` com motivo estrutural `trechos_insuficientes_p4` aceito pelo catálogo fechado; (d) `debugPipelineT400 == false` permanece `false` (portão A intocado).

## 3. Build, pacote operacional B e entrega

- Gerar `E7-R92-candidato.apk` em `D:/Projetos/granite-lab/build/E7-R92-resultados-20261128/` com auditoria das 3 `.so` (ORT/JNI byte a byte vs pins R85; `heap.so` só build-id). **Não instalar.**
- Atualizar `e7r92-b01-portao-B.json` (`portao_b_explicito: true`, sem `portao_a_explicito`, `pipeline_t400=true`, `pipeline_projector_intra_op=1`, nonce seco), `pins-R92.json` e `verificar-plano-R92.py` (RC 0, `campo_habilitado=False`, suíte negativa 14/14).
- Entregar brutos em `D:/Projetos/granite-lab/build/E7-R92-resultados-20261128/`, relatório em `docs/especialista/granite/relatorios/E7-R92-RELATORIO.md`, evidências em `docs/especialista/granite/evidencias/E7-R92/` (diff, XMLs RED/GREEN, pacote operacional, `E7-R92-report.json` schema v3 + `FormatChecker` positivo e negativo `bloqueada_para_campo`, manifesto `E7-R92-SHA256.txt` com JSON na primeira linha e **obrigatório incluir `relatorios/E7-R92-RELATORIO.md`**).

UTF-8 estrito. **Compilado ≠ testado com dublês ≠ medido no Android.** Portão B segue bloqueado para campo.
