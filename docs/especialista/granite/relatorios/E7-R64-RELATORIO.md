# Granite E7 R64 — última triagem de memória da sonda CTC, só no PC

**26/11/2026 · F10 · tentativa `E7-R64-20261126` · zero ADB; sem instalar APK nem pedir janela.**
Ordem: `PROMPT-GRANITE-E7-R64-20261126` · [parecer R63](../pareceres/PARECER-E7-R63-20261126.md).
Raiz nova `D:/Projetos/granite-lab/build/E7-R64-resultados-20261126/`; R63 e E6-R23
preservados (report R63 `0b5af6b8…` e engine E6-R23 `1f8d98d3…` reconferidos).
Sem JNI/NEON, CPU-2F, EXTENDED/ALL/8T, W8A8, NPU/HTP do editor, F01, E8/E9, Whisper
ou SIG de produção. Nada autoriza aparelho.

## 0. Tabela de decisão

| Pergunta da rodada | Resposta | Base |
|---|---|---|
| Há H1 comparável fresco? | **não** — T200 R43 é o último de 7 trechos, com editor residente; pico não isolável | [auditoria](../evidencias/E7-R64/E7-R64-AUDITORIA-MEMORIA.md) |
| Planilha corrige o pico? | **não limita** — obrigatórios ~70–110 MB; pico é de sessão/arena/abertura | [planilha](../evidencias/E7-R64/E7-R64-PLANILHA-CORRIGIDA.md) |
| Portão | **`bloqueada_em_recurso`** — sem novo build para contornar | [auditoria](../evidencias/E7-R64/E7-R64-AUDITORIA-MEMORIA.md) |
| Vacina v3 | **validador real**, negativo `bloqueada_para_campo` rejeitado | [validação](../evidencias/E7-R64/E7-R64-SCHEMA-VALIDACAO.md) |
| Classificação | **`bloqueada_em_recurso`** — arquivar sonda, sem campo | §1–§2 |

## 1. O que foi feito (sem somar etapas)

1. **Memória primeiro.** Auditados os brutos H1 (`r43-p1-b1`, PID 27837, APK
   `e6r23/12 f4bc3435…`, encoder HTP estrito / projetor-editor CPU W8 6T, shapes
   T400 `bpe [100,100352]` + T200 `bpe [50,100352]`, rota efetiva, ordem
   abertura → primeiro forward → CTC, `VmHWM 3.517.556 KiB` / `VmPeak 14.431.648 KiB`).
   O pico ocorre ao **abrir o T200 com editor residente após 6×T400**; não existe
   nos brutos primeiro trecho T200 em processo fresco com a mesma coexistência.
   PSS pontual, soma de picos e divisão por sete não provam margem e não foram usados.
2. **Planilha corrigida, portão fechado.** BPE cheio T200 `50×100352` (20.070.400 B)
   + cópia do getter; multilayer até 3×; editor com todas as `S` linhas ×2.
   Separados obrigatórios/coexistência de custos não limitados de sessão/arena.
   Teto 3.145.728 KiB, triagem 2.935.808 KiB, histórico 3.517.556 KiB acima dos
   dois; portão pós-job não previne o primeiro pico. Sem margem sustentada →
   **encerrada como `bloqueada_em_recurso`; nenhum build novo** (§2 do adaptador
   não executado por falta de premissa; H1/CTC/pesos/geometria intocados; `capture`
   segue sem liberação e sem encadeamento).
3. **Vacina de custódia.** Schema real `SCHEMA-RELATORIO-FASE-v3.json` com
   `Draft202012Validator` + `FormatChecker`; saída e código de retorno comprovados
   em log; negativo com `status=bloqueada_para_campo` rejeitado pelo enum;
   positivo usa `bloqueada_em_recurso`. Nada escrito manualmente; R63 não alterado.
   **Compilado ≠ testado com dublês ≠ medido no Android** (vale para R63; R64 sem build).

## 2. Custódia e limites

- Só PC: zero launches, zero `verify`, zero forwards; nenhum APK instalado ou selado
  nesta rodada; Lab de referência e SIG intocados; R63 e E6-R23 preservados.
- Limites: sem dado novo de aparelho; sem objeto ARM64 novo; host não executado
  além do validador JSON; sem medição de primeiro T200 fresco.
- Preservados: R63 inteiro (manifesto 16/16) e cadeia anterior. Esta rodada acrescenta
  `relatorios/E7-R64-RELATORIO.md` + `evidencias/E7-R64/` (3 MD + log do validador +
  JSON do relatório + validação + manifesto).
- Campo futuro só por ordem própria, aprovação do APK exato e janela exclusiva;
  nada nesta ordem autoriza aparelho.

## 3. Evidências

[Auditoria](../evidencias/E7-R64/E7-R64-AUDITORIA-MEMORIA.md) ·
[Planilha](../evidencias/E7-R64/E7-R64-PLANILHA-CORRIGIDA.md) ·
[Validação schema](../evidencias/E7-R64/E7-R64-SCHEMA-VALIDACAO.md) ·
[Log do validador](../evidencias/E7-R64/E7-R64-schema-check.log) ·
[JSON relatório](../evidencias/E7-R64/E7-R64-report.json) ·
[Validação](../evidencias/E7-R64/E7-R64-report-validation.txt) ·
[Manifesto](../evidencias/E7-R64/E7-R64-SHA256.txt)

## 4. Próximo passo

Devolvido para parecer como **`bloqueada_em_recurso`**. Arquivar a sonda H1/CTC
sem pedir janela; reabrir só com evidência nova de primeiro T200 fresco que
sustente margem, por ordem própria.
