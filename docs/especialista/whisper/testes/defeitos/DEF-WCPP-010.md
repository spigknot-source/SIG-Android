# DEF-WCPP-010 — `output_file_name` fica oculto após o sucesso: o nome do arquivo não é observável na UI

| Campo | Valor |
|---|---|
| **ID** | `DEF-WCPP-010` |
| **Título** | Após transcrição concluída, `R.id.output_file_name` permanece `GONE`: o usuário não vê qual arquivo corresponde à tela |
| **Severidade** | **S4** (cosmético/ponto cego de verificação: não corrompe, mas impede conferir tela × arquivo) |
| **Motor** | Whisper.cpp (rota arquivo) |
| **Modelo / hardware** | independente; medido em todas as células de arquivo (`tiny`/`small`, CPU/Vulkan) |
| **Rota** | arquivo pronto |
| **Rodada** | T01 (observação) · **T03 (confirmado em todos os passos pós-sucesso)** |
| **Estado** | **aberto** — reproduzido em **todos os passos com transcrição concluída** |

## 1. O que acontece

Em 100% dos passos com `status = Transcrição concluída com sucesso!`:

| Fonte | Valor medido |
|---|---|
| `output_file_name` (texto) | `""` |
| `output_file_name` (visibilidade) | `GONE` |
| botão Exportar (`button_output_export`) | `GONE` (só aparece após Salvar em pasta) |
| botão Salvar (`button_save_to_folder`) | visível |

O rótulo só aparece **depois** de "Salvar em pasta"
(`WhisperActivity.kt:3983-3984`: `outputFileName.text = txtFile.name` +
`visibility = VISIBLE`). No sucesso, a linha 3135 o esconde
(`outputFileName.visibility = View.GONE`).

## 2. Por que importa

A fonte #2 do oráculo (§6.3), **na UI**, não é observável: o usuário não tem
como saber o nome do arquivo que corresponde ao texto da tela sem passar pelo
fluxo de salvar. A T01/T03 contornam lendo `lastSession.txtFile` em processo —
o usuário não tem esse acesso.

## 3. Evidências

Amostra (todas as repetições idem):

| Caminho | O que prova |
|---|---|
| `evidencias/T03/celulas/s01/s01__S01__r1.json` → passo `A` | `output_file_name=""`, `output_file_name_visivel=false`, `botao_exportar_visivel=false` |
| `evidencias/T03/celulas/s02/s02__S02__r1.json` → passos A/B/C | idem nos 3 passos |
| `uiautomator`/a11y de qualquer passo pós-sucesso | nó `output_file_name` com `text=""` |
| `WhisperActivity.kt:3135` vs `:3983-3984` | esconde no sucesso, mostra após salvar |

## 4. O que **não** é este defeito

- Não corrompe nem perde texto: o arquivo existe e é íntegro (`arquivo == tela`
  em todos os passos medidos).
- Sozinho não causa `DEF-WCPP-002`; mas sem o nome visível o usuário não tem
  como auditar qual arquivo o Exportar vai entregar — o que agrava os
  `DEF-WCPP-007`/`008`/`009`.
