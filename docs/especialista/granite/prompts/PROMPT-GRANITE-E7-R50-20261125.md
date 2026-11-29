# Granite Lab — E7 R50: corrigir os pinos da sonda, sem campo

**F10 · tentativa `E7-R50-20261125`.** Primeiro crie `todo_write`: reproduzir a recusa, corrigir pinos e profiling, provar contra os arquivos, gerar APK. Leia o [parecer R49](<../pareceres/PARECER-E7-R49-20261125.md>). **Só PC, zero ADB.** Não instale nem execute APK. Não reabra CPU-2F, F01, ORT-CPU, A8, editor NPU, Vulkan, E8 ou E9. Preserve R49; raiz isolada `D:/Projetos/granite-lab/build/E7-R50-resultados-20261125/`.

## 1. A recusa é determinística

As constantes de [GraniteE7R49Sonda.kt](<../evidencias/E7-R49/E7-R49-GraniteE7R49Sonda.kt#L50-L61>) não são os arquivos. Use estes hashes, já recalculados:

- S89 embeddings: `b3ce59aa21f942522cb1156afa7a1731b09985b949922864b6f3bbf17818d8b7` (a constante atual tem `949862864`).
- S130 posições: `d27961ba6788f7e9bb6d50cc564038abcbe904e5a77deb6cc22c9461c6e01cb3` (a constante atual tem 62 hex, sem `90`).

S89 posições e S130 embeddings já conferem; não os “corrija”. Reproduza RED: com as constantes atuais, `validarEntrada` recusa os dois arquivos reais antes de `abrirEditor`. GREEN só depois da troca, contra os arquivos físicos, não contra cópias fabricadas no teste.

## 2. O que entra no APK novo

- Publique os quatro pinos uma vez e faça identidades, BASE-HASHES e plano copiarem essa fonte. Um teste deve ler as constantes Kotlin (ou o pino gerado delas) e comparar com SHA dos quatro arquivos. Teste que só confere o script Python consigo mesmo não conta.
- No caminho isolado, falha de `enableProfiling` tem de reprovar na abertura, sem `runCatching` que a engula. Não mude o default H1. Não deixe `editorPerfilDir` global ligado fora da sessão da sonda: o open isolado já recebe o diretório por argumento.
- Não redesenhe a bancada. Mantenha uma sessão e um `llm.run` perfilado por forma, no máximo duas formas, sem encoder/projetor, sem retries. Gere `:app:assembleDebug` local, sele SHA, pacote, ABI e log. O APK R49 não serve.

**Relatório obrigatório:** `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R50-RELATORIO.md`, evidências em `evidencias/E7-R50/`, JSON schema v3 + `FormatChecker` e manifesto com o JSON na primeira linha e o Markdown coberto. Perfil ARM64 continua **não executado**. Campo só em ordem posterior, com aprovação do APK novo e janela confirmada.
