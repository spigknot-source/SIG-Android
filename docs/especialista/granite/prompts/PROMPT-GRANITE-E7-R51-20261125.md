# Granite Lab — E7 R51: perfil ARM64 do editor W8, condicional

**Não comece sem duas autorizações explícitas do Gustavo nesta conversa:** instalar/usar o APK `484c3874a48bed94d4cdc4902d8532fe146154f2b15836ddde73a92a10bbef35` (11.231.287 B, `E7-R50-apk-sonda.apk`) e confirmar a janela no OnePlus. Outro APK, inclusive o R49, está proibido. Sem as duas, entregue só o bloqueio. Leia o [parecer R50](<../pareceres/PARECER-E7-R50-20261125.md>).

Se autorizado, crie `todo_write`: preservar o controle, estagiar e conferir, perfilar as duas formas, exportar e devolver o controle. **Um processo, no máximo dois forwards perfilados** (S89 e depois S130), sem warmup, sem segundo forward, sem retries, sem encoder/projetor. Não reabra CPU-2F, F01, ORT-CPU, A8, editor NPU, Vulkan, E8 ou E9.

## Campo

- Aparelho exclusivo: CPH2747 `100.108.27.64:5555`, no AC, trava cooperativa própria, tela do Lab no topo, bateria ≤36 °C antes de cada forma. Sem dado válido de térmica ou `VmHWM`, pare. Não toque em apps do usuário nem no Whisper.
- Antes de instalar: backup do APK controle `e6r23/12` (`f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4`) e pull de `getExternalFilesDir`. O R50 tem o mesmo `applicationId` e **substitui** o Lab. Depois da coleta, reinstale o controle e confira o SHA antes de encerrar.
- Confira no aparelho, dentro do app, os hashes do APK, do grafo, dos dados e dos quatro insumos. Divergência recusa a forma antes do forward. Plano novo, nonce novo, diretórios de saída inexistentes. `enableProfiling` é prefixo de arquivo: colete o `profile_*.json` efetivo, não uma pasta com esse nome.
- Por forma: uma sessão CPU BASIC/6T, um `llm.run` perfilado, `endProfiling` antes de fechar, recibo com `open/run/materialização/CTC` separados, IDs, `VmHWM` e PSS. Tempos perfilados são diagnósticos, não latência de produto. Pare antes da segunda forma se o recibo não for `ok`, o perfil estiver ausente/vazio, ou `VmHWM` estiver ausente, inválido ou acima de 3.145.728 KiB.

## Decisão

Atribua o perfil por operador sem somar eventos aninhados. Separe `MatMulNBits` do corpo, `lm_head`, atenção/normas/RoPE/casts e tempo não atribuído. Sem dado que discrimine kernel, não fale em i8mm/KleidiAI. Cabeça abaixo de 12% do run observável permanece baixa prioridade. NPU só volta se o perfil sustentar ganho líquido depois de abertura, ponte e sufixo. Não exporte editor HTP nesta rodada.

**Relatório obrigatório, mesmo bloqueado:** `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R51-RELATORIO.md`, evidências em `evidencias/E7-R51/`, JSON schema v3 + `FormatChecker` e manifesto com o JSON na primeira linha e o Markdown coberto.
