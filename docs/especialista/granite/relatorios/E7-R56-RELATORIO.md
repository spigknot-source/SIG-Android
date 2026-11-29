# Granite E7 R56 — A/B BASIC×EXTENDED em 4 células pronto, sem campo

**25/11/2026 · F10 · tentativa `E7-R56-20261125` · status: concluída para revisão (bancada + APK selado, sem campo).**
Ordem: [PROMPT-GRANITE-E7-R56-20261125.md](../prompts/PROMPT-GRANITE-E7-R56-20261125.md) ·
[parecer R55](../pareceres/PARECER-E7-R55-20261125.md) ·
[relatório R55](E7-R55-RELATORIO.md).
**Somente PC + build local de bancada, zero ADB** (nenhuma consulta/sonda no aparelho, nenhum APK em campo, nenhum SIG, sem repetir profiling/corpus/F01, sem ORT-CPU/A8/HTP-SEG/CABEÇA, sem F01/CPU-2F/Vulkan/E8/E9, sem ARM64 executado).
Raiz isolada `D:/Projetos/granite-lab/build/E7-R56-resultados-20261125/`; controle A e R55 preservados (A é o padrão). CPU-2F arquivado — não instalado, não retomado.

## 0. Abertura — A/B em 4 células no caminho real, H1 intacto, perfil segue sem medida ARM64

| Pergunta | Resposta |
|---|---|
| **Base da sessão?** | **Controle E6-R23 / lab isolado R53→R55, não sonda R50.** Snapshot `E6-R23-resultados-20261121/lab` copiado via R55 bit a bit; `GraniteEncoderTuning` intacto (diff vazio). |
| **Único plano, um acionamento?** | **Sim: um plano com 4 células seladas `BASIC/S89→EXTENDED/S89→EXTENDED/S130→BASIC/S130` num único processo.** Reserva `batch_id`/nonce/SHA antes de abrir; mesmo nonce nunca reexecuta. Célula ausente/extra/duplicada/fora de ordem/nível inválido/outro grafo/S145/profiling/arena/outra contagem recusa com zero opens/runs. |
| **Mantidos?** | **Sim.** Default `BASIC/6T`, pesos `int8b-blk128`, ORT 1.29.0, `arm64-v8a`, 6T, grafo `6bbefb7b…` + dados `9e7102e3…` originais, pinos S89/S130 idênticos à R55, sem profiling/threads/arena/encoder/projetor/default sem plano. |
| **Relógio isolado?** | **Sim.** `run_ms` só em torno de `OrtSession.run` (tensores/mapa/saídas prontos via `SessaoReal.preparar`, fora do `run_ms`); custos distintos abrir +11 / preparar +13 / executar +17 / liberar-post +19 — nunca `7.0/7.0`. |
| **Parada do caminho real?** | **Sim.** Bench chama o MESMO coordenador dos dublês com `SessaoReal` (`sessao.run` real); parse estrito `^VmHWM:\s+(\d+)\s+kB$` (recusa `-1`/`+1`/zero/overflow/ausente/duplicata/malformado/unidade errada), teto 3.145.728 KiB com bloqueio inclusive na transição 1→2; fonte pré-célula (AC, ≤36 °C, delta <2 estrito); paridade = digest BASIC×EXTENDED da mesma forma, divergência bloqueia; qualquer falha bloqueia as subsequentes. |
| **Prova host?** | **Sim.** Sonda 30/30 + bench 10/10 + entradas 18/18 GREEN; core 272 (271 GREEN + 1 exclusão conhecida bridge); app 28/28 GREEN. |
| **APK de bancada novo?** | **Gerado e selado, não instalado.** `:app:assembleDebug` → `E7-R56-apk-ab.apk` (11.261.883 B, SHA `7b02c404599658f7954c02b888163d3f37e577772c4b208e4e2e5f4aebd277c0`, `e2r17` v12/`e6r23`, `arm64-v8a`); zero ADB, sem campo. **R55 não serve de base (um braço por despacho).** |
| **Campo executado?** | **Não executado (correto).** Sem nova janela e sem aprovação do APK exato: 0 sessões, 0 forwards, 0 perfis no aparelho. Triagem (≥8% no `run` limpo, sem dispersão) **não medida** por ordem. |

**Decisão:** sem dado ARM64 novo, nenhuma ablação é justificada. O próximo passo continua sendo a bancada validada aqui, com medição em ordem própria — **somente com ordem posterior, janela confirmada e APK exato R56 aprovado**. Nada autoriza aparelho ou APK experimental.

## 1. Delta E6-R23/R55→R56 (caminho real + relógio + parada; bancada não redesenhada)

- **Pinos:** herdados da R55/R53/R50 corrigida (S89-embeds `…949922864…`, S130-pos `…904e5a77…` 64 hex); fonte única `GraniteE7R56Sonda.kt`; teste lê as constantes Kotlin e compara com o SHA dos 4 arquivos físicos (18/18 GREEN contra os arquivos, não cópias fabricadas).
- **Coordenador puro:** `GraniteE7R56Sonda` (761 linhas, 35187 B) — valida o plano inteiro e os 4 arquivos físicos antes da primeira abertura, a partir da única cópia do plano efetivamente consumida; reserva nonce; lê fonte pré-célula; abre 1× e roda exatamente 1× `sessao.run` limpo por célula; fecha sessão e libera preparação em `finally`; `ok` só após portão e limpeza.
- **Caminho real:** `GraniteE7R56Bench` (449 linhas) chama o MESMO coordenador com `AmbienteReal`/`SessaoReal`; run único em `SessaoReal.executar` via `sessao.run`, preparar fora do run. Activity roteia E7R56 primeiro (depois E7R55→E7R53; H1 inalterado sem plano).
- **Orçamento mantido:** 4 células seladas, 4 opens/runs/closes, mesmo PID, 1 editor + 1 run por célula, sem warmup/retry, só `BASIC_OPT`×`EXTENDED_OPT`, sem encoder/projetor/run instrumentado/retries/profiling.

## 2. Custódia e limitações

- Preservados: E6-R23, R43–R55, controle A (padrão), F01, modelos, APK controle `e6r23/12`, APK R53 (`e1d1e69c…`, não serve de base), APK R50 (`484c3874…`, não serve de base), APK R55 (`490a3545…`, não serve de base — um braço), Lab de referência e todas as evidências anteriores; raiz nova E7-R56; pesos grandes por caminho/tamanho/SHA (sem cópia).
- Entregue em `evidencias/E7-R56/`: identidades/SHAs, A/B implementado, portão/build, diagnóstico (não executado), Kotlin/diff/build/APK, plano futuro, teste de entradas + saída, 30+10 testes JVM + XMLs, JSON schema v3 + `FormatChecker` e manifesto com o JSON na primeira linha, incluindo este Markdown.
- Limitações: host x86 ≠ ARM64; testes provam ordem selada/resolução/ciclo de vida/roteamento/pinos/abertura+run/relógios/VmHWM/fonte/paridade-digest/reserva-nonce, não paridade/ganho/RSS; bancada pronta/compilada ≠ medida; campo Android **não executado** (nunca zero como métrica); `GraniteE2R13EditorBridgeTest` excluído da suite (fixture `../../host` ausente, mesma exclusão R47/R49/R50/R53/R55).
- Instalar o APK R56 no futuro **substituiria** o Lab existente (mesmo `applicationId`); plano futuro explica como preservar o controle (backup APK + `getExternalFilesDir` + reinstalar controle + trava `.travas-e7/aparelho-100_108_27_64_5555.lock`); **troca não feita**.

## 3. Evidências

[Identidades/SHAs](../evidencias/E7-R56/E7-R56-IDENTIDADES-SHAS.md) ·
[A/B implementado](../evidencias/E7-R56/E7-R56-AB-IMPLEMENTADO.md) ·
[Portão/build](../evidencias/E7-R56/E7-R56-PORTAO-BUILD.md) ·
[Diagnóstico (não executado)](../evidencias/E7-R56/E7-R56-DIAGNOSTICO.md) ·
[Kotlin/diff/build/APK](../evidencias/E7-R56/E7-R56-KOTLIN-DIFF.md) ·
[Plano futuro](../evidencias/E7-R56/E7-R56-PLANO-AB.md) ·
[Teste entradas](../evidencias/E7-R56/E7-R56-test-entradas.py) ·
[Saída entradas](../evidencias/E7-R56/E7-R56-test-entradas-saida.txt) ·
[Relatório JSON](../evidencias/E7-R56/E7-R56-report.json) ·
[Validação](../evidencias/E7-R56/E7-R56-report-validation.txt) ·
[Manifesto](../evidencias/E7-R56/E7-R56-SHA256.txt)

Devolvido para parecer. **Nada autoriza aparelho ou APK além da bancada selada.**
