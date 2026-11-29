# Parecer de continuidade E7 — encerrar a trilha de infraestrutura e medir

**24/11/2026 · F10 · regra de parada do [plano v4, §3.4](<../planejamento/PLANO-GRANITE-20261115.md#L48>).** Aplicada com atraso. Pelo plano, a E7 é a comparação formal entre as rotas aprovadas, medindo WER, CER, tempo e memória. As rodadas R4–R37 construíram e auditaram, quase todas só no PC, uma sonda de campo e um caminho de leitura com garantias crescentes. Nenhuma delas mudou uma decisão de rota, perfil ou produto. A regra deveria ter sido acionada por volta da R16–R18. A responsabilidade é do especialista.

## Decisão

1. **Encerrar a trilha R15–R37.** O código e as evidências ficam preservados como estão. O portão de ordem formal, o prompt R37 e o modelo de ordem perdem efeito.
2. **Referências F01 resolvidas.** Três revisores transcreveram os 202 clipes, e o Gustavo adjudicou por escuta 34 divergências. A [F01-REFERENCIA-v2.csv](<../evidencias/F01/F01-REFERENCIA-v2.csv>) é o FLEURS com 39 correções em 31 clipes (0,94% das palavras). Quatro casos de homofonia ou grafia mantiveram o FLEURS.
3. **Rotas comparadas:** CPU F2 ([E1 R2](<PARECER-E1-R2-20261116.md>)) e H1, com encoder no HTP e editor no CPU ([E2 R30](<PARECER-E2-R30-20261120.md>)). O CPU REF FP16 sai da comparação, porque é controle numérico e não rota candidata. O editor Vulkan segue reprovado ([E5 R1](<PARECER-E5-R1-20261116.md>)).
4. **Autorização:** o Gustavo autorizou nesta sessão o uso do OnePlus 15 `100.108.27.64` para a comparação, com o Lab `e6r23/12` já validado.
5. **Próxima ordem:** [E7 R38](<../prompts/PROMPT-GRANITE-E7-R38-20261124.md>). Qualidade nos 202 clipes, tempo e memória em arquivos longos, e uma tabela de decisão. A custódia fica simples: manifesto SHA-256 e schema v3.

Depois da R38, o próximo passo é a E8, a integração ao SIG da rota escolhida, que exige ordem própria.
