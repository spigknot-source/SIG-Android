# REVISÃO — O1-R2 · O texto da tela é o da transcrição atual em todas as saídas

**Veredito: aceita com ressalvas, com o diagnóstico do `DEF-WCPP-015` corrigido.**

- `DEF-WCPP-007`, `008` e `009`: confirmadas como `CORRIGIDA_NO_LAB`.
- `DEF-WCPP-002`: `PARCIAL`. As 6 saídas ficam coerentes **depois** que a sessão é publicada, mas ainda existe uma janela em que Copiar, Compartilhar e Exportar entregam a transcrição anterior.
- Instrumento S02: consertado.
- O1-R3: liberada.

**Lab ≠ produção.** Sem commit nem publicação.

## 1. Verificação independente

- [MANIFESTO-O1-R2](../manifestos/MANIFESTO-O1-R2.sha256): **423/423**. Nenhum arquivo de `evidencias/O1-R2/` está fora do selo, e o selo foi a última gravação da rodada (corrige a falha da O1-R1).
- Escopo: o patch próprio inclui os arquivos novos (`WhisperSaidaSessao.kt`, o teste e o runner `O1R2DeviceTest.kt`). Os modificados são só `WhisperActivity.kt` e `MODULE-MAP.md`.
- O RED agora é **comportamental**: 11 falhas por asserção depois da extração do seam com caracterização verde. Ficou cumprida a ressalva da O1-R1.
- Reexecutei na mesma árvore ([registro](../evidencias/O1-R2-revisao/gates-reexecucao-revisao.txt)) e os três passaram (`EXIT=0`): `WhisperSaidaSessaoO1R2Test` (17 testes, 0 falhas), `validate-agent-harness.tests.ps1 -Quiet` e `check-module-map.ps1 -Quiet`.
- Aparelho: `active=773ded06d55ed782` (dono `u0_a534`); prefs e `whisper_ort_htp.xml` iguais ao pré-voo; launcher intacto.

## 2. Correção do diagnóstico do `DEF-WCPP-015` (vinculante)

A ficha diz que "a sessão é a melhor fonte e a tela é a pior" e que o problema é "prévia escrevendo no widget depois do terminal". **Os arquivos no aparelho mostram o contrário** ([evidência](../evidencias/O1-R2-revisao/h7-sessoes-vermelho-tiny.txt), H7 `h7-r6`, `tiny`, vermelho, `Whisper.cpp`):

| Instante (relógio do aparelho) | Evento | Texto |
|---|---|---|
| 09:42:40.7 | sessão do job **A** publicada em `…09h42_2` (`job_id=1 gen=4`) | A (`BRAVO`, 139 chars) — **correto** |
| 09:43:06.9 | o runner pressiona **Copiar** depois de parar o job **B**; o recibo vai para a pasta **de A** | **A** (139 chars, `afe2a7fc…`), enquanto a tela já mostra **B** |
| 09:43:07.4 | sessão do job **B** publicada em `…09h43` (`job_id=2 gen=5`) | B (`DELTA`, 110 chars) — **correto** |
| 09:43:08.2 | Compartilhar | B (`eebad4da…`) — correto |

**Os arquivos das duas sessões estão certos, e a tela também.** O defeito está na **janela entre o início de um job novo e a publicação da sessão dele**: durante esse intervalo, a "sessão atual" continua sendo a anterior. Copiar, Compartilhar e Exportar ficam habilitados e entregam o texto do job **anterior**, enquanto a tela mostra o novo.

O seam confirma: [`WhisperSaidaSessao.kt`](../../../../../app/src/main/java/br/gov/sp/pcsp/launcher/WhisperSaidaSessao.kt) tem `abrir`, `limpar`, `marcarOrfao` e `recriar`, mas **nenhum estado de "job em andamento"**. Começar um job não invalida a sessão anterior, e Copiar usa o texto da sessão (`c2CopiarEntregaOTextoDaSessaoENaoODaTela`), não o da tela.

Consequências:
- **Não é exclusivo do `Whisper.cpp`.** No H3 (ORT), o runner esperou o render estabilizar antes de medir, e isso deu tempo para a publicação. A janela existe em todas as rotas.
- **A janela cresce com o modelo.** Ela dura todo o `stop_finalize`: ~0,5 s no `tiny` CPU, mas dezenas de segundos em `small`/`v3Turbo` CPU (a T09 mediu até ~97 s).
- **É exatamente o relato original do usuário:** a saída não é a da transcrição que acabou de ser feita.
- **Severidade mantida em S2.** O efeito real é entregar o texto de outra transcrição, então a ficha é **prioridade 1 da O1-R3**.

O ID `DEF-WCPP-015` fica como está; a descrição vigente é a desta seção. A ficha selada não foi editada.

## 3. Outras ressalvas

1. **Baseline do `WhisperActivity.kt` não foi copiada antes da edição.** Ela foi reconstruída desfazendo as 13 edições. O round-trip prova que o patch é consistente, mas não prova que a baseline reconstruída é igual à original. Na O1-R3, a cópia da baseline é obrigatória e precisa ser conferida pelo SHA registrado no pré-voo, antes da primeira edição.
2. **O payload do Compartilhar foi provado pelo recibo do próprio produto** (`saida.jsonl`), não pela captura do `Intent`. A captura é possível sem `espresso-intents`: basta um `Instrumentation.ActivityMonitor` com `onStartActivity(Intent)` (API 24+), que lê o `Intent` e bloqueia o envio. Essa captura passa a ser obrigatória na O1-R3.
3. **Arquivos novos na pasta de saída do usuário.** O código de produto passou a gravar `saida.json` (identidade da sessão) e `saida.jsonl` (recibo de cada Copiar/Compartilhar/Exportar) em `/SIG/Whisper/<sessão>/`, **também no build de produção**. Os dois guardam só SHA e contagem, sem texto. Mesmo assim, são arquivos novos visíveis ao usuário. **Decisão pendente do Gustavo**; enquanto ela não sai, o `saida.jsonl` tem de ficar restrito ao lab (`WhisperLabSeams`), e o `saida.json` só pode ficar em produção se a restauração do recreate depender dele (documentar). Também há inconsistência de formato no `job_id`: no arquivo ORT vira `ort-route-36076850627591`, no ao vivo vira `1`.
4. **`active` foi restaurado escrevendo o marcador direto**, não pelo fluxo suportado. O estado final está correto, mas na O1-R3 a restauração tem de usar o fluxo (`WhisperOrtPackageInstaller.ativar`).
5. **Mudança de UI deliberada.** O Exportar agora aparece quando existe sessão exportável. Isso é coerente com o contrato ("nunca botão que falha em silêncio"); fica registrado para quando a produção for liberada.

## 4. Decisão

- **Fichas:** `DEF-WCPP-007`, `008` e `009` = `CORRIGIDA_NO_LAB`. `DEF-WCPP-002` = `PARCIAL`; fecha junto com o `DEF-WCPP-015` na O1-R3. `DEF-WCPP-015` = aberto, S2, com o diagnóstico da §2.
- **[O1-R3 liberada](../prompts/PROMPT-WHISPER-CORRECAO-O1-R3.md), nesta ordem:**
  1. `DEF-WCPP-015` (janela de saída antiga);
  2. `DEF-WCPP-011` (invariância de `COMMITTED`);
  3. resíduos da O1-R1: o rótulo `HYBRID` da tela e a ordem da composição de hardware;
  4. restrição do `saida.jsonl` ao lab;
  5. captura real do `Intent`;
  6. regressão e aceite da O1.
