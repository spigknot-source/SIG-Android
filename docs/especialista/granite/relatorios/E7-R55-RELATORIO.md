# Granite E7 R55 — bancada BASIC×EXTENDED com 1 run pronta, sem campo

**25/11/2026 · F10 · tentativa `E7-R55-20261125` · status: concluída para revisão (bancada + APK selado, sem campo).**
Ordem: [PROMPT-GRANITE-E7-R55-20261125.md](../prompts/PROMPT-GRANITE-E7-R55-20261125.md) ·
[parecer R54](../pareceres/PARECER-E7-R54-20261125.md) ·
[relatório R54](E7-R54-RELATORIO.md).
**Somente PC + build local de bancada, zero ADB** (nenhuma consulta/sonda no aparelho, nenhum APK em campo, nenhum SIG, sem repetir profiling/corpus/F01, sem ORT-CPU/A8/HTP-SEG/CABEÇA, sem F01/CPU-2F/Vulkan/E8/E9, sem ARM64 executado).
Raiz isolada `D:/Projetos/granite-lab/build/E7-R55-resultados-20261125/`; controle A e R54 preservados (A é o padrão). CPU-2F arquivado — não instalado, não retomado.

## 0. Abertura — BASIC×EXTENDED com run pronto, H1 intacto, perfil segue sem medida ARM64

| Pergunta | Resposta |
|---|---|
| **Base da sessão?** | **Controle E6-R23 / lab isolado R53, não sonda R50.** Snapshot `E6-R23-resultados-20261121/lab` copiado via R53 bit a bit; `GraniteEncoderTuning` intacto (diff vazio). |
| **Único delta de sessão?** | **`nivel=BASIC` (`BASIC_OPT`) ou `nivel=EXTENDED` (`EXTENDED_OPT`) no editor CPU via plano opt-in explícito.** `llmPara` H1 intacto (`nivel=null`⇒`BASIC_OPT`); `abrirEditorNivelIsolado` reusa `criarSessao` com `6T`, sem profiling/arena. |
| **Mantidos?** | **Sim.** Default `BASIC/6T`, pesos `int8b-blk128`, grafo `6bbefb7b…` + dados `9e7102e3…` originais, sem profiling/threads/arena/encoder/projetor/default sem plano. |
| **Plano opt-in?** | **`e7r55-editor-nivel-plan.json` nomeando `BASIC` ou `EXTENDED` explicitamente.** Sem plano, H1 permanece BASIC; `ALL`/8 threads/outro grafo/S145/outro nível recusados antes de abrir (`aberturas=0`, `runs=0`). |
| **Prova host com dublê?** | **Sim.** Sem plano H1 segue `BASIC`; braço `BASIC` seleciona `BASIC_OPT` e roda 1 run por forma (S89→S130); braço `EXTENDED` seleciona `EXTENDED_OPT` e roda 1 run por forma; `open_ms`/`run_ms` separados (`7.0`/`7.0`); `VmHWM` ausente/inválido/acima do teto reprova e impede a próxima forma. Nenhum teste só-imprime-constante. |
| **APK de bancada novo?** | **Gerado e selado, não instalado.** `:app:assembleDebug` → `E7-R55-apk-nivel.apk` (11.232.091 B, SHA `490a354554e295acdfda445bd67e01d96e5ad3517bf2f0be1e8fc72eaa6954abe`, `e2r17` v12/`e6r23`, `arm64-v8a`); zero ADB, sem campo. **R53 não serve de base (só open, recusava BASIC).** |
| **Campo executado?** | **Não executado (correto).** Sem nova janela e sem aprovação do APK exato: 0 sessões, 0 forwards, 0 perfis no aparelho. Triagem (≥8% no `llm.run` não instrumentado) **não medida** por ordem. |

**Decisão:** sem dado ARM64 novo, nenhuma ablação é justificada. O próximo passo continua sendo a bancada validada aqui, com medição em ordem própria — **somente com ordem posterior, janela confirmada e APK exato R55 aprovado**. Nada autoriza aparelho ou APK experimental.

## 1. Delta E6-R23/R53→R55 (só nível+run; bancada não redesenhada)

- **Pinos:** herdados da R53/R50 corrigida (S89-embeds `…949922864…`, S130-pos `…904e5a77…` 64 hex); fonte única `GraniteE7R55Sonda.kt`; teste lê as constantes Kotlin e compara com o SHA dos 4 arquivos físicos (18/18 GREEN contra os arquivos, não cópias fabricadas).
- **Resolução:** `resolverNivel(null)`=BASIC (H1); `resolverNivel("BASIC")`=BASIC (controle explícito); `resolverNivel("EXTENDED")`=EXTENDED; outro (incluindo ALL) lança; `optLevelPara` usa o mesmo `Nivel.paraOrt()` do motor.
- **Isolamento + run:** `executarForma` valida plano+entrada antes de abrir, abre 1× via dublê/motor, roda exatamente 1× `llm.run` não instrumentado, zero encoder/projetor, fecha sempre, `open_ms`/`run_ms` separados, `VmHWM` com portão e `break`; recibo com nível/optLevel/`open_ms`/`run_ms`/`vmhwm_kib`/`saida_sha`. `executarBancada` percorre S89→S130 no mesmo processo.
- **Orçamento mantido:** por braço, até 2 formas (S89→S130), até 2 aberturas + 2 runs no total, sem encoder/projetor/run instrumentado/retries/profiling.

## 2. Custódia e limitações

- Preservados: E6-R23, R43–R54, controle A (padrão), F01, modelos, APK controle `e6r23/12`, APK R53 (`e1d1e69c…`, não serve de base), APK R50 (`484c3874…`, não serve de base), Lab de referência e todas as evidências anteriores; raiz nova E7-R55; pesos grandes por caminho/tamanho/SHA (sem cópia).
- Entregue em `evidencias/E7-R55/`: identidades/SHAs, nível implementado, portão/build, diagnóstico (não executado), Kotlin/diff/build/APK, plano futuro, teste de entradas + saída, 13+2 testes JVM + XMLs, JSON schema v3 + `FormatChecker` e manifesto com o JSON na primeira linha, incluindo este Markdown.
- Limitações: host x86 ≠ ARM64; testes provam resolução/ciclo de vida/roteamento/pinos/abertura+run/VmHWM, não paridade/ganho/RSS; bancada pronta/compilada ≠ medida; campo Android **não executado** (nunca zero como métrica); `GraniteE2R13EditorBridgeTest` excluído da suite (fixture `../../host` ausente, mesma exclusão R47/R49/R50/R53).
- Instalar o APK R55 no futuro **substituiria** o Lab existente (mesmo `applicationId`); plano futuro explica como preservar o controle (backup APK + `getExternalFilesDir` + reinstalar controle); **troca não feita**.

## 3. Evidências

[Identidades/SHAs](../evidencias/E7-R55/E7-R55-IDENTIDADES-SHAS.md) ·
[Nível implementado](../evidencias/E7-R55/E7-R55-NIVEL-IMPLEMENTADO.md) ·
[Portão/build](../evidencias/E7-R55/E7-R55-PORTAO-BUILD.md) ·
[Diagnóstico (não executado)](../evidencias/E7-R55/E7-R55-DIAGNOSTICO.md) ·
[Kotlin/diff/build/APK](../evidencias/E7-R55/E7-R55-KOTLIN-DIFF.md) ·
[Plano futuro](../evidencias/E7-R55/E7-R55-PLANO-NIVEL.md) ·
[Teste entradas](../evidencias/E7-R55/E7-R55-test-entradas.py) ·
[Saída entradas](../evidencias/E7-R55/E7-R55-test-entradas-saida.txt) ·
[Relatório JSON](../evidencias/E7-R55/E7-R55-report.json) ·
[Validação](../evidencias/E7-R55/E7-R55-report-validation.txt) ·
[Manifesto](../evidencias/E7-R55/E7-R55-SHA256.txt)

Devolvido para parecer. **Nada autoriza aparelho ou APK além da bancada selada.**
