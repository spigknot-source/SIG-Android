# RELATÓRIO — Rodada T05 (Robustez, Ciclo de Vida, Estresse Térmico e Alucinação em Silêncio — Whisper.cpp)

**Data:** 2026-11-26 (America/Sao_Paulo) · **Executor:** agente IA (lead) + subagente `t05-impl` (instrumentação)
**Aparelho:** PJA110 / SM8550, serial `100.114.88.45:5555` (CPH2747 não usado) · **Transporte:** ADB Wi-Fi
**Revisão que liberou:** `revisoes/REVISAO-WHISPER-TESTES-T04.md` (aceita com ressalvas documentais menores)

> Este relatório segue literalmente os **10 itens numerados do §8 do plano**
> (`planos/PLANO-TESTES-WHISPER.md`). Todas as tabelas vêm dos JSONs/CSV gerados
> pelo analisador (`scripts/t05_analisar.py`); nenhum número foi digitado à mão.
> Dado não medido = `NAO_MEDIDO` (regras 10–11).

---

## 1. Resumo executivo e veredito

**Veredito: T05 EXECUTADA — 41/41 células COMPLETA no driver, 2 fichas novas (`DEF-WCPP-013` S2, `DEF-WCPP-014` S3), pronta para revisão antes da T06.**

- **B1 (20 sessões):** sem vazamento — PSS por rota estável (ARQ 170→208 MB em dente-de-serra GC, VER 372→376 MB plano), threads 31–32, FDs 147–154, sem órfãos (du `files/art-lab` +104 KB = os próprios JSONs). Backend Vulkan nas 20, zero fallback.
- **B2 (12 transições):** 12/12 OK, `effectiveBackendKind()==pedido` em todas, sem crash/ANR, texto coerente (marcador `ALFA-SETE` onde aplicável); `releaseLoadedModel` pós-`v3Turbo` derruba PSS em 410 MB (arquivo) e 1,7 GB (live, pico 2,3 GB).
- **B3 (M1–M4 × arquivo/vermelho × CPU/Vulkan):** 16/16 sem crash nativo, sem ANR, sem tombstone novo; **mas sem mensagem de erro explícita** — arquivo estaciona em `Mídia selecionada.`, live em `tiny pronto.` (só o diálogo de download sinaliza) → **`DEF-WCPP-013`**. Restore com SHA conferido 16/16.
- **B4 (escrita):** sabotagem segura funciona e é detectada pela sonda 6/6; transcrições seguem íntegras (a sonda não está na rota real de saída) — sem crash. Reação do app à falha de escrita **no próprio diretório de saída**: `NAO_MEDIDO (segurança do dispositivo)` — sabotar `/sdcard/SIG/Whisper` atingiria área compartilhada com o launcher.
- **B5 (`v3Turbo` Vulkan):** 4/4 OK, backend Vulkan mantido (ef=1), pico PSS ≈ 610 MB (arquivo) / 2,25 GB (live), pós-release ≈ 165/590 MB; sem `OutOfMemory`/`VK_ERROR`/kill — sem troca silenciosa.
- **B6 (2× 5 min):** 22 + 42 iterações, sem crash/ANR/thermal kill, `effectiveBackendKind` pedido o tempo todo; **degradação térmica de RTF não mensurável** (Δtemp ≤ 1 °C, `thermal_status=0` — noite fria, carga modesta).
- **B7 (`F-SILENCIO`):** 28/28 reps não-vazias — alucinação sistemática com rótulo fixo por modelo (tiny `[MÚSICA]`, base `[MÚSICA DE FUNDO]`, small `[Som de fio]`, turbo `...`) → **`DEF-WCPP-014`**. Sem os clássicos (`Obrigado` etc.).
- Custo de método: 4 bugs de harness encontrados e corrigidos no caminho (detalhados no §7), nenhum mascarou resultado final — todas as células afetadas foram refeitas em aparelho quieto.

## 2. Estado inicial e final do aparelho

**Inicial** (`evidencias/T05/00-prevoo/`, `RESUMO-PREVOO-T05.md`): PJA110, bateria 100 % (AC, 28,8 °C, `Thermal Status: 0`), Data-Free ≈ 647 GiB (69 %), `.so` v15 `e937ed6b…`, pacotes lab/`.test`/launcher presentes, instrumentação registrada, modelos `tiny` 77 691 713 B (`be07e048…`) / `base` / `small` / `v3Turbo` 1 624 555 275 B conferidos por tamanho+SHA, fixtures + PCMs no sandbox (inclui `F-SILENCIO.wav` + `F-SILENCIO.pcm` provisionado nesta rodada, SHA conferido aparelho=host). Git HEAD `4bf079e1060b1c0e49fba5853d0bb0e275731186`, WIP alheio extenso preservado (ver `10-git-status.txt`).

**Final:** mesmos pacotes (launcher intacto — só `install -r` no `.test`, 4 vezes), modelos íntegros (`tiny` restaurado e conferido por SHA após cada sabotagem do Bloco 3; posse `u0_a534` devolvida após o achado do Bloco 4), sem tombstone novo, armazenamento e bateria/temperatura normais. Nenhum commit, nenhuma publicação, nenhum wipe (`uninstall`/`pm clear`/`connected*Test` jamais executados contra o launcher).

## 3. O que foi executado célula por célula

41 run_ids, todos `COMPLETA` no driver (rc=0). `run_status` do runner: `OK` onde houve transcrição terminal; `ERRO` (esperado) nas 16 NEGATIVO (recusa sem estado terminal — o dado).

| Bloco | run_id(s) | Cena | Resultado |
|---|---|---|---|
| B1 | `t5-sessoes20` | SESSOES20 (10 arq tiny-VK + 10 ver C4 tiny-VK, 1 processo) | COMPLETA 389→415 s; 20/20 OK |
| B2 | `t5-transicao` | TRANSICAO (12 passos: tiny→base→small→tiny→turbo→tiny × CPU↔VK × arq/ver-cancel/branco) | COMPLETA 612 s; 12/12 OK, 0 fallback |
| B3 | `t5-neg-m1..m4-{arq,live}-{cpu,vk}` (16) | NEGATIVO (backup SHA → sabotagem → 1 tentativa → restore SHA) | COMPLETA 184 s (arq) / 431 s (live) cada; runner ERRO 16/16 (sem crash/ANR) |
| B4 | `t5-esp-{dir,blq}-{arq,bra,ver}` (6) | ESPACO (sonda no probe sabotado + rota real) | COMPLETA; sonda detecta 6/6; transcribe OK 6/6 |
| B5 | `t5-oom-turbo-vk` | OOM (3× arq F-CURTO + 1× ver C4, turbo-VK) | COMPLETA 685 s; 4/4 OK |
| B6 | `t5-term-1-small-vk`, `t5-term-2-base-cpu` | TERMICA (loop ≥ 300 s, amostra/20 s) | COMPLETA 314/303 s |
| B7 | `t5-sil-arq-{tiny,base,small,turbo}-{cpu,vk}` (8) + `t5-sil-{bra,ver}-{tiny,base,small}-vk` (6) | SILENCIO (2 reps internas) | COMPLETA; 28/28 não-vazias |

Células FALHOU/BLOQUEADO de canários e debug (rc=125/0) durante a estabilização do harness permanecem no ledger como história; cada uma foi refeita com `--forcar` em aparelho quieto (o rerun é o resultado válido). `t5-sessoes20-pcm-desvio/` preserva a passagem com PCM cru (ver §7).

## 4. Tabelas de métricas

Fonte: `benchmarks/BENCH-WHISPER-T05-ROBUSTEZ.md` (+ `.csv`, `BENCH-WHISPER-T05-SESSOES.csv`, `BENCH-WHISPER-T05-TERMICA.csv`), gerados pelo analisador (checks OK: 41 reps; `serie_termica_host.json` e dir `-pcm-desvio` excluídos por desenho).

- **B1 (leak):** ARQUIVO Δpss +37 543 KiB (170 213→207 756, dente-de-serra: máx 211 164, mín 170 213), fdsΔ −2, threads 31–32; VERMELHO Δpss +3 613 KiB (372 266→375 879), fdsΔ +4, threads 32. Critério (> +50 MB monotônicos): **não atingido em nenhuma rota** — sem ficha. `t_transcribe` estável (arq 3,4–5,9 s; ver 31,3–31,7 s). Temps 30,1→30,8 °C. cache/ estável (33180 KB); `files/art-lab` +104 KB (= JSONs da rodada).
- **B2 (transições):** 12/12 `backend_ok=True`, `fallback=False`; marcador `ALFA-SETE` presente nos passos tiny-arquivo; quedas pós-release: p9 409 739 KiB, p11 1 716 428 KiB. Sem crash/ANR (processo único do início ao fim).
- **B3 (negativos):** `tombstone=False` 16/16; `restaura_confere=True` 16/16; `fallback=True` só nos pedidos Vulkan — backend nunca engajado (efetivo=0 = default parado, nada executou; **não** é troca GPU→CPU — ver §5/`DEF-WCPP-013`).
- **B4 (espaço):** `escrita_ok=False` 6/6 (sonda detecta `chmod 500` e arquivo-bloqueio); `status_ui` = sucesso 6/6 (isolamento: o probe não é a saída real). Sem crash.
- **B5 (OOM):** arquivo 3× OK (t ≈ 74–76 s, ef=1; pico PSS 623 900/584 927/579 023 KiB; pós-release 167 804/584 055/166 819 KiB); vermelho-1 OK (437 s, pico 2 310 111 KiB ≈ 2,25 GB, pós 592 478 KiB). Sem OOM/VK_ERROR/lowmemory/thermal kill (logcat varrido pelo driver).
- **B6 (térmica):** T5-TERM-1 (small-VK): 22 iters, 313 s, bateria 27,3→27,6 °C, status 0→0, RTF 1,208→1,078, ef=1 sempre. T5-TERM-2 (base-CPU): 42 iters, 302 s, 27,7→28,7 °C, status 0, RTF 0,626→0,623, ef=0 sempre. **Degradação térmica: não** (Δtemp ≤ 1 °C) — ambiente-limite, não veredito de produto.
- **B7 (silêncio):** `nao_vazio=2/2` nas 14 células (contrato; regex do runner `aluc=0` cobre só os clássicos): tiny `[MÚSICA]`, base `[MÚSICA DE FUNDO]`, small `[Som de fio]`, turbo `...`. BRA rep2 = 2× rep1; VER estável duplo. Detalhe por rep na §8 do BENCH.

Classe `DENTRO`/`FORA` de §6.4.1: **não aplicável** — a T05 não mede SLOs de latência ao vivo (isso foi a T04); as células aqui classificam-se pelo veredito do bloco (acima).

## 5. Achados / `DEF-*`

- **Novos:**
  - [`DEF-WCPP-013.md`](../defeitos/DEF-WCPP-013.md) (S2): modelo ausente/vazio/truncado/corrompido sem erro explícito — arquivo estaciona em `Mídia selecionada.`, live em `tiny pronto.` (só o diálogo de download sinaliza; `isComplete` é só tamanho, `DownloadFileStorage.kt:8`). 16/16, sem crash/ANR/tombstone, restore 16/16.
  - [`DEF-WCPP-014.md`](../defeitos/DEF-WCPP-014.md) (S3): alucinação sistemática em silêncio — rótulo fixo por modelo, 28/28 reps, 4 modelos × CPU/Vulkan × 3 rotas.
- **Atualizados:** `INDICE-DEFEITOS.md` (+ seção T05; Estado `DEF-WCPP-005` já saneado na abertura).
- **Sem ficha (com motivo):** B1 (sem leak), B2 (zero fallback), B5 (sem OOM), B6 (sem degradação mensurável), B4-real-output (`NAO_MEDIDO`, §7), `fallback=True` mecânico nas NEGATIVO-VK (backend nunca engajado — documentado, não é troca).

## 6. Comandos executados e exit codes

- Builds `.test` (`gradlew -PwhisperLab=true :app:assembleWhisperlabDebugAndroidTest`): v1/v2/v3/v4 → `BUILD SUCCESSFUL` (11 s / 7 s / 6 s / 5 s), logs em `00-prevoo/build-t05-test-apk*.log`.
- `adb install -r ...app-whisperlab-debug-androidTest.apk` (4×) → `Success` (nunca `uninstall`; launcher jamais tocado).
- `t05_driver.py prevoo` → `PRE-CONDICOES OK` (bateria, temp, pacotes, lib v15, modelos, fixtures, margem /data).
- `t05_driver.py celulas` (41 células em 7 specs, `--somente`/`--forcar`): todas `COMPLETA`, rc=0. Canários intermediários: rc=125 (watchdog de despacho — calor + driver duplo, superado) e FALHOU rc=0 (morte por force-stop de driver órfão, §7); BLOQUEADO (sabotagem que não pegava — paths, §7).
- Provisionamento: `ffmpeg` (F-SILENCIO.pcm), `adb push` + `su cp/chown/chmod` (fixtures + reseed do `tiny` a partir do launcher íntegro), `sha256sum` de conferência — todos rc=0.
- Nenhum `git commit/push`, nenhuma publicação, nenhum wipe.

## 7. Desvios (e vacinas aplicadas)

1. **PCM cru via FixtureProvider (B1 1ª passagem):** `F-CURTO.pcm` no `transcribeSelectedMedia` → `FFmpegKit failed to start` + `NoClassDefFoundError` 10/10 (metade live OK). Causa: rota arquivo exige container (FFmpeg); PCM cru não é suportado. **Vacina:** ARQUIVO usa `F-CURTO.wav` (specs + defaults do runner); passagem preservada em `celulas/t5-sessoes20-pcm-desvio/`; rerun limpo 20/20.
2. **`restaurar_modelo` com `.format` quebrado** (`"cp -f {} {} && chmod 660 {}"` com 2 args → `IndexError`): restore nunca executava; `t5-neg-m1-arq-vk` seguinte fez backup do vazio. **Vacina:** 3º arg + verificação (backup: existe+SHA+tamanho oficial; restore: existe+SHA pós; `HarnessAbort` em vez de contaminar).
3. **Dois drivers concorrentes (o mais grave):** `job_kill` matou o wrapper pwsh mas o `python.exe` (PID 28176 + cliente adb 41036) sobreviveu e seguiu sabotando/instrumentando por ~20 min, cruzando com canários (mortes `Process crashed` por force-stop alheio, backup envenenado com 1 MB). **Vacinas:** matar por PID/cmdline e conferir (`Get-CimInstance`); disciplina de driver único antes de cada rodada; `esperar_morte` (dreno de pidof pós-force-stop — o kill do AM é assíncrono); backup com gate de tamanho oficial (impede envenenar o `.bak`); reseed do `tiny` a partir do launcher íntegro (somente leitura).
4. **Restore root quebrava o app:** `cp` via su criava modelo `root:ext_data_rw` ilegível p/ o app (`canRead()=false` → B4 falhou com “modelo ausente ou ilegível”). **Vacina:** `chown UID:ext_data_rw` no restore (UID via `dumpsys`).
5. **`/data/data` × `/data/user/0` divergem** neste aparelho (esqueleto root vs dir real) + CWD do `run-as` é a raiz do pacote (faltava `files/`): sabotagem B4 caía no vazio / criava irmãos fantasmas. **Vacina:** tudo via `run-as` com prefixo `files/`, com verificação (`ls -ld dr-x` / teste de escrita); `files/` raiz é root (sem `mkdir` — alvo sob `art-lab/`).
6. **Watchdog de despacho vs NEGATIVO:** parcial “iniciado” era apagado pela limpeza e cenas sem parcial intermediária morriam aos 240 s. **Vacinas:** parcial antes/depois da limpeza (ordem), teto 180 s no ARQUIVO negativo, `logcat-full.txt` sem filtro + `anr-crash.txt` (tombstones/ANR/crash-buffer) em toda NEGATIVO.
7. **Resfriamento:** `resfriar()` só olhava bateria (34,4 °C com skin 45,8 °C/status 3 travou um despacho). **Vacina:** gate também em skin<38 e status<3; TÉRMINA resfria até 33 °C entre corridas (§B6).
8. Escopo honesto do B4: sabotagem em probe isolado ≠ saída real; reação à falha **na saída real** = `NAO_MEDIDO (segurança do dispositivo)` — sabotar `/sdcard/SIG/Whisper` atingiria área compartilhada com o launcher.

## 8. Confirmações de governança

- **Anti-wipe:** nenhum `adb uninstall`, `pm clear`, `connectedDebugAndroidTest`/`connectedAndroidTest` contra `br.gov.sp.pcsp.launcher` (só `am force-stop` no lab/`.test` + `install -r` no `.test`).
- **Zero alteração de produção:** `app/src/main/**`, `cpp`, `NativeDependencyManager.kt`, pacotes/ZIPs intocados (verificação: `git status` final só lista teste/scripts/docs da campanha + WIP alheio pré-existente). Código novo só em `app/src/androidTest/**` (flavor whisperlab) e `docs/.../scripts/`.
- **Zero publicação/commit/push:** nada publicado, nada commitado.
- **WIP alheio preservado:** `10-git-status.txt` (início) vs status final — só acréscimos da campanha; HEAD `4bf079e` inalterado.
- **Sem sobrescrita T01–T04:** tudo novo em `evidencias/T05/` + `manifestos/MANIFESTO-T05.sha256`; saneamento T04 restrito ao pontual liberado (sem reexecução).
- **Regra 10:** zero fallback silencioso em 41 células (efetivo sempre == pedido onde houve execução); negativas-VK documentadas como backend-não-engajado.
- **Regras 7/11:** ausência de log tratada como ausência de evidência (gates de instrumento documentados); nada estimado.

## 9. Pendências e sugestões para a T06

1. `DEF-WCPP-013`: erro explícito para modelo inválido + validação de conteúdo (SHA/tamanho já existem no pacote nativo — estender aos ggml) em vez de só diálogo de download; decidir se live deve recusar com mensagem.
2. `DEF-WCPP-014`: avaliar `no_speech_threshold`/gate de energia em silêncio; o acúmulo rep2 do BRANCO (2×) merece confronto com `DEF-WCPP-002/007` (“não mistura” vs apêndice entre gravações).
3. `fallback` mecânico do runner (efetivo≠pedido com nada executado) → refinar semântica (ex.: `NAO_ENGajADO`) para não poluir a T06.
4. B6 com calor real (dia quente ou carga maior): a degradação térmica de RTF segue `NAO_MEDIDA` (Δtemp ≤ 1 °C aqui).
5. B4 saída-real segue `NAO_MEDIDO`; se a T06 quiser cobri-lo, precisa de alvo isolado de verdade (dir de sessão dedicado, nunca `/sdcard/SIG` compartilhado).
6. Nota C1-WER (T04): `refs_c1.txt` (1 ocorrência) × `c1_75s.pcm` (loop ~3–4×) — expandir a referência para o loop integral ou pontuar por marcador (ver `00-prevoo/nota-C1-WER.md`).
7. Vacinas de harness desta rodada que viram regra: kill por PID de drivers órfãos (nunca só o wrapper), `files/` prefixo em `run-as`, `chown` pós-`cp` root, backup com gate de tamanho, dreno pós-force-stop, parcial-antes-da-limpeza.

## 10. Lista de arquivos produzidos + manifesto

Manifesto: `manifestos/MANIFESTO-T05.sha256` (escopo próprio T05; verificado com `sha256sum -c` no diretório do workspace).
Gerados (amostra; lista completa no manifesto + `evidencias/T05/INDEX.md`):

- `relatorios/RELATORIO-WHISPER-TESTES-T05.md` (este)
- `benchmarks/BENCH-WHISPER-T05-ROBUSTEZ.md` + `.csv` + `BENCH-WHISPER-T05-SESSOES.csv` + `BENCH-WHISPER-T05-TERMICA.csv`
- `defeitos/DEF-WCPP-013.md`, `defeitos/DEF-WCPP-014.md`, `defeitos/INDICE-DEFEITOS.md` (+ seção T05)
- `evidencias/T05/INDEX.md`, `00-prevoo/` (13 arquivos), `celulas/<41 run_ids>/` (celula.json, instrument.txt, logcat.txt, logcat-full.txt, JSONs, amostras, passos, anr-crash), `t05_ledger.jsonl`, `tabelas-resumo.md`
- `scripts/t05_driver.py`, `t05_analisar.py`, `spec-t05-b{1..7}-*.json` (7)
- `app/src/androidTest/.../T05RobustezTest.kt`
- `prompts/PROMPT-WHISPER-TESTES-T05.md` (cópia de trabalho; original no anexo da sessão)

**STOP — T05 concluída. Aguardando revisão antes da T06 (consolidação da Fase A).**
