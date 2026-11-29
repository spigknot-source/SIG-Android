# DEF-WCPP-007 — Botão LIMPAR limpa só a View; sessão, status e resumo sobrevivem e o Export entrega o texto velho

| Campo | Valor |
|---|---|
| **ID** | `DEF-WCPP-007` |
| **Título** | LIMPAR esvazia `live_transcript_text` mas mantém `lastSession`, `status`, `resumo_text` e ações de saída armadas; Exportar entrega o texto anterior |
| **Severidade** | **S2** (resultado errado: o usuário limpa e o Exportar/Salvar continua operando sobre a sessão anterior) |
| **Motor** | Whisper.cpp (rota arquivo) |
| **Modelo / hardware** | independente; medido em `tiny`/CPU |
| **Rota** | arquivo pronto (passo `pos-limpar` do S04, após transcrição concluída) |
| **Rodada** | T03 (2026-11-25) |
| **Estado** | **aberto** — reproduzido **3/3** |

## 1. O que acontece

Após uma transcrição concluída, clicar em LIMPAR (`R.id.button_clear_transcript`):

| Fonte | Valor medido (3/3) |
|---|---|
| tela (`live_transcript_text`) | `""` (0 caracteres — limpa corretamente) |
| arquivo (`lastSession.txtFile`) | **164 caracteres — o texto de A intacto** |
| `status` | `Transcrição concluída com sucesso!…` (não limpo — já visto na T01 S6) |
| `resumo_text` | integral (não limpo), visível |
| `output_actions` / botão Salvar | visíveis e armados |
| Copiar após Limpar | botão habilitado, clique mostra `Toast` de vazio; clipboard mantém sentinela (nada novo copiado) |
| **Exportar após Limpar** | **resolver abre com os 164 caracteres do texto anterior** (`EXPORT_STALE` 3/3) |
| Compartilhar após Limpar | resolver abre com texto vazio (consistente com a tela) |

## 2. Por que acontece (código, sem correção)

O listener do botão (`WhisperActivity.kt:552-562`) só reseta o estado do ao
vivo (`liveTranscriptCoalescer`, `livePreviewStabilizer`, fronteira
`liveLastCommittedEndOffset`) e faz `liveTranscriptText.setText("")`. Ele
**não** chama `clearOutput()` (`WhisperActivity.kt:4036-4050`) — que é quem
anula `lastSession`/`tempSessionDir`, esconde `outputActions` e reseta
`terminal_text`. O `clearOutput()` só é alcançado ao selecionar nova mídia
(`loadPickedMedia`, `:1308`/`:1358`/`:2527`).

Ou seja: existem **duas limpezas** — a do botão (só-View) e a real
(`clearOutput`) — e o botão não usa a real.

## 3. Reprodução por ADB

```powershell
adb -s 100.114.88.45:5555 shell "am instrument -w -r -e class br.gov.sp.pcsp.launcher.T03TextIntegrityTest -e runId rep -e cenario S04 -e reps 1 -e modelA tiny -e fixtureA F-PAR-A.wav -e fixtureB F-PAR-B.wav -e timeoutMs 600000 -e outdir art-lab/t03 br.gov.sp.pcsp.whisperlab.test/androidx.test.runner.AndroidJUnitRunner"
```

Veredito do oráculo no passo `pos-limpar`: `EXPORT_STALE` (3/3).

## 4. Resultado esperado × obtido

| | Esperado | Obtido |
|---|---|---|
| `lastSession` após Limpar | nulo (sem sessão) | sessão de A intacta |
| Exportar após Limpar | nada a exportar (ou aviso) | entrega os 164 caracteres de A |
| `status`/`resumo` após Limpar | limpos | texto de A |

## 5. Evidências

| Caminho | O que prova |
|---|---|
| `evidencias/T03/celulas/s04/s04__S04__r{1,2,3}.json` → passo `pos-limpar` | `tela_chars=0`, `arquivo_chars=164`, status/resumo de A |
| mesmos JSONs → `acoes.pos-limpar.exportar_*` | `resolver_abriu=true`, `exportar_arquivo_chars=164` |
| `evidencias/T03/celulas/s04/evid/s04__S04__r*_pos-limpar.a11y.xml` | árvore fora do processo com View vazia |
| `evidencias/T03/celulas/s04/evid/*_resolver.png`, `*_picker.png` | handoff real do SO fotografado |

## 6. O que **não** é este defeito

- Não é o `DEF-WCPP-002` relatado (texto trocado entre execuções): aqui a tela
  está corretamente vazia; o problema é a sessão fantasma por trás dela.
- Não é falha do instrumento: o clique é no botão real, o resolver abre de
  verdade e o arquivo lido é o `txtFile` da sessão viva.

## 7. Impacto no usuário

Alto potencial de vazamento: o usuário limpa a tela (entendendo que apagou o
conteúdo sensível de uma ocorrência) e, ao Exportar/Salvar em seguida, grava
ou compartilha exatamente o texto que achou ter apagado.
