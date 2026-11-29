# Granite E7 R66 — fechamento documental da campanha do editor

**26/11/2026 · F10 · tentativa `E7-R66-20261126` · status: concluída para revisão (só documentação, sem build, inferência, ADB ou pedido de janela).**
Ordem: [PROMPT-GRANITE-E7-R66-20261126.md](../prompts/PROMPT-GRANITE-E7-R66-20261126.md) ·
[parecer R65](../pareceres/PARECER-E7-R65-20261126.md) ·
[relatório R65](E7-R65-RELATORIO.md).
Raiz nova `D:/Projetos/granite-lab/build/E7-R66-resultados-20261126/` (só referência; sem build).
Preservados H1/BASIC/6T, R43–R65, F01, Whisper, SIG de produção e todos os vedados
(sonda H1/CTC, JNI/NEON, CPU-2F, EXTENDED/ALL/8T, W8A8, NPU/HTP do editor, HTP-SEG, Vulkan, E8/E9).

## 0. Tabela de decisão

| Pergunta da rodada | Resposta | Base |
|---|---|---|
| Atribuição B1 × CPU-2F corrigida sem reescrever selos | **sim** — +27,74% e reprovação a B1; B0 sem benefício da purga; CPU-2F sem execução Android | [correção](../evidencias/E7-R66/E7-R66-CORRECAO-ATRIBUICAO.md) |
| Matriz fechada com fonte primária e reabertura concreta | **sim** — perfil ARM64, EXTENDED, W8A8, HTP-SEG, CTC e projetor | [matriz](../evidencias/E7-R66/E7-R66-MATRIZ-DECISOES.md) |
| R57 / R58 / R59 separados corretamente | **sim** — R57 composto, R58 prova host, R59 3 blocos fixos sem ≥8% | matriz §2 |
| FP16 na interface identifica aritmética interna? | **não** — interface ≠ prova de kernel | matriz §3 |
| Projetor documentado sem nova bancada | **sim** — parede 3.499 ms, `[1,bucket,4096]` / encoder `[1,bucket,160]`, hash condicional off, arena não pedida p/ desligamento | matriz §6 |
| Falha R63 / validação R64 registradas sem resselar | **sim** — `bloqueada_para_campo` rejeitado; R64 passa | §1 item 3 |
| Quadro para Gustavo entregue | **sim** — referência sem homologação, metas v4 + teto mantidos, 134⊂202, sem promoção, encerrar e aguardar | [quadro](../evidencias/E7-R66/E7-R66-QUADRO-GUSTAVO.md) |
| Classificação | **concluída para revisão** — encerrar campanha, sem E8/E9 nem nova execução | §1–§2 |

## 1. O que foi feito (sem somar etapas, sem misturar relógios)

1. **Correção de linhagem (aditiva).** A [correção](../evidencias/E7-R66/E7-R66-CORRECAO-ATRIBUICAO.md)
   atribui os **+27,74% no segundo WAV** (p1 +27,08%, p2 +28,39%; ciclo
   +23,49%/+22,34% soma, +22,90%/+22,05% `job_total_ms`) e os picos acima do
   teto (3.435,1/3.422,1 MiB) a **B1 residente × A na R43**, sem atribuir a
   B0 o benefício da purga (B0 sem purge T200 não acelerou e piorou pico).
   CPU-2F (R44–R47) fica registrada pela **recusa no caminho real**
   (`H1Cru` vs `Entrada`/`Map`, `IllegalArgumentException` antes de
   aquisição/`preparar`) e pelas **lacunas de medição** (sem `onChunkJob`,
   sem `chunk_end`/`ctc_ids`, progresso misturado, runner fora do plano)
   que motivaram o arquivamento — **sem execução Android, sem ganho/RSS/
   paridade medidos**. Preservados os selos; nada reescrito.
2. **Matriz de decisões.** A [matriz](../evidencias/E7-R66/E7-R66-MATRIZ-DECISOES.md)
   fecha com fontes primárias e condição concreta de reabertura: perfil ARM64
   do editor (R51, corpo dominante, cabeça <12%, sem kernel provado);
   EXTENDED (R57 relógio composto, R58 prova host, R59 três blocos isolados
   de ordem fixa sem ganho reproduzível ≥8%); W8A8 (FP16 é interface, não
   aritmética; bloqueio por falta de prova, efetivo W8A16, divergência host
   4/4); HTP-SEG (não executado, vedado; E2 R14 3,93/3,88 GiB, R20 troca com
   F4); CTC (R61 paredes + cópia heap + C inseguro, R62 peças sem despacho,
   R63 despacho ligado sem campo, R64 `bloqueada_em_recurso` por 3.517.556
   KiB > teto sem T200 fresco); projetor (parede 3.499 ms = 7 etapas,
   entrada `[1,bucket,4096]`, encoder `[1,bucket,160]`, hash condicional
   desativado, `cpu_arena_requested=false` ≠ arena desativada; sem insumo/
   isolamento/margem; **sem nova bancada**).
3. **Vacina de schema.** Falha histórica da R63: `status=
   bloqueada_para_campo` não pertence ao enum do schema v3 real, apesar do
   `0 erros` declarado; selo R63 preservado, **sem resselar retrospectivamente**.
   Validação real da R64 conferida: `Draft202012Validator` + `FormatChecker`,
   0 erros no positivo `bloqueada_em_recurso`, negativo rejeitado. A R66
   repete o procedimento real (positivo + negativo, log e exit code reais).
4. **Quadro para Gustavo.** O [quadro](../evidencias/E7-R66/E7-R66-QUADRO-GUSTAVO.md)
   mantém referência H1 política A / editor BASIC 6T **sem homologação**,
   metas v4 e teto 3 GiB, lacunas de ciclo/memória/qualidade por hipótese,
   nenhuma variante promovida. Não confunde os **134 prioritários** (subconjunto)
   com pares adicionais aos **202 congelados**; preserva pendências de
   adjudicação. Recomenda **encerrar a campanha atual e aguardar decisão
   explícita, sem iniciar E8/E9 nem propor nova rodada por inércia**.

## 2. Custódia e limites

- Só PC: zero launches, zero `verify`, zero forwards; nenhum APK instalado ou
  selado; Lab de referência e SIG intocados; E6-R23 e H1 intactos; sem matriz
  R43/R44, sem ALL/8T, sem NPU/HTP/Vulkan/E8/E9, sem CPU-2F, sem F01, sem
  adoção, sem Whisper.
- Limites: sem dado novo de aparelho; sem objeto ARM64 novo; host não
  executado além do validador JSON; sem medição de primeiro T200 fresco;
  números citados são dos recibos/logs selados, não novas medições.
- Preservados: R43–R65 e cadeia anterior. Esta rodada acrescenta
  `relatorios/E7-R66-RELATORIO.md` + `evidencias/E7-R66/` (3 MD + JSON do
  relatório + validação + log do validador + manifesto).
- Campo futuro só por ordem própria, aprovação do APK exato e janela
  exclusiva; nada nesta ordem autoriza aparelho.
- **Compilado ≠ testado com dublês ≠ medido no Android — aqui, só
  documentação e análise no PC.**

## 3. Evidências

[Correção de atribuição](../evidencias/E7-R66/E7-R66-CORRECAO-ATRIBUICAO.md) ·
[Matriz de decisões](../evidencias/E7-R66/E7-R66-MATRIZ-DECISOES.md) ·
[Quadro Gustavo](../evidencias/E7-R66/E7-R66-QUADRO-GUSTAVO.md) ·
[JSON relatório](../evidencias/E7-R66/E7-R66-report.json) ·
[Validação](../evidencias/E7-R66/E7-R66-report-validation.txt) ·
[Log do validador](../evidencias/E7-R66/E7-R66-schema-check.log) ·
[Manifesto](../evidencias/E7-R66/E7-R66-SHA256.txt)

## 4. Próximo passo

Devolvido para parecer como **`concluida_para_revisao`**. Não produzir APK,
não medir latência/memória, não abrir E8. Aguardar decisão explícita do
Gustavo; sem nova rodada de execução por inércia.
