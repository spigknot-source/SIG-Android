# Granite E7 R53 — editor EXTENDED opt-in preparado, sem campo

**25/11/2026 · F10 · tentativa `E7-R53-20261125` · status: concluída para revisão (preparo + APK selado, sem campo).**
Ordem: [PROMPT-GRANITE-E7-R53-20261125.md](../prompts/PROMPT-GRANITE-E7-R53-20261125.md) ·
[parecer R52](../pareceres/PARECER-E7-R52-20261125.md) ·
[relatório R52](E7-R52-RELATORIO.md).
**Somente PC + build local de bancada, zero ADB** (nenhuma consulta/sonda no aparelho, nenhum APK em campo, nenhum SIG, sem repetir profiling/corpus/F01, sem ORT-CPU/A8/HTP-SEG/CABEÇA, sem F01/CPU-2F/Vulkan/E8/E9, sem ARM64 executado).
Raiz isolada `D:/Projetos/granite-lab/build/E7-R53-resultados-20261125/`; controle A e R52 preservados (A é o padrão). CPU-2F arquivado — não instalado, não retomado.

## 0. Abertura — EXTENDED opt-in pronto, H1 intacto, perfil segue sem medida ARM64

| Pergunta | Resposta |
|---|---|
| **Base da sessão?** | **Controle E6-R23, não sonda R50.** Snapshot `E6-R23-resultados-20261121/lab` copiado bit a bit; `GraniteEncoderTuning` intacto (diff vazio). |
| **Única mudança de sessão?** | **`nivel=EXTENDED` (`EXTENDED_OPT`) no editor CPU via plano opt-in.** `llmPara` H1 intacto (`nivel=null`⇒`BASIC_OPT`); `abrirEditorNivelIsolado` reusa `criarSessao` com `EXTENDED/6T`, sem profiling/arena. |
| **Mantidos?** | **Sim.** Default `BASIC/6T`, pesos `int8b-blk128`, grafo `6bbefb7b…` + dados `9e7102e3…` originais, sem profiling/threads/arena/encoder/projetor/default sem plano. |
| **Plano opt-in?** | **`e7r53-editor-nivel-plan.json` nomeando `EXTENDED` explicitamente.** Sem plano, H1 permanece BASIC; `ALL`/8 threads/outro grafo/S145 recusados antes de abrir (`aberturasEditor=0`). |
| **Prova host com dublê?** | **Sim.** Default BASIC/`BASIC_OPT`; plano EXTENDED→`EXTENDED_OPT` (dublê registra nível, 1/0/0, recibo `ok`); inválido recusa sem abrir. Nenhum teste só-imprime-constante. |
| **APK de bancada novo?** | **Gerado e selado, não instalado.** `:app:assembleDebug` → `E7-R53-apk-nivel.apk` (11.211.971 B, SHA `e1d1e69c…`, `e2r17` v12/`e6r23`, `arm64-v8a`); zero ADB, sem campo. **R50 não serve de base.** |
| **Campo executado?** | **Não executado (correto).** Sem nova janela e sem aprovação do APK exato: 0 sessões, 0 forwards, 0 perfis no aparelho. Triagem (≥8% no `llm.run` não instrumentado) **não medida** por ordem. |

**Decisão:** sem dado ARM64 novo, nenhuma ablação é justificada. O próximo passo continua sendo o preparo validado aqui, com medição de triagem em ordem própria — **somente com ordem posterior, janela confirmada e APK exato R53 aprovado**. Nada autoriza aparelho ou APK experimental.

## 1. Delta E6-R23→R53 (só nível; bancada não redesenhada)

- **Pinos:** herdados da R50 corrigida (S89-embeds `…949922864…`, S130-pos `…904e5a77…` 64 hex); fonte única `GraniteE7R53Sonda.kt`; teste lê as constantes Kotlin e compara com o SHA dos 4 arquivos físicos (18/18 GREEN contra os arquivos, não cópias fabricadas).
- **Resolução:** `resolverNivel(null)`=BASIC (H1); `resolverNivel("EXTENDED")`=EXTENDED; outro (incluindo ALL) lança; `optLevelPara` usa o mesmo `Nivel.paraOrt()` do motor.
- **Isolamento:** `executarAbertura` valida plano+entrada antes de abrir, abre 1× via dublê/motor, zero encoder/projetor, fecha sempre, recibo com nível/optLevel; `VmHWM` acima do teto reprova.
- **Orçamento mantido:** até 2 formas (S89→S130), até 2 aberturas no total, sem encoder/projetor/run/retries/profiling.

## 2. Custódia e limitações

- Preservados: E6-R23, R43–R52, controle A (padrão), F01, modelos, APK controle `e6r23/12`, APK R50 (`484c3874…`, não serve de base), Lab de referência e todas as evidências anteriores; raiz nova E7-R53; pesos grandes por caminho/tamanho/SHA (sem cópia).
- Entregue em `evidencias/E7-R53/`: identidades/SHAs, nível implementado, portão/build, diagnóstico (não executado), Kotlin/diff/build/APK, plano futuro, teste de entradas + saída, 8+2 testes JVM + XMLs, JSON schema v3 + `FormatChecker` e manifesto com o JSON na primeira linha, incluindo este Markdown.
- Limitações: host x86 ≠ ARM64; testes provam resolução/ciclo de vida/roteamento, não paridade/ganho/RSS; preparo pronto/compilado ≠ medido; campo Android **não executado** (nunca zero como métrica); `GraniteE2R13EditorBridgeTest` excluído da suite (fixture `../../host` ausente, mesma exclusão R47/R49/R50).
- Instalar o APK R53 no futuro **substituiria** o Lab existente (mesmo `applicationId`); plano futuro explica como preservar o controle (backup APK + `getExternalFilesDir` + reinstalar controle); **troca não feita**.

## 3. Evidências

[Identidades/SHAs](../evidencias/E7-R53/E7-R53-IDENTIDADES-SHAS.md) ·
[Nível implementado](../evidencias/E7-R53/E7-R53-NIVEL-IMPLEMENTADO.md) ·
[Portão/build](../evidencias/E7-R53/E7-R53-PORTAO-BUILD.md) ·
[Diagnóstico (não executado)](../evidencias/E7-R53/E7-R53-DIAGNOSTICO.md) ·
[Kotlin/diff/build/APK](../evidencias/E7-R53/E7-R53-KOTLIN-DIFF.md) ·
[Plano futuro](../evidencias/E7-R53/E7-R53-PLANO-NIVEL.md) ·
[Teste entradas](../evidencias/E7-R53/E7-R53-test-entradas.py) ·
[Saída entradas](../evidencias/E7-R53/E7-R53-test-entradas-saida.txt) ·
[Relatório JSON](../evidencias/E7-R53/E7-R53-report.json) ·
[Validação](../evidencias/E7-R53/E7-R53-report-validation.txt) ·
[Manifesto](../evidencias/E7-R53/E7-R53-SHA256.txt)

Devolvido para parecer. **Nada autoriza aparelho ou APK além do preparo selado.**
