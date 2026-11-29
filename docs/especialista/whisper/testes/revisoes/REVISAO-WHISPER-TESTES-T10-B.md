# REVISÃO — T10-B · Diligências focais B1→B2→B3 no PJA110

**Veredito: aceita com ressalvas. Duas conclusões do relatório foram corrigidas por diligência do especialista, que abriu `DEF-ORT-008`. Com isso, a fase de diagnóstico está encerrada e a Onda O1 pode ser planejada.** Sem correção de produto, default ou publicação.

## 1. Verificação independente

- [Relatório](../relatorios/RELATORIO-WHISPER-TESTES-T10-B.md): 13.808 B, SHA `FE0491C4…D415B5`, `## 1.`–`## 10.`. As únicas ocorrências de `[truncated` são citações da própria vacina, nas linhas 186 e 210.
- [MANIFESTO-T10-B](../manifestos/MANIFESTO-T10-B.sha256): **126/126**. Selados intactos: T10-R2 17/17, T10-R1 17/17, T10 15/15, T09b 34/35 (somente `INDEX.md`).
- Git: zero mudança sob `app/`; 135 entradas novas, nenhuma removida. Destas, **10 são da rodada Granite E7-R87**, de outro agente, e entraram entre os snapshots. É WIP alheio, não da T10-B, e corrige a afirmação da §8 de que "`git status` só mostra novos `*T10-B*`".
- [Checks](../evidencias/T10-B/t10b-checks.txt): são **15** (14 PASS + 1 FAIL esperado no S02), não "14 linhas, 13 PASS" (§4/§6). Deslize numérico.

## 2. O que fica aceito

| Tema | Resultado aceito | Limite |
|---|---|---|
| Texto (B1) | Arquivo `base` ORT CPU: **B substitui A** sem mistura, com recibos `ort-route` e `jobId/gen` distintos (S01). Copiar = tela (S03). A/A classificado corretamente como `STALE`. | Faltou a volta a A; S08 usou a mesma fixture nas 3 rotas; share, export e bytes do arquivo ficaram `NAO_MEDIDO`. O relato do usuário está provado só na rota de arquivo. |
| S02 ORT→CPP | O passo `CPP` registrou `ort-route-…` de novo: instrumento inválido, como na T09b. | A troca de motor continua sem prova. |
| `DEF-ORT-001` | Branco com `tiny` inativo mostra a mensagem exata; a ativação pelo fluxo de arquivo funciona sem redownload; com o pacote ativo, os dois microfones gravam. | O vermelho é tratado em `DEF-ORT-008`. |
| `DEF-ORT-003` | Com `HYBRID` herdado + `tiny`, a tela grava sem `ROTA_INVALIDA`. | O hardware efetivo na tela continua `NAO_MEDIDO`. |
| Cauda | `base` NPU C4, parar e cancelar no meio da fala, com HTP. | A sessão seguinte não foi medida. |
| `DEF-ORT-004` / `006` | Loop `tiny` em F-PAR-B e "Hardware: indisponível" reproduzidos. | — |

## 3. Correções do especialista (diligência ADB só de leitura, [evidências](../evidencias/T10-B-revisao/) + [MANIFESTO-T10-B-REVISAO](../manifestos/MANIFESTO-T10-B-REVISAO.sha256))

1. **O "sem Ouvindo" do turbo NPU não é uma falha muda.** O executor não abriu o JSONL da sessão, que ficou no aparelho (16 linhas), e salvou logcat vazio. As duas células registram `live_load_refused` com `reason="Onnx RT: hardware NPU indisponível para whisper-large-v3-turbo."` (`WhisperOrtRoute.kt:407-409`) e `live_terminal outcome=error phase=carga`. O pacote turbo estava ativo e conferido (`ativacao_active_ok=true`, `773ded06…`).
2. **Causa provável da recusa:** a memória persistente de falhas da HTP do lab ([`whisper_ort_htp.xml`](../evidencias/T10-B-revisao/whisper_ort_htp.xml)) tem `falhas:whisper-large-v3-turbo|SM8550|v3|9a1b9e97… = 3`, e `FALHAS_PARA_DESLIGAR = 3` (`WhisperOrtHtpAdmissao.kt:28,158,235`). Isso dá `Motivo.FALHAS_CONSECUTIVAS`: a NPU fica **desligada para o turbo entre processos**, sem aviso ao usuário. As falhas da T09b provavelmente encheram o contador. Ressalvas: o logcat desses PIDs já rotacionou, e o log das 05:12 (`ort-rota pedida=cpu … motivo=admitido`) foi de um pedido CPU, sem prova direta da decisão. Isso muda a leitura de `DEF-ORT-007`, cuja causa na T09b segue aberta: **na T10-B o turbo NPU não falhou ao iniciar; foi recusado por um interruptor persistente e invisível.** O `small` também tem `falhas=1`.
3. **"Processo reaproveitado" não foi exercitado:** as duas células turbo rodaram em PIDs distintos, 18406 e 22006.
4. **Novo defeito [`DEF-ORT-008`](../defeitos/DEF-ORT-008.md) (S2, O1):** o microfone vermelho perde o motivo da recusa de carga. Com `tiny` inativo, o JSONL diz "Prepare o pacote Onnx RT de whisper-tiny…", mas a tela mostra só "Transcrição ao vivo finalizada.". O mesmo acontece com o turbo. É o achado com maior efeito na sensação de que "o app não funciona".
5. **Desvio de processo:** `b1-s01-base-cpu` foi repetido com o mesmo `run_id`, e o JSON foi sobrescrito. O ledger preserva as duas execuções; a regra de `run_id` novo vale para as próximas rodadas.

## 4. Decisão

1. **Diagnóstico encerrado.** As lacunas restantes (A→B→A em todas as rotas, payload de share/export, bytes do arquivo e troca de motor) são limitações dos runners históricos. Elas passam a ser **o RED da própria O1**, com runner novo e os 6 gates, sem uma T10-C.
2. **O1 passa a ter 9 fichas:** as 8 do [plano R2](../relatorios/ADENDA-PLANO-CORRECAO-T10-R2.md) + `DEF-ORT-008`.
3. **Novo item para a O2, junto com `DEF-ORT-007`:** a memória de falhas da HTP precisa ser visível ao usuário (motivo + ação "tentar NPU de novo") e ter regra de expiração/reset. Ela não pode desligar a NPU para sempre de forma silenciosa.
4. **Estado do lab:** o contador de falhas do turbo (3) **não foi zerado** nesta revisão. Zerá-lo muda o estado do aparelho e fica para a O2, com RED registrado antes.
5. O índice de defeitos selado não foi editado; `DEF-ORT-008` está registrado nesta revisão e na própria ficha.
