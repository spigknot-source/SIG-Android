# Granite E7 R49 — sonda ARM64 do editor W8 entregue e compilada, sem campo

**25/11/2026 · F10 · tentativa `E7-R49-20261125` · status: concluída para revisão (implementação + APK selado, sem campo).**
Ordem: [PROMPT-GRANITE-E7-R49-20261125.md](../prompts/PROMPT-GRANITE-E7-R49-20261125.md) ·
[parecer R48](../pareceres/PARECER-E7-R48-20261125.md) ·
[desenho R48](../evidencias/E7-R48/E7-R48-SONDA-MINIMA.md) ·
[relatório R48](E7-R48-RELATORIO.md).
**Somente PC + build local de bancada, zero ADB** (nenhuma consulta/sonda no aparelho, nenhum APK em campo, nenhum SIG, sem repetir profiling/corpus/F01, sem ORT-CPU/A8/HTP-SEG/CABEÇA, sem F01/CPU-2F/Vulkan/E8/E9, sem ARM64 executado).
Raiz isolada `D:/Projetos/granite-lab/build/E7-R49-resultados-20261125/`; R43–R48 e controle A preservados (A é o padrão). CPU-2F arquivado — não instalado, não retomado.

## 0. Abertura — sonda pronta, perfil segue sem medida ARM64

| Pergunta | Resposta |
|---|---|
| **Controle fixado (H1 original)?** | **Sim.** W8 `int8b-blk128` / `BASIC_OPT` / 6T + política A R43; grafo `6bbefb7b…`, data `9e7102e3…`, ORT `1.29.0`, OS `Android`, ABI `arm64-v8a`; S89+S130 íntegras recalculadas (18/18 OK), S145 ausente e não fabricada. |
| **Sonda isolada implementada (não só desenhada)?** | **Sim.** Delta mínimo em cópia isolada E6-R23 (`editorPerfilDir` + `perfilEditorPara`/`abrirEditorIsoladoSonda`/`finalizarPerfilSonda` + núcleo `GraniteE7R49Sonda` + bench opt-in `GraniteE7R49Bench` roteado pelo `autoBench`); default sem profiling intacto. |
| **Prova com dublês do caminho do entrypoint?** | **Sim.** 11 testes sonda (recusa SHA/shape/modelo antes de abrir, 1 sessão/1 run, zero encoder/projetor, ordem `open/run/finalizar/close`, recusa sem perfil, limpeza em falha, default, VmHWM, S145 rejeitada) + 2 testes roteamento + 193 H1-A = **204 + 2 GREEN** no host. |
| **APK de bancada?** | **Gerado e selado, não instalado.** `:app:assembleDebug` → `E7-R49-apk-sonda.apk` (11.222.355 B, SHA `d5f5b3a0…`, `e2r17` v12/`e6r23`, `arm64-v8a`); zero ADB, sem campo. |
| **Perfil ARM64 executado?** | **Não executado (correto).** Sem nova janela e sem aprovação do APK exato: 0 sessões, 0 forwards, 0 perfis no aparelho. Sonda pronta ≠ medida. |
| **O que segue sem prova?** | Paridade end-to-end (logits/IDs/texto), latência e RSS Android, ganho; perfil ORT por operador ARM64 (ordem separada). Backend falso/dublês NÃO são paridade. |

**Decisão:** sem dado ARM64 novo, nenhuma ablação é justificada (mesma decisão R48). O próximo passo continua sendo o perfil diagnóstico do editor original (S89+S130, até 1+1 por forma) — **somente com ordem própria, janela confirmada e APK exato aprovado**. Nada autoriza aparelho ou APK experimental.

## 1. Correção R48 (o desenho tinha 2 forwards/forma; R49 tem 1)

- **Orçamento corrigido:** R48 desenhava execução sem profiling + outra com profiling por forma; a ordem R49 permite **um único forward perfilado por forma** (até 2 no total). Implementado: `executarForma` corre exatamente 1× `run` com profiling, sem warmup/segundo forward/retries.
- **Isolamento real (não `load` genérico):** bench novo abre **somente o editor** via `abrirEditorIsoladoSonda` (reuso de `criarSessao`); `load`/`encoderPara`/`projectorPara` nunca chamados no caminho E7R49 (dublê falha se chamado; teste 0/0 GREEN).
- **Contrato ORT respeitado:** `enableProfiling` sem `runCatching` (erro reprova); `endProfiling()` antes de fechar + verificação de `profile_*.json` não vazio (erro nunca é sucesso); fecha tensor/resultado/sessão em `finally`; nunca recibo `ok` sem perfil.
- **Consumidores exercitados:** materialização checa shape `[1,S,100352]`/dtype; CTC colapsa só a fatia textual `[validAudio,S)` + margens top1–top2 (`GraniteLogitTopK`); offset `textFrames=slots` checado.
- **Portão futuro embutido:** recibo com `pid/nonce/CPU/BASIC/6T`, hashes E/S, `ids`, perfil bruto, `VmHWM`/PSS; para antes da próxima forma se `VmHWM` ausente/inválido ou > 3.145.728 KiB.

## 2. Custódia e limitações

- Preservados: E6-R23, R43–R48, controle A (padrão), F01, modelos, APK controle `e6r23/12`, Lab de referência e todas as evidências anteriores; raiz nova E7-R49; pesos grandes por caminho/tamanho/SHA (sem cópia).
- Entregue em `evidencias/E7-R49/`: identidades/SHAs, sonda implementada, portão/build, diagnóstico (não executado), Kotlin/diff/build/APK, plano diagnóstico com hashes reais, teste de entradas + saída, 13 testes JVM (11+2) + XMLs, JSON schema v3 + `FormatChecker` e manifesto com o JSON na primeira linha, incluindo este Markdown.
- Limitações: host x86 ≠ ARM64; testes provam integridade/ciclo de vida/roteamento, não paridade/ganho/RSS; sonda pronta/compilada ≠ medida; campo Android **não executado** (nunca zero como métrica); `GraniteE2R13EditorBridgeTest` excluído da suite (fixture `../../host` ausente, fora do escopo — mesma exclusão R47).
- Instalar o APK R49 no futuro **substituiria** o Lab existente (mesmo `applicationId`); plano diagnóstico explica como preservar o controle (backup APK + `getExternalFilesDir` + reinstalar controle); **troca não feita**.

## 3. Evidências

[Identidades/SHAs](../evidencias/E7-R49/E7-R49-IDENTIDADES-SHAS.md) ·
[Sonda implementada](../evidencias/E7-R49/E7-R49-SONDA-IMPLEMENTADA.md) ·
[Portão/build](../evidencias/E7-R49/E7-R49-PORTAO-BUILD.md) ·
[Diagnóstico (não executado)](../evidencias/E7-R49/E7-R49-DIAGNOSTICO.md) ·
[Kotlin/diff/build/APK](../evidencias/E7-R49/E7-R49-KOTLIN-DIFF.md) ·
[Plano diagnóstico](../evidencias/E7-R49/E7-R49-PLANO-DIAGNOSTICO.md) ·
[Teste entradas](../evidencias/E7-R49/E7-R49-test-entradas.py) ·
[Saída entradas](../evidencias/E7-R49/E7-R49-test-entradas-saida.txt) ·
[Relatório JSON](../evidencias/E7-R49/E7-R49-report.json) ·
[Validação](../evidencias/E7-R49/E7-R49-report-validation.txt) ·
[Manifesto](../evidencias/E7-R49/E7-R49-SHA256.txt)

Devolvido para parecer. **Nada autoriza aparelho ou APK experimental.**
