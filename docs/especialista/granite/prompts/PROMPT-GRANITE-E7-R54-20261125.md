# Granite Lab — E7 R54: medir EXTENDED contra BASIC, condicional

**Não comece sem duas autorizações explícitas do Gustavo nesta conversa:** instalar/usar o APK `e1d1e69c017dd617ce9bfce22de93aa9f4453ba332ed2a30b262edd2edcdd2ce` (11.211.971 B, `E7-R53-apk-nivel.apk`) e confirmar a janela no OnePlus. Sem as duas, entregue só o bloqueio. Leia o [parecer R53](<../pareceres/PARECER-E7-R53-20261125.md>).

Se autorizado, crie `todo_write`: preservar o controle, medir BASIC, medir EXTENDED, devolver o controle. **Não ligue profiling.** Não mude threads, grafo, arena, encoder ou projetor. Não reabra CPU-2F, F01, A8, NPU, Vulkan, E8 ou E9.

## Medição

- Aparelho exclusivo CPH2747 `100.108.27.64:5555`, no AC, trava própria, Lab no topo, bateria ≤36 °C e diferença <2 °C entre braços. Sem térmica ou `VmHWM` válido, pare. Não toque no Whisper.
- Antes de instalar: backup e SHA do controle instalado. O valor correto tem 64 hex: `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4`. Depois da coleta, reinstale esse backup e arquive o `sha256sum` do `base.apk`, não só o pedido.
- Mesmo processo e mesma ordem para os dois braços: S89 e depois S130, um `llm.run` não instrumentado por forma/braço, sem warmup e sem segundo forward. BASIC é o controle; EXTENDED é o único delta. Cronometre abertura e `run` separados. Pare se `VmHWM` faltar, for inválido ou passar de 3.145.728 KiB.
- A triagem pede ≥8% no `run` não instrumentado, acima da dispersão, sem perder em abertura, ciclo ou térmica. Um par só não basta para declarar ganho: publique os dois números e diga se a amostra é inconclusiva. Não some abertura ao `run`.

**Relatório obrigatório, mesmo bloqueado:** `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R54-RELATORIO.md`, evidências em `evidencias/E7-R54/`, JSON schema v3 + `FormatChecker` e manifesto com o JSON na primeira linha e o Markdown coberto. Diga qual hash ficou instalado ao encerrar.
