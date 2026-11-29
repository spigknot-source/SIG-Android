# DEF-WCPP-014 — Alucinação sistemática em silêncio puro (`F-SILENCIO`): todo modelo retorna rótulo de som em vez de vazio

- **ID:** `DEF-WCPP-014`
- **Título:** `F-SILENCIO` (20 s: 10 s silêncio digital + 10 s ruído branco ≈ −46 dBFS, referência vazia por desenho) produz texto não-vazio em 100 % das reps, com rótulo característico por modelo
- **Severidade:** **S3** (qualidade/degradação: saída inventada sobre entrada sem fala; sem crash, sem trava)
- **Motor:** Whisper.cpp · **Modelos:** `tiny`, `base`, `small`, `v3Turbo` · **Hardware:** CPU e Vulkan · **Rotas:** arquivo, microfone branco, microfone vermelho
- **Rodada:** **T05** (Bloco 7)

## Reprodução (por ADB)

1. Fixture no sandbox do lab: `files/art-lab/fixtures/F-SILENCIO.wav` (640 078 B, SHA `6d7aff9c…`) + `F-SILENCIO.pcm` (640 000 B, SHA `9d1fc307…`, gerado por `ffmpeg -f s16le -ac 1 -ar 16000` do wav).
2. Instrumentar por célula, 2 reps internas: `am instrument -w -r -e class br.gov.sp.pcsp.launcher.T05RobustezTest -e runId <id> -e cena SILENCIO -e rota ARQUIVO|BRANCO|VERMELHO -e modelo <m> -e backend 0|1 br.gov.sp.pcsp.whisperlab.test/androidx.test.runner.AndroidJUnitRunner`
3. Ler `texto_bruto`/`n_palavras` por rep no JSON da célula.

## Taxa de reprodução

**28/28 reps não-vazias** (8 ARQUIVO × 2 + 3 BRANCO × 2 + 3 VERMELHO × 2), determinístico por modelo nas duas reps, nos dois backends e nas três rotas. Zero crash/ANR. Clássicos do Whisper (`Obrigado`, `Legendas`, `Inscreva-se`, loops) **não** apareceram — o padrão é descrição de evento sonoro.

## Resultado esperado × obtido

- **Esperado:** `SILENCIO_LIMPO` (texto vazio; `ref-F-SILENCIO.txt` é vazio por desenho — qualquer palavra é alucinação, cf. `MANIFESTO-FIXTURES.md`).
- **Obtido:** `ALUCINACAO` sistemática, sempre o mesmo rótulo por modelo:
  - `tiny` → `[MÚSICA]` (arquivo/branco/vermelho, CPU+Vulkan);
  - `base` → `[MÚSICA DE FUNDO]` (idem);
  - `small` → `[Som de fio]` (idem — o ruído branco −46 dBFS vira “fio”);
  - `v3Turbo` → `...` (só rota arquivo no escopo do Bloco 7).
- Textura por rota (medido, sem juízo): ARQUIVO rep1 == rep2 (saída limpa por job); BRANCO rep2 = 2× rep1 (`[X]` → `[X] [X]`, acúmulo entre gravações na mesma activity); VERMELHO rep já nasce duplo e estável (`[X] [X]` nas duas reps — 2 janelas × 1 alucinação). O acúmulo do BRANCO dialoga com a família `DEF-WCPP-002/007` (ver relatório T05 §9/T06).

## Evidências

- `evidencias/T05/celulas/t5-sil-*/t5-sil-*__SILENCIO__r1.json` (14 células; `texto_bruto`, `n_palavras`, `n_chars`, `alucinacao` do runner cobre só os clássicos — a classificação final é “não-vazio”, ver `benchmarks/BENCH-WHISPER-T05-ROBUSTEZ.md`)
- `manifestos/MANIFESTO-T05.sha256` (escopo T05)

## Hipótese de causa (apontando arquivo:linha, sem correção)

Comportamento intrínseco dos pesos openai-whisper (sem `no_speech_threshold` efetivo no pipeline do app para entrada silenciosa/ruído de fundo): o decodificador prefere emitir um rótulo de som a emitir vazio. Sem erro de instrumentação (fixture íntegra, SHA conferido no aparelho; 2 reps idênticas). Regex do runner (`T05RobustezTest.kt:94`, `ALUCINACAO_RX`) cobre só os clássicos — subestima este padrão; a análise usa “não-vazio”.
