# Granite E7 R50 — pinos corrigidos, profiling fail-fast, APK novo selado, sem campo

**25/11/2026 · F10 · tentativa `E7-R50-20261125` · status: concluída para revisão (correção + APK selado, sem campo).**
Ordem: [PROMPT-GRANITE-E7-R50-20261125.md](../prompts/PROMPT-GRANITE-E7-R50-20261125.md) ·
[parecer R49](../pareceres/PARECER-E7-R49-20261125.md) ·
[relatório R49](E7-R49-RELATORIO.md).
**Somente PC + build local de bancada, zero ADB** (nenhuma consulta/sonda no aparelho, nenhum APK em campo, nenhum SIG, sem repetir profiling/corpus/F01, sem ORT-CPU/A8/HTP-SEG/CABEÇA, sem F01/CPU-2F/Vulkan/E8/E9, sem ARM64 executado).
Raiz isolada `D:/Projetos/granite-lab/build/E7-R50-resultados-20261125/`; R43–R49 e controle A preservados (A é o padrão). CPU-2F arquivado — não instalado, não retomado.

## 0. Abertura — recusa determinística corrigida, APK novo pronto, perfil segue sem medida ARM64

| Pergunta | Resposta |
|---|---|
| **Recusa R49 reproduzida?** | **Sim.** Com as constantes R49, `validarEntrada` recusa S89-embeds e S130-pos reais antes de `abrirEditor` (`aberturasEditor=0`) — script host + teste Kotlin RED. |
| **Pinos corrigidos contra os arquivos?** | **Sim.** Fonte única `GraniteE7R50Sonda.kt`: S89-embeds `…949922864…`, S130-pos `…904e5a77…` (64 hex); identidades, BASE-HASHES e plano copiam a fonte; teste lê as constantes e compara com o SHA dos 4 arquivos (18/18 + 14/14 GREEN). |
| **Profiling fail-fast + sem global?** | **Sim.** `enableProfiling` direto (falha reprova na abertura); `llmPara` H1 (`null`); bench R50 nunca toca `editorPerfilDir`; default sem profiling intacto. |
| **APK de bancada novo?** | **Gerado e selado, não instalado.** `:app:assembleDebug` → `E7-R50-apk-sonda.apk` (11.231.287 B, SHA `484c3874…`, `e2r17` v12/`e6r23`, `arm64-v8a`); zero ADB, sem campo. **O APK R49 não serve.** |
| **Perfil ARM64 executado?** | **Não executado (correto).** Sem nova janela e sem aprovação do APK exato: 0 sessões, 0 forwards, 0 perfis no aparelho. |
| **O que segue sem prova?** | Paridade end-to-end (logits/IDs/texto), latência e RSS Android, ganho; perfil ORT por operador ARM64 (ordem separada). Backend falso/dublês NÃO são paridade. |

**Decisão:** sem dado ARM64 novo, nenhuma ablação é justificada (mesma decisão R49). O próximo passo continua sendo o perfil diagnóstico do editor original (S89+S130, até 1+1 por forma) — **somente com ordem própria, janela confirmada e APK exato R50 aprovado**. Nada autoriza aparelho ou APK experimental.

## 1. Correção R49→R50 (só pinos e contrato; bancada não redesenhada)

- **Pinos:** 2 hashes trocados na fonte única; S89-pos/S130-embeds intocados. RED antes (recusa), GREEN depois (aceita + executa no dublê), sempre contra os arquivos físicos.
- **Fail-fast:** `createSessionOptions` sem `runCatching` em `enableProfiling` (erro reprova na abertura, não em `endProfiling`); `abrirEditorIsoladoSonda` já propagava.
- **Sem global:** bench R50 recebe o diretório por argumento e nunca seta `editorPerfilDir`; `llmPara` revertido a H1 (`null`); campo mantido só por compatibilidade de default/limpeza.
- **Orçamento mantido:** 1 sessão + 1 `llm.run` perfilado por forma, máx. 2 formas, sem encoder/projetor, sem retries.

## 2. Custódia e limitações

- Preservados: E6-R23, R43–R49, controle A (padrão), F01, modelos, APK controle `e6r23/12`, APK R49 (`d5f5b3a0…`, não serve), Lab de referência e todas as evidências anteriores; raiz nova E7-R50; pesos grandes por caminho/tamanho/SHA (sem cópia).
- Entregue em `evidencias/E7-R50/`: identidades/SHAs, sonda corrigida, portão/build, diagnóstico (não executado), Kotlin/diff/build/APK, plano diagnóstico, teste de entradas + saída, RED, 14+2 testes JVM + XMLs, JSON schema v3 + `FormatChecker` e manifesto com o JSON na primeira linha, incluindo este Markdown.
- Limitações: host x86 ≠ ARM64; testes provam integridade/ciclo de vida/roteamento, não paridade/ganho/RSS; sonda pronta/compilada ≠ medida; campo Android **não executado** (nunca zero como métrica); `GraniteE2R13EditorBridgeTest` excluído da suite (fixture `../../host` ausente, mesma exclusão R47/R49).
- Instalar o APK R50 no futuro **substituiria** o Lab existente (mesmo `applicationId`); plano diagnóstico explica como preservar o controle (backup APK + `getExternalFilesDir` + reinstalar controle); **troca não feita**.

## 3. Evidências

[Identidades/SHAs](../evidencias/E7-R50/E7-R50-IDENTIDADES-SHAS.md) ·
[Sonda corrigida](../evidencias/E7-R50/E7-R50-SONDA-IMPLEMENTADA.md) ·
[Portão/build](../evidencias/E7-R50/E7-R50-PORTAO-BUILD.md) ·
[Diagnóstico (não executado)](../evidencias/E7-R50/E7-R50-DIAGNOSTICO.md) ·
[Kotlin/diff/build/APK](../evidencias/E7-R50/E7-R50-KOTLIN-DIFF.md) ·
[Plano diagnóstico](../evidencias/E7-R50/E7-R50-PLANO-DIAGNOSTICO.md) ·
[Teste entradas](../evidencias/E7-R50/E7-R50-test-entradas.py) ·
[Saída entradas](../evidencias/E7-R50/E7-R50-test-entradas-saida.txt) ·
[RED R49](../evidencias/E7-R50/E7-R50-RED-R49-saida.txt) ·
[Relatório JSON](../evidencias/E7-R50/E7-R50-report.json) ·
[Validação](../evidencias/E7-R50/E7-R50-report-validation.txt) ·
[Manifesto](../evidencias/E7-R50/E7-R50-SHA256.txt)

Devolvido para parecer. **Nada autoriza aparelho ou APK experimental.**
