# REVISÃO — O1-R3 · Janela de saída, `COMMITTED` intocável e aceite da Onda O1

**Veredito: a rodada fica aceita, a Onda O1 não.**

- **`DEF-WCPP-015`** (janela de saída antiga) e **`DEF-WCPP-011`** (`COMMITTED`): confirmadas `CORRIGIDA_NO_LAB`. A prova é forte, com mais de 1 500 comparações no J3 e 39 recusas sem vazamento no J1.
- **Rótulo `HYBRID`** (`DEF-ORT-003`, UI): corrigido.
- **Cartão de hardware** (`DEF-ORT-006`): **regrediu** em relação à O1-R1. A ficha nova `DEF-ORT-009` está com o diagnóstico errado (§2).
- **Relatório:** contradiz a si mesmo sobre o J6, e a matriz de aceite não foi gerada a partir da evidência (§3).

Fica liberada uma **rodada curta de fechamento, a [O1-R4](../prompts/PROMPT-WHISPER-CORRECAO-O1-R4.md)**. **Lab ≠ produção.** Sem commit nem publicação.

## 1. Verificação independente

- [MANIFESTO-O1-R3](../manifestos/MANIFESTO-O1-R3.sha256): **693/693**. Nenhum arquivo fora do selo, e o selo foi a última gravação.
- Baseline com SHA do pré-voo para 80 arquivos (check C01), e o patch próprio limitado a 11 arquivos (C09). O RED tem 20 falhas por asserção, sem `Unresolved`.
- Reexecutei na mesma árvore, e todos saíram com `EXIT=0` ([registro](../evidencias/O1-R3-revisao/gates-reexecucao-revisao.txt)):
  - `WhisperSaidaSessaoO1R3Test`: 12 testes, 0 falhas;
  - `LiveTextCommitterO1R3Test`: 4 testes, 0 falhas;
  - `WhisperHardwareUiO1R3Test`: 10 testes, 0 falhas;
  - `LiveTextCommitterTest`: 8 testes, 0 falhas;
  - harness e `check-module-map`.
- As provas de aparelho do 015 e do 011 se sustentam:
  - **J1** (`small` CPU no `Whisper.cpp`): **39 recusas** com "Transcrição em andamento", **zero** entrega do texto de A durante os **138 s** de finalização, e depois Copiar entrega B.
  - **J3**: `committed_reescritas = 0` em 1 201 e 366 comparações, com a série fechada só depois da publicação.
- `saida.jsonl` e `saida.json` ficaram só no lab, e o `job_id` virou string canônica. Isso resolve o JSON inválido da rota ORT.

## 2. `DEF-ORT-009`: regressão, não "rota ORT sem alimentação"

O cartão do vermelho ORT `base` NPU (J4-b) mostra `Hardware: indisponível`. A ficha atribui isso a "o `onRotaEfetiva` só existe no laço `Whisper.cpp`". **O código mostra que não**: `WhisperActivity.kt:6743-6744` passa o `onRotaEfetiva` ao `prepareLive` do **Onnx RT** (mesmo bloco do `publishOrtPartialNow`). Na **O1-R1, a G5 provou essa mesma rota funcionando**: o vermelho `base` NPU mostrou `CPU+NPU (HTP FP16)`, conferido contra 32×`htp` + 1×`cpu` no logcat. Portanto:

1. **É regressão de `DEF-ORT-006`**, introduzida na O1-R2 ou na O1-R3. A O1-R2 só repetiu G1/G3/G4 e não a G5, por isso ninguém viu. A causa exata continua aberta: o JSONL da sessão não registra a rota por trecho.
2. **A contagem também está errada no aparelho.** `liveRotasEfetivas` é um `Set` (`WhisperActivity.kt:256`, `synchronizedSet(LinkedHashSet())`), então cada rota aparece no máximo uma vez. O teste unitário passa listas direto ao `comporHardware` e não pega isso. No J6 o cartão saiu **10× `CPU · 1 trecho`**, em jobs de vários trechos ([evidência](../evidencias/O1-R3-revisao/j6-cartoes-e-prefs.txt)).
3. A severidade continua **S3**, mas o estado muda para **regressão aberta da O1**. Ela não pode ser empurrada para a O2.

A ficha selada não foi editada; o diagnóstico que vale é o desta seção.

## 3. O relatório contradiz a si mesmo sobre o J6

| Onde | O que diz |
|---|---|
| Cabeçalho e §7.7 | "J6 completo ficou fora da janela… não medido" |
| §3.4 e §9.1 | "J6 fechado nesta rodada — 21/21 combos verdes" |
| §6 (C4) | J2 com exit 1: "arquivo sem janela" |
| §3.4 (J2) | "OK 7/7 … arquivo: 4 recusas" |
| [Matriz](../evidencias/O1-R3/matriz-aceite-O1.csv) | 181 PASS / 1 FAIL / **58 NAO_MEDIDO, todos com o motivo "J6 completo pendente"** |

O que a evidência mostra:

- O J6 **rodou**: 11 JSONs, o último verde às 14:32.
- Mas **todas as combinações ORT do J6 foram forçadas para CPU**. O runner chama `prefsPara(engineCpp, "CPU", modelo)` (`O1R3DeviceTest.kt:1644-1666`), e os 42 cartões dizem `Hardware: CPU`.
- Por isso, **a NPU do ORT em `tiny`/`base`/`small` não foi exercitada na regressão**. As 46 linhas `NAO_MEDIDO` de `DEF-ORT-003`/`006` estão certas, mas pelo motivo errado.
- As 12 linhas de `009`/`011`/`015` não foram atualizadas com o que o J6 mediu.

**A matriz foi montada à mão e não a partir das evidências**, e o relatório foi atualizado aos pedaços.

## 4. Pontos para decisão do Gustavo (carregados para a O2)

1. **Copiar durante o ao vivo.** O B1 passou a recusar as quatro ações durante qualquer job. Antes, no ao vivo, o Copiar entregava a prévia parcial da tela. O contrato está certo (nunca texto de outro job), mas muda o uso. A alternativa é um "Copiar parcial" explícito, identificado como do job atual.
2. **`saida.json` em produção:** ficou só no lab, porque a restauração da recriação não depende dele.
3. **Exportar:** o botão aparece quando existe sessão exportável.
4. **Integração/commit e APK de produção:** só depois do aceite da O1.

Também ficou registrado: a J4 reproduziu de novo `DEF-WCPP-001` no ORT, com o status "parcial — pipeline recusou leitura" e o cartão "Concluído". Isso é O2.
