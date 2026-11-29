# BENCH WHISPER T04 — microfone branco (Whisper.cpp, grava → transcreve)

> Gerado por `scripts/t04_analisar.py` (mediana das reps; detalhe no `.csv`). RTF = t_transcribe_ms / duração do áudio.

| run_id | n | fixture | modelo | bk_ef | t_transc med (ms) | RTF med | WER med | palavras err med | clipboard==tela |
|---|---|---|---|---|---:|---:|---:|---:|---|
| b-base-cpu-curto | 2 | F-CURTO.pcm | base | 0 | 6174 | 0.511 | 0.368 | 7 | True |
| b-base-cpu-parb | 2 | F-PAR-B.pcm | base | 0 | 6378 | 0.532 | 0.375 | 6 | True |
| b-base-vk-curto | 2 | F-CURTO.pcm | base | 1 | 5540 | 0.458 | 0.368 | 7 | True |
| b-base-vk-para | 2 | F-PAR-A.pcm | base | 1 | 5656 | 0.487 | 0.400 | 6 | True |
| b-small-cpu-curto | 2 | F-CURTO.pcm | small | 0 | 21062 | 1.742 | 0.211 | 4 | True |
| b-small-vk-curto | 2 | F-CURTO.pcm | small | 1 | 13966 | 1.155 | 0.211 | 4 | True |
| b-small-vk-parb | 2 | F-PAR-B.pcm | small | 1 | 15114 | 1.260 | 0.188 | 3 | True |
| b-tiny-cpu-curto | 2 | F-CURTO.pcm | tiny | 0 | 3195 | 0.264 | 0.105 | 2 | True |
| b-tiny-cpu-para | 2 | F-PAR-A.pcm | tiny | 0 | 2842 | 0.245 | 0.400 | 6 | True |
| b-tiny-vk-curto | 2 | F-CURTO.pcm | tiny | 1 | 3556 | 0.294 | 0.158 | 3 | True |
| b-turbo-vk-curto | 2 | F-CURTO.pcm | v3Turbo | 1 | 76646 | 6.340 | 0.105 | 2 | True |
