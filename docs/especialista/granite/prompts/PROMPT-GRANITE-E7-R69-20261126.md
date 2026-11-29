# Granite Lab — E7 R69: piloto de campo A×P1 (cauda T200 primeiro) no OnePlus 15

> **PRÉ-REQUISITO OBRIGATÓRIO:** só execute esta ordem após aprovação explícita de Gustavo do APK candidato `E7-R68-candidato.apk` (`SHA-256 f6f3d4b880df782dd6461860b83ace066a145ca8c50aa31eaebc0cda4afdc251`, `11.215.119 B`) e confirmação de janela exclusiva no OnePlus 15 CPH2747 (`100.108.27.64:5555`). Nunca toque no PJA110 do Whisper.

Primeiro crie `todo_write`: validar pinos/trava/ambiente, selar plano AB/BA com nonces, executar os 2 pares com portão de memória por célula, restaurar controle `e6r23/12`, auditar paridade/deltas e selar o pacote. **F10 · tentativa `E7-R69-20261126` · piloto de campo exclusivo A×P1 (delta único `tail_first_acoustic`).** Base: [parecer R68](<../pareceres/PARECER-E7-R68-20261126.md>) e [plano E7 §4](<../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L52-L76>).

## 1. Pinos, custódia do aparelho e pré-checagens

- **Aparelho:** OnePlus 15 CPH2747 (`100.108.27.64:5555`), trava exclusiva `D:/Projetos/granite-lab/build/.travas-e7/aparelho-100_108_27_64_5555.lock`.
- **Backup e restauração obrigatórios:** antes de instalar o candidato, fazer backup e `sha256sum` do `base.apk` instalado; ao final (inclusive em erro ou aborto), reinstalar o controle `e6r23/12` (`11.195.563 B`, SHA `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4`) e confirmar seu `sha256sum` pós-restauração no dispositivo.
- **APK candidato único:** `D:/Projetos/granite-lab/build/E7-R68-resultados-20261126/E7-R68-candidato.apk` — conferir SHA `f6f3d4b880df782dd6461860b83ace066a145ca8c50aa31eaebc0cda4afdc251` antes e após `adb install` (`sha256sum` do `base.apk` no aparelho). Proibido recompilar.
- **Recorte pinado (40 s, 6×T400 + 1×T200):** WAV SHA `2da798ea97963cfbea8b8734a244bb2bbf0a8300eb3c78cc0ecd3498a6699abc`.
- **Condições ambientais antes de cada célula:** AC ligado, tela/Lab em foco, bateria ≤36 °C, Δ<2 °C intra-par; registrar temperatura e nível de bateria antes e depois de cada célula.

## 2. Matriz experimental (plano selado antes do 1º disparo)

- Gerar e selar por SHA-256 o plano `E7-R69-plano.json` antes do primeiro lançamento, com nonces únicos persistidos antes de cada despacho, sem retry nem aquecimento ocultos:
  - **Par 1 (AB):** `r69-p1-a` (`tail_first_acoustic: false`, H1 política A) → `r69-p1-p1` (`tail_first_acoustic: true`, P1).
  - **Par 2 (BA):** `r69-p2-p1` (`tail_first_acoustic: true`, P1) → `r69-p2-a` (`tail_first_acoustic: false`, H1 política A).
- **Em cada célula:** PID fresco (`am force-stop` antes), `runs = 2` (frio + quente no mesmo PID), mesma rota H1 política A (`HTP` estrito T200/T400, projetor CPU, editor W8 `int8b-blk128` 6T `BASIC_OPT`, 8 s/2 s, `PRESERVE`, `PURGE_CLOSE_EDITOR`, `bucket_swap_close_both_first=true`), mudando **exclusivamente** `tail_first_acoustic`.
- **Portão de memória após CADA célula:** ler `VmHWM` efetivo do PID da célula e `PSS` pontual. Se faltar prova de `VmHWM` ou `VmHWM > 3.145.728 KiB` (3 GiB), **abortar imediatamente as células seguintes**, gravar recibo terminal de falha e restaurar o controle `e6r23/12`.

## 3. Critérios de verificação e go/no-go

- **Paridade exata obrigatória em todas as 8 passagens (4 células × 2 runs):**
  - Texto normalizado/raw com SHA-256 `e268a466c78d3466346ec81290aeff59330973765db53b782c788ac05fb6643b` e assinatura de trechos `2219bbb8030fffdc`, além de paridade exata dos hashes `ctc_ids` por trecho (0..6) entre A e P1.
- **Invariantes P1 nos recibos:**
  - `tail_first_acoustic = true`, `ordem_execucao = a6,0,1,2,3,4,5,e6`, `editor_opens_por_wav = 1` (frio e quente), `bucket_previsto_vs_calculado.todos_ok = true`, todos os 7 trechos presentes em `chunks` (com `timeline` e `frontend`), `progress_monotonic = true`, zero `open encoder` com `llm` aberto.
  - Em A: `tail_first_acoustic = false`, `editor_opens_por_wav = 2` (frio e quente).
- **Go técnico:** mediana dos 2 pares no 2º WAV (quente) com ganho **≥4,5 s**, mesma direção nos dois pares; ciclo completo (frio+quente) não pior; `VmHWM ≤ 2.935.808 KiB` (triagem, folga ~205 MiB) em todo o ciclo; paridade exata.
- **Trade-off obrigatório para decisão de Gustavo:** reportar explicitamente `first_text_ms` / `job_to_first_nonblank_chunk_ms` frio e quente de A vs P1 (esperado +2,5–3,5 s no recorte de 40 s). **Não** declarar o trade-off aceitável por conta própria.
- **Refutação:** `VmHWM > 2.935.808 KiB`; ganho quente <4,5 s; divergência de texto/CTC/invariantes; ou `editor_opens_por_wav != 1` em P1.

## 4. Entregáveis e selos

- Relatório obrigatório: `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R69-RELATORIO.md` (tabela de decisão, tabela completa das 4 células frio/quente com cada delta, mediana, dispersão, `VmHWM`, `PSS`, `editor_opens`, `first_text_ms`, paridade exata, custódia do `base.apk` antes/depois e classificação clara sem relaxar metas).
- Evidências: `D:/Projetos/SIG/docs/especialista/granite/evidencias/E7-R69/` (plano selado, CSV de tempos/memória, recibos/logs brutos ou referenciados, `E7-R69-report.json`, validação `Draft202012Validator` + `FormatChecker` com positivo e negativo `bloqueada_para_campo`, e manifesto `E7-R69-SHA256.txt` com `evidencias/E7-R69/E7-R69-report.json` na 1ª linha e Markdown coberto).
- Brutos: `D:/Projetos/granite-lab/build/E7-R69-resultados-20261126/`.
- Não abrir E8/E9, não promover variante sem parecer, não tocar em F01/Whisper/SIG de produção.
