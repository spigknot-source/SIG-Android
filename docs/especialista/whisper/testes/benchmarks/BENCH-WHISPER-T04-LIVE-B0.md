# BENCH WHISPER T04 — baseline B0 (Whisper.cpp, microfone vermelho)

> Gerado por `scripts/t04_analisar.py` a partir dos JSONs/JSONL/logcat das células `b0-*` (perfil `B0` medido nesta rodada, §6.4.7). Fixture C1 = `c1_75s.pcm` (75 s); C5 = `F-LIVE-C5.pcm` (121 s).

| modelo | backend | fixture | n | WER med | TTFT med (ms) | Δ_ui p50 (ms) | Δ_ui p95 (ms) | lag p95 (ms) | stop_fin med (ms) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| base | 0 | F-LIVE-C5.pcm | 1 | 0.139 | 9220 | 9656 | 21635 | 4389 | 14074 |
| base | 0 | c1_75s.pcm | 2 | 1.311 | 8666 | 22941 | 25944 | 6189 | 73274 |
| base | 1 | F-LIVE-C5.pcm | 2 | 0.148 | 5813 | 13592 | 16408 | 4416 | 5780 |
| base | 1 | c1_75s.pcm | 2 | 1.300 | 5314 | 11600 | 20242 | 3505 | 17583 |
| small | 0 | F-LIVE-C5.pcm | 1 | 0.071 | 26682 | 32451 | 33035 | 41 | 190943 |
| small | 0 | c1_75s.pcm | 1 | 1.122 | 26472 | 57878 | 80229 | 47 | 281848 |
| small | 1 | F-LIVE-C5.pcm | 2 | 0.070 | 12590 | 14761 | 18706 | 60 | 26456 |
| small | 1 | c1_75s.pcm | 2 | 1.167 | 11488 | 25186 | 33335 | 62 | 79956 |
| tiny | 0 | F-LIVE-C5.pcm | 2 | 0.237 | 5638 | 13874 | 21307 | 48 | 4297 |
| tiny | 0 | c1_75s.pcm | 2 | 1.389 | 5209 | 12892 | 20847 | 42 | 6782 |
| tiny | 1 | F-LIVE-C5.pcm | 2 | 0.235 | 4663 | 13372 | 17707 | 620 | 2708 |
| tiny | 1 | c1_75s.pcm | 2 | 1.444 | 3782 | 12145 | 23248 | 55 | 1950 |
