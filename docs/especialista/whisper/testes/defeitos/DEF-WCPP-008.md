# DEF-WCPP-008 — Após `recreate()`, a tela restaura o texto sem sessão: sem arquivo, sem resumo, com Export morto porém visível

| Campo | Valor |
|---|---|
| **ID** | `DEF-WCPP-008` |
| **Título** | Recriação da Activity restaura `live_transcript_text` sem `lastSession`: texto órfão não-exportável, com botão Exportar visível que nada faz |
| **Severidade** | **S3** (degradação: o usuário vê o texto e não consegue salvá-lo/exportá-lo; o botão sugere ação impossível) |
| **Motor** | Whisper.cpp (rota arquivo) |
| **Modelo / hardware** | independente; medido em `tiny`/CPU |
| **Rota** | arquivo pronto + `Activity.recreate()` (rotação tem o mesmo caminho de `onSaveInstanceState`) |
| **Rodada** | T01 S7 (sonda) · **T03 S06A (3/3, oráculo de 6 fontes)** |
| **Estado** | **aberto** — reproduzido **3/3** |

## 1. O que acontece

Após concluir A e recriar a Activity:

| Fonte | Valor medido (3/3) |
|---|---|
| tela (`live_transcript_text`) | **163 caracteres de A, restaurados** (correto visualmente) |
| arquivo (`lastSession.txtFile`) | **nulo — 0 caracteres** (`ARQUIVO≠TELA`) |
| `resumo_text` | **vazio** |
| `status` | **vazio** |
| árvore fora do processo (a11y) | texto presente, igual à View |
| Copiar nesse estado | **funciona** (163 caracteres, igual à tela) |
| Compartilhar nesse estado | **funciona** (resolver abre com o texto da tela) |
| **Exportar nesse estado** | **nada acontece** (`showExportMenu`: `lastSession ?: return`); botão Exportar **visível** |
| Salvar em pasta nesse estado | picker abre, mas `tempSessionDir` é nulo → nada é gravado |
| Rodar B depois | conclui normal (163→159 caracteres, sessão nova íntegra) |

## 2. Por que acontece (código, sem correção)

`onSaveInstanceState` guarda o texto da View, mas `lastSession` (com os
`File` da sessão) não é parcelável nem restaurado — a nova instância nasce sem
sessão. O menu Exportar e o Salvar operam sobre `lastSession`/`tempSessionDir`
nulos e retornam em silêncio (`WhisperActivity.kt:3901`, `:3927`).

## 3. Reprodução por ADB

```powershell
adb -s 100.114.88.45:5555 shell "am instrument -w -r -e class br.gov.sp.pcsp.launcher.T03TextIntegrityTest -e runId rep -e cenario S06A -e reps 1 -e modelA tiny -e fixtureA F-PAR-A.wav -e fixtureB F-PAR-B.wav -e timeoutMs 600000 -e outdir art-lab/t03 br.gov.sp.pcsp.whisperlab.test/androidx.test.runner.AndroidJUnitRunner"
```

Veredito do oráculo no passo `pos-recreate`: `ARQUIVO≠TELA` (3/3).

## 4. Resultado esperado × obtido

| | Esperado | Obtido |
|---|---|---|
| Texto + arquivo após `recreate()` | ambos restaurados, ou tela limpa com aviso | texto sem arquivo, sem aviso |
| Exportar com botão visível | exporta ou explica | silenciosamente nada faz |

## 5. Evidências

| Caminho | O que prova |
|---|---|
| `evidencias/T03/celulas/s06a/s06a__S06A__r{1,2,3}.json` → passo `pos-recreate` | `tela_chars=163`, `arquivo_chars=0`, resumo/status vazios |
| mesmos JSONs → `acoes-pos-recreate` | Copiar/Compartilhar OK; `exportar_ok=false`; picker abre e dispensa |
| `evidencias/T03/celulas/s06a/evid/*pos-recreate.a11y.xml` | árvore fora do processo com o texto |
| T01: `evidencias/T01/celulas/txt-s7/*.json` | primeira caracterização (3/3) |

## 6. O que **não** é este defeito

- Não é corrupção de texto: a tela mostra exatamente A, sem mistura.
- Não é o `DEF-WCPP-007` (Limpar): aqui nenhuma ação do usuário apagou nada;
  foi o ciclo de vida da Activity.
- Rodar B depois do `recreate()` é íntegro (sessão nova substitui tudo).
