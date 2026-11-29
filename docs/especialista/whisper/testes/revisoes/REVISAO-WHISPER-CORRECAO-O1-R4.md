# REVISÃO — O1-R4 · Fechamento da Onda O1

**Veredito: rodada aceita. O `NAO_ACEITA` da Onda O1 está correto e fica mantido.** É a primeira rodada em que o veredito sai de uma matriz gerada pela evidência, sem linha ajustada à mão para virar verde. Ficou resolvido:

- **`DEF-ORT-009`/`006`:** cartão de hardware com contagem real, causa provada antes da correção;
- **`DEF-ORT-003` com NPU real;**
- **`DEF-ORT-008`.**

A O1 não fecha por dois motivos: o `DEF-WCPP-016` (§2) e 4 linhas da matriz marcadas como "inexistentes por desenho" sem que isso seja verdade (§3). Fica liberada a [O1-R5](../prompts/PROMPT-WHISPER-CORRECAO-O1-R5.md). **Lab ≠ produção.** Sem commit nem publicação.

## 1. Verificação independente

- [MANIFESTO-O1-R4](../manifestos/MANIFESTO-O1-R4.sha256): **158/158**. Nenhum arquivo fora do selo, e o selo foi a última gravação.
- Matriz: 61 linhas, todas com `origem_json` e `checks`. As 20 origens existem em disco.
- Reexecutei e tudo deu `EXIT=0` ([registro](../evidencias/O1-R4-revisao/analise-revisao-O1-R4.txt)):
  - `LiveRotasAcumuladorO1R4Test`: 12 testes, 0 falhas;
  - `LiveTextCommitterO1R3Test`: 4 testes, 0 falhas;
  - `o1_matriz_aceite_test.py`: 13 testes, OK;
  - harness.
- **A causa do `DEF-ORT-009` está provada, e meu diagnóstico na O1-R3 ficou incompleto.** O log só de lab mostrou que a rota chega (9×`htp`, mesma Activity). Havia duas falhas somadas:
  - o `Set` deduplicava as rotas, e cada uma aparecia como `· 1 trecho`;
  - o `mostrarResumo` normalizava de novo o rótulo já composto, e o sufixo `· N trechos` virava `indisponível`.

  O teste permanente agora passa pelo caminho real (acumulador → composição → cartão).
- **Contador de falhas do `small` foi de 1 para 0** porque o produto zera a memória quando a HTP tem sucesso (`registrarSucesso`). É comportamento de produto, não escrita externa. O contador do turbo continua em 3.

## 2. `DEF-WCPP-016`: real, determinístico e com gatilho localizado

Recalculei a primeira divergência das amostras nas duas execuções ([análise](../evidencias/O1-R4-revisao/analise-revisao-O1-R4.txt)). O resultado é idêntico nas duas:

| Execução | Antes → depois | `committed_end` anterior | 1ª divergência | Eventos na janela |
|---|---|---|---|---|
| `o1r4-r10-k5` | 183 → 203 chars | 170 | posição **67** | `live_repair` região 4 `ok=false text="Vista."` → `live_terminal_tipado ERROR pendencia=true` → `live_text_final` → `live_ui_publish source=terminal_final` → `live_terminal parcial` |
| `o1r4-r12-k5-j3` | 183 → 203 chars | 170 | posição **67** | os mesmos eventos (`stop_finalize_ms=174 928`) |

O que isso mostra:

1. **A reescrita acontece no terminal, logo depois de um reparo que falhou.** Não é o `completeRepair` (que a O1-R3 protegeu) nem uma corrida. O texto ` ao Pau` entra na posição 67, no início da fala (~4 s), embora a região 4 seja de 15,3–15,8 s do áudio.
2. Há duas hipóteses para a O1-R5 provar com captura, sem presumir nenhuma:
   - **(a)** `finalize()` (`LiveTextCommitter.kt:469-499`) decide `protegidas` **antes** de `promoteReviewableLocked()` e drena a região "no lugar" logo depois;
   - **(b)** depois do reparo falho, a região retida fica numa posição da `timeline` que não corresponde ao tempo dela (fixture em laço, finalização de ~175 s).
3. **A ficha tem erros internos.** O título diz "intermitente", o §2 diz "2 tentativas, 1 falha", o §5 diz "ausência na reexecução" e as amostras são descritas "a 1 Hz". A evidência é outra: **2/2 determinístico** e amostragem de **120 ms**. Vale esta seção; a ficha selada não foi editada.
4. **Escopo: O1, não O2.** É o contrato da `DEF-WCPP-011` falhando numa combinação que a O1 não havia medido. Ligação a registrar: o reparo falho também é o que leva o terminal a `ERROR`/"parcial", a mesma família do `DEF-WCPP-001` (O2). A correção do 016 não deve tentar mudar esse desfecho.

## 3. Quatro linhas "por desenho" que não são

A regra do §D só aceita `NAO_MEDIDO` para uma combinação que **não existe**. Conferi no código:

| Linhas | Motivo dado na matriz | Fato |
|---|---|---|
| `DEF-WCPP-002` × branco × cpp (`tiny`/`base`/`small`/`v3Turbo`) | "mesmo caminho de lote do arquivo (`transcribeSelectedMedia`)" | **Falso.** `stopWhiteRecording` (`WhisperActivity.kt:5682`) chama `transcribeRecordedWav` (`:5747` → `:5842`), uma função própria, com sessão, reserva e publicação próprias. |
| `DEF-ORT-003` × vermelho × CPU (3) | "HYBRID→CPU é o próprio pedido aceito" | O diálogo oferece **Usar CPU**. É um caminho real que não foi medido. |
| `DEF-ORT-001` × vermelho × CPU (3) | "pacote já ativo roda sem oferta" | Pacote **inativo** com CPU é um caminho real. A decisão de pacote não depende do hardware, mas isso não foi provado no aparelho. |
| `DEF-ORT-008` × menores × NPU (3) | "NPU admitida: não há recusa" | **Aceito** como inexistente por desenho. |

Com isso, a matriz real tem **1 `FAIL` e 10 pendências medíveis**. O veredito `NAO_ACEITA` não muda.

## 4. Decisões do Gustavo

As decisões da [revisão O1-R3 §4](REVISAO-WHISPER-CORRECAO-O1-R3.md) continuam abertas: Copiar durante o ao vivo, `saida.json` em produção, botão Exportar e integração/commit/APK.
