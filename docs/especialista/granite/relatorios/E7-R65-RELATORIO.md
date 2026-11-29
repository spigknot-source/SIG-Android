# Granite E7 R65 — balanço da campanha e triagem documental do projetor

**26/11/2026 · F10 · tentativa `E7-R65-20261126` · status: concluída para revisão (só documentação e análise no PC, zero ADB, sem build, sem campo).**
Ordem: [PROMPT-GRANITE-E7-R65-20261126.md](../prompts/PROMPT-GRANITE-E7-R65-20261126.md) ·
[parecer R64](../pareceres/PARECER-E7-R64-20261126.md) ·
[etapa 3 do plano E7](../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L33-L35).
Raiz nova `D:/Projetos/granite-lab/build/E7-R65-resultados-20261126/` (só referência; sem build).
Preservados H1/BASIC/6T, R43–R64, F01, Whisper, SIG de produção e todos os vedados
(sonda H1/CTC, JNI/NEON, CPU-2F, EXTENDED/ALL/8T, W8A8, NPU/HTP do editor, Vulkan, E8/E9).

## 0. Tabela de decisão

| Pergunta da rodada | Resposta | Base |
|---|---|---|
| Campanha consolidada por trilha | **sim** — 6 trilhas com evidência e motivo | [consolidação](../evidencias/E7-R65/E7-R65-CONSOLIDACAO-CAMPANHA.md) |
| Projetor reconstituído na fonte e nos recibos | **sim** — entradas T200/T400, grafos/pesos, provider/sessão, parede 3.499 ms | [reconstituição](../evidencias/E7-R65/E7-R65-PROJETOR-RECONSTITUICAO.md) |
| Parede 3.499 ms é `OrtSession.run` puro ou ganho disponível? | **não** — soma de 7 paredes de etapa, com capture/instrumento dentro | recibo `r43-p1-b1` quente/frio + log por chunk |
| Há insumo intermediário íntegro e reutilizável? | **não** — zero dump; hash/saída não substitui entrada | [R61](../relatorios/E7-R61-RELATORIO.md) + §1 abaixo |
| Alteração isolada de `intra_op` só no projetor demonstrada? | **não** — exige novo código/APK e prova de invariância inexistentes | snapshot E6-R23 + recibos `session_config` |
| Margem de memória para ensaio H1 com coexistência? | **não** — 3.517.556 KiB histórico > teto 3.145.728 KiB | [R64](../relatorios/E7-R64-RELATORIO.md) + [parecer R64](../pareceres/PARECER-E7-R64-20261126.md) |
| Desenho focal proposto? | **não** — sem premissa, sem nova bancada | [decisão](../evidencias/E7-R65/E7-R65-DECISAO.md) |
| Classificação | **concluída para revisão** — encerrar frente do projetor | §1–§2 |

## 1. O que foi feito (sem somar etapas, sem misturar relógios)

1. **Balanço sem promoção.** A [consolidação](<../evidencias/E7-R65/E7-R65-CONSOLIDACAO-CAMPANHA.md>)
   registra por trilha: CPU-2F encerrada por memória apesar de +27,74% (R43);
   perfil do editor medido 1×/forma com corpo `MatMulNBits` dominante e cabeça
   <12% (R51); EXTENDED encerrado após medianas +1,0%/+0,9% em 3 blocos com
   relógio isolado (R57–R59); W8A8 bloqueado como W8A16 efetivo com
   divergência host 4/4 (R60); CTC/JNI-NEON bloqueado e sonda arquivada sem
   campo por falta de margem (R61–R64); HTP-SEG não executado e vedado
   (plano etapa 4 + E2 R14/R20 + R51). Meta ≤10 s e teto 3 GiB não relaxados;
   tempos diagnósticos, requisitos não medidos e resultados de produto
   seguem separados; R57 (composto) não se mistura a R58/R59 (isolado).
2. **Projetor sem premissa.** A [reconstituição](<../evidencias/E7-R65/E7-R65-PROJETOR-RECONSTITUICAO.md>)
   prova na fonte e nos recibos: entrada `multilayer_features FLOAT
   [1,bucket,4096]` (T400 6.553.600 B / T200 3.276.800 B de núcleo);
   saída observada `[1,81,2048]` (T400) / `[1,42,2048]` (T200);
   grafos `ae7c553d…` (t0200) / `14b6f3d…` (t0400); sessão **CPU,
   `config={}`, `strict=true`, `intra_op=null`, sem arena** (igual t200/t400);
   parede quente **3.499 ms = 6×T400 (3.250 ms) + 1×T200 (249 ms)**,
   soma de 7 paredes de etapa — não `run` puro, não ganho livre.
   Não há dump íntegro reutilizável; `intra_op` isolado exigiria novo
   código/APK sem prova de invariância; sem margem de memória, a ordem veda
   ensaio H1 com coexistência.
3. **Decisão.** Sem insumo, sem isolamento e sem base de memória, a
   [decisão](<../evidencias/E7-R65/E7-R65-DECISAO.md>) **recomenda encerrar
   esta frente sem nova bancada**, sem build experimental, sem E8 e sem campo
   futuro. Reabertura só por ordem própria com os três juntos: dumps
   congelados com paridade exata do output, implementação isolada com prova
   de invariância, e orçamento + primeiro T200 com margem. Um ensaio isolado
   não provaria abertura/coexistência, `VmHWM` fresco, paridade de corpus,
   ciclo/primeiro-texto/cancelamento, nem térmica/controle.

## 2. Custódia e limites

- Só PC: zero launches, zero `verify`, zero forwards; nenhum APK instalado ou
  selado; Lab de referência e SIG intocados; E6-R23 e H1 intactos; sem matriz
  R43/R44, sem ALL/8T, sem NPU/HTP/Vulkan/E8/E9, sem CPU-2F, sem F01, sem
  adoção, sem Whisper.
- Limites: sem dado novo de aparelho; sem objeto ARM64 novo; host não
  executado além do validador JSON; sem medição de primeiro T200 fresco;
  números citados são dos recibos/logs selados, não novas medições.
- Preservados: R43–R64 e cadeia anterior. Esta rodada acrescenta
  `relatorios/E7-R65-RELATORIO.md` + `evidencias/E7-R65/` (3 MD + JSON do
  relatório + validação + log do validador + manifesto).
- Campo futuro só por ordem própria, aprovação do APK exato e janela
  exclusiva; nada nesta ordem autoriza aparelho.

## 3. Evidências

[Consolidação](../evidencias/E7-R65/E7-R65-CONSOLIDACAO-CAMPANHA.md) ·
[Projetor](../evidencias/E7-R65/E7-R65-PROJETOR-RECONSTITUICAO.md) ·
[Decisão](../evidencias/E7-R65/E7-R65-DECISAO.md) ·
[JSON relatório](../evidencias/E7-R65/E7-R65-report.json) ·
[Validação](../evidencias/E7-R65/E7-R65-report-validation.txt) ·
[Log do validador](../evidencias/E7-R65/E7-R65-schema-check.log) ·
[Manifesto](../evidencias/E7-R65/E7-R65-SHA256.txt)

## 4. Próximo passo

Devolvido para parecer como **`concluida_para_revisao`**. Não produzir APK,
não medir latência/memória, não abrir E8. **Compilado ≠ testado com dublês ≠
medido no Android — aqui, só documentação e análise no PC.**
