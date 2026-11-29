# Granite E7 R54 — EXTENDED × BASIC bloqueado: sem as duas autorizações, zero campo

**25/11/2026 · F10 · tentativa `E7-R54-20261125` · status: bloqueado** (no schema v3: `bloqueada_em_recurso`). A rodada abriu e fechou no **portão da ordem R54**: sem as duas autorizações explícitas do Gustavo nesta conversa — (1) instalar/usar o APK `e1d1e69c017dd617ce9bfce22de93aa9f4453ba332ed2a30b262edd2edcdd2ce` (`E7-R53-apk-nivel.apk`, 11211971 B) e (2) confirmar a janela no OnePlus — **nenhuma medição foi iniciada**. **Zero ADB, zero sessões, zero forwards, zero amostras.** Nada foi instalado, removido, cronometrado ou deduzido sobre ganho.
Ordem: [PROMPT-GRANITE-E7-R54-20261125.md](../prompts/PROMPT-GRANITE-E7-R54-20261125.md) ·
[parecer R53](../pareceres/PARECER-E7-R53-20261125.md) ·
[relatório R53](E7-R53-RELATORIO.md).
**Somente PC, zero ADB** (nenhuma consulta/sonda no aparelho, nenhum APK em campo, sem profiling, sem mudar threads/grafo/arena/encoder/projetor, sem reabrir CPU-2F/F01/A8/NPU/Vulkan/E8/E9, sem tocar no Whisper).

## 0. Tabela de decisão (tudo não executado)

| Pergunta da rodada | Resposta | Base |
|---|---|---|
| BASIC medido (S89 depois S130, 1 `llm.run` não instrumentado por forma, sem warmup/segundo forward) | **não executado** | 0 aberturas, 0 runs |
| EXTENDED medido (mesmo processo e mesma ordem, único delta) | **não executado** | 0 aberturas, 0 runs |
| Triagem ≥8% no `run` não instrumentado, acima da dispersão, sem perder em abertura/ciclo/térmica | **não medida** | zero pares |
| Um par só basta para declarar ganho? | **não — e não há nem um par**; publicar os dois números e dizer se a amostra é inconclusiva continua pendente | 0 amostras |
| Abertura somada ao `run`? | **não somada (e nem medida)** | — |

Nenhum campo de abertura, `run`, ciclo, `VmHWM`, bateria ou térmica existe nesta rodada: todos estão **vazios** nas evidências, com status `nao_executado`. Zero não é métrica.

## 1. Por que a rodada parou no portão

1. **Autorização do APK exato: ausente.** A ordem exige aprovação explícita nesta conversa para instalar/usar o `E7-R53-apk-nivel.apk` (`e1d1e69c017dd617ce9bfce22de93aa9f4453ba332ed2a30b262edd2edcdd2ce`, 11211971 B). Não foi dada. O APK R53 segue selado na evidência R53, **não instalado**.
2. **Janela no OnePlus: não confirmada.** Aparelho exclusivo CPH2747 `100.108.27.64:5555`, no AC, trava própria, Lab no topo, bateria ≤36 °C e diferença <2 °C entre braços — nada disso foi verificado porque a janela não foi concedida. Sem janela, não há contra o que conferir térmica, `VmHWM` ou exclusividade.
3. **Portão veda início parcial.** Sem as duas, a ordem manda entregar só o bloqueio. Preservar o controle (backup + SHA `...391f4`), medir BASIC, medir EXTENDED e devolver o controle (reinstalar backup + arquivar `sha256sum` do `base.apk`) — as quatro etapas do `todo_write` — **não foram iniciadas**. Nenhum `todo_write` de medição foi criado.

O parecer R53 foi lido e respeitado: preparo EXTENDED opt-in aceito no host, meta de 8% não medida, CPU-2F arquivado, E8 fora. A R54 era só a medição condicional — e a condição não se cumpriu.

## 2. O que foi executado — e o que não foi

| Ação | Executada |
|---|---|
| ler prompt R54 (workspace × anexo) e parecer R53 | **sim** (somente host) |
| conferir portão das duas autorizações nesta conversa | **sim** (ambas ausentes) |
| backup e SHA do controle instalado | **0** (exige aparelho) |
| instalar APK R53 / medir BASIC (S89→S130) | **0** |
| medir EXTENDED (S89→S130, único delta) | **0** |
| cronometrar abertura e `run` separados | **0** |
| ler térmica / `VmHWM` / `dumpsys` / trava / Lab no topo | **0** (zero ADB) |
| ligar profiling, mudar threads/grafo/arena/encoder/projetor | **0** (vedado e não feito) |
| reabrir CPU-2F/F01/A8/NPU/Vulkan/E8/E9, tocar Whisper | **0** |
| reinstalar backup do controle, arquivar `sha256sum` do `base.apk` | **0** (nada foi instalado) |
| `push`, `pull`, `rm`, `setprop`, `settings`, `run-as`, `am`, `force-stop`, reboot | **0** |

**Delta no aparelho: nenhum.** Nenhum diretório criado, nenhum dado apagado, nenhum APK substituído (mesmo `applicationId` preservado por inação).

## 3. Custódia e limitações

- Preservados: R53 e toda a cadeia anterior; nenhum selo reescrito, nenhum relatório anterior tocado. Esta rodada acrescenta exatamente **três entradas novas** — `relatorios/E7-R54-RELATORIO.md` e o diretório `evidencias/E7-R54/` (portão, diagnóstico, JSON, validação, manifesto).
- Prompt: workspace `1977 B` SHA `93b8ed70fe326a80c94b341744afd8d2bf7b5d530ee6a408667f9b2f3cedf40e`; anexo `1977 B` SHA `93b8ed70fe326a80c94b341744afd8d2bf7b5d530ee6a408667f9b2f3cedf40e`; **idênticos: True**.
- Limitações: host ≠ ARM64; bloqueio por falta de autorização não é prova de ausência de ganho; `nao_verificado_sem_adb` não é hash instalado — é declaração explícita de que o instalado **não foi lido**; triagem, abertura, ciclo e térmica seguem **não medidos**.
- **Hash instalado ao encerrar: `nao_verificado_sem_adb`.** Esperado do controle: `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4` (64 hex) — **não conferido nesta rodada** por zero ADB. Nenhum `sha256sum` de `base.apk` foi arquivado porque nenhum backup foi coletado.

## 4. Evidências

[E7-R54-PORTAO.json](../evidencias/E7-R54/E7-R54-PORTAO.json) ·
[E7-R54-DIAGNOSTICO.md](../evidencias/E7-R54/E7-R54-DIAGNOSTICO.md) ·
[Relatório JSON](../evidencias/E7-R54/E7-R54-report.json) ·
[Validação](../evidencias/E7-R54/E7-R54-report-validation.txt) ·
[Manifesto](../evidencias/E7-R54/E7-R54-SHA256.txt)

## 5. Próximo passo

Quando (e somente quando) o Gustavo der **nesta conversa** as duas autorizações — APK exato `e1d1e69c017dd617ce9bfce22de93aa9f4453ba332ed2a30b262edd2edcdd2ce` e janela no OnePlus — a medição segue a ordem R54 à risca: backup + SHA do controle instalado, mesmo processo e mesma ordem (S89 depois S130, um `llm.run` não instrumentado por forma/braço, sem warmup/segundo forward, sem profiling), BASIC como controle e EXTENDED como único delta, abertura e `run` cronometrados separados, parada se `VmHWM` faltar/for inválido/pass ar de 3.145.728 KiB, e ao fim reinstalar o backup e arquivar o `sha256sum` do `base.apk`. Um par só não declara ganho: publicar os dois números e dizer se a amostra é inconclusiva, sem somar abertura ao `run`.

Devolvido para parecer. **Nada autoriza aparelho ou APK experimental.**
