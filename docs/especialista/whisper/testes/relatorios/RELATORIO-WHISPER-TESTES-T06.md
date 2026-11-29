# RELATÓRIO — Rodada T06 · Consolidação da Fase A (Whisper.cpp)

Executor (host, sem aparelho). Prompt:
`prompts/PROMPT-WHISPER-TESTES-T06.md`. Estado: **concluído, aguarda aprovação
para a Fase B (T07 — Onnx RT)**.

---

## 1. Resumo executivo + veredito

A Fase A (T01–T05, Whisper.cpp no PJA110) está consolidada sem nenhuma nova
execução no aparelho: **557 registros instrumentados** (39 + 218 + 97 + 117 +
41 + 20 + 25) conferidos célula a célula contra os 9 CSVs oficiais pelo
`scripts/t06_consolidar.py` (**PASS 64/64**, `evidencias/T06/consolidacao-checks.txt`).
Arquivo e branco prontos nos defaults do §4 da consolidação; vermelho fora dos
SLOs em 94/95 reps; 14 defeitos `DEF-WCPP-001..014` catalogados e priorizados;
9 lacunas `NAO_MEDIDO` com decisão de escopo; 7 vacinas de harness e gancho T07
registrados. **Veredito: T06 cumprida — Fase A fechada, liberar T07.**

## 2. Estado inicial/final do aparelho

O aparelho **não foi alterado nesta rodada** (rodada 100 % de host: nenhum
`adb`, nenhum APK, nenhum `install`/`clear`). Estado preservado do fim da T05:
launcher intacto, 4 modelos ggml restaurados com SHA-256 conferido (16/16), sem
tombstone novo, bateria/térmica não aplicáveis (sem execução).
`git status --porcelain` + `HEAD` antes/depois em
`evidencias/T06/git-status-antes.txt` e `git-status-depois.txt` (HEAD
`4bf079e1060b1c0e49fba5853d0bb0e275731186`; diferença antes→depois = só os
arquivos novos da T06; nenhum WIP alheio tocado).

## 3. Célula a célula

Não aplicável (sem execução). Verificação executada no lugar: 64 checks do
script — 9 existências + 9 contagens de linhas dos CSVs, coerência de status
(T01 36+3, T02 202+14+2, T05 25+16 e 7 blocos), `fallback=True` mecânico 8/8
Vulkan × False 8/8 CPU (rotulado `NAO_ENGAJADO`), 15 fichas no INDICE, guarda
`NAO_MEDIDO` (2200 células vazias, nenhuma estimada), 11–38 linhas por tabela.
Resultado: **64/64 OK, exit code 0**.

## 4. Tabelas de métricas

Todas em `evidencias/T06/tabelas-consolidadas.md` (geradas, não digitadas):
Tabela 1 arquivo (38 linhas + varredura threads + perfil rápido×padrão);
Tabela 2 branco (11 run_ids, 22/22 `clipboard==tela`) + 2b silêncio (14 células,
acúmulo rep2=2×rep1 em 3/14); Tabela 3 vermelho (95 reps, `FORA`=94) + 3b B0
(12 células); Tabela 4 robustez (7 blocos, 41 células + 20 sessões + 25 iters);
Tabela 5 defeitos (14 fichas priorizadas S1<S2<S3<S4 × frequência). Classe
`DENTRO`/`FORA`/`NAO_MEDIDO` só onde o CSV tem a coluna `classe` (T04 live);
nas demais, `NAO_MEDIDO` marca célula vazia/sentinela do CSV.

## 5. Achados (defeitos)

Nenhum defeito novo na T06 (sem execução). `DEF-WCPP-001..014` verificados:
14/14 fichas existem e são citadas no `INDICE-DEFEITOS.md`; `DEF-ORT-001`
mantido como ficha-semente da Fase B. Priorização recalculada na Tabela 5
(ordem: `002, 001, 007, 011, 012, 013, 004, 003, 005, 006, 008, 009, 014,
010`). Inconsistências de vocabulário INDICE×fichas (006–010 "confirmado" vs
"aberto — reproduzido N/N") registradas na consolidação §3 sem reescrita das
fichas — saneamento documental futuro, fora do escopo da T06.

## 6. Comandos relevantes + exit codes

- `python docs/especialista/whisper/testes/scripts/t06_consolidar.py` → exit 0,
  `resultado: PASS (64/64 checks)` (log integral em
  `evidencias/T06/consolidacao-checks.txt`).
- Capturas de `git status --porcelain` / `git rev-parse HEAD` (exit 0) com o
  ambiente `GIT_CONFIG_*` do harness neutralizado → `git-status-antes.txt` /
  `git-status-depois.txt`.
- Manifesto `manifestos/MANIFESTO-T06.sha256` gerado por hash SHA-256 (Python
  `hashlib`, mesmo formato `sha256sum`) e verificado por releitura (todos os
  arquivos conferem).
- Nenhum `adb`, nenhum build, nenhum teste unitário (escopo host analítico;
  produção intocada por desenho).

## 7. Desvios do prompt e porquê

1. `INDEX.md` atualizado na linha T06 e com seção `## Entregas da T06` (exigido
   no item D.5 do prompt).
2. `Tabela 1c` compara rápido×padrão só em F-CURTO (F-LONGO não tem perfil
   rápido nos CSVs — restrição dos dados, não escolha).
3. Frequência da Tabela 5 conta rodadas citadas na ficha (texto integral), não
   a coluna "Visto em" — fórmula documentada no cabeçalho da tabela.
4. Verificação do manifesto feita por releitura hash (Python), pois `sha256sum`
   não existe neste host Windows — equivalência de formato mantida.
5. Sem `REVISAO-WHISPER-TESTES-T02.md`/`T03.md`: não existem em disco; a
   consolidação linka os relatórios/benchmarks reais (regra 5 do prompt).

## 8. Confirmações

- **Anti-wipe:** nenhum comando tocou o aparelho (zero `adb` nesta rodada).
- **Zero alteração de produção:** nenhum arquivo em `app/src/main/**`,
  `*.kt`, pacotes nativos ou ZIPs foi lido para edição e nenhum foi alterado;
  `git status` antes→depois difere só pelos arquivos novos da T06.
- **Zero publicação:** nenhum commit, push, tag ou release.
- **WIP alheio preservado:** 275 linhas de `git status` (trabalho de terceiros
  em `app/src/**`, `MODULE-MAP.md`, docs granite) intactas — só leitura.

## 9. Pendências / próxima rodada

T06 encerra a Fase A. Para a Fase B (T07 — Onnx RT): reproduzir o bloqueio
`DEF-ORT-001` (`WhisperActivity.kt:4798–4807`), provisionar o pacote ORT no
aparelho e aplicar as 7 vacinas + regra `NAO_ENGAJADO` desde o primeiro driver.
Pendente do especialista: `REVISAO-WHISPER-TESTES-T02/T03` e aprovação desta
consolidação. Retestes futuros herdados: fase quente longa, calor real (B6),
P3/P03, scroll com overflow (§6 da consolidação).

## 10. Arquivos produzidos + manifesto

- `relatorios/CONSOLIDACAO-FASE-A.md` (documento principal, §§1–7)
- `relatorios/RELATORIO-WHISPER-TESTES-T06.md` (este arquivo, 10 itens do §8)
- `scripts/t06_consolidar.py` (gerador/validador reproduzível, exit 0)
- `evidencias/T06/INDEX.md`, `tabelas-consolidadas.md`,
  `consolidacao-checks.txt`, `git-status-antes.txt`, `git-status-depois.txt`
- `manifestos/MANIFESTO-T06.sha256` (escopo próprio T06, verificado)
- `INDEX.md` (linha T06 atualizada + seção `## Entregas da T06`)
