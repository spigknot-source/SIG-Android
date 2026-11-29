# Granite E7 R47 — caminho H1 opt-in CPU-2F testado no host; piloto desenhado, não autorizado

**25/11/2026 · F10 · tentativa `E7-R47-20261125` · status: concluída para revisão
(host + integração H1 via orquestrador + APK de bancada selado, sem campo).**
Ordem: [PROMPT-GRANITE-E7-R47-20261125.md](../prompts/PROMPT-GRANITE-E7-R47-20261125.md) ·
[parecer R46](../pareceres/PARECER-E7-R46-20261125.md) ·
[plano E7](../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md) ·
[relatório R46](E7-R46-RELATORIO.md).
**Somente PC + build local de bancada; zero ADB** (nenhuma consulta/sonda no
aparelho, nenhum APK em campo, nenhum SIG, sem repetir profiling/corpus, sem
ORT-CPU/A8/HTP-SEG/CABEÇA, sem F01, sem ARM64, sem E8/E9).
Raiz isolada `D:/Projetos/granite-lab/build/E7-R47-resultados-20261125/`;
R43–R46 e controle A preservados (A é o padrão). Build local permitido; nada instalado
ou executado em campo (exigiria ordem, janela e aprovação próprias).

## 0. Abertura — H1 real ligado ao orquestrador R46, com prova host

| Pergunta | Resposta |
|---|---|
| **Base H1 identificada (parecer R46 §1)?** | **Sim.** Snapshot E6-R23 `D:/Projetos/granite-lab/build/E6-R23-resultados-20261121/lab`
(APK e6r23/12 SHA f4bc…), `GraniteE6R1Bench` + `jobs`, política A R43 (HTP estrito,
runs=2, 8 s/2 s T400/T200, projetor CPU, W8 BASIC/6T, PRESERVE). |
| **Orquestrador chamado no caminho real (§2)?** | **Sim (host).** `transcribeFileCpu2fH1` delega a
`GraniteCpu2fOrchestrator.transcrever` como implementação chamada (não espelho).
Fonte preguiçosa (frontend 1x, sem re-preparo no flush), purge real com retorno,
PRESERVE, liberações em finally, pico lote+staging+trabalho, timer só llm.run. |
| **Plano efetivo com SHAs reais (§3)?** | **Sim.** `plano-R47.json` SHA 325b6fb7… com APK
5641B48F… (11.217.729 B, bancada, não instalado) e WAV R40 2da798… fixados.
Runner R46 como base, 4 lançamentos jobs/runs=2 A→CPU-2F/CPU-2F→A, sem retry,
gates recibo/reserva/pico. 26/26 + RED 4/4. Não despachado. |
| **APK de bancada?** | **Gerado e selado, não instalado.** `:app:assembleDebug` →
`app-debug.apk` (11.217.729 B, SHA `5641B48F…`); sem ADB, sem campo. |
| **O que segue sem prova?** | Paridade end-to-end (logits/IDs/texto), latência e RSS Android; ganho ≥4,5 s;
perfil ARM64 original (ordem separada). Backend falso/dublês NÃO são paridade. |

## 1. Correção H1 (preservado R43–R46)

- **Adapter** (`GraniteE6R1Cpu2fH1.kt`, novo): decidir via dispatcher R46,
  executarJobs (mesmo adaptador da bancada e dos testes), comporPreserve (joinAll
  PRESERVE), transcreverComOrquestrador (ordem + PRESERVE, sanidade com espaço-join).
- **Engine H1** (diff +330): H1Cru, prepararH1 (frontend/bucket/encoder/projector/
  interleave/copyEmbedding + pré-checagem nucleoEst), editarH1 (llm.run isolado +
  CAPTURE llm_run + finally), Sessoes reais (purge real applied+ms+CAPTURE,
  abrir/fechar com identidade), transcribeFileCpu2fH1 (timeline com política H1,
  fonte preguiçosa, PRESERVE fixo). Nenhum transcribeFile existente alterado; H1-A intacto.
- **Bench H1** (diff +43/-23): opt-in `cpu2f` via decidir, require PRESERVE, branch
  A/cpu2fH1 no loop runs, recibo `cpu2f`. Default A por construção.
- **Gates:** 252/252 JVM host (9 H1 novo + 17 orquestrador + 7 plano + H1-A 219);
  26/26 runner com dublês; `compileDebugKotlin` núcleo+app `BUILD SUCCESSFUL`;
  `assembleDebug` OK. Backend falso/dublês = ciclo de vida e orquestração.

## 2. Piloto futuro: plano efetivo, não despacho

`plano-R47.json` (SHA `325b6fb7…`, `E7-R47-PLANO-PILOTO-8WAVs.md`): 4 lançamentos
únicos A→CPU-2F/CPU-2F→A, 1 célula `jobs`/`runs=2` por lançamento, até 8 WAVs,
mesmo APK (SHA 5641B48F…), WAV R40 SHA 2da798…, nonce `20261125-E7R47`, `VmHWM`
teto 3.145.728 KiB e margem 2.867 MiB. Gates futuros (≥4,5 s no 2º WAV, paridade
exata, pico com folga, primeiro parcial separado) **não executados**. Amarração APK
concreto × identidade do plano ocorre na ordem de campo, com janela e aprovação
separadas. Sem isso, nenhum despacho.

## 3. Custódia e limitações

- Preservados: E6-R23 (base H1), R43–R46, controle A (padrão), F01, modelos, Lab de
  referência e evidências anteriores; raiz nova; bases reconstruídas e revalidadas
  pelos pinos (`E7-R47-BASE-HASHES.txt`).
- Entregue em `evidencias/E7-R47/`: adapter/engine/bench/orquestrador/plano finais,
  bases E6-R23/R46, diffs, testes H1/orch/plano + logs, plano efetivo + SHA, runner
  + testes (RED 4/4 + GREEN 26/26), build/APK logs + SHA, JSON schema v3 +
  `FormatChecker` e manifesto com o JSON na primeira linha, incluindo o Markdown.
- Limitações: backend falso = ciclo de vida (não paridade/ganho/RSS); host
  x86 ≠ ARM64; `llm.run` com instrumento dedicado só no H1-CPU2F (CAPTURE llm_run);
  sem APK em campo; sem ORT-CPU/A8/HTP-SEG/CABEÇA.
- Excluído do build host: `GraniteE2R13EditorBridgeTest` (fixture `../../host`
  ausente no layout main; E2R13 fora do escopo H1 R47).

## 4. Evidências

[Contrato/testes](<../evidencias/E7-R47/E7-R47-CPU2F-CONTRATO-TESTES.md>) ·
[Kotlin/diff/build/APK](<../evidencias/E7-R47/E7-R47-KOTLIN-DIFF.md>) ·
[Plano piloto](<../evidencias/E7-R47/E7-R47-PLANO-PILOTO-8WAVs.md>) ·
[Relatório JSON](<../evidencias/E7-R47/E7-R47-report.json>) ·
[Validação](<../evidencias/E7-R47/E7-R47-report-validation.txt>) ·
[Manifesto](<../evidencias/E7-R47/E7-R47-SHA256.txt>)

Devolvido para parecer. **Nada autoriza aparelho ou APK experimental. Mesmo verde
não autoriza campo: seria necessária ordem posterior, janela e aprovação do APK.
Ganho, paridade e RSS Android permanecem não medidos.**
