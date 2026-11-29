# Granite Lab — E7 R57: medir o A/B BASIC×EXTENDED em campo, condicional

**Não comece sem duas autorizações explícitas do Gustavo nesta conversa:** instalar/usar o APK `7b02c404599658f7954c02b888163d3f37e577772c4b208e4e2e5f4aebd277c0` (11.261.883 B, `E7-R56-apk-ab.apk`, `e2r17` v12/`e6r23`, `arm64-v8a`) e confirmar janela exclusiva no OnePlus. Outro APK está proibido. Sem as duas, entregue só o bloqueio. Leia o [parecer R56](<../pareceres/PARECER-E7-R56-20261125.md>) e o [plano A/B](<../evidencias/E7-R56/E7-R56-PLANO-AB.md>).

Se autorizado, crie `todo_write` primeiro: preservar o controle, medir as 4 células seladas, devolver o controle. **Um processo, quatro células, um `sessao.run` por célula**, sem warmup, sem retry, sem profiling. Não mude threads, grafo, arena, encoder, projetor, pesos ou precisão. Não reabra CPU-2F, F01, ALL, 8T, A8, NPU/HTP, Vulkan, E8 ou E9, nem toque no Whisper.

## Campo

- Aparelho exclusivo CPH2747 `100.108.27.64:5555`, no AC, trava cooperativa própria `D:/Projetos/granite-lab/build/.travas-e7/aparelho-100_108_27_64_5555.lock`, Lab em foco, bateria ≤36 °C antes de cada célula, fonte registrada por célula, delta estrito <2 °C no segundo membro de cada par. Sem leitura válida de fonte ou `VmHWM`, não abrir a célula. Não toque em apps do usuário.
- Antes de instalar: backup e SHA-256 do controle instalado (`f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4`, 64 hex, 11.195.563 B). O R56 tem o mesmo `applicationId` e **substitui** o Lab. Depois da coleta, reinstale esse backup e arquive a saída do `sha256sum` do `base.apk`.
- No aparelho: `pm path` + SHA do APK instalado, grafo/dados e os quatro insumos antes do primeiro forward; plano único com as 4 células `BASIC/S89→EXTENDED/S89→EXTENDED/S130→BASIC/S130`, `batch_id`/nonce novos, diretórios de saída inexistentes. Divergência recusa antes de abrir (`0 opens`, `0 runs`).
- Por célula: abrir, preparar (fora do `run_ms`), exatamente 1 `sessao.run` limpo com `run_ms` só em torno de `OrtSession.run`, `open_ms`/`prep_ms` separados (nunca somar), saída Float32 `[1,S,100352]` validada com SHA-256 do conteúdo, `VmHWM` estrito ≤ 3.145.728 KiB, paridade por digest BASIC×EXTENDED da mesma forma, fechamento em `finally`. Qualquer falha bloqueia as subsequentes. `VmHWM` do mesmo PID é cumulativo: registrar por célula, nunca tratar como pico isolado do braço.

## Decisão

Publique os quatro pares de `open_ms`/`prep_ms`/`run_ms`, `VmHWM`, fonte e SHAs por célula. Um par só e uma passagem por forma **não declaram ganho**: diga se a amostra é inconclusiva, sem somar abertura ao `run`. A triagem de ≥8% no `run` limpo exige dispersão e ciclo/temperatura preservados, fora desta rodada se faltar réplica. Não exporte editor HTP nem reabra frentes vedadas.

**Relatório obrigatório, mesmo bloqueado:** `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R57-RELATORIO.md`, evidências em `evidencias/E7-R57/`, JSON schema v3 + `FormatChecker` e manifesto com o JSON na primeira linha e o Markdown coberto. Diga explicitamente qual hash ficou instalado ao encerrar. Compilado ≠ testado com dublês ≠ medido no Android.
