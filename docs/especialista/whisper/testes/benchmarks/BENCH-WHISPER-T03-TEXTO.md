# BENCH WHISPER T03 — texto (Whisper.cpp, oráculo de 6 fontes)

> Gerado por `scripts/t03_analisar.py` a partir dos JSONs de passo + árvores de acessibilidade serializadas fora do processo (`*.a11y.xml`; o `uiautomator dump` do host só vale onde não há instrumentação — P03). Fixtures de arquivo com marcador único; passos de rota viva não usam marcador (texto de fala contínua real).

Fontes por passo: (1) tela em processo + spans, (2) árvore de acessibilidade serializada fora do processo + screenshot + confronto view×a11y em processo, (3) `lastSession.txtFile`, (4) `terminal_text` + JSONL do lab, (5) Copiar/Compartilhar/Exportar/Salvar reais, (6) `resumo_text` + `status` + `output_file_name` (+ visibilidade).

## 1. Cenários — resumo por cenário

| cenário | reps | passos | OK | vereditos não-OK |
|---|---|---:|---:|---|
| `S01` | 3 | 6 | 6 | — |
| `S02` | 3 | 9 | 9 | — |
| `S03` | 3 | 6 | 6 | — |
| `S04` | 3 | 9 | 6 | EXPORT_STALE=3 |
| `S05` | 3 | 12 | 9 | CLIPBOARD≠TELA=3 |
| `S06A` | 3 | 9 | 6 | ARQUIVO≠TELA=3 |
| `S06B` | 3 | 9 | 9 | — |
| `S07A1` | 1 | 1 | 1 | — |
| `S07A2` | 3 | 3 | 0 | CLIPBOARD≠TELA=3 |
| `S07B1` | 3 | 6 | 3 | CLIPBOARD≠TELA=3 |
| `S07B2` | 3 | 3 | 0 | CLIPBOARD≠TELA=3 |
| `S08` | 3 | 12 | 6 | ARQUIVO≠TELA=3, EXPORT≠TELA=3 |
| `S09` | 3 | 6 | 3 | ARQUIVO≠TELA=3 |
| `S10` | 3 | 3 | 3 | — |
| `S11` | 3 | 3 | 3 | — |

## 2. Todos os passos (amostras, não só agregados)

| cenário | rep | passo | fixture | modelo | backend | tela | arq | veredito | flags |
|---|---|---|---|---|---|---:|---:|---|---|
| `S01` | 1 | A | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S01` | 1 | B | F-PAR-B.wav | tiny | CPU | 159 | 160 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S01` | 2 | A | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S01` | 2 | B | F-PAR-B.wav | tiny | CPU | 159 | 160 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S01` | 3 | A | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S01` | 3 | B | F-PAR-B.wav | tiny | CPU | 159 | 160 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S02` | 1 | A-tiny-cpu-pt | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S02` | 1 | B-small-vulkan-pt | F-PAR-B.wav | small | GPU (Vulkan) | 147 | 148 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S02` | 1 | C-tiny-cpu-auto | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S02` | 2 | A-tiny-cpu-pt | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S02` | 2 | B-small-vulkan-pt | F-PAR-B.wav | small | GPU (Vulkan) | 147 | 148 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S02` | 2 | C-tiny-cpu-auto | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S02` | 3 | A-tiny-cpu-pt | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S02` | 3 | B-small-vulkan-pt | F-PAR-B.wav | small | GPU (Vulkan) | 147 | 148 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S02` | 3 | C-tiny-cpu-auto | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S03` | 1 | A | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S03` | 1 | B | F-PAR-B.wav | tiny | CPU | 159 | 160 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S03` | 2 | A | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S03` | 2 | B | F-PAR-B.wav | tiny | CPU | 159 | 160 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S03` | 3 | A | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S03` | 3 | B | F-PAR-B.wav | tiny | CPU | 159 | 160 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S04` | 1 | A | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S04` | 1 | B-pos-limpar | F-PAR-B.wav | tiny | CPU | 159 | 160 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S04` | 1 | pos-limpar | — | — | CPU | 0 | 164 | EXPORT_STALE | TELA_VAZIA_ARQUIVO_CHEIO; EXPORT_STALE |
| `S04` | 2 | A | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S04` | 2 | B-pos-limpar | F-PAR-B.wav | tiny | CPU | 159 | 160 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S04` | 2 | pos-limpar | — | — | CPU | 0 | 164 | EXPORT_STALE | TELA_VAZIA_ARQUIVO_CHEIO; EXPORT_STALE |
| `S04` | 3 | A | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S04` | 3 | B-pos-limpar | F-PAR-B.wav | tiny | CPU | 159 | 160 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S04` | 3 | pos-limpar | — | — | CPU | 0 | 164 | EXPORT_STALE | TELA_VAZIA_ARQUIVO_CHEIO; EXPORT_STALE |
| `S05` | 1 | A | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S05` | 1 | B-cancelado | F-PAR-B.wav | tiny | CPU | 0 | 0 | CLIPBOARD≠TELA | VAZIO; CLIPBOARD≠TELA(retido=163c) |
| `S05` | 1 | C-apos-3s | F-CURTO.wav | tiny | CPU | 151 | 152 | OK |  |
| `S05` | 1 | C-pos-cancel | F-CURTO.wav | tiny | CPU | 151 | 152 | OK |  |
| `S05` | 2 | A | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S05` | 2 | B-cancelado | F-PAR-B.wav | tiny | CPU | 0 | 0 | CLIPBOARD≠TELA | VAZIO; CLIPBOARD≠TELA(retido=163c) |
| `S05` | 2 | C-apos-3s | F-CURTO.wav | tiny | CPU | 151 | 152 | OK |  |
| `S05` | 2 | C-pos-cancel | F-CURTO.wav | tiny | CPU | 151 | 152 | OK |  |
| `S05` | 3 | A | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S05` | 3 | B-cancelado | F-PAR-B.wav | tiny | CPU | 0 | 0 | CLIPBOARD≠TELA | VAZIO; CLIPBOARD≠TELA(retido=163c) |
| `S05` | 3 | C-apos-3s | F-CURTO.wav | tiny | CPU | 151 | 152 | OK |  |
| `S05` | 3 | C-pos-cancel | F-CURTO.wav | tiny | CPU | 151 | 152 | OK |  |
| `S06A` | 1 | A | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S06A` | 1 | B-pos-recreate | F-PAR-B.wav | tiny | CPU | 159 | 160 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S06A` | 1 | pos-recreate | — | tiny | CPU | 163 | 0 | ARQUIVO≠TELA | ARQUIVO≠TELA; RESUMO_VAZIO; STATUS_VAZIO; A11Y_TREE_AUSENTE |
| `S06A` | 2 | A | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S06A` | 2 | B-pos-recreate | F-PAR-B.wav | tiny | CPU | 159 | 160 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S06A` | 2 | pos-recreate | — | tiny | CPU | 163 | 0 | ARQUIVO≠TELA | ARQUIVO≠TELA; RESUMO_VAZIO; STATUS_VAZIO; A11Y_TREE_AUSENTE |
| `S06A` | 3 | A | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S06A` | 3 | B-pos-recreate | F-PAR-B.wav | tiny | CPU | 159 | 160 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S06A` | 3 | pos-recreate | — | tiny | CPU | 163 | 0 | ARQUIVO≠TELA | ARQUIVO≠TELA; RESUMO_VAZIO; STATUS_VAZIO; A11Y_TREE_AUSENTE |
| `S06B` | 1 | ouvindo | F-CURTO.pcm | small | CPU | 0 | 0 | OK |  |
| `S06B` | 1 | pos-fim | F-CURTO.pcm | small | CPU | 119 | 0 | OK |  |
| `S06B` | 1 | pos-foreground | F-CURTO.pcm | small | CPU | 0 | 0 | OK |  |
| `S06B` | 2 | ouvindo | F-CURTO.pcm | small | CPU | 0 | 0 | OK |  |
| `S06B` | 2 | pos-fim | F-CURTO.pcm | small | CPU | 119 | 0 | OK |  |
| `S06B` | 2 | pos-foreground | F-CURTO.pcm | small | CPU | 0 | 0 | OK |  |
| `S06B` | 3 | ouvindo | F-CURTO.pcm | small | CPU | 0 | 0 | OK |  |
| `S06B` | 3 | pos-fim | F-CURTO.pcm | small | CPU | 119 | 0 | OK |  |
| `S06B` | 3 | pos-foreground | F-CURTO.pcm | small | CPU | 0 | 0 | OK |  |
| `S07A1` | 1 | ouvindo-antes-da-morte | F-CURTO.pcm | small | CPU | 0 | 0 | OK |  |
| `S07A2` | 1 | pos-morte-reabertura | — | small | CPU | 0 | 0 | CLIPBOARD≠TELA | CLIPBOARD≠TELA(retido=119c); A11Y_TREE_AUSENTE |
| `S07A2` | 2 | pos-morte-reabertura | — | small | CPU | 0 | 0 | CLIPBOARD≠TELA | CLIPBOARD≠TELA(retido=28c); A11Y_TREE_AUSENTE |
| `S07A2` | 3 | pos-morte-reabertura | — | small | CPU | 0 | 0 | CLIPBOARD≠TELA | CLIPBOARD≠TELA(retido=28c); A11Y_TREE_AUSENTE |
| `S07B1` | 1 | A | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S07B1` | 1 | reaberta-mesmo-processo | — | tiny | CPU | 0 | 0 | CLIPBOARD≠TELA | CLIPBOARD≠TELA(retido=163c); RESUMO_VAZIO; STATUS_VAZIO; A11Y_TREE_AUSENTE |
| `S07B1` | 2 | A | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S07B1` | 2 | reaberta-mesmo-processo | — | tiny | CPU | 0 | 0 | CLIPBOARD≠TELA | CLIPBOARD≠TELA(retido=163c); RESUMO_VAZIO; STATUS_VAZIO; A11Y_TREE_AUSENTE |
| `S07B1` | 3 | A | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S07B1` | 3 | reaberta-mesmo-processo | — | tiny | CPU | 0 | 0 | CLIPBOARD≠TELA | CLIPBOARD≠TELA(retido=163c); RESUMO_VAZIO; STATUS_VAZIO; A11Y_TREE_AUSENTE |
| `S07B2` | 1 | reaberta-processo-novo | — | tiny | CPU | 0 | 0 | CLIPBOARD≠TELA | CLIPBOARD≠TELA(retido=28c); RESUMO_VAZIO; STATUS_VAZIO; A11Y_TREE_AUSENTE |
| `S07B2` | 2 | reaberta-processo-novo | — | tiny | CPU | 0 | 0 | CLIPBOARD≠TELA | CLIPBOARD≠TELA(retido=28c); RESUMO_VAZIO; STATUS_VAZIO; A11Y_TREE_AUSENTE |
| `S07B2` | 3 | reaberta-processo-novo | — | tiny | CPU | 0 | 0 | CLIPBOARD≠TELA | CLIPBOARD≠TELA(retido=28c); RESUMO_VAZIO; STATUS_VAZIO; A11Y_TREE_AUSENTE |
| `S08` | 1 | A-arquivo | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S08` | 1 | A-arquivo-pos-vermelho | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S08` | 1 | vermelho-em-curso | c1_75s.pcm | tiny | CPU | 141 | 164 | ARQUIVO≠TELA | ARQUIVO≠TELA |
| `S08` | 1 | vermelho-fim | c1_75s.pcm | tiny | CPU | 212 | 164 | EXPORT≠TELA | ARQUIVO≠TELA; EXPORT≠TELA |
| `S08` | 2 | A-arquivo | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S08` | 2 | A-arquivo-pos-vermelho | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S08` | 2 | vermelho-em-curso | c1_75s.pcm | tiny | CPU | 141 | 164 | ARQUIVO≠TELA | ARQUIVO≠TELA |
| `S08` | 2 | vermelho-fim | c1_75s.pcm | tiny | CPU | 236 | 164 | EXPORT≠TELA | ARQUIVO≠TELA; EXPORT≠TELA |
| `S08` | 3 | A-arquivo | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S08` | 3 | A-arquivo-pos-vermelho | F-PAR-A.wav | tiny | CPU | 163 | 164 | OK | MARCADOR_AUSENTE_NA_TELA |
| `S08` | 3 | vermelho-em-curso | c1_75s.pcm | tiny | CPU | 141 | 164 | ARQUIVO≠TELA | ARQUIVO≠TELA |
| `S08` | 3 | vermelho-fim | c1_75s.pcm | tiny | CPU | 211 | 164 | EXPORT≠TELA | ARQUIVO≠TELA; EXPORT≠TELA |
| `S09` | 1 | branco-fim | F-PAR-B.pcm | tiny | CPU | 114 | 0 | ARQUIVO≠TELA | MARCADOR_AUSENTE_NA_TELA; ARQUIVO≠TELA |
| `S09` | 1 | vermelho-fim | c1_75s.pcm | tiny | CPU | 152 | 0 | OK |  |
| `S09` | 2 | branco-fim | F-PAR-B.pcm | tiny | CPU | 114 | 0 | ARQUIVO≠TELA | MARCADOR_AUSENTE_NA_TELA; ARQUIVO≠TELA |
| `S09` | 2 | vermelho-fim | c1_75s.pcm | tiny | CPU | 151 | 0 | OK |  |
| `S09` | 3 | branco-fim | F-PAR-B.pcm | tiny | CPU | 114 | 0 | ARQUIVO≠TELA | MARCADOR_AUSENTE_NA_TELA; ARQUIVO≠TELA |
| `S09` | 3 | vermelho-fim | c1_75s.pcm | tiny | CPU | 151 | 0 | OK |  |
| `S10` | 1 | pos-fim | c1_75s.pcm | tiny | CPU | 454 | 0 | OK |  |
| `S10` | 2 | pos-fim | c1_75s.pcm | tiny | CPU | 458 | 0 | OK |  |
| `S10` | 3 | pos-fim | c1_75s.pcm | tiny | CPU | 458 | 0 | OK |  |
| `S11` | 1 | pos-fim | c1_75s.pcm | tiny | CPU | 1096 | 0 | OK |  |
| `S11` | 2 | pos-fim | c1_75s.pcm | tiny | CPU | 1096 | 0 | OK |  |
| `S11` | 3 | pos-fim | c1_75s.pcm | tiny | CPU | 1096 | 0 | OK |  |

## 3. Ações de saída por passo com ações

| cenário | rep | passo-pai | clip==tela | share handoff | export handoff | save picker |
|---|---|---|---|---|---|---|
| `S01` | 1 | A | True | True | True | True |
| `S01` | 1 | B | True | True | True | True |
| `S01` | 2 | A | True | True | True | True |
| `S01` | 2 | B | True | True | True | True |
| `S01` | 3 | A | True | True | True | True |
| `S01` | 3 | B | True | True | True | True |
| `S02` | 1 | A-tiny-cpu-pt | True | True | True | True |
| `S02` | 1 | B-small-vulkan-pt | True | True | True | True |
| `S02` | 1 | C-tiny-cpu-auto | True | True | True | True |
| `S02` | 2 | A-tiny-cpu-pt | True | True | True | True |
| `S02` | 2 | B-small-vulkan-pt | True | True | True | True |
| `S02` | 2 | C-tiny-cpu-auto | True | True | True | True |
| `S02` | 3 | A-tiny-cpu-pt | True | True | True | True |
| `S02` | 3 | B-small-vulkan-pt | True | True | True | True |
| `S02` | 3 | C-tiny-cpu-auto | True | True | True | True |
| `S03` | 1 | A | True | True | True | True |
| `S03` | 1 | B | True | True | True | True |
| `S03` | 2 | A | True | True | True | True |
| `S03` | 2 | B | True | True | True | True |
| `S03` | 3 | A | True | True | True | True |
| `S03` | 3 | B | True | True | True | True |
| `S04` | 1 | A | True | True | True | True |
| `S04` | 1 | B-pos-limpar | True | True | True | True |
| `S04` | 1 | pos-limpar | False | True | True | True |
| `S04` | 2 | A | True | True | True | True |
| `S04` | 2 | B-pos-limpar | True | True | True | True |
| `S04` | 2 | pos-limpar | False | True | True | True |
| `S04` | 3 | A | True | True | True | True |
| `S04` | 3 | B-pos-limpar | True | True | True | True |
| `S04` | 3 | pos-limpar | False | True | True | True |
| `S05` | 1 | A | True | True | True | True |
| `S05` | 1 | B-cancelado | False | True | True | True |
| `S05` | 1 | C-apos-3s | True | True | True | True |
| `S05` | 1 | C-pos-cancel | True | True | True | True |
| `S05` | 2 | A | True | True | True | True |
| `S05` | 2 | B-cancelado | False | True | True | True |
| `S05` | 2 | C-apos-3s | True | True | True | True |
| `S05` | 2 | C-pos-cancel | True | True | True | True |
| `S05` | 3 | A | True | True | True | True |
| `S05` | 3 | B-cancelado | False | True | True | True |
| `S05` | 3 | C-apos-3s | True | True | True | True |
| `S05` | 3 | C-pos-cancel | True | True | True | True |
| `S06A` | 1 | A | True | True | True | True |
| `S06A` | 1 | B-pos-recreate | True | True | True | True |
| `S06A` | 1 | pos-recreate | True | True | True | True |
| `S06A` | 2 | A | True | True | True | True |
| `S06A` | 2 | B-pos-recreate | True | True | True | True |
| `S06A` | 2 | pos-recreate | True | True | True | True |
| `S06A` | 3 | A | True | True | True | True |
| `S06A` | 3 | B-pos-recreate | True | True | True | True |
| `S06A` | 3 | pos-recreate | True | True | True | True |
| `S06B` | 1 | ouvindo | True | True | True | None |
| `S06B` | 1 | pos-fim | True | True | True | True |
| `S06B` | 1 | pos-foreground | True | True | True | None |
| `S06B` | 2 | ouvindo | True | True | True | None |
| `S06B` | 2 | pos-fim | True | True | True | True |
| `S06B` | 2 | pos-foreground | True | True | True | None |
| `S06B` | 3 | ouvindo | True | True | True | None |
| `S06B` | 3 | pos-fim | True | True | True | True |
| `S06B` | 3 | pos-foreground | True | True | True | None |
| `S07A1` | 1 | ouvindo-antes-da-morte | True | True | True | None |
| `S07A2` | 1 | pos-morte-reabertura | False | True | True | True |
| `S07A2` | 2 | pos-morte-reabertura | False | True | True | True |
| `S07A2` | 3 | pos-morte-reabertura | False | True | True | True |
| `S07B1` | 1 | A | True | True | True | True |
| `S07B1` | 1 | reaberta-mesmo-processo | False | True | True | True |
| `S07B1` | 2 | A | True | True | True | True |
| `S07B1` | 2 | reaberta-mesmo-processo | False | True | True | True |
| `S07B1` | 3 | A | True | True | True | True |
| `S07B1` | 3 | reaberta-mesmo-processo | False | True | True | True |
| `S07B2` | 1 | reaberta-processo-novo | False | True | True | True |
| `S07B2` | 2 | reaberta-processo-novo | False | True | True | True |
| `S07B2` | 3 | reaberta-processo-novo | False | True | True | True |
| `S08` | 1 | A-arquivo | True | True | True | True |
| `S08` | 1 | A-arquivo-pos-vermelho | True | True | True | True |
| `S08` | 1 | vermelho-em-curso | True | True | True | None |
| `S08` | 1 | vermelho-fim | True | True | True | True |
| `S08` | 2 | A-arquivo | True | True | True | True |
| `S08` | 2 | A-arquivo-pos-vermelho | True | True | True | True |
| `S08` | 2 | vermelho-em-curso | True | True | True | None |
| `S08` | 2 | vermelho-fim | True | True | True | True |
| `S08` | 3 | A-arquivo | True | True | True | True |
| `S08` | 3 | A-arquivo-pos-vermelho | True | True | True | True |
| `S08` | 3 | vermelho-em-curso | True | True | True | None |
| `S08` | 3 | vermelho-fim | True | True | True | True |
| `S09` | 1 | branco-fim | True | True | True | True |
| `S09` | 1 | vermelho-fim | True | True | True | True |
| `S09` | 2 | branco-fim | True | True | True | True |
| `S09` | 2 | vermelho-fim | True | True | True | True |
| `S09` | 3 | branco-fim | True | True | True | True |
| `S09` | 3 | vermelho-fim | True | True | True | True |
| `S10` | 1 | pos-fim | True | True | True | True |
| `S10` | 2 | pos-fim | True | True | True | True |
| `S10` | 3 | pos-fim | True | True | True | True |
| `S11` | 1 | pos-fim | True | True | True | True |
| `S11` | 2 | pos-fim | True | True | True | True |
| `S11` | 3 | pos-fim | True | True | True | True |

