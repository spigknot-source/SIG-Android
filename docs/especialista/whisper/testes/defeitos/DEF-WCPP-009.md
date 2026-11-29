# DEF-WCPP-009 — Rotas ao vivo (vermelho e branco) não criam sessão de arquivo: Exportar morre em silêncio e a última sessão de arquivo segue valendo

| Campo | Valor |
|---|---|
| **ID** | `DEF-WCPP-009` |
| **Título** | Microfone vermelho/branco publica texto e resumo mas nunca cria `lastSession`: Exportar/Salvar após o ao vivo operam sobre sessão inexistente ou obsoleta |
| **Severidade** | **S3** (degradação: texto ao vivo não-exportável; ou export de arquivo de job anterior) |
| **Motor** | Whisper.cpp (rotas ao vivo) |
| **Modelo / hardware** | independente; medido em `tiny`/CPU (vermelho) |
| **Rota** | microfone vermelho (PCM injetado) e microfone branco (gravação + transcrição) |
| **Rodada** | **T03** S08/S09 (3/3 cada) · **T04** (branco: coerência tela/clipboard/resumo 22/22; export fora do escopo do runner T04) |
| **Estado** | **aberto** — reproduzido **3/3** |

## 1. O que acontece

| Passo | Tela | Arquivo (`lastSession`) | Exportar |
|---|---|---|---|
| S08 `vermelho-fim` (c1 ao vivo, 12 s) | 211–236 caracteres do ao vivo | **arquivo de A** (sessão do job de arquivo anterior) | resolver abre com **o arquivo de A** (`EXPORT≠TELA`) |
| S09 `branco-fim` (F-PAR-B gravado e transcrito) | 114 caracteres de B | **vazio** (branco não cria sessão) | **nada acontece** (sem sessão) |
| S09 `vermelho-fim` | 151–152 caracteres do ao vivo | **vazio** | **nada acontece** |

Em nenhum passo ao vivo o oráculo encontrou mistura entre rotas (o texto da
tela é sempre o da rota corrente — ver `DEF-WCPP-002`): o problema é só a
ausência de sessão de arquivo por trás do texto ao vivo.

## 2. Por que acontece (código, sem correção)

- Só a rota de arquivo do seletor cria `OutputSession`
  (`WhisperActivity.kt:3128`, `lastSession = outputSession`).
- A gravação (`transcribeRecordedWav`, `:5011`) publica no ledger
  (`GravacaoResultadoFinal.kt`) mas nunca cria `OutputSession`.
- O ao vivo (`completeLiveMicStop`) publica resumo/status e nunca cria sessão.
- Exportar (`showExportMenu`, `:3901`: `lastSession ?: return`) e Salvar
  (`saveTempOutputsToUri`, `:3927`: `tempSessionDir ?: return`) retornam em
  silêncio sem sessão — ou operam sobre a sessão obsoleta do job anterior.

## 3. Reprodução por ADB

```powershell
adb -s 100.114.88.45:5555 shell "am instrument -w -r -e class br.gov.sp.pcsp.launcher.T03TextIntegrityTest -e runId rep -e cenario S08 -e reps 1 -e modelA tiny -e stopMs 12000 -e fixtureA F-PAR-A.wav -e pcm c1_75s.pcm -e timeoutMs 900000 -e outdir art-lab/t03 br.gov.sp.pcsp.whisperlab.test/androidx.test.runner.AndroidJUnitRunner"
```

Vereditos: `EXPORT≠TELA` nos passos `vermelho-fim` (S08), `ARQUIVO≠TELA` no
`branco-fim` (S09).

## 4. Resultado esperado × obtido

| | Esperado | Obtido |
|---|---|---|
| Exportar após ao vivo | exporta o texto ao vivo, ou avisa que não há arquivo | exporta arquivo de job anterior (vermelho após arquivo) ou nada faz (branco/vermelho isolados) |

## 5. Evidências

| Caminho | O que prova |
|---|---|
| `evidencias/T03/celulas/s08/s08__S08__r{1,2,3}.json` → `vermelho-fim` | tela 211–236c (ao vivo), arquivo 164c (A), `EXPORT≠TELA` |
| `evidências/T03/celulas/s09/s09__S09__r{1,2,3}.json` → `branco-fim` | tela 114c (B), arquivo vazio, `exportar_ok=false` |
| mesmos JSONs → `vermelho-fim` (S09) | tela 151–152c, arquivo vazio |

## 7. T04 — branco sem ações de saída (confirmado o mecanismo, sem re-teste de export)

O runner T04 (`T04LiveTest`, cena `BRANCO`) não aciona Exportar/Salvar (fora do
escopo do prompt T04); mede coerência tela × clipboard × resumo em 22/22 reps
(todas `clipboard_igual_tela=true`, `resumo_modelo/hardware` coerentes,
`BENCH-WHISPER-T04-BRANCO.md`). A ausência de `OutputSession` nas rotas viva/
branca continua caracterizada pela T03 (3/3); nenhum dado da T04 a contradiz
— e a T04 prova que o texto exibido/copiado é sempre o da rota corrente.

## 8. O que **não** é este defeito (mantido)

- Não há vazamento de texto entre rotas (provado pelos mesmos passos:
  `A-arquivo-pos-vermelho` volta a `tela == arquivo == A`, sem rastro do ao
  vivo; ver `DEF-WCPP-002`).
- Não é o `DEF-WCPP-007` (lá a sessão existe e está obsoleta por ação do
  usuário; aqui a sessão nunca é criada pela rota).
