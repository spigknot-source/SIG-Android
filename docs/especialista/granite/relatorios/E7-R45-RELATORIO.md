# Granite E7 R45 — retenção e limpeza do CPU-2F corrigidas; integração opt-in compilada

**25/11/2026 · F10 · tentativa `E7-R45-20261125` · status: concluída para revisão (host + integração Kotlin compilada, sem campo).**
Ordem: [PROMPT-GRANITE-E7-R45-20261125.md](../prompts/PROMPT-GRANITE-E7-R45-20261125.md) ·
[parecer R44](../pareceres/PARECER-E7-R44-20261125.md) · [plano E7](../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md) ·
[relatório R44](E7-R44-RELATORIO.md).
**Somente PC + build local de bancada; zero ADB** (nenhuma consulta/sonda no aparelho,
nenhum APK no aparelho, nenhum SIG, sem repetir profiling/corpus, sem ORT-CPU/A8/HTP-SEG/CABEÇA).
Raiz isolada `D:/Projetos/granite-lab/build/E7-R45-resultados-20261125/`, cópia isolada;
R43/R44 e controle A preservados (A é o padrão). Build local permitido; nada instalado/executado
em campo (exigiria ordem, janela e aprovação próprias).

## 0. Abertura — os 2 bloqueios da R44 viraram GREEN, com integração compilada

| Pergunta | Resposta |
|---|---|
| **R44-B1 (teto × preparação real) corrigido?** | **Sim (host).** RED reproduzido no congelado: 20×S145 preparadas antes da 1ª edição. GREEN em streaming: 20×S145 em 3 lotes (1 abertura/lote), pico 9.520.192 B estável; 60×S145 com o mesmo pico. Lote libera buffers antes do seguinte (`-> 0B` no log). |
| **R44-B2 (cancelamento fase 1) corrigido?** | **Sim (host).** RED: cancelamento antes do 2º trecho deixava `encoder_aberto=True/projetor_aberto=True`. GREEN: política única de limpeza fecha somente adquiridos (inclusive fase 1, aquisição parcial, purge/barreira), preserva a primária, sem parcial final, com resgate de novo job. |
| **Há integração compilada ou só protótipo?** | **Integração compilada (Kotlin), não instalada, sem prova de campo.** `GraniteCpu2fOrchestrator.kt` (puro) + `transcribeFileCpu2f` no engine + flag `cpu2f=false` por padrão na bancada; `:granite-core:compileDebugKotlin` e `:app:compileDebugKotlin` `BUILD SUCCESSFUL`. Sem APK, sem ADB, sem inferência real. Falta verificar antes do campo: plano validado + reserva, `runs=2`, paridade exata, `VmHWM ≤2.867 MiB` (teto 3.072), latência/RSS Android. |
| **O que segue sem prova?** | Paridade end-to-end, latência e RSS Android; ganho ≥4,5 s; perfil ARM64 original (ordem separada). Texto do backend falso NÃO é paridade. |

## 1. RED no protótipo congelado (preservado)

- Congelados: `evidencias/E7-R45/E7-R45-cpu2f-R44-original.py` (= R44, SHA `C61D…`) e
  `E7-R45-red-R44.py` → `E7-R45-red-R44-saida.txt`:
  `RED-1 REPRODUZIDO: 20 entradas preparadas antes da primeira edição` (3 lotes, mas tudo
  preparado antes) e `RED-2 REPRODUZIDO: sessão viva após cancelamento na fase 1`
  (`encoder_aberto=True projetor_aberto=True`). Bruto e versão original preservados;
  R43/R44 intactos.

## 2. Correção e integração opt-in

- **Orquestrador corrigido** (`E7-R45-cpu2f.py`, espelho da integração): streaming por lote,
  staging pendente ≤1 entrada contabilizada, tetos 8 MiB/8 trechos/2 MiB + tetos de
  staging/trabalho, barreira com purge no ponto, limpeza única, rejeição explícita,
  logs de identidades/razões/tempos em fronteiras separadas (purge ≠ prova de RSS).
- **Kotlin** (`E7-R45-GraniteCpu2fOrchestrator.kt` idêntico ao Lab + bloco opt-in no
  engine/bench, ver `E7-R45-KOTLIN-DIFF.md`): reaproveita frontend/slots/posições/CTC/decoder;
  preserva H1-A (HTP T200/T400, projetor CPU, W8 BASIC/6T, 8 s/2 s, `PRESERVE`); sem
  mudar grafos/dtypes/buckets/contexto/pesos. Default A provado por construção
  (`cpu2f=false` → `transcribeFile` original). Build local compila; sem APK/campo.
- **Gates**: 51/51 host (`E7-R45-test-cpu2f-saida.txt`) conservando as 31 verificações R44
  aplicáveis (R44-27 substituída: 1º parcial após o 1º lote, trade-off explícito);
  recorte 7 trechos em 1 lote; 2 WAVs = 2 aberturas; 20 e 60×S145 com pico estável;
  limite exato/excedido; staging/cópia; buckets ida+volta sem coexistência;
  cancelamento após 1ª aquisição; falha do projetor após abrir encoder (fecha encoder);
  erro na barreira e em edição; resgate, progressão/callbacks, ordem e ausência de
  transcrição final em falha. Fixture S89 diferencia hashes de ingresso/cópia/CTC de
  logits/IDs/texto (fake ≠ paridade).
- **Futuro (se integração passar)**: desenho de até 8 WAVs (A→CPU-2F e CPU-2F→A,
  `runs=2`/braço, mesmo APK) com runner que consome plano validado, reserva antes do
  despacho, para sem dado/violation e não repete (7/7 com dublês,
  `E7-R45-runner-futuro-saida.txt`); gates ≥4,5 s, paridade exata, `VmHWM ≤2.867 MiB`
  (teto 3.072). **Não executado**; ARM64 original separado. Ver
  `E7-R45-PLANO-FUTURO-8WAVs.md`.

## 3. Custódia e limitações

- Preservados: R43/R44, controle A (padrão), F01, modelos, APK, Lab de referência e
  evidências anteriores; raiz nova `E7-R45-resultados-20261125`.
- Entregue em `evidencias/E7-R45/`: RED/GREEN, fontes/diff, logs de testes/build, prova
  de limite e de fechamento, plano futuro, JSON schema v3 + `FormatChecker` e manifesto
  com o JSON na primeira linha e Markdown coberto. Pesos grandes por caminho/tamanho/SHA.
- Limitações: backend falso = ciclo de vida (não modelo/ganho/RSS); host x86 ≠ ARM64;
  `llm.run` sem instrumento dedicado; sem APK/campo; sem ORT-CPU/A8/HTP-SEG/CABEÇA;
  S145/S125 sem captura (staging por S conhecido após preparar).

## 4. Evidências

[Contrato/testes](<../evidencias/E7-R45/E7-R45-CPU2F-CONTRATO-TESTES.md>) ·
[Kotlin/diff/build](<../evidencias/E7-R45/E7-R45-KOTLIN-DIFF.md>) ·
[Plano futuro](<../evidencias/E7-R45/E7-R45-PLANO-FUTURO-8WAVs.md>) ·
[Relatório JSON](<../evidencias/E7-R45/E7-R45-report.json>) ·
[Validação](<../evidencias/E7-R45/E7-R45-report-validation.txt>) ·
[Manifesto](<../evidencias/E7-R45/E7-R45-SHA256.txt>)

Devolvido para parecer. **Nada autoriza aparelho ou APK experimental.**
