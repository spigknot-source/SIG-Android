# DEF-WCPP-013 — Modelo ausente/vazio/truncado/corrompido não gera erro explícito: rota arquivo estaciona em “Mídia selecionada.” e live em “tiny pronto.” (oferta de download em diálogo)

- **ID:** `DEF-WCPP-013`
- **Título:** Modelo ggml ausente/vazio/truncado/corrompido não produz mensagem de erro explícita — a rota arquivo estaciona em “Mídia selecionada.” e a live em “tiny pronto.” (o app desvia para o diálogo de download)
- **Severidade:** **S2** (resultado errado/diagnóstico errado: M3/M4 com bytes presentes mas inválidos são diagnosticados como “ainda não temos o modelo”; no contexto sem interação com o diálogo, nada acontece e nada explica)
- **Motor:** Whisper.cpp · **Modelos:** `tiny` (sabotado no sandbox do lab) · **Hardware:** CPU e Vulkan · **Rotas:** arquivo + microfone vermelho
- **Rodada:** **T05** (Bloco 3)

## Reprodução (por ADB, sandbox do lab apenas)

1. Backup: `adb -s 100.114.88.45:5555 shell su -c 'cp -f /sdcard/Android/data/br.gov.sp.pcsp.whisperlab/files/whisper_models/ggml-tiny.bin /data/local/tmp/t05bak/tiny.bak'`
2. Sabotar (um por vez): M1 `rm -f ggml-tiny.bin` · M2 `truncate -s 0 ggml-tiny.bin` · M3 `head -c 1048576 ggml-tiny.bin > /tmp; cat > ggml-tiny.bin` · M4 `head -c 1048576 /dev/urandom > ggml-tiny.bin`
3. Instrumentar: `am instrument -w -r -e class br.gov.sp.pcsp.launcher.T05RobustezTest -e runId <id> -e cena NEGATIVO -e cenario M<M> -e rota ARQUIVO|VERMELHO -e backend 0|1 -e modelo tiny -e pcm F-CURTO.wav|F-LIVE-C4.pcm br.gov.sp.pcsp.whisperlab.test/androidx.test.runner.AndroidJUnitRunner`
4. Restaurar + conferir: `cp -f /data/local/tmp/t05bak/tiny.bak ggml-tiny.bin && sha256sum ggml-tiny.bin` (= `be07e048…`, 77 691 713 B)

## Taxa de reprodução

**16/16** (M1–M4 × arquivo/vermelho × CPU/Vulkan), processo sempre vivo, **zero** crash nativo, **zero** ANR, **zero** tombstone novo, restore com SHA conferido 16/16.

## Resultado esperado × obtido

- **Esperado (prompt T05 §B3):** sem crash/ANR + **mensagem de erro explícita e compreensível** (status/resumo/terminal + logcat) + sem fallback silencioso + recuperação após restore.
- **Obtido:** sem crash/ANR (PASS nessa parte); **sem mensagem de erro** — arquivo estaciona em `Mídia selecionada.` (resumo vazio, terminal só `$ whisper --aguardando arquivo`), live estaciona em `tiny pronto.` (nunca chega a `Ouvindo`). O runner aguardou o teto (180 s arquivo / ~431 s live) sem estado terminal. `effectiveBackendKind()=0` nos pedidos Vulkan = backend nunca engajado (nada executou — **não** é troca GPU→CPU; o flag mecânico `fallback` do runner misfira aqui, ver relatório).

## Evidências

- `evidencias/T05/celulas/t5-neg-*/t5-neg-*__NEGATIVO__r1.json` (16× `run_status=ERRO`, `status_ui` acima, `tombstone=false`)
- `evidencias/T05/celulas/t5-neg-*/anr-crash.txt` (sem ANR, sem tombstone novo) + `logcat-full.txt`
- `manifestos/MANIFESTO-T05.sha256` (escopo T05)

## Hipótese de causa (apontando arquivo:linha, sem correção)

`WhisperActivity.kt:2512–2520` (`transcribeSelectedMedia`): `!DownloadFileStorage.isComplete(modelFile(model), model.bytes)` → como há `downloadUrl`, chama `confirmModelDownload(model)` (`WhisperActivity.kt:1621–1643`, diálogo `DownloadPlanDialog` “Ainda não temos o modelo … Baixar agora?”) e **retorna sem tocar no status** — o diálogo é a única sinalização, e o runner/usuário sem interação estaciona. `DownloadFileStorage.kt:8–9`: `isComplete` é **só tamanho** (sem SHA) — M3/M4 (1 MB ≠ 77 MB) caem no mesmo ramo de “não baixado”; um arquivo de 77 MB com conteúdo inválido (não testado — fora do escopo seguro do Bloco 3) **passaria** no gate e chegaria ao `whisper_init` nativo. Rota live: recusa silenciosa análoga (nunca `Ouvindo`, sem erro).
