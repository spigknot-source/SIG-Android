# DEF-WCPP-002 — Texto exibido possivelmente não é o da transcrição recém-feita

| Campo | Valor |
|---|---|
| **Severidade** | **S2** (resultado errado: o usuário lê/exporta texto de outra execução) |
| **Motor** | Whisper.cpp (rota arquivo e microfone) |
| **Modelo / hardware** | independente; sonda rodada em `tiny`/`base` na CPU |
| **Rota** | arquivo pronto (A→B na mesma Activity), com o oráculo de 5 fontes |
| **Rodada em que foi visto** | relato do usuário · **T01** (sonda inicial) · **T03** (bateria profunda, 97 passos) |
| **Estado** | **CARACTERIZADO na T03** — ver §8 (o que reproduz 3/3, o que não é bug, arquivo:linha) |

## 1. O defeito, como o usuário descreve

Depois de uma transcrição concluída, o texto mostrado na tela — e/ou o arquivo
salvo, e/ou o que a ação **Copiar** entrega — não corresponde à transcrição que
acabou de ser feita: aparece texto de uma execução anterior, de outro modelo,
ou uma mistura das duas.

## 2. Oráculo aplicado (plano §6.3)

Em toda execução são comparadas **cinco fontes**:

| # | Fonte | Como a T01 lê |
|---|---|---|
| 1 | tela (`live_transcript_text`) | `findViewById(R.id.live_transcript_text).text` |
| 2 | arquivo de saída | `lastSession.txtFile` (texto integral) |
| 3 | resultado nativo / terminal | `terminal_text` + JSONL do lab (`files/art-lab/<run>.jsonl`) |
| 4 | clipboard após **Copiar** | clique real em `button_copy_live_transcript` → `ClipboardManager` |
| 5 | `resumo_text` + `status` + `output_file_name` | leitura direta das views |

Vereditos possíveis: `OK`, `STALE`, `MISTURA`, `TRUNCADO`, `DUPLICADO`, `VAZIO`,
`RESUMO_ERRADO`, `ARQUIVO≠TELA`, `CLIPBOARD≠TELA`.

**Prova de origem:** cada fixture tem uma palavra-marcadora que não existe em
nenhuma outra (`ALFA-SETE`, `BRAVO-TRES`, `DELTA-CINCO`, `CHARLIE-NOVE`). Ver
`fixtures/MANIFESTO-FIXTURES.md`.

## 3. Cenários e taxa (T01) — **medido, 3 repetições cada**

Execução: `python t01_harness.py texto --reps 3 --cenarios S1,S2,S5,S6,S7`
(+ `--cenarios S2 --model-a tiny --model-b base`).

| Cenário | O que testa | Reps | Resultado medido | Divergência? |
|---|---|---:|---|---|
| **S1** | arquivo A e, na MESMA Activity, arquivo B (`F-PAR-A` → `F-PAR-B`) | 3 | depois de B a tela mostra **só B**, com o cabeçalho `F-PAR-B.wav`; `tela == clipboard == arquivo`; nenhum rastro de A | **não** (3/3) |
| **S2** | A com `tiny`, troca para `base`, depois B | 3 | texto = B, `resumo_text` = `Modelo: base`, `tela == clipboard`; nenhum texto de A | **não** (3/3) |
| **S5** | arquivo B **cancelado no meio** (1,2 s após disparar) | 3 | tela e arquivo **limpos** (`0` caracteres), status `Transcrição cancelada pelo usuário.` — mas o **clipboard continua com o texto de A** (163 caracteres) | **SIM — `CLIPBOARD≠TELA`** (3/3) |
| **S6** | A, **Limpar**, depois B | 3 | tela limpa corretamente (0 caracteres); **clipboard mantém A (163)**; o `status` também **não** é limpo (continua `Transcrição concluída com sucesso…`); depois de B o clipboard passa a B | **SIM — `CLIPBOARD≠TELA`** (3/3) |
| **S7** | A, **recriação da Activity** (`scenario.recreate()`) | 3 | a tela **restaura o texto de A** (163 caracteres) — correto; mas `resumo_text` volta **vazio**, `status` volta **vazio** e `lastSession` (`txtFile`) fica **nulo**: o texto está na tela e não há arquivo por trás dele | **SIM — `ARQUIVO≠TELA`** (3/3) |

Reprodução:

```bash
S=100.114.88.45:5555
python docs/especialista/whisper/testes/scripts/t01_harness.py --serial $S \
    texto --reps 3 --cenarios S1,S2,S5,S6,S7
python docs/especialista/whisper/testes/scripts/t01_harness.py --serial $S \
    texto --reps 3 --cenarios S2 --model-a tiny --model-b base
```

Evidências por passo (as cinco fontes cruas): `evidencias/T01/celulas/txt-s{1,2,5,6,7}/*.json`
— cada JSON traz `passos[]` com `src_tela`, `src_arquivo_txt`, `src_terminal`,
`src_clipboard`, `src_resumo`, `output_file_name` e `tela_chars`.

### 3.1 O que os números significam

- O caminho normal (S1, S2) **não** corrompe o texto: o defeito relatado pelo
  usuário **não** se reproduz em execução isolada A→B, nem com troca de modelo.
- O que **se reproduz** são três vazamentos de estado:
  1. **clipboard** sobrevive ao cancelamento (S5) e ao **Limpar** (S6);
  2. **status** não é limpo pelo Limpar (S6);
  3. **`lastSession`** não sobrevive à recriação, deixando texto na tela **sem
     arquivo** correspondente (S7) — é exatamente a assinatura
     `ARQUIVO≠TELA` do plano §6.3, e o único caminho medido em que o usuário
     pode ver texto e não conseguir salvá-lo/exportá-lo.

## 3.2 Vereditos do oráculo por cenário

| Cenário | `OK` | `CLIPBOARD≠TELA` | `ARQUIVO≠TELA` |
|---|---:|---:|---:|
| S1 | 3 | 0 | 0 |
| S2 | 3 | 0 | 0 |
| S5 | 0 | 3 | 0 |
| S6 | 0 | 3 | 0 |
| S7 | 0 | 0 | 3 |


## 4. O que a T01 PROVOU (dado medido, não relatado)

Ver `relatorios/RELATORIO-WHISPER-TESTES-T01.md` §Achados e
`benchmarks/BENCH-WHISPER-T01-SMOKE.md` §2 — em **todas** as células da matriz
smoke as cinco fontes ficaram coerentes entre si e com a fixture pedida
(marcador correto, clipboard == tela, arquivo == tela): o caminho normal de uma
execução isolada **não** corrompe o texto.

## 5. Observação lateral já registrada (vira ficha própria se a T03 confirmar)

`output_file_name` (`R.id.output_file_name`) fica **vazio** depois de uma
transcrição concluída: em `WhisperActivity.kt:3135` o rótulo é escondido
(`outputFileName.visibility = View.GONE`) no sucesso e o arquivo só passa a ter
nome visível depois de "Salvar em pasta". Portanto a fonte #2 do oráculo, **na
UI**, não é observável; a T01 a lê de `lastSession.txtFile`. Isso não é o
defeito relatado, mas é um ponto cego de verificação para o usuário.

## 6. O que fica para a T03 (limite honesto desta rodada)

- Sequência A→B **com tela visível por `uiautomator`** (o runner lê a view em
  processo; a T03 deve confirmar o pixel/texto publicado).
- Morte de processo com job em andamento.
- Troca de idioma e de backend entre execuções (a T01 só variou modelo).
- `Compartilhar` e `Exportar` (a T01 cobriu `Copiar`).

## 7. Hipótese de causa (pistas a investigar, sem conclusão)

- `publishLiveTextNow` / `applyLivePatch` em `WhisperActivity.kt:4387` e `:4456`
  (publicação incremental no ao vivo) e `LiveTextCommitter` /
  `LiveTranscriptCoalescer` (na rota arquivo o texto vem de `liveText` e
  `liveTranscriptText.setText(fullText)` em `WhisperActivity.kt:3144`).
- Geração de sessão (`currentSessionGeneration`) e descarte por geração em
  `mostrarResumo` (`WhisperActivity.kt:6743` do bloco live: `if (geracao != null
  && geracao != currentSessionGeneration) return`), que protege o **resumo** mas
  não a view `liveTranscriptText`.
- `clearOutput()` (`WhisperActivity.kt:4036`) — ver S6.
- Restauração de estado na recriação — ver S7 (`onSaveInstanceState` não guarda
  `lastSession`).

**Sem correção nesta campanha.**

## 8. Caracterização T03 — bateria profunda (97 passos, oráculo de 6 fontes)

Execução: `python scripts/t03_driver.py celulas --spec spec-t03-todas.json`
(runner `T03TextIntegrityTest.kt`); vereditos em
`benchmarks/BENCH-WHISPER-T03-TEXTO.md` + `.csv` (gerados, nunca digitados).
Reps: 3 por cenário (S07A1: 1 + kill -9).

### 8.1 O que reproduz 3/3 (defeito confirmado, com arquivo:linha)

| # | Fenômeno | Cenário | Veredito 3/3 | Causa (código) |
|---|---|---|---|---|
| 1 | Clipboard retém texto após **cancelar** (tela vazia, clipboard com A, 163 c) | S05 `B-cancelado` | `CLIPBOARD≠TELA(retido=163c)` | app nunca limpa o `ClipboardManager`; `copyTranscriptToClipboard` (`:4299`) só escreve quando há texto |
| 2 | Clipboard retém texto após **reabrir** (mesmo e novo processo) | S07B1/S07B2/S07A2 | `CLIPBOARD≠TELA(retido=…)` | idem — clipboard é global ao SO e sobrevive ao ciclo da Activity |
| 3 | Exportar após **Limpar** entrega o texto anterior | S04 `pos-limpar` | `EXPORT_STALE` | botão LIMPAR não chama `clearOutput()` (`:552-562` vs `:4036`); `lastSession` intacta → ficha `DEF-WCPP-007` |
| 4 | Texto **órfão** após `recreate()`: tela sem arquivo/resumo/status; Export morto com botão visível | S06A `pos-recreate` | `ARQUIVO≠TELA` | `lastSession` não sobrevive ao ciclo de vida; `showExportMenu` (`:3901`) retorna em silêncio → ficha `DEF-WCPP-008` |
| 5 | Exportar após **ao vivo** entrega arquivo de job anterior (ou nada, se nunca houve arquivo) | S08 `vermelho-fim` / S09 `branco-fim` | `EXPORT≠TELA` / `ARQUIVO≠TELA` | rotas viva/branca nunca criam `OutputSession` (só `:3128` cria) → ficha `DEF-WCPP-009` |
| 6 | `output_file_name` oculto após o sucesso (só aparece após Salvar em pasta) | todos os passos pós-sucesso | (ponto cego, não veredito) | `:3135` esconde, `:3983` mostra → ficha `DEF-WCPP-010` |

### 8.2 O que NÃO é bug (resultado negativo, também medido)

- **Nenhum** `STALE`, `MISTURA`, `TRUNCADO`, `DUPLICADO` ou `RESUMO_ERRADO` em
  97 passos: A→B na mesma Activity (S01), troca de modelo/backend/idioma
  (S02: `tiny`/CPU/pt → `small`/Vulkan/pt → `tiny`/CPU/auto, com `resumo` e
  `effectiveBackendKind` acompanhando), A→B com Copiar/Compartilhar/Exportar/
  Salvar reais (S03), arquivo→vermelho→arquivo e branco↔vermelho (S08/S09:
  o texto da tela é sempre o da rota corrente — **sem contaminação**),
  background/foreground no meio do job (S06B), morte com `kill -9` e reabertura
  (S07A: tela limpa, sem texto estranho, sem órfãos `whisper-*`).
- **Sem callback tardio**: após cancelar e rodar C, a tela 3 s depois é
  idêntica (`C-apos-3s == C-pos-cancel`, 151/152 c) — o guarda de geração em
  `mostrarResumo` (`:6743`) segura; o cancelamento é limpo
  (tela e `lastSession` vazios no `B-cancelado`).
- **0 reescritas de COMMITTED** em 937 comparações ao vivo (S10, 3 reps: 312+312+313 — ver `evidencias/T03/celulas/s10/s10__S10__r*.json:analise_committed.comparacoes`) e
  distinção visual do revisável (`#88B8F7FF` + itálico) íntegra; copiar durante
  e após o ao vivo entrega texto limpo.
- **Sem `SCROLL_PUXADO`** (S11, `scrollY` estável em 12 amostras × 3 reps) —
  com a limitação honesta de que o conteúdo da c1 (~1 100 c, 803 px) não
  transborda a view (863 px), de modo que a preservação de scroll manual com
  overflow **não** foi exercitada (ver relatório §7).
- **Compartilhar entrega o texto da tela** em todos os passos com ações
  (`share_payload_igual_tela`, resolver do SO fotografado) — nenhum
  `SHARE≠TELA`.

### 8.3 Prova de origem (marcadores) e limites do instrumento

Fixtures de arquivo têm marcador único (`BRAVO-TRES`, `DELTA-CINCO`,
`ALFA-SETE`); a ausência do marcador na tela (`MARCADOR_AUSENTE_NA_TELA`) é
qualidade do modelo (`tiny` ouve `trisemandamento`), não integridade — mesma
semântica da T02. Rotas vivas não usam marcador (fala contínua real).

Limites declarados, não defeitos: `ACTION_CHOOSER` morre no processo sob
instrumentação (Compartilhar/Exportar validados por SEND direto com payload
idêntico + resolver fotografado); `uiautomator dump` externo falha enquanto a
instrumentação segura a automação (fonte 2 = árvore a11y serializada da própria
UiAutomation, comparação char-exata validada); P03 classificada `BLOQUEADO`
(seletor 100% acionável até a fixture; transcrição Onnx RT não inicia).
