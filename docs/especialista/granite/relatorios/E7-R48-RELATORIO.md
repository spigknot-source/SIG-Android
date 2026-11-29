# Granite E7 R48 — perfil ARM64 do editor W8 original: preparo selado, diagnóstico não executado

**25/11/2026 · F10 · tentativa `E7-R48-20261125` · status: concluída para revisão (só preparo PC + bloqueio de campo).**
Ordem: [PROMPT-GRANITE-E7-R48-20261125.md](../prompts/PROMPT-GRANITE-E7-R48-20261125.md) ·
[parecer R47](../pareceres/PARECER-E7-R47-20261125.md) ·
[plano E7](../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md) ·
[relatório R47](E7-R47-RELATORIO.md).
**Somente PC, zero ADB** (nenhuma consulta/sonda no aparelho, nenhum APK em campo, nenhum SIG, sem repetir profiling/corpus/F01, sem ORT-CPU/A8/HTP-SEG/CABEÇA, sem F01/CPU-2F/Vulkan/E8/E9, sem ARM64 executado).
Raiz isolada `D:/Projetos/granite-lab/build/E7-R48-resultados-20261125/`; R43–R47 e controle A preservados (A é o padrão). CPU-2F arquivado nesta campanha — **não instalado, não retomado, runner R47 não consertado**.

## 0. Abertura — onde o editor original gasta tempo segue sem medida ARM64

| Pergunta | Resposta |
|---|---|
| **Controle fixado (H1 original da E6-R23)?** | **Sim.** W8 `int8b-blk128` / `BASIC_OPT` / 6T + mesmas opções da R43 (HTP estrito T200/T400, projetor CPU, 8 s/2 s, `PRESERVE`); grafo `6bbefb7b…`, data `9e7102e3…`, ORT `1.29.0`, APK `e6r23/12 f4bc…`; S89+S130 íntegras recalculadas, S145 ausente e não fabricada. |
| **Existe sonda isolada com perfil por operador?** | **Não.** `perfilDir=null` fixo no editor (sem `enableProfiling`); `probe-s89/s57` são recibos de lote; `ReplayE6R20` não é replay W8 com ORT-profiling. Sonda **não pronta**. |
| **Sonda mínima preparada?** | **Desenhada, não instalada.** Delta mínimo em cópia isolada (2 hunks + modo `editor-profile` opt-in), sem CPU-2F, sem mudar pesos/precisão/controle; fonte→APK mapeado, APK **não gerado** (SHA pendente, exige aprovação separada). |
| **Perfil ARM64 executado?** | **Não executado (bloqueio).** Sem nova janela do Gustavo e sem aprovação de APK experimental: 0 sessões, 0 forwards, 0 perfis, 0 recibos. Sem `VmHWM`/térmica válidos não se prossegue. |
| **Qual grupo merece a próxima ablação?** | **Nenhum — sem base.** Sem perfil não se elege corpo × cabeça × atenção/normas/RoPE/casts, não se propõe ORT-CPU/A8/NPU, e cabeça segue em baixa prioridade pelo corte de 12%. |

**Decisão:** sem dado ARM64 novo, nenhuma ablação é justificada. O próximo passo continua sendo o perfil diagnóstico do editor original (S89+S130, até 1 sessão + 1 forward perfilado por forma) — **somente com ordem própria, janela e APK exato aprovado**. Não exportar editor HTP nesta rodada.

## 1. Controle e entradas congelados (sem fabricar)

- Modelo/dados/ORT/APK/SHAs e opções H1 em [`E7-R48-IDENTIDADES-SHAS.md`](../evidencias/E7-R48/E7-R48-IDENTIDADES-SHAS.md): grafo 2.221.414 B + data 1.657.409.536 B; 281 `MatMulNBits` 8/blk128 sem `accuracy_level`; cauda norma→`lm_head`→`/8.0`→`Cast`→logits Float32; `session_config` R43 `CPU/intra_op=6` e `route.nivel=BASIC`.
- S89 (`pt_br_1552`, 89=56+33, bucket 400) + S130 (`fr_fr_1553`, 130=69+61, bucket 400) com embeds/pos/SHAs/tamanhos/dtypes conferidos no host (`E7-R48-test-entradas.py` → 18/18 OK); S125/S145 sem captura — fora do perfil.
- Portão/preparo/bloqueio em [`E7-R48-PORTAO-PREPARO.md`](../evidencias/E7-R48/E7-R48-PORTAO-PREPARO.md): zero ADB, sem janela, sem aprovação de APK, sem `VmHWM`/memória válidos.

## 2. Sonda — verificação e menor delta (sem improvisar coleta)

Detalhe em [`E7-R48-SONDA-MINIMA.md`](../evidencias/E7-R48/E7-R48-SONDA-MINIMA.md): auditoria do snapshot E6-R23 prova que o editor nunca liga `enableProfiling`; delta mínimo = `editorPerfilDir` + `perfilDir` no `llmPara` + modo `editor-profile` (1 sessão + 1 forward por forma, sem encoder/projetor residentes, sem retries, `open/run/materialização/CTC-decode` separados, `VmHWM≤3.145.728 KiB`, reserva persistente). Contrato de E/S testado no host; contrato de saída/perfil/identidade especificado para campo futuro. **Nada foi instalado ou medido no aparelho.**

## 3. Diagnóstico e decisão

Diagnóstico ARM64 em [`E7-R48-DIAGNOSTICO.md`](../evidencias/E7-R48/E7-R48-DIAGNOSTICO.md): **não executado**. Sem dado que discrimine kernel, nenhuma atribuição i8mm/KleidiAI e nenhum gargalo físico é declarado; tempos com profiling, quando houver, serão diagnósticos, não latência de produto.

Por isso: **não há grupo de operações a eleger**. Se ORT-CPU voltar à pauta, mudar **apenas** o nível de otimização inicialmente (sem combinar threads/precisão). Cabeça <12% do run observável mantém baixa prioridade. NPU só como hipótese se perfil futuro sustentar ganho líquido após abertura+ponte+sufixo. Sem F01/CPU-2F/A8/Vulkan/E8/E9.

## 4. Custódia e limitações

- Preservados: E6-R23, R43–R47, controle A, F01, modelos, APK `e6r23/12`, Lab de referência e todas as evidências anteriores; raiz nova `E7-R48-resultados-20261125`; pesos grandes por caminho/tamanho/SHA (sem cópia).
- Entregue em `evidencias/E7-R48/`: identidades/SHAs, portão/preparo, sonda mínima, diagnóstico (bloqueio), teste de entradas + saída, JSON schema v3 + `FormatChecker` e manifesto com o JSON na primeira linha, incluindo este Markdown.
- Limitações: host x86 ≠ ARM64; teste de entradas prova integridade, não modelo/ganho/RSS; sonda desenhada ≠ sonda pronta/instalada; campo Android **não executado** (nunca zero como métrica).

## 5. Evidências

[Identidades/SHAs](../evidencias/E7-R48/E7-R48-IDENTIDADES-SHAS.md) ·
[Portão/preparo](../evidencias/E7-R48/E7-R48-PORTAO-PREPARO.md) ·
[Sonda mínima](../evidencias/E7-R48/E7-R48-SONDA-MINIMA.md) ·
[Diagnóstico (bloqueio)](../evidencias/E7-R48/E7-R48-DIAGNOSTICO.md) ·
[Teste entradas](../evidencias/E7-R48/E7-R48-test-entradas.py) ·
[Saída teste](../evidencias/E7-R48/E7-R48-test-entradas-saida.txt) ·
[Relatório JSON](../evidencias/E7-R48/E7-R48-report.json) ·
[Validação](../evidencias/E7-R48/E7-R48-report-validation.txt) ·
[Manifesto](../evidencias/E7-R48/E7-R48-SHA256.txt)

Devolvido para parecer. **Nada autoriza aparelho ou APK experimental.**
