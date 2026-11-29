# Granite E7 R46 — CPU-2F qualificado no host; piloto desenhado, não autorizado

**25/11/2026 · F10 · tentativa `E7-R46-20261125` · status: concluída para revisão
(host + integração Kotlin corrigida + APK de bancada selado, sem campo).**
Ordem: [PROMPT-GRANITE-E7-R46-20261125.md](../prompts/PROMPT-GRANITE-E7-R46-20261125.md) ·
[parecer R45](../pareceres/PARECER-E7-R45-20261125.md) ·
[plano E7](../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md) ·
[relatório R45](E7-R45-RELATORIO.md).
**Somente PC + build local de bancada; zero ADB** (nenhuma consulta/sonda no
aparelho, nenhum APK em campo, nenhum SIG, sem repetir profiling/corpus, sem
ORT-CPU/A8/HTP-SEG/CABEÇA, sem F01, sem ARM64, sem E8/E9).
Raiz isolada `D:/Projetos/granite-lab/build/E7-R46-resultados-20261125/`;
R45 e controle A preservados (A é o padrão). Build local permitido; nada instalado
ou executado em campo (exigiria ordem, janela e aprovação próprias).

## 0. Abertura — os 3 achados da R45 viraram GREEN, com caminho Kotlin provado

| Pergunta | Resposta |
|---|---|
| **Pico lógico subcontado (parecer R45) corrigido?** | **Sim (host).** RED reproduzido no Kotlin chamado pelo Lab: pico 22716 omitia o staging simultâneo (mínimo 24216). GREEN: `pico(lote+staging+trabalho)` com igualdade exata; bytes lógicos ≠ temporários (teto explícito) ≠ RSS (não medido). |
| **Verificação tardia/redundante de staging corrigida?** | **Sim (host).** `estimarBytes` (Long saturante) rejeita com `ErroTeto` ANTES de `preparar` alocar; engine pré-verifica `s` antes de `FloatArray`. No GREEN, o teste achou e selou ainda um overflow com `s` hostil. |
| **Dois caminhos de falha na limpeza unificados?** | **Sim (host).** RED: primária substituída (`expected:<falha [ediçã]o> but was:<falha [fechament]o>`) e encoder nunca tentado (`enc=0/proj=1`). GREEN: primária preservada + `suppressed`, tentativas independentes, bloqueio até `confirmarLimpeza`/`release()`. |
| **Há caminho Kotlin real ou só espelho?** | **Caminho real.** `GraniteLabActivity.runBench` → `GraniteLabBench.readSessions` + `decidirCpu2f` (delegado ao dispatcher puro testado) → `transcribeFile` (A, omitida/false) ou `transcribeFileCpu2f` (CPU-2F, `true` explícito); mesmo APK (`apk_sha256`). 24/24 JVM no Kotlin chamado pelo Lab; 2 WAVs do recorte = 2 aberturas de editor. |
| **Runner obedece o plano?** | **Sim (host, dublês).** RED: 4/4 defeitos R45 reproduzidos (5 IDs externos aceitos, reserva `w` com 1 linha, repetição após reinício). GREEN 26/26: plano `be9e6a96…` fixo, 4 lançamentos, reserva append com 4 linhas, sem repetição após reinício, paradas em recibo/paridade/`VmHWM` (teto 3.145.728 KiB, margem 2.867 MiB). |
| **APK de bancada?** | **Gerado e selado, não instalado.** `:app:assembleDebug` → `app-debug.apk` (10.919.116 B, SHA `E74B3278…`); sem ADB, sem campo. |
| **O que segue sem prova?** | Paridade end-to-end (logits/IDs/texto), latência e RSS Android; ganho ≥4,5 s; perfil ARM64 original (ordem separada). Texto do backend falso NÃO é paridade. |

## 1. RED no Kotlin chamado pelo Lab (preservado)

`E7-R46-test-kotlin-RED-saida.txt` + `E7-R46-test-kotlin-RED.xml`: 3/3 falharam
como esperado na base R45 (pico 22716 vs 24216; primária substituída; encoder
não tentado). Sem tocar em R45, SIG ou Lab de referência além dos hunks selados.

## 2. Correção e integração (só bancada, opt-in)

- **Orquestrador** (`final-R46-GraniteCpu2fOrchestrator.kt`, diff +222/−31):
  pico simultâneo, `TEMP_MAX_BYTES`, `estimarBytes` pré-alocação, limpeza
  unificada com `limpezaPendente`/`confirmarLimpeza`. Reaproveita a política R45;
  recorte em 1 lote; 8 trechos / 8 MiB / 2 MiB + tetos de staging/trabalho.
- **Engine** (só bloco CPU-2F, diff +111/−10): pré-checagem de `s` antes de
  `FloatArray`, `CPU2F_TEMP_MAX_BYTES`, fechamentos independentes sem liberar
  referência em falha, `cpu2fLimpezaPendente` até `release()`, recibos
  `abrir_editor`/`run`/`purge`/`primeiro-texto` separados. Nenhum
  `transcribeFile*` existente alterado; H1-A preservado.
- **Bench + dispatcher** (diff +4/−2; `GraniteCpu2fPlano.kt` novo): decisão
  `cpu2f` delegada ao puro testado; default A por construção.
- **Gates**: 24/24 JVM host (17 orquestrador + 7 plano); 26/26 runner com dublês;
  `compileDebugKotlin` núcleo+app `BUILD SUCCESSFUL`; `assembleDebug` OK.
  Backend falso/dublês = ciclo de vida e orquestração (não modelo/ganho/RSS).

## 3. Piloto futuro: plano congelado, não despacho

`E7-R46-plano-R46.json` (SHA `be9e6a96…`, `E7-R46-PLANO-PILOTO-8WAVs.md`): 4
lançamentos únicos A→CPU-2F/CPU-2F→A, 1 célula `jobs`/`runs=2` por lançamento,
até 8 WAVs, mesmo APK, nonce `20261125-E7R46`, `VmHWM` teto 3.145.728 KiB e margem
2.867 MiB. Gates futuros (≥4,5 s no 2º WAV, paridade exata, pico com folga,
primeiro parcial separado) **não executados**. A amarração APK concreto ×
identidade do plano ocorre na ordem de campo, com janela e aprovação separadas
do APK. Sem isso, nenhum despacho.

## 4. Custódia e limitações

- Preservados: R45, controle A (padrão), F01, modelos, Lab de referência e
  evidências anteriores; raiz nova; bases R45 reconstruídas por reversão exata e
  revalidadas pelos pinos (script `E7-R46-selar-base-diffs.py`).
- Entregue em `evidencias/E7-R46/`: RED/GREEN Kotlin e runner, fontes/diffs,
  testes, logs, plano canônico e SHA do APK, JSON schema v3 + `FormatChecker` e
  manifesto com o JSON na primeira linha de hashes, incluindo o Markdown.
- Limitações: backend falso = ciclo de vida (não paridade/ganho/RSS); host
  x86 ≠ ARM64; `llm.run` sem instrumento dedicado; sem APK em campo; sem
  ORT-CPU/A8/HTP-SEG/CABEÇA.

## 5. Evidências

[Contrato/testes](<../evidencias/E7-R46/E7-R46-CPU2F-CONTRATO-TESTES.md>) ·
[Kotlin/diff/build/APK](<../evidencias/E7-R46/E7-R46-KOTLIN-DIFF.md>) ·
[Plano piloto](<../evidencias/E7-R46/E7-R46-PLANO-PILOTO-8WAVs.md>) ·
[Relatório JSON](<../evidencias/E7-R46/E7-R46-report.json>) ·
[Validação](<../evidencias/E7-R46/E7-R46-report-validation.txt>) ·
[Manifesto](<../evidencias/E7-R46/E7-R46-SHA256.txt>)

Devolvido para parecer. **Nada autoriza aparelho ou APK experimental.**
