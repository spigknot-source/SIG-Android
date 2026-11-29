# Granite E7 R60 — triagem W8A8 só no PC: bloqueado, sem caminho verificável

**26/11/2026 · F10 · tentativa `E7-R60-20261126` · zero ADB.**
Ordem: [PROMPT-GRANITE-E7-R60-20261126.md](../prompts/PROMPT-GRANITE-E7-R60-20261126.md) ·
[parecer R59](../pareceres/PARECER-E7-R59-20261126.md) ·
[atribuição R51](../evidencias/E7-R51/E7-R51-ATRIBUICAO.md) ·
[plano E7 etapa 4](../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L37-L40).
Raiz nova `D:/Projetos/granite-lab/build/E7-R60-resultados-20261126/`.
EXTENDED encerrado; BASIC/6T é o controle. Sem ALL/8T, sem APK, sem aparelho, sem Lab de referência, sem SIG.

## 0. Tabela de decisão

| Pergunta da rodada | Resposta | Base |
|---|---|---|
| Runtime pinado selado | **sim** — APK `f4bc3435…`, AAR `cc4cfd72…` (ORT 1.29.0), `.so f1caf544…/2483a05b…`, grafo `6bbefb7b…` + dados `9e7102e3…` | [identidades](../evidencias/E7-R60/E7-R60-IDENTIDADES-SHAS.md) |
| `MatMulNBits` W8/blk128 efetivo | **W8A16, não W8A8** — 281 nós sem `accuracy_level`, `B UINT8 [N,K/128,128]` + `scales FP16`, `A` FP16; sem `zp` | [contrato](../evidencias/E7-R60/E7-R60-CONTRATO-MATMULNBITS.md) |
| Operadores representativos | **2 do corpo** — `down_proj layers.0` (K4096/N2048) + `q_proj layers.0` (K2048/N2048), sem `lm_head` | [operadores](../evidencias/E7-R60/E7-R60-OPERADORES.md) |
| Contrato host default × acc4 | **4/4 DIVERGÊNCIA** além de 1e-3/1e-3 (`max_abs≈0,012–0,018`, `rel≈0,005–0,007`); wiring OK | [host-contrato](../evidencias/E7-R60/E7-R60-HOST-CONTRATO.md) |
| Testemunho ARM64 de despacho | **sem método** — `CPUExecutionProvider`/`MatMul_Q8` opacos; strings ≠ prova | [testemunho](../evidencias/E7-R60/E7-R60-TESTEMUNHO-ARM64.md) |
| Classificação | **`bloqueado`** — sem kernel W8A8 verificável nem observabilidade de despacho | §1–§2 |

## 1. Por que bloqueado (condição de parada)

1. **Efetivo é W8A16.** O grafo tem 281 `MatMulNBits` (`com.microsoft`, `bits=8`, `block_size=128`, sem `accuracy_level`),
   packing `B UINT8` + `scales FP16`, cadeia `Cast_1 (to=FP16)` e perfis R51 com `A/out FP16`. W8A8 (A-INT8) exigiria
   quantizar `A` (nós inexistentes) + kernel compatível — nenhum observado no pinado.
2. **Só strings, com pista contrária.** O `.so` 1.29.0 tem `MatMulNBits×76`/`KleidiAI×21`/`neon×18`/`sme×16`/`i8mm×2`,
   mas `sdot×0`/`MatMul_Q8×0`; o contexto KleidiAI é Q4 com `zero_points` e os `kai_*` visíveis são `qai4/qai8dxp+f32`,
   `neon_dotprod`, `sme_mopa/sme2` — **nada liga W8/blk128+A-INT8 a via rápida**. Faixa `accuracy_level 0–4` provada
   por strings; o default sem atributo não tem valor provado no pinado.
3. **Contrato host diverge.** Mesmos pesos/escalas/entrada/forma, fixture determinística `seed 20261126`, FP16,
   `M=1/4`: `default≠acc4` nas 4 células além da tolerância pré-fixada. Wiring (abre/roda/forma/tipo/finitude) passa;
   equivalência falha. E o host é 1.25.1 x86 — `acc=9` roda nele embora o pinado diga `0–4` — logo o host não é
   controle do pinado. Host não prova ganho/paridade/kernel ARM64.
4. **Sem observabilidade.** R51 já concluiu “sem dado que discrimine kernel” (só `CPUExecutionProvider`, nome
   `MatMul_Q8`); a R60 confirma a opacidade. Sem sinal que separe despacho vs fallback fora da medida, a ordem
   manda fechar como bloqueado. O gate prospectivo (≥20% no forward vs melhor CPU, com qualidade/ciclo/memória)
   só se avalia no forward completo — micrografo/host não o avaliam.

## 2. Custódia e limites

- Só PC: zero launches, zero `verify`, zero forwards; nenhum APK instalado; Lab de referência e SIG intocados.
- Não repetida a matriz R59; sem ALL/8T; sem NPU/HTP/Vulkan/E8/E9/Whisper; sem CPU-2F; sem F01; sem adoção.
- Limites: host 1.25.1 x86 ≠ pinado 1.29.0 ARM64; fixture sintética (contrato, não paridade real);
  micrografos com `A` FP16 arbitrário (não ativações capturadas); sem medição de tempo; 1 aparelho/1 boot da R51
  continua valendo para o traço; números do host valem só para wiring/divergência.
- Preservados: R51, R59 e cadeia anterior. Esta rodada acrescenta `relatorios/E7-R60-RELATORIO.md` + `evidencias/E7-R60/`
  (5 MD + JSON do contrato + JSON do relatório + validação + manifesto). Brutos grandes (grafo 1,6 GB, perfis R51,
  micros 4–8 MB, `.npy`) ficam na raiz R60 referenciados por SHA, como a R51 fez com perfis/logcat.

## 3. Evidências

[Identidades](../evidencias/E7-R60/E7-R60-IDENTIDADES-SHAS.md) ·
[Contrato](../evidencias/E7-R60/E7-R60-CONTRATO-MATMULNBITS.md) ·
[Operadores](../evidencias/E7-R60/E7-R60-OPERADORES.md) ·
[Host-contrato](../evidencias/E7-R60/E7-R60-HOST-CONTRATO.md) ·
[Testemunho](../evidencias/E7-R60/E7-R60-TESTEMUNHO-ARM64.md) ·
[JSON contrato](../evidencias/E7-R60/E7-R60-host-contrato.json) ·
[Relatório JSON](../evidencias/E7-R60/E7-R60-report.json) ·
[Validação](../evidencias/E7-R60/E7-R60-report-validation.txt) ·
[Manifesto](../evidencias/E7-R60/E7-R60-SHA256.txt)

## 4. Próximo passo

Devolvido para parecer como **`bloqueado`**. Reabrir só com (i) prova de kernel W8/blk128+A-INT8 (ou W8+A-FP16
acelerado) no código do pinado, (ii) método de observar despacho vs fallback fora da medida com controle
positivo/negativo, e (iii) nova ordem com janela/APK próprios. **Compilado ≠ testado com dublês ≠ medido no Android —
aqui, só contrato no PC, sem Android.**
