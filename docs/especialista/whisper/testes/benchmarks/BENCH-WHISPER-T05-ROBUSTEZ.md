# BENCH WHISPER T05 — robustez, ciclo de vida, estresse e silêncio (Whisper.cpp)

> Gerado por `scripts/t05_analisar.py` a partir dos JSONs/JSONL/logcat (1 linha por célula = pior caso das reps; detalhe no `.csv`). Dado não medido = NAO_MEDIDO.

## 1. Todas as reps (dado bruto)

| run_id | rep | cena | status | detalhe |
|---|---|---|---|---|
| t5-esp-blq-arq | 1 | ESPACO | OK | falha-silenciosa esc_ok=False |
| t5-esp-blq-bra | 1 | ESPACO | OK | falha-silenciosa esc_ok=False |
| t5-esp-blq-ver | 1 | ESPACO | OK | outro esc_ok=False |
| t5-esp-dir-arq | 1 | ESPACO | OK | falha-silenciosa esc_ok=False |
| t5-esp-dir-bra | 1 | ESPACO | OK | falha-silenciosa esc_ok=False |
| t5-esp-dir-ver | 1 | ESPACO | OK | outro esc_ok=False |
| t5-neg-m1-arq-cpu | 1 | NEGATIVO | ERRO | M1 fb=False tomb=False |
| t5-neg-m1-arq-vk | 1 | NEGATIVO | ERRO | M1 fb=True tomb=False |
| t5-neg-m1-live-cpu | 1 | NEGATIVO | ERRO | M1 fb=False tomb=False |
| t5-neg-m1-live-vk | 1 | NEGATIVO | ERRO | M1 fb=True tomb=False |
| t5-neg-m2-arq-cpu | 1 | NEGATIVO | ERRO | M2 fb=False tomb=False |
| t5-neg-m2-arq-vk | 1 | NEGATIVO | ERRO | M2 fb=True tomb=False |
| t5-neg-m2-live-cpu | 1 | NEGATIVO | ERRO | M2 fb=False tomb=False |
| t5-neg-m2-live-vk | 1 | NEGATIVO | ERRO | M2 fb=True tomb=False |
| t5-neg-m3-arq-cpu | 1 | NEGATIVO | ERRO | M3 fb=False tomb=False |
| t5-neg-m3-arq-vk | 1 | NEGATIVO | ERRO | M3 fb=True tomb=False |
| t5-neg-m3-live-cpu | 1 | NEGATIVO | ERRO | M3 fb=False tomb=False |
| t5-neg-m3-live-vk | 1 | NEGATIVO | ERRO | M3 fb=True tomb=False |
| t5-neg-m4-arq-cpu | 1 | NEGATIVO | ERRO | M4 fb=False tomb=False |
| t5-neg-m4-arq-vk | 1 | NEGATIVO | ERRO | M4 fb=True tomb=False |
| t5-neg-m4-live-cpu | 1 | NEGATIVO | ERRO | M4 fb=False tomb=False |
| t5-neg-m4-live-vk | 1 | NEGATIVO | ERRO | M4 fb=True tomb=False |
| t5-oom-turbo-vk | 1 | OOM | OK | falhas=0/4 |
| t5-sessoes20 | 1 | SESSOES20 | OK | ok=20 Δpss=205666 fdsΔ=0 |
| t5-sil-arq-base-cpu | 1 | SILENCIO | OK | nao_vazio=2/2 (contrato; regex runner aluc=0) palavras=[5, 5] |
| t5-sil-arq-base-vk | 1 | SILENCIO | OK | nao_vazio=2/2 (contrato; regex runner aluc=0) palavras=[5, 5] |
| t5-sil-arq-small-cpu | 1 | SILENCIO | OK | nao_vazio=2/2 (contrato; regex runner aluc=0) palavras=[5, 5] |
| t5-sil-arq-small-vk | 1 | SILENCIO | OK | nao_vazio=2/2 (contrato; regex runner aluc=0) palavras=[5, 5] |
| t5-sil-arq-tiny-cpu | 1 | SILENCIO | OK | nao_vazio=2/2 (contrato; regex runner aluc=0) palavras=[3, 3] |
| t5-sil-arq-tiny-vk | 1 | SILENCIO | OK | nao_vazio=2/2 (contrato; regex runner aluc=0) palavras=[3, 3] |
| t5-sil-arq-turbo-cpu | 1 | SILENCIO | OK | nao_vazio=2/2 (contrato; regex runner aluc=0) palavras=[3, 3] |
| t5-sil-arq-turbo-vk | 1 | SILENCIO | OK | nao_vazio=2/2 (contrato; regex runner aluc=0) palavras=[3, 3] |
| t5-sil-bra-base-vk | 1 | SILENCIO | OK | nao_vazio=2/2 (contrato; regex runner aluc=0) palavras=[3, 6] |
| t5-sil-bra-small-vk | 1 | SILENCIO | OK | nao_vazio=2/2 (contrato; regex runner aluc=0) palavras=[3, 6] |
| t5-sil-bra-tiny-vk | 1 | SILENCIO | OK | nao_vazio=2/2 (contrato; regex runner aluc=0) palavras=[1, 2] |
| t5-sil-ver-base-vk | 1 | SILENCIO | OK | nao_vazio=2/2 (contrato; regex runner aluc=0) palavras=[3, 3] |
| t5-sil-ver-small-vk | 1 | SILENCIO | OK | nao_vazio=2/2 (contrato; regex runner aluc=0) palavras=[6, 6] |
| t5-sil-ver-tiny-vk | 1 | SILENCIO | OK | nao_vazio=2/2 (contrato; regex runner aluc=0) palavras=[2, 2] |
| t5-term-1-small-vk | 1 | TERMICA | OK | rtf 1.208→1.078 em 313s |
| t5-term-2-base-cpu | 1 | TERMICA | OK | rtf 0.626→0.623 em 302s |
| t5-transicao | 1 | TRANSICAO | OK | falhas=0 fallbacks=0 |

## 2. Curva das 20 sessões (SESSOES20)

> PSS/FDs/threads por sessão em `BENCH-WHISPER-T05-SESSOES.csv`. Critério do Bloco 1: crescimento monotônico de PSS (> +50 MB líquidos após estabilização), FDs, threads ou órfãos abre ficha `DEF-WCPP-*`.

- `t5-sessoes20` r1 ARQUIVO: n=10 Δpss=37543 KiB (170213→207756) fdsΔ=-2 threads_max=32
- `t5-sessoes20` r1 VERMELHO: n=10 Δpss=3613 KiB (372266→375879) fdsΔ=4 threads_max=32
- `t5-sessoes20` r1: GLOBAL n=20 Δpss_s20_s1=205666 KiB fdsΔ=0 threads_max=32 (mistura rotas; ler por rota acima)

## 3. Transições (TRANSICAO)

| run_id | passo | modelo | bk_ped | bk_ef | bk_ok | status | marcador? | queda_pss_pós_release |
|---|---|---|---:|---:|---|---|---|---|
| t5-transicao | 1 | tiny | 0 | 0 | True | OK | True |  |
| t5-transicao | 2 | tiny | 1 | 1 | True | OK | True |  |
| t5-transicao | 3 | base | 0 | 0 | True | OK | False |  |
| t5-transicao | 4 | base | 1 | 1 | True | OK |  |  |
| t5-transicao | 5 | base | 0 | 0 | True | OK | False |  |
| t5-transicao | 6 | small | 1 | 1 | True | OK | False |  |
| t5-transicao | 7 | small | 0 | 0 | True | OK |  |  |
| t5-transicao | 8 | tiny | 1 | 1 | True | OK | True |  |
| t5-transicao | 9 | v3Turbo | 1 | 1 | True | OK | False | 409739 |
| t5-transicao | 10 | tiny | 0 | 0 | True | OK | True |  |
| t5-transicao | 11 | v3Turbo | 1 | 1 | True | OK |  | 1716428 |
| t5-transicao | 12 | tiny | 1 | 1 | True | OK | True |  |

## 4. Modelos sabotados (NEGATIVO)

| run_id | cenário | rota | bk | status_ui | fallback? | tombstone | restaura_confere |
|---|---|---|---|---|---|---|---|
| t5-neg-m1-arq-cpu | M1 | ARQUIVO | 0 | Mídia selecionada. | False | False | True |
| t5-neg-m1-arq-vk | M1 | ARQUIVO | 1 | Mídia selecionada. | True | False | True |
| t5-neg-m1-live-cpu | M1 | VERMELHO | 0 | tiny pronto. | False | False | True |
| t5-neg-m1-live-vk | M1 | VERMELHO | 1 | tiny pronto. | True | False | True |
| t5-neg-m2-arq-cpu | M2 | ARQUIVO | 0 | Mídia selecionada. | False | False | True |
| t5-neg-m2-arq-vk | M2 | ARQUIVO | 1 | Mídia selecionada. | True | False | True |
| t5-neg-m2-live-cpu | M2 | VERMELHO | 0 | tiny pronto. | False | False | True |
| t5-neg-m2-live-vk | M2 | VERMELHO | 1 | tiny pronto. | True | False | True |
| t5-neg-m3-arq-cpu | M3 | ARQUIVO | 0 | Mídia selecionada. | False | False | True |
| t5-neg-m3-arq-vk | M3 | ARQUIVO | 1 | Mídia selecionada. | True | False | True |
| t5-neg-m3-live-cpu | M3 | VERMELHO | 0 | tiny pronto. | False | False | True |
| t5-neg-m3-live-vk | M3 | VERMELHO | 1 | tiny pronto. | True | False | True |
| t5-neg-m4-arq-cpu | M4 | ARQUIVO | 0 | Mídia selecionada. | False | False | True |
| t5-neg-m4-arq-vk | M4 | ARQUIVO | 1 | Mídia selecionada. | True | False | True |
| t5-neg-m4-live-cpu | M4 | VERMELHO | 0 | tiny pronto. | False | False | True |
| t5-neg-m4-live-vk | M4 | VERMELHO | 1 | tiny pronto. | True | False | True |

## 5. Erro de escrita (ESPACO)

| run_id | modo | rota | comportamento | escrita_ok | status_ui |
|---|---|---|---|---|---|
| t5-esp-blq-arq | ARQUIVO_BLOQUEIO | ARQUIVO | falha-silenciosa | False | Transcrição concluída com sucesso! Clique no disquete para s |
| t5-esp-blq-bra | ARQUIVO_BLOQUEIO | BRANCO | falha-silenciosa | False | Transcrição concluída com sucesso! |
| t5-esp-blq-ver | ARQUIVO_BLOQUEIO | VERMELHO | outro | False | Ao vivo 36.1s — sucesso: trechos=4 falhas=0 semFala=0 cancel |
| t5-esp-dir-arq | DIR_SEM_PERMISSAO | ARQUIVO | falha-silenciosa | False | Transcrição concluída com sucesso! Clique no disquete para s |
| t5-esp-dir-bra | DIR_SEM_PERMISSAO | BRANCO | falha-silenciosa | False | Transcrição concluída com sucesso! |
| t5-esp-dir-ver | DIR_SEM_PERMISSAO | VERMELHO | outro | False | Ao vivo 35.5s — sucesso: trechos=4 falhas=0 semFala=0 cancel |

## 6. OOM v3Turbo (OOM)

| run_id | fase | status | bk_ef | pss_antes | pss_pico | pss_pós_release |
|---|---|---|---|---|---|---|
| t5-oom-turbo-vk | arquivo-1 | OK | 1 | 137560 | 623900 | 167804 |
| t5-oom-turbo-vk | arquivo-2 | OK | 1 | 167848 | 584927 | 584055 |
| t5-oom-turbo-vk | arquivo-3 | OK | 1 | 584038 | 579023 | 166819 |
| t5-oom-turbo-vk | vermelho-1 | OK | 1 |  | 2310111 | 592478 |

## 7. Corrida térmica (TERMICA — série em `BENCH-WHISPER-T05-TERMICA.csv`)

| run_id | iters | dur_real_s | rtf_ini | rtf_fim | degradação? |
|---|---|---:|---|---|---|
| t5-term-1-small-vk | 22 | 313 | 1.208 | 1.078 | não |
| t5-term-2-base-cpu | 42 | 302 | 0.626 | 0.623 | não |

## 8. Silêncio (SILENCIO — contrato: ref vazia; qualquer palavra do modelo = ALUCINACAO)

| run_id | rep_int | modelo | bk | palavras | chars | regex_runner | contrato | status |
|---|---|---|---|---:|---:|---|---|---|
| t5-sil-arq-base-cpu | 1 | base | 0 | 5 | 65 | False | ALUCINACAO | Transcrição concluída com sucesso! Clique no disquete para s |
| t5-sil-arq-base-cpu | 2 | base | 0 | 5 | 65 | False | ALUCINACAO | Transcrição concluída com sucesso! Clique no disquete para s |
| t5-sil-arq-base-vk | 1 | base | 1 | 5 | 65 | False | ALUCINACAO | Transcrição concluída com sucesso! Clique no disquete para s |
| t5-sil-arq-base-vk | 2 | base | 1 | 5 | 65 | False | ALUCINACAO | Transcrição concluída com sucesso! Clique no disquete para s |
| t5-sil-arq-small-cpu | 1 | small | 0 | 5 | 60 | False | ALUCINACAO | Transcrição concluída com sucesso! Clique no disquete para s |
| t5-sil-arq-small-cpu | 2 | small | 0 | 5 | 60 | False | ALUCINACAO | Transcrição concluída com sucesso! Clique no disquete para s |
| t5-sil-arq-small-vk | 1 | small | 1 | 5 | 60 | False | ALUCINACAO | Transcrição concluída com sucesso! Clique no disquete para s |
| t5-sil-arq-small-vk | 2 | small | 1 | 5 | 60 | False | ALUCINACAO | Transcrição concluída com sucesso! Clique no disquete para s |
| t5-sil-arq-tiny-cpu | 1 | tiny | 0 | 3 | 56 | False | ALUCINACAO | Transcrição concluída com sucesso! Clique no disquete para s |
| t5-sil-arq-tiny-cpu | 2 | tiny | 0 | 3 | 56 | False | ALUCINACAO | Transcrição concluída com sucesso! Clique no disquete para s |
| t5-sil-arq-tiny-vk | 1 | tiny | 1 | 3 | 56 | False | ALUCINACAO | Transcrição concluída com sucesso! Clique no disquete para s |
| t5-sil-arq-tiny-vk | 2 | tiny | 1 | 3 | 56 | False | ALUCINACAO | Transcrição concluída com sucesso! Clique no disquete para s |
| t5-sil-arq-turbo-cpu | 1 | v3Turbo | 0 | 3 | 51 | False | ALUCINACAO | Transcrição concluída com sucesso! Clique no disquete para s |
| t5-sil-arq-turbo-cpu | 2 | v3Turbo | 0 | 3 | 51 | False | ALUCINACAO | Transcrição concluída com sucesso! Clique no disquete para s |
| t5-sil-arq-turbo-vk | 1 | v3Turbo | 1 | 3 | 51 | False | ALUCINACAO | Transcrição concluída com sucesso! Clique no disquete para s |
| t5-sil-arq-turbo-vk | 2 | v3Turbo | 1 | 3 | 51 | False | ALUCINACAO | Transcrição concluída com sucesso! Clique no disquete para s |
| t5-sil-bra-base-vk | 1 | base | 1 | 3 | 17 | False | ALUCINACAO | Transcrição concluída com sucesso! |
| t5-sil-bra-base-vk | 2 | base | 1 | 6 | 35 | False | ALUCINACAO | Transcrição concluída com sucesso! |
| t5-sil-bra-small-vk | 1 | small | 1 | 3 | 12 | False | ALUCINACAO | Transcrição concluída com sucesso! |
| t5-sil-bra-small-vk | 2 | small | 1 | 6 | 25 | False | ALUCINACAO | Transcrição concluída com sucesso! |
| t5-sil-bra-tiny-vk | 1 | tiny | 1 | 1 | 8 | False | ALUCINACAO | Transcrição concluída com sucesso! |
| t5-sil-bra-tiny-vk | 2 | tiny | 1 | 2 | 17 | False | ALUCINACAO | Transcrição concluída com sucesso! |
| t5-sil-ver-base-vk | 1 | base | 1 | 3 | 17 | False | ALUCINACAO | Ao vivo 29.3s — sucesso: trechos=2 falhas=0 semFala=0 cancel |
| t5-sil-ver-base-vk | 2 | base | 1 | 3 | 17 | False | ALUCINACAO | Ao vivo 28.7s — sucesso: trechos=2 falhas=0 semFala=0 cancel |
| t5-sil-ver-small-vk | 1 | small | 1 | 6 | 25 | False | ALUCINACAO | Ao vivo 42.8s — sucesso: trechos=2 falhas=0 semFala=0 cancel |
| t5-sil-ver-small-vk | 2 | small | 1 | 6 | 25 | False | ALUCINACAO | Ao vivo 41.4s — sucesso: trechos=2 falhas=0 semFala=0 cancel |
| t5-sil-ver-tiny-vk | 1 | tiny | 1 | 2 | 17 | False | ALUCINACAO | Ao vivo 22.9s — sucesso: trechos=2 falhas=0 semFala=0 cancel |
| t5-sil-ver-tiny-vk | 2 | tiny | 1 | 2 | 17 | False | ALUCINACAO | Ao vivo 22.8s — sucesso: trechos=2 falhas=0 semFala=0 cancel |
