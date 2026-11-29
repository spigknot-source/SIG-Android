# PROMPT — Rodada T06 · Consolidação da Fase A (Whisper.cpp)

Você é o **executor** da campanha de testes do Whisper local do SIG Android. A **T05 foi aceita** (`revisoes/REVISAO-WHISPER-TESTES-T05.md`), encerrando a bateria de execução da Fase A (Whisper.cpp).

**Esta é a Rodada T06 — Consolidação da Fase A (`CONSOLIDACAO-FASE-A.md`).** É uma rodada **puramente analítica e de consolidação no host**: **NÃO** é necessário rodar novos testes no aparelho PJA110 nem instalar APKs.

---

## 0. Regras invioláveis (valem do início ao fim)

1. **Zero edição de produção:** NÃO alterar `app/src/main/**`, `app/src/main/cpp/**`, `NativeDependencyManager.kt`, pacotes nativos ou ZIPs. Esta rodada também **não corrige código ainda** — o plano de correção só será executado após a T10 (após fechar também a Fase B / Onnx RT).
2. **Zero execução destrutiva / zero toque no aparelho:** não precisa conectar ao PJA110; se por qualquer motivo consultar `adb`, manter estritamente o anti-wipe.
3. **Zero publicação / git write:** NÃO commitar, NÃO dar push, NÃO publicar nada. Preservar 100% do WIP alheio (`git status --porcelain` + `HEAD` antes/depois).
4. **Zero número digitado à mão:** todas as tabelas quantitativas de `CONSOLIDACAO-FASE-A.md` devem ser geradas ou validadas automaticamente por um script de host (`scripts/t06_consolidar.py`) lendo diretamente os CSVs/JSONs oficiais de **T01, T02, T03, T04 e T05**.
5. **Honestidade total (regras 7, 10 e 11):**
   - Tudo o que não foi medido aparece explicitamente como **`NAO_MEDIDO`** (com motivo), jamais estimado.
   - Troca silenciosa de motor/hardware é sempre destacada; o `fallback=True` mecânico das negativas Vulkan da T05 deve ser explicado como `NAO_ENGAJADO` (nada executou), não como fallback real.
   - Não inventar links para arquivos que não existem (ex.: `REVISAO-WHISPER-TESTES-T02.md` e `T03.md` não existem em disco; linkar os relatórios/benchmarks reais).
6. **Não sobrescrever T01–T05:** salvar entregas novas em `relatorios/CONSOLIDACAO-FASE-A.md`, `relatorios/RELATORIO-WHISPER-TESTES-T06.md`, `scripts/t06_consolidar.py`, `evidencias/T06/` e `manifestos/MANIFESTO-T06.sha256`.
7. **Parar ao fim da T06** e aguardar aprovação do especialista antes da Fase B (T07 — Onnx RT).

---

## A. Fontes obrigatórias de entrada (ler via script/leitura)

- `planos/PLANO-TESTES-WHISPER.md` (especialmente §3, §6.4.1–§6.4.7, §7, §8, §9)
- `relatorios/RELATORIO-WHISPER-TESTES-T01.md` .. `T05.md`
- `benchmarks/BENCH-WHISPER-T01-SMOKE.csv`, `BENCH-WHISPER-T02-VELOCIDADE.csv`, `BENCH-WHISPER-T03-TEXTO.csv`, `BENCH-WHISPER-T04-LIVE-B0.csv`, `BENCH-WHISPER-T04-LIVE.csv`, `BENCH-WHISPER-T04-BRANCO.csv`, `BENCH-WHISPER-T05-ROBUSTEZ.csv`, `BENCH-WHISPER-T05-SESSOES.csv`, `BENCH-WHISPER-T05-TERMICA.csv`
- `defeitos/INDICE-DEFEITOS.md` e todas as fichas `defeitos/DEF-WCPP-001.md` .. `DEF-WCPP-014.md` (+ `DEF-ORT-001.md` apenas como referência de fronteira)
- `revisoes/REVISAO-WHISPER-TESTES-T01.md`, `T04.md` e `T05.md`
- `evidencias/T05/00-prevoo/nota-C1-WER.md`

---

## B. Script de consolidação e verificação (`scripts/t06_consolidar.py`)

Criar um script Python reproduzível (`scripts/t06_consolidar.py`) que:
1. Lê todos os CSVs oficiais de T01–T05 e executa **verificações cruzadas de integridade**:
   - contagem de linhas/células/reps por rodada vs números declarados nos relatórios;
   - existência de cada ficha `DEF-WCPP-001`..`014` e consistência de severidade/estado com `defeitos/INDICE-DEFEITOS.md`;
   - conferência de que nenhum valor `NAO_MEDIDO` foi substituído por número estimado.
2. Gera os blocos de tabelas Markdown em `evidencias/T06/tabelas-consolidadas.md` (e incorpora/valida em `relatorios/CONSOLIDACAO-FASE-A.md`) cobrindo:
   - **Tabela 1 — Matriz Arquivo (Velocidade × Qualidade):** 4 modelos × {CPU, Vulkan, OpenCL} × {curto `F-CURTO`, longo `F-LONGO`} × {padrão, rápido `beam=1/best_of=1`}, com RTF, `t_load_ms`, `t_transcribe_ms`, WER, marcador, status/motivo (`RECUSADO`, `NAO_MEDIDO`, `ANR`). Incluir resumo da varredura de threads CPU (2/4/6/8).
   - **Tabela 2 — Matriz Microfone Branco:** modelo × backend × RTF × integridade (`clipboard==tela`, resumo) + comportamento em `F-SILENCIO` (incluindo acúmulo `rep2 = 2× rep1`).
   - **Tabela 3 — Matriz Microfone Vermelho (Conformidade §6.4.1):** modelo × backend × perfil VAD (`B0`, `C1`, `C2`, `C2_700`) × fixture (`C1`, `C4`, `C5`) com `TTFT`, `Δ_ui p50/p95`, `lag p95`, `idx_peak`, `stop_finalize_ms`, WER (com nota de `nota-C1-WER.md` para `C1`), `balanced`, reescritas `COMMITTED`, `main_stall`, PSS pico e classe **`DENTRO` / `FORA` / `NAO_MEDIDO`**.
   - **Tabela 4 — Matriz Robustez e Ciclo de Vida (T05):** resumo quantitativo dos 7 blocos (B1 20 sessões, B2 12 transições, B3 16 negativos, B4 6 escrita + lacuna saída real, B5 OOM `v3Turbo`, B6 térmica 5 min + lacuna calor real, B7 28 silêncios).
   - **Tabela 5 — Catálogo Priorizado de Defeitos (`DEF-WCPP-001`..`014`):** ordenado por prioridade (Severidade × Frequência × Impacto).
3. Salva o log de execução e as verificações em `evidencias/T06/consolidacao-checks.txt` (exit code 0 obrigatório).

---

## C. Estrutura obrigatória de `relatorios/CONSOLIDACAO-FASE-A.md`

1. **Sumário executivo da Fase A (T01–T05):** o que funciona bem, o que está quebrado, quantas células/reps foram executadas no total no PJA110 e estado geral de prontidão do Whisper.cpp.
2. **Matrizes consolidadas (Tabelas 1 a 4 geradas pelo script):** Arquivo, Microfone Branco, Microfone Vermelho (§6.4.1) e Robustez/Ciclo de Vida, com análise concisa abaixo de cada tabela (incluindo o achado de método da T02 sobre `releaseLoadedModel()` e ausência de cache quente, e o impacto real do `C2` padrão no APK).
3. **Catálogo priorizado de defeitos da Fase A (`DEF-WCPP-001`..`014` — Tabela 5 + agrupamento por família):**
   - Família A — Integridade de texto e estado de UI (`DEF-WCPP-002`, `007`, `008`, `009`, `010`, `011`, + conexão com o acúmulo `BRANCO rep2 = 2×` da `014`).
   - Família B — Ciclo de vida, erro explícito e estabilidade (`DEF-WCPP-001`, `006`, `012`, `013`).
   - Família C — Desempenho, qualidade e transparência de métricas (`DEF-WCPP-003`, `004`, `005`, `014`).
   - Registro explícito de hipóteses **refutadas** na Fase A (ex.: perda de cauda ao clicar `Parar` no meio da fala — 0 `CAUDA_PERDIDA` em 45 checks na T04; vazamento de memória/FDs/threads em 20 sessões — refutado na T05 B1; OOM de `v3Turbo` Vulkan — sem crash até 2,25 GB na T05 B5).
4. **Recomendação fundamentada de defaults (Whisper.cpp no SM8550 / Adreno 740):**
   - Tabela `Modelo × Rota (Arquivo / Branco / Vermelho)` com: backend recomendado, `beam_size`/`best_of`, `threads` CPU, política para `OpenCL` (remoção/bloqueio), política para `v3Turbo` ao vivo (bloqueio/aviso explícito), política de perfil VAD e gate de silêncio (`no_speech_threshold`/energia), e decisão sobre cache/reuso de modelo entre jobs (`releaseLoadedModel()`).
   - Justificar cada escolha com números das tabelas (ex.: `base` `beam=1/best_of=1` reduzindo WER 0,526→0,368 na T02; `tiny` CPU > Vulkan em arquivo longo; `small` escalando até 7 threads na CPU e ganhando 34–41% em Vulkan).
5. **Roteiro priorizado de correções da Fase A (para execução pós-T10):**
   - Dividido em **Onda 1 (P0 — integridade, crash/ANR e contratos)**, **Onda 2 (P1 — latência ao vivo, SLOs §6.4.1 e qualidade)** e **Onda 3 (P2 — polimento, silêncio e otimizações)**.
   - Para cada correção: IDs `DEF-WCPP-*` endereçados, arquivos-alvo (`arquivo:linha`), resumo técnico da mudança proposta, critério objetivo de aceite e teste automatizado permanente (unitário + instrumentação lab) a adicionar.
6. **Lacunas `NAO_MEDIDO` da Fase A e decisões de escopo:**
   - Tabela consolidada de tudo o que ficou `NAO_MEDIDO` em T01–T05 (T02 longa quente, T04 `audio_ctx` e OpenCL, T04 censuras turbo, T05 B4 saída real, T05 B6 degradação térmica sob calor real) indicando se precisa de reteste futuro ou se é aceito como limite conhecido.
7. **Fronteira com a Fase B (Onnx RT — T07–T09) e regras permanentes de harness:**
   - Checklist das **7 vacinas de harness** aprendidas em T01–T05 que se tornam obrigatórias a partir da T07 (driver único + kill por PID/cmdline via `Get-CimInstance`, `files/` em `run-as`, `chown UID:ext_data_rw` pós-`cp` root, backup com gate de tamanho+SHA, `esperar_morte` pós-`force-stop`, parcial-antes-da-limpeza, `resfriar()` com bateria+skin+status, renomear `fallback` mecânico sem execução para `NAO_ENGAJADO`).
   - Gancho objetivo para a T07 (`DEF-ORT-001` em `WhisperActivity.kt:4798-4807` e ausência de provisionamento do pacote ORT no aparelho).

---

## D. Entregáveis obrigatórios da T06

Salvar tudo em `D:\Projetos\SIG\docs\especialista\whisper\testes\`:
1. `relatorios/CONSOLIDACAO-FASE-A.md` — documento principal da consolidação (seções 1–7 acima).
2. `relatorios/RELATORIO-WHISPER-TESTES-T06.md` — **seguindo literalmente os 10 itens numerados do plano §8** (para manter uniformidade da campanha; no item 2 indicar que o aparelho não foi alterado nesta rodada, preservando o estado final da T05 + `git status`/HEAD antes/depois).
3. `scripts/t06_consolidar.py` — gerador/validador reproduzível das tabelas consolidadas.
4. `evidencias/T06/INDEX.md`, `evidencias/T06/tabelas-consolidadas.md`, `evidencias/T06/consolidacao-checks.txt`, `evidencias/T06/git-status-antes.txt`, `evidencias/T06/git-status-depois.txt`.
5. `manifestos/MANIFESTO-T06.sha256` (escopo próprio T06, verificado com `sha256sum -c`) + atualização da linha T06 e seção `## Entregas da T06` em `INDEX.md`.

Ao concluir, **pare** e devolva o caminho de `relatorios/CONSOLIDACAO-FASE-A.md` e `relatorios/RELATORIO-WHISPER-TESTES-T06.md` para aprovação antes da abertura da Fase B (**T07 — Onnx RT**).
