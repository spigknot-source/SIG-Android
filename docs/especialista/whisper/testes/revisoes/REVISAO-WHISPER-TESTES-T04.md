# REVISÃO — Rodada T04 (Microfone Branco e Microfone Vermelho — Whisper.cpp)

**Data:** 2026-11-26  
**Revisor:** Especialista / Orquestrador  
**Fontes auditadas:**
- `relatorios/RELATORIO-WHISPER-TESTES-T04.md`
- `benchmarks/BENCH-WHISPER-T04-LIVE-B0.md` e `benchmarks/BENCH-WHISPER-T04-LIVE.md`
- `benchmarks/BENCH-WHISPER-T04-BRANCO.md`
- `defeitos/DEF-WCPP-011.md`, `defeitos/DEF-WCPP-012.md` e `defeitos/INDICE-DEFEITOS.md`
- `evidencias/T04/INDEX.md` e `INDEX.md`

---

## 1. Veredito

**T04 ACEITA COM RESSALVAS DOCUMENTAIS MENORES — RODADA T05 LIBERADA.**

A execução técnica da T04 foi excepcional em abrangência, rigor instrumental e honestidade de campo (117 repetições em 73 `run_ids`, tabelas geradas do JSON/JSONL/logcat, 0 números inventados, censuras documentadas com parciais preservadas, anti-wipe 100% cumprido). As ressalvas abaixo são apenas de limpeza documental e não exigem reexecução de nenhuma célula da T04.

---

## 2. Principais achados comprovados na T04

1. **Perfil VAD padrão do APK provado (Passo 0):** `strategy_desc` confirmou **`C2` (`max=9000ms/corte=1000ms`)** em 100% das reps, validando a exigência de não confiar no campo `strategy="vadsegment"`.
2. **Quase todas as células ao vivo estão `FORA` dos SLOs do §6.4.1 (medido, não estimado):**
   - Mesmo no motor mais rápido (`tiny` Vulkan), `TTFT` (3,6–5,8 s), `Δ_ui p95` (5,5–12,7 s) e `lag p95` (4,5–7,5 s) estouram os tetos de motores rápidos (`TTFT ≤ 3,0 s`, `Δ_ui p95 ≤ 4,0 s`, `lag p95 ≤ 4,0 s`).
   - **`DEF-WCPP-005` provado no ao vivo:** em `F-LIVE-C5` (121 s contínuos), `base` CPU sob janelas curtas (`C1`/`C2`/`C2_700`) degrada 10× frente à `B0` (`idx_peak=10`, `stop_finalize` 150–171 s vs `idx_peak=1`, `stop_finalize` 14 s na `B0`).
3. **Novo defeito crítico `DEF-WCPP-011` (S2 — achado de alto impacto):**
   - Amostragem a 1 Hz flagrou **reescrita de texto já marcado como `COMMITTED` em 47/95 reps** (todos os modelos, backends e perfis VAD), causada pelo reparo deferido de região retida (`live_repair`/`pending_repair`) e pelo flush final. Explicação convincente para o 0/937 da T03 S10 (que parava aos 30 s sem dreno completo).
4. **Novo defeito `DEF-WCPP-012` (S2 — `v3Turbo` ao vivo inviável):**
   - `v-turbo-vk-c4` levou 418 s para 28 s (RTF ≈ 15×, TTFT 67,9 s, `stop_finalize` 379 s, PSS pico 2,3 GB); `v-turbo-vk-c1` disparou **33 `main_stall`** e excedeu o teto (censura honesta com 882 eventos preservados); `v-turbo-cpu-c4` não atingiu estado terminal no teto.
5. **Oráculo da cauda (§6.4.4a) — hipótese de perda por `Parar` refutada:**
   - Em 45 verificações (`C4`/`C5`), **0 `CAUDA_PERDIDA`** (31 `CAUDA_OK` + 14 `CAUDA_TROCA` por erro de reconhecimento ASR, com `balanced=true` e `perdidas=0`). O dreno no `Parar` preserva a cauda.
6. **Demais verificações fechadas:**
   - **`DEF-WCPP-001` quantificado:** falso `pipeline-rejected` ocorre em **13/17 (76%)** das paradas no meio da fala e **0/73** no EOF, sempre sem perda de amostra.
   - **Scroll manual com overflow real (pendência T03 S11):** resolvido em `scroll-tiny-vk-c5` (`conteúdo 1259 > view 1204`, posição preservada).
   - **Disjuntor da prévia (§6.4.4d):** skips preventivos seguraram a carga sem interromper definitivos (18/18 em C5) e sem precisar disparar trip (`preview_failures` máx 0).
   - **Três relógios (`DEF-WCPP-003`):** reconciliados em 95 reps (`eficiência = áudio/decode` em 100%).
   - **Microfone branco:** 22/22 `clipboard==tela`, resumo coerente e RTF compatível com T02 (após auto-detecção e reexecução limpa das 6 células Vulkan).
   - **Auto-auditoria exemplar:** B0 APK1 arquivada em `superseded-b0-apk1/`, vacinas de driver/watchdog aplicadas, `audio_ctx` classificado honestamente como `NAO_MEDIDO`, OpenCL classificado como `NAO_MEDIDO (bloqueado por DEF-WCPP-006)`.

---

## 3. Apontamentos para saneamento rápido na abertura da T05 (sem reexecutar T04)

1. **Limpeza documental pontual (2–3 min):**
   - `defeitos/INDICE-DEFEITOS.md`: remover o cabeçalho vazio duplicado `## Atualizações da T04` na linha 25; trocar `\DEF-WCPP-001\`..`\DEF-WCPP-012\` por crases `` `DEF-WCPP-*` `` (linhas 50–56); atualizar a coluna `Estado` do `DEF-WCPP-005` na tabela principal (remover o trecho antigo `não remedido no ao vivo`).
   - `evidencias/T04/INDEX.md`: corrigir a linha 8 para linkar `benchmarks/BENCH-WHISPER-T04-BRANCO.md` e remover o parágrafo `Blocos:` duplicado (linhas 37–45).
2. **Conformidade estrutural do relatório (§8 do plano):**
   - O relatório T04 omitiu no corpo as seções explícitas de **comandos executados + exit codes** (§8 item 6) e **lista de arquivos produzidos** (§8 item 10), além de referenciar `§8.2` inexistente na linha 109. A partir da **T05**, manter literalmente os **10 itens numerados do §8**.
3. **Diagnóstico rápido do `WER C1 ≈ 1,0–1,4` (para não distorcer a T06):**
   - Em `BENCH-WHISPER-T04-LIVE.md`, `c1_75s.pcm` teve WER > 1,0 em todos os modelos (até `small` com 1,12–1,22), enquanto `F-LIVE-C5` teve WER 0,07–0,24. Na abertura da T05 (ou nota para a T06), inspecionar em 1 minuto se `ref-F-LIVE-C1.txt` está desalinhada do áudio `c1_75s.pcm` (sem reexecutar a T04; apenas registrar a causa).

---

## 4. Liberação

**Rodada T05 liberada** conforme `prompts/PROMPT-WHISPER-TESTES-T05.md`.
