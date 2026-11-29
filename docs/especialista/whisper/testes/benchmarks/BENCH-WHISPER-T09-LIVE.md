# BENCH WHISPER T09 — ao vivo ORT (matriz + cauda + relogios + paridade + ORT×CPP)

> Gerado por `scripts/t09_analisar.py` (R1: A.0 T09b). `Δ_ui` = intervalo de PUBLICACAO
> (limite superior; ver plano §6.4.5). `lag` = mono_pub − (job_start + audio).
> Classe §6.4.1 por celula (DENTRO/FORA/NAO_MEDIDO) na ultima coluna.
> chunks = htp/htp-cpu/cpu/rp (htp-cpu = NPU->CPU, antes ignorado).
> cauda = oc literal + veredito (OK/TROCA/PERDIDA; TROCA = frase final
> presente sem marcador literal, erro fonetico de ASR, nao perda).

## Tabela 1 — matriz principal + perfis + cauda (uma linha por repeticao no CSV)

| bloco | modelo | hw | fixture | strategy | N | first_speech | first_partial | ttft_motor | Δ_ui p50/p95 | lag p50/p95 | idx | spool | bal | perd | stop | WER (e/N) | ΔWER vs B0 | churn | COMMIT-rew | KIND seg/est | cauda_oc/veredito | relog capt/audio/proc | chunks htp/htp-cpu/cpu/rp | motor | classe |
|---|---|---|---|---|---:|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 03-b0 | base | CPU | F-LIVE-C5.pcm | b0 | 1 | 2046 | 3222 | 1176 | 208/12315 | 4160/6634 | 1 | 512640 | True | 0 | 52 | 0.241 (64/266) | +0.0pp | 0.099 | 0 | 10/0 | 1/CAUDA_OK | 123400/121005/12710 | 0/0/18/0 | ORT | FORA:D_UI,LAG |
| 03-b0 | base | CPU | F-LIVE-C5.pcm | b0 | 1 | 2033 | 3176 | 1143 | 208/12402 | 4158/6583 | 1 | 512640 | True | 0 | 68 | 0.241 (64/266) | +0.0pp | 0.103 | 0 | 10/0 | 1/CAUDA_OK | 123400/121005/12839 | 0/0/18/0 | ORT | FORA:D_UI,LAG |
| 03-b0 | base | CPU | c1_75s.pcm | b0 | 1 | 2124 | 3344 | 1220 | 209/10032 | 4695/15695 | 1 | 501760 | True | 0 | 88 | 1.228 (124/101) | +0.0pp | 0.186 | 0 | 7/0 | -1/NA | 77300/75000/16960 | 0/0/10/0 | ORT | FORA:D_UI,LAG |
| 03-b0 | base | CPU | c1_75s.pcm | b0 | 1 | 2137 | 3338 | 1201 | 206/8728 | 4663/17230 | 1 | 835200 | True | 0 | 42 | 1.228 (124/101) | +0.0pp | 0.171 | 0 | 7/0 | -1/NA | 77300/75000/18418 | 0/0/10/0 | ORT | FORA:D_UI,LAG |
| 03-b0 | base | NPU | F-LIVE-C5.pcm | b0 | 1 | 2026 | 2947 | 921 | 196/13509 | 3578/6427 | 1 | 512640 | True | 0 | 38 | 0.199 (53/266) | +0.0pp | 0.098 | 0 | 10/0 | 0/CAUDA_TROCA | 122100/121005/6518 | 17/0/0/0 | ORT | FORA:D_UI,LAG |
| 03-b0 | base | NPU | F-LIVE-C5.pcm | b0 | 1 | 2025 | 2849 | 824 | 196/13519 | 3369/6362 | 1 | 512640 | True | 0 | 52 | 0.199 (53/266) | +0.0pp | 0.088 | 0 | 10/0 | 0/CAUDA_TROCA | 121900/121005/6322 | 17/0/0/0 | ORT | FORA:D_UI,LAG |
| 03-b0 | base | NPU | c1_75s.pcm | b0 | 1 | 2128 | 2952 | 824 | 204/10212 | 6846/8913 | 1 | 501760 | True | 0 | 42 | 1.218 (123/101) | +0.0pp | 0.168 | 0 | 7/0 | -1/NA | 76100/75000/11784 | 9/0/2/2 | ORT | FORA:D_UI,LAG |
| 03-b0 | base | NPU | c1_75s.pcm | b0 | 1 | 2135 | 2988 | 853 | 203/10280 | 6772/8934 | 1 | 501760 | True | 0 | 32 | 1.218 (123/101) | +0.0pp | 0.172 | 0 | 7/0 | -1/NA | 76100/75000/11738 | 9/0/2/2 | ORT | FORA:D_UI,LAG |
| 03-b0 | small | CPU | F-LIVE-C5.pcm | b0 | 1 | 2037 | 4590 | 2553 | 208/12042 | 5468/8639 | 1 | 512640 | True | 0 | 4061 | 0.165 (44/266) | +0.0pp | 0.070 | 0 | 10/0 | 1/CAUDA_OK | 127800/121005/27485 | 0/0/16/0 | ORT | FORA:D_UI |
| 03-b0 | small | CPU | c1_75s.pcm | b0 | 1 | 2142 | 4861 | 2719 | 208/8777 | 6358/11604 | 1 | 501760 | True | 0 | 2570 | 1.426 (144/101) | +0.0pp | 0.111 | 0 | 7/0 | -1/NA | 80500/75000/22240 | 0/0/10/0 | ORT | FORA:D_UI |
| 03-b0 | small | NPU | F-LIVE-C5.pcm | b0 | 1 | 2025 | 3526 | 1501 | 211/12239 | 4860/7544 | 1 | 512640 | True | 0 | 484 | 0.169 (45/266) | +0.0pp | 0.067 | 0 | 10/0 | 1/CAUDA_OK | 124400/121005/16875 | 16/0/0/0 | ORT | FORA:D_UI,LAG |
| 03-b0 | small | NPU | F-LIVE-C5.pcm | b0 | 1 | 2013 | 3383 | 1370 | 208/12679 | 4703/7428 | 1 | 512640 | True | 0 | 546 | 0.169 (45/266) | +0.0pp | 0.067 | 0 | 10/0 | 1/CAUDA_OK | 124400/121005/16388 | 16/0/0/0 | ORT | FORA:D_UI,LAG |
| 03-b0 | small | NPU | c1_75s.pcm | b0 | 1 | 2132 | 3600 | 1468 | 210/6878 | 6147/12992 | 1 | 501760 | True | 0 | 972 | 1.525 (154/101) | +0.0pp | 0.126 | 0 | 7/0 | -1/NA | 78900/75000/21996 | 9/0/1/1 | ORT | FORA:D_UI,LAG |
| 03-b0 | small | NPU | c1_75s.pcm | b0 | 1 | 2131 | 3654 | 1523 | 207/6918 | 6180/12973 | 1 | 501760 | True | 0 | 1180 | 1.525 (154/101) | +0.0pp | 0.122 | 0 | 7/0 | -1/NA | 79100/75000/22059 | 9/0/1/1 | ORT | FORA:D_UI,LAG |
| 03-b0 | tiny | CPU | F-LIVE-C5.pcm | b0 | 1 | 2034 | 2827 | 793 | 205/12791 | 3739/6242 | 1 | 512640 | True | 0 | 31 | 0.519 (138/266) | +0.0pp | 0.092 | 0 | 10/0 | 0/CAUDA_PERDIDA | 122300/121005/8144 | 0/0/17/0 | ORT | FORA:D_UI,LAG,CAUDA |
| 03-b0 | tiny | CPU | F-LIVE-C5.pcm | b0 | 1 | 2047 | 2776 | 729 | 206/12854 | 3706/6284 | 1 | 512640 | True | 0 | 38 | 0.519 (138/266) | +0.0pp | 0.076 | 0 | 10/0 | 0/CAUDA_PERDIDA | 122200/121005/8411 | 0/0/17/0 | ORT | FORA:D_UI,LAG,CAUDA |
| 03-b0 | tiny | CPU | c1_75s.pcm | b0 | 1 | 2136 | 2817 | 681 | 209/452 | 8399/12349 | 1 | 501760 | True | 0 | 43 | 1.129 (114/101) | +0.0pp | 0.299 | 0 | 7/0 | -1/NA | 77100/75000/23001 | 0/0/12/0 | ORT | FORA:LAG,CHURN |
| 03-b0 | tiny | CPU | c1_75s.pcm | b0 | 1 | 2146 | 2883 | 737 | 208/3855 | 7517/12592 | 1 | 501760 | True | 0 | 85 | 1.129 (114/101) | +0.0pp | 0.305 | 0 | 7/0 | -1/NA | 77300/75000/21350 | 0/0/12/0 | ORT | FORA:LAG,CHURN |
| 03-b0 | tiny | NPU | F-LIVE-C5.pcm | b0 | 1 | 2021 | 2675 | 654 | 194/13704 | 3222/6115 | 1 | 512640 | True | 0 | 44 | 0.316 (84/266) | +0.0pp | 0.072 | 0 | 10/0 | 1/CAUDA_OK | 122000/121005/4881 | 16/0/0/0 | ORT | FORA:D_UI,LAG |
| 03-b0 | tiny | NPU | F-LIVE-C5.pcm | b0 | 1 | 2029 | 2715 | 686 | 201/13743 | 3206/6147 | 1 | 512640 | True | 0 | 43 | 0.316 (84/266) | +0.0pp | 0.072 | 0 | 10/0 | 1/CAUDA_OK | 122000/121005/4837 | 16/0/0/0 | ORT | FORA:D_UI,LAG |
| 03-b0 | tiny | NPU | c1_75s.pcm | b0 | 1 | 2123 | 2808 | 685 | 186/13191 | 3478/8379 | 1 | 501760 | True | 0 | 45 | 1.376 (139/101) | +0.0pp | 0.081 | 0 | 7/0 | -1/NA | 75800/75000/3585 | 11/0/0/0 | ORT | FORA:D_UI,LAG |
| 03-b0 | tiny | NPU | c1_75s.pcm | b0 | 1 | 2121 | 2841 | 720 | 188/13130 | 3417/8397 | 1 | 501760 | True | 0 | 50 | 1.376 (139/101) | +0.0pp | 0.080 | 0 | 7/0 | -1/NA | 75900/75000/3543 | 11/0/0/0 | ORT | FORA:D_UI,LAG |
| 03-b0 | v3Turbo | NPU | F-LIVE-C5.pcm | b0 | 1 | 2034 | 3844 | 1810 | 210/13359 | 3592/6398 | 1 | 512640 | True | 0 | 43 | 0.195 (52/266) | +0.0pp | 0.060 | 0 | 10/0 | 1/CAUDA_OK | 122700/121005/10052 | 15/0/0/0 | ORT | FORA:D_UI,LAG |
| 03-b0 | v3Turbo | NPU | F-LIVE-C5.pcm | b0 | 1 | 2034 | 3876 | 1842 | 207/13308 | 3415/6387 | 1 | 512640 | True | 0 | 34 | 0.195 (52/266) | +0.0pp | 0.063 | 0 | 10/0 | 1/CAUDA_OK | 122800/121005/10098 | 15/0/0/0 | ORT | FORA:D_UI,LAG |
| 03-b0 | v3Turbo | NPU | c1_75s.pcm | b0 | 1 | 2138 | 4102 | 1964 | 205/12596 | 4044/13164 | 1 | 501760 | True | 0 | 30 | 1.178 (119/101) | +0.0pp | 0.135 | 0 | 7/0 | -1/NA | 76000/75000/16608 | 10/0/0/0 | ORT | FORA:D_UI,LAG |
| 03-b0 | v3Turbo | NPU | c1_75s.pcm | b0 | 1 | 2127 | 3796 | 1669 | 209/12710 | 4014/13189 | 1 | 501760 | True | 0 | 31 | 1.178 (119/101) | +0.0pp | 0.135 | 0 | 7/0 | -1/NA | 76000/75000/16308 | 10/0/0/0 | ORT | FORA:D_UI,LAG |
| 04-vermelho | base | CPU | F-LIVE-C2.pcm | default | 1 | 2150 | 3289 | 1139 | 500/2837 | 3090/4406 | 1 | 306560 | True | 0 | 30 | 1.099 (78/71) | NAO_MEDIDO | 0.142 | 0 | 11/0 | -1/NA | 62100/49080/9184 | 0/0/37/0 | ORT | FORA:LAG |
| 04-vermelho | base | CPU | F-LIVE-C2.pcm | default | 1 | 2136 | 3248 | 1112 | 226/4079 | 3199/4499 | 1 | 306560 | True | 0 | 56 | 1.099 (78/71) | NAO_MEDIDO | 0.127 | 0 | 11/0 | -1/NA | 62100/49080/9761 | 0/0/33/0 | ORT | FORA:D_UI,LAG |
| 04-vermelho | base | CPU | F-LIVE-C2.pcm | default | 1 | 2123 | 3216 | 1093 | 217/3377 | 3125/4375 | 1 | 306560 | True | 0 | 34 | 1.099 (78/71) | NAO_MEDIDO | 0.125 | 0 | 11/0 | -1/NA | 62100/49080/9375 | 0/0/35/0 | ORT | FORA:LAG |
| 04-vermelho | base | CPU | F-LIVE-C3.pcm | default | 1 | 2038 | 3145 | 1107 | 213/3004 | 2656/8878 | 1 | 352000 | True | 0 | 28 | 2.000 (118/59) | NAO_MEDIDO | 0.294 | 0 | 8/0 | -1/NA | 62500/60000/15097 | 0/0/29/0 | ORT | FORA:LAG,CHURN |
| 04-vermelho | base | CPU | F-LIVE-C3.pcm | default | 1 | 2045 | 3170 | 1125 | 211/3090 | 2694/9673 | 1 | 352000 | True | 0 | 47 | 2.000 (118/59) | NAO_MEDIDO | 0.280 | 0 | 8/0 | -1/NA | 62400/60000/15789 | 0/0/26/0 | ORT | FORA:LAG,CHURN |
| 04-vermelho | base | CPU | F-LIVE-C5.pcm | default | 1 | 2046 | 3222 | 1176 | 226/3273 | 4786/5844 | 1 | 352000 | True | 0 | 84 | 0.383 (102/266) | +14.3pp | 0.135 | 0 | 18/0 | 0/CAUDA_TROCA | 124100/121005/18291 | 0/0/68/0 | ORT | FORA:LAG,WER(+14.3pp) |
| 04-vermelho | base | CPU | F-LIVE-C5.pcm | default | 1 | 2043 | 3212 | 1169 | 233/3247 | 4808/5723 | 1 | 352000 | True | 0 | 174 | 0.383 (102/266) | +14.3pp | 0.137 | 0 | 18/0 | 0/CAUDA_TROCA | 124100/121005/18361 | 0/0/68/0 | ORT | FORA:LAG,WER(+14.3pp) |
| 04-vermelho | base | CPU | c1_75s.pcm | default | 1 | 2120 | 3242 | 1122 | 209/2923 | 6104/13670 | 1 | 700160 | True | 0 | 2831 | 1.515 (153/101) | +28.7pp | 0.254 | 0 | 11/0 | -1/NA | 80700/73960/34568 | 0/0/32/0 | ORT | FORA:LAG,WER(+28.7pp),CHURN |
| 04-vermelho | base | CPU | c1_75s.pcm | default | 1 | 2138 | 3272 | 1134 | 209/2201 | 5884/13494 | 1 | 700160 | True | 0 | 2581 | 1.515 (153/101) | +28.7pp | 0.250 | 0 | 11/0 | -1/NA | 80500/73960/35535 | 0/0/32/0 | ORT | FORA:LAG,WER(+28.7pp),CHURN |
| 04-vermelho | base | CPU | c1_75s.pcm | default | 1 | 2142 | 3260 | 1118 | 209/1042 | 7405/14894 | 2 | 758400 | True | 0 | 4559 | 1.515 (153/101) | +28.7pp | 0.242 | 0 | 11/0 | -1/NA | 82200/73960/36403 | 0/0/28/0 | ORT | FORA:LAG,WER(+28.7pp),STOP |
| 04-vermelho | base | NPU | F-LIVE-C2.pcm | default | 1 | 2116 | 2937 | 821 | 214/2622 | 2716/3811 | 1 | 306560 | True | 0 | 68 | 1.070 (76/71) | NAO_MEDIDO | 0.184 | 0 | 11/0 | -1/NA | 60900/49080/4884 | 37/0/1/1 | ORT | NAO_MEDIDO:DWER |
| 04-vermelho | base | NPU | F-LIVE-C2.pcm | default | 1 | 2142 | 3018 | 876 | 241/2653 | 2809/3840 | 1 | 306560 | True | 0 | 53 | 1.070 (76/71) | NAO_MEDIDO | 0.182 | 0 | 11/0 | -1/NA | 60900/49080/5015 | 37/0/1/1 | ORT | NAO_MEDIDO:DWER |
| 04-vermelho | base | NPU | F-LIVE-C2.pcm | default | 1 | 2134 | 2932 | 798 | 220/2700 | 2793/3822 | 1 | 306560 | True | 0 | 85 | 1.070 (76/71) | NAO_MEDIDO | 0.184 | 0 | 11/0 | -1/NA | 60900/49080/4800 | 37/0/1/1 | ORT | NAO_MEDIDO:DWER |
| 04-vermelho | base | NPU | F-LIVE-C3.pcm | default | 1 | 2010 | 2851 | 841 | 527/3092 | 2126/3419 | 1 | 352000 | True | 0 | 81 | 1.661 (98/59) | NAO_MEDIDO | 0.222 | 0 | 8/0 | -1/NA | 60800/60000/4121 | 33/0/0/0 | ORT | NAO_MEDIDO:DWER |
| 04-vermelho | base | NPU | F-LIVE-C3.pcm | default | 1 | 2029 | 2843 | 814 | 508/3047 | 2123/3334 | 1 | 352000 | True | 0 | 77 | 1.661 (98/59) | NAO_MEDIDO | 0.222 | 0 | 8/0 | -1/NA | 60800/60000/3933 | 33/0/0/0 | ORT | NAO_MEDIDO:DWER |
| 04-vermelho | base | NPU | F-LIVE-C5.pcm | default | 1 | 2021 | 2856 | 835 | 229/3415 | 4250/6835 | 1 | 352000 | True | 0 | 30 | 0.282 (75/266) | +8.3pp | 0.131 | 0 | 18/0 | 0/CAUDA_TROCA | 121900/121005/11152 | 0/0/0/0 | ORT | FORA:LAG,WER(+8.3pp) |
| 04-vermelho | base | NPU | F-LIVE-C5.pcm | default | 1 | 2027 | 2837 | 810 | 236/3321 | 4190/6871 | 1 | 352000 | True | 0 | 40 | 0.282 (75/266) | +8.3pp | 0.139 | 0 | 18/0 | 0/CAUDA_TROCA | 121800/121005/11405 | 71/0/1/1 | ORT | FORA:LAG,WER(+8.3pp) |
| 04-vermelho | base | NPU | c1_75s.pcm | default | 1 | 2107 | 2887 | 780 | 289/2847 | 2816/6404 | 1 | 361600 | True | 0 | 30 | 1.267 (128/101) | +5.0pp | 0.159 | 0 | 11/0 | -1/NA | 76100/73960/5696 | 46/0/0/0 | ORT | FORA:LAG,WER(+5.0pp) |
| 04-vermelho | base | NPU | c1_75s.pcm | default | 1 | 2131 | 2955 | 824 | 279/2747 | 2822/6369 | 1 | 361600 | True | 0 | 40 | 1.267 (128/101) | +5.0pp | 0.137 | 0 | 11/0 | -1/NA | 76100/73960/5921 | 46/0/0/0 | ORT | FORA:LAG,WER(+5.0pp) |
| 04-vermelho | base | NPU | c1_75s.pcm | default | 1 | 2130 | 2990 | 860 | 264/2798 | 2817/6330 | 1 | 361600 | True | 0 | 79 | 1.267 (128/101) | +5.0pp | 0.138 | 0 | 11/0 | -1/NA | 76100/73960/5854 | 46/0/0/0 | ORT | FORA:LAG,WER(+5.0pp) |
| 04-vermelho | small | CPU | F-LIVE-C2.pcm | default | 1 | 2127 | 4747 | 2620 | 215/1722 | 6157/16921 | 1 | 529920 | True | 0 | 2968 | 1.056 (75/71) | NAO_MEDIDO | 0.229 | 0 | 11/0 | -1/NA | 65900/49080/24349 | 0/0/24/0 | ORT | NAO_MEDIDO:DWER |
| 04-vermelho | small | CPU | F-LIVE-C2.pcm | default | 1 | 2131 | 4674 | 2543 | 211/1780 | 6874/17138 | 1 | 529920 | True | 0 | 4045 | 1.056 (75/71) | NAO_MEDIDO | 0.224 | 0 | 11/0 | -1/NA | 66700/49080/24983 | 0/0/24/0 | ORT | NAO_MEDIDO:DWER |
| 04-vermelho | small | CPU | F-LIVE-C3.pcm | default | 1 | 2023 | 4595 | 2572 | 212/4355 | 5414/7298 | 1 | 352000 | True | 0 | 5148 | 1.627 (96/59) | NAO_MEDIDO | 0.193 | 0 | 8/0 | -1/NA | 67500/60000/19855 | 0/0/22/0 | ORT | NAO_MEDIDO:DWER |
| 04-vermelho | small | CPU | F-LIVE-C5.pcm | default | 1 | 2037 | 4603 | 2566 | 213/3755 | 6000/10333 | 1 | 578560 | True | 0 | 10126 | 0.256 (68/266) | +9.0pp | 0.097 | 0 | 18/0 | 1/CAUDA_OK | 133600/121005/44909 | 0/0/45/0 | ORT | FORA:WER(+9.0pp),STOP |
| 04-vermelho | small | CPU | c1_75s.pcm | default | 1 | 2130 | 4685 | 2555 | 212/5376 | 3992/7785 | 1 | 549760 | True | 0 | 1710 | 0.931 (94/101) | -49.5pp | 0.094 | 0 | 11/0 | -1/NA | 79700/73960/27535 | 0/0/23/0 | ORT | DENTRO |
| 04-vermelho | small | CPU | c1_75s.pcm | default | 1 | 2140 | 4751 | 2611 | 210/5306 | 4030/7785 | 1 | 549760 | True | 0 | 1899 | 0.931 (94/101) | -49.5pp | 0.102 | 0 | 11/0 | -1/NA | 79800/73960/27697 | 0/0/23/0 | ORT | DENTRO |
| 04-vermelho | small | NPU | F-LIVE-C2.pcm | default | 1 | 2111 | 3491 | 1380 | 216/3108 | 4083/5260 | 1 | 306560 | True | 0 | 45 | 1.183 (84/71) | NAO_MEDIDO | 0.185 | 0 | 11/0 | -1/NA | 62300/49080/10973 | 37/0/0/0 | ORT | FORA:LAG |
| 04-vermelho | small | NPU | F-LIVE-C2.pcm | default | 1 | 2125 | 3581 | 1456 | 232/3311 | 3933/5375 | 1 | 306560 | True | 0 | 42 | 1.183 (84/71) | NAO_MEDIDO | 0.183 | 0 | 11/0 | -1/NA | 62400/49080/11409 | 36/0/0/0 | ORT | FORA:LAG |
| 04-vermelho | small | NPU | F-LIVE-C2.pcm | default | 1 | 2140 | 3565 | 1425 | 217/3218 | 4092/5982 | 1 | 306560 | True | 0 | 41 | 1.183 (84/71) | NAO_MEDIDO | 0.177 | 0 | 11/0 | -1/NA | 62200/49080/10800 | 31/0/1/1 | ORT | FORA:LAG |
| 04-vermelho | small | NPU | F-LIVE-C3.pcm | default | 1 | 2030 | 3362 | 1332 | 214/3560 | 3472/5107 | 1 | 352000 | True | 0 | 89 | 1.441 (85/59) | NAO_MEDIDO | 0.307 | 0 | 8/0 | -1/NA | 62700/60000/9339 | 30/0/0/0 | ORT | FORA:LAG,CHURN |
| 04-vermelho | small | NPU | F-LIVE-C3.pcm | default | 1 | 2033 | 3434 | 1401 | 214/3519 | 3614/5241 | 1 | 352000 | True | 0 | 62 | 1.441 (85/59) | NAO_MEDIDO | 0.303 | 0 | 8/0 | -1/NA | 62900/60000/9651 | 29/0/0/0 | ORT | FORA:LAG,CHURN |
| 04-vermelho | small | NPU | F-LIVE-C5.pcm | default | 1 | 2033 | 3476 | 1443 | 212/3650 | 4976/7180 | 1 | 352000 | True | 0 | 656 | 0.229 (61/266) | +6.0pp | 0.106 | 0 | 18/0 | 1/CAUDA_OK | 124700/121005/22150 | 58/0/0/0 | ORT | FORA:LAG,WER(+6.0pp) |
| 04-vermelho | small | NPU | F-LIVE-C5.pcm | default | 1 | 2037 | 3440 | 1403 | 213/3692 | 5000/7035 | 1 | 352000 | True | 0 | 689 | 0.229 (61/266) | +6.0pp | 0.106 | 0 | 18/0 | 1/CAUDA_OK | 124700/121005/21787 | 57/0/0/0 | ORT | FORA:LAG,WER(+6.0pp) |
| 04-vermelho | small | NPU | c1_75s.pcm | default | 1 | 2133 | 3578 | 1445 | 213/3484 | 3510/7167 | 1 | 361600 | True | 0 | 105 | 0.990 (100/101) | -53.5pp | 0.111 | 0 | 11/0 | -1/NA | 76900/73960/14654 | 34/0/0/0 | ORT | FORA:LAG |
| 04-vermelho | small | NPU | c1_75s.pcm | default | 1 | 2130 | 3585 | 1455 | 228/3997 | 3550/7224 | 1 | 361600 | True | 0 | 59 | 0.990 (100/101) | -53.5pp | 0.108 | 0 | 11/0 | -1/NA | 77000/73960/15314 | 31/0/0/0 | ORT | FORA:LAG |
| 04-vermelho | small | NPU | c1_75s.pcm | default | 1 | 2122 | 3511 | 1389 | 214/3644 | 3534/7180 | 1 | 361600 | True | 0 | 40 | 0.990 (100/101) | -53.5pp | 0.112 | 0 | 11/0 | -1/NA | 76800/73960/15053 | 32/0/0/0 | ORT | FORA:LAG |
| 04-vermelho | tiny | CPU | F-LIVE-C2.pcm | default | 1 | 2139 | 2890 | 751 | 289/2655 | 2695/3813 | 1 | 306560 | True | 0 | 25 | 1.225 (87/71) | NAO_MEDIDO | 0.231 | 0 | 11/0 | -1/NA | 61300/49080/5706 | 0/0/40/0 | ORT | NAO_MEDIDO:DWER |
| 04-vermelho | tiny | CPU | F-LIVE-C2.pcm | default | 1 | 2145 | 2915 | 770 | 276/2537 | 2703/3819 | 1 | 306560 | True | 0 | 28 | 1.225 (87/71) | NAO_MEDIDO | 0.254 | 0 | 11/0 | -1/NA | 61200/49080/5666 | 0/0/40/0 | ORT | FORA:CHURN |
| 04-vermelho | tiny | CPU | F-LIVE-C2.pcm | default | 1 | 2144 | 2902 | 758 | 277/2608 | 2715/3972 | 1 | 306560 | True | 0 | 52 | 1.225 (87/71) | NAO_MEDIDO | 0.232 | 0 | 11/0 | -1/NA | 61300/49080/5758 | 0/0/40/0 | ORT | NAO_MEDIDO:DWER |
| 04-vermelho | tiny | CPU | F-LIVE-C3.pcm | default | 1 | 2038 | 2786 | 748 | 280/2804 | 2124/3370 | 1 | 352000 | True | 0 | 78 | 2.051 (121/59) | NAO_MEDIDO | 0.203 | 0 | 8/0 | -1/NA | 61500/60000/5078 | 0/0/35/0 | ORT | NAO_MEDIDO:DWER |
| 04-vermelho | tiny | CPU | F-LIVE-C3.pcm | default | 1 | 2012 | 2755 | 743 | 298/3096 | 2142/3136 | 1 | 352000 | True | 0 | 28 | 2.051 (121/59) | NAO_MEDIDO | 0.208 | 0 | 8/0 | -1/NA | 61400/60000/5301 | 0/0/35/0 | ORT | NAO_MEDIDO:DWER |
| 04-vermelho | tiny | CPU | F-LIVE-C5.pcm | default | 1 | 2040 | 2811 | 771 | 264/3941 | 4000/5468 | 1 | 352000 | True | 0 | 46 | 0.515 (137/266) | -0.4pp | 0.133 | 0 | 18/0 | 0/CAUDA_TROCA | 122500/121005/11702 | 0/0/61/0 | ORT | FORA:LAG |
| 04-vermelho | tiny | CPU | F-LIVE-C5.pcm | default | 1 | 2039 | 2827 | 788 | 262/4191 | 4041/5365 | 1 | 352000 | True | 0 | 49 | 0.515 (137/266) | -0.4pp | 0.132 | 0 | 18/0 | 0/CAUDA_TROCA | 122600/121005/11400 | 0/0/61/0 | ORT | FORA:D_UI,LAG |
| 04-vermelho | tiny | CPU | c1_75s.pcm | default | 1 | 2144 | 2894 | 750 | 288/3680 | 2438/6168 | 1 | 361600 | True | 0 | 59 | 1.238 (125/101) | +10.9pp | 0.124 | 0 | 11/0 | -1/NA | 75800/73960/7681 | 0/0/37/0 | ORT | FORA:LAG,WER(+10.9pp) |
| 04-vermelho | tiny | CPU | c1_75s.pcm | default | 1 | 2142 | 2907 | 765 | 266/3782 | 2608/6148 | 1 | 361600 | True | 0 | 45 | 1.238 (125/101) | +10.9pp | 0.121 | 0 | 11/0 | -1/NA | 75700/73960/7679 | 0/0/37/0 | ORT | FORA:LAG,WER(+10.9pp) |
| 04-vermelho | tiny | CPU | c1_75s.pcm | default | 1 | 2130 | 2862 | 732 | 258/3744 | 2433/6182 | 1 | 361600 | True | 0 | 93 | 1.238 (125/101) | +10.9pp | 0.114 | 0 | 11/0 | -1/NA | 75800/73960/7815 | 0/0/36/0 | ORT | FORA:LAG,WER(+10.9pp) |
| 04-vermelho | tiny | NPU | F-LIVE-C2.pcm | default | 1 | 2111 | 2847 | 736 | 312/2387 | 2497/3613 | 1 | 306560 | True | 0 | 76 | 1.310 (93/71) | NAO_MEDIDO | 0.219 | 0 | 11/0 | -1/NA | 60700/49080/3108 | 41/0/0/0 | ORT | NAO_MEDIDO:DWER |
| 04-vermelho | tiny | NPU | F-LIVE-C2.pcm | default | 1 | 2131 | 2847 | 716 | 272/2372 | 2526/3501 | 1 | 306560 | True | 0 | 33 | 1.310 (93/71) | NAO_MEDIDO | 0.207 | 0 | 11/0 | -1/NA | 60600/49080/3066 | 41/0/0/0 | ORT | NAO_MEDIDO:DWER |
| 04-vermelho | tiny | NPU | F-LIVE-C2.pcm | default | 1 | 2120 | 2837 | 717 | 212/2384 | 2521/3530 | 1 | 306560 | True | 0 | 37 | 1.310 (93/71) | NAO_MEDIDO | 0.219 | 0 | 11/0 | -1/NA | 60700/49080/3257 | 41/0/0/0 | ORT | NAO_MEDIDO:DWER |
| 04-vermelho | tiny | NPU | F-LIVE-C3.pcm | default | 1 | 2016 | 2710 | 694 | 222/2948 | 2007/3710 | 1 | 352000 | True | 0 | 31 | 2.186 (129/59) | NAO_MEDIDO | 0.266 | 0 | 8/0 | -1/NA | 60800/60000/4962 | 35/0/1/1 | ORT | FORA:CHURN |
| 04-vermelho | tiny | NPU | F-LIVE-C3.pcm | default | 1 | 2036 | 2720 | 684 | 220/3037 | 2025/3668 | 1 | 352000 | True | 0 | 30 | 2.186 (129/59) | NAO_MEDIDO | 0.266 | 0 | 8/0 | -1/NA | 60800/60000/4868 | 35/0/1/1 | ORT | FORA:CHURN |
| 04-vermelho | tiny | NPU | F-LIVE-C5.pcm | default | 1 | 2027 | 2699 | 672 | 224/3278 | 3731/4405 | 1 | 352000 | True | 0 | 34 | 0.395 (105/266) | +7.9pp | 0.110 | 0 | 18/0 | 1/CAUDA_OK | 121500/121005/6841 | 73/0/0/0 | ORT | FORA:LAG,WER(+7.9pp) |
| 04-vermelho | tiny | NPU | F-LIVE-C5.pcm | default | 1 | 2042 | 2659 | 617 | 502/3126 | 3774/4406 | 1 | 352000 | True | 0 | 36 | 0.395 (105/266) | +7.9pp | 0.116 | 0 | 18/0 | 1/CAUDA_OK | 121500/121005/6821 | 74/0/0/0 | ORT | FORA:LAG,WER(+7.9pp) |
| 04-vermelho | tiny | NPU | c1_75s.pcm | default | 1 | 2132 | 2785 | 653 | 468/3081 | 2175/7988 | 1 | 361600 | True | 0 | 39 | 1.337 (135/101) | -4.0pp | 0.153 | 0 | 11/0 | -1/NA | 75600/73960/6236 | 41/0/1/1 | ORT | FORA:LAG |
| 04-vermelho | tiny | NPU | c1_75s.pcm | default | 1 | 2121 | 2755 | 634 | 357/3080 | 2153/7790 | 1 | 361600 | True | 0 | 84 | 1.337 (135/101) | -4.0pp | 0.153 | 0 | 11/0 | -1/NA | 75600/73960/6207 | 41/0/1/1 | ORT | FORA:LAG |
| 04-vermelho | tiny | NPU | c1_75s.pcm | default | 1 | 2116 | 2862 | 746 | 555/2944 | 2131/7781 | 1 | 361600 | True | 0 | 40 | 1.337 (135/101) | -4.0pp | 0.152 | 0 | 11/0 | -1/NA | 75500/73960/6320 | 41/0/1/1 | ORT | FORA:LAG |
| 04-vermelho | v3Turbo | CPU | F-LIVE-C2.pcm | default | 1 | 2139 | 12194 | 10055 | 202/7914 | 41856/89355 | 5 | 1336320 | True | 0 | 93340 | 0.986 (70/71) | NAO_MEDIDO | 0.030 | 0 | 11/0 | -1/NA | 156300/49080/90027 | 0/0/19/0 | ORT | FORA:D_UI,STOP |
| 04-vermelho | v3Turbo | CPU | F-LIVE-C2.pcm | default | 1 | 2133 | 11535 | 9402 | 199/7988 | 35675/89377 | 5 | 1336320 | True | 0 | 94007 | 0.986 (70/71) | NAO_MEDIDO | 0.032 | 0 | 11/0 | -1/NA | 156600/49080/89492 | 0/0/19/0 | ORT | FORA:D_UI,STOP |
| 04-vermelho | v3Turbo | CPU | F-LIVE-C3.pcm | default | 1 | 2034 | 11303 | 9269 | 204/8277 | 20728/43669 | 3 | 1248000 | True | 0 | 39824 | 1.373 (81/59) | NAO_MEDIDO | 0.053 | 0 | 8/0 | -1/NA | 102600/60000/66753 | 0/0/12/0 | ORT | FORA:D_UI,STOP |
| 04-vermelho | v3Turbo | CPU | F-LIVE-C5.pcm | default | 1 | 2043 | 11367 | 9324 | 207/8234 | 31286/100310 | 5 | 1749120 | True | 0 | 96591 | 0.192 (51/266) | NAO_MEDIDO | 0.026 | 0 | 18/0 | 1/CAUDA_OK | 220200/121005/150143 | 0/0/26/0 | ORT | FORA:D_UI,FILA_IDX,STOP |
| 04-vermelho | v3Turbo | CPU | c1_75s.pcm | default | 1 | 2134 | 11615 | 9481 | 206/8197 | 37871/62619 | 5 | 1694080 | True | 0 | 66957 | 0.921 (93/101) | NAO_MEDIDO | 0.080 | 0 | 11/0 | -1/NA | 144900/73960/93047 | 0/0/17/0 | ORT | FORA:D_UI,STOP |
| 04-vermelho | v3Turbo | CPU | c1_75s.pcm | default | 1 | 2140 | 11417 | 9277 | 204/8197 | 37743/62440 | 5 | 1694080 | True | 0 | 67112 | 0.921 (93/101) | NAO_MEDIDO | 0.077 | 0 | 11/0 | -1/NA | 144600/73960/93115 | 0/0/17/0 | ORT | FORA:D_UI,STOP |
| 04-vermelho | v3Turbo | HYBRID | F-LIVE-C2.pcm | default | 1 | 2146 | 5190 | 3044 | 551/2954 | 3485/4551 | 1 | 306560 | True | 0 | 44 | 0.944 (67/71) | NAO_MEDIDO | 0.174 | 0 | 11/0 | -1/NA | 62300/49080/11631 | 0/37/0/0 | ORT | FORA:LAG |
| 04-vermelho | v3Turbo | HYBRID | F-LIVE-C2.pcm | default | 1 | 2115 | 5141 | 3026 | 558/2924 | 3453/4570 | 1 | 306560 | True | 0 | 46 | 0.944 (67/71) | NAO_MEDIDO | 0.177 | 0 | 11/0 | -1/NA | 62300/49080/11572 | 0/37/0/0 | ORT | FORA:LAG |
| 04-vermelho | v3Turbo | HYBRID | F-LIVE-C2.pcm | default | 1 | 2137 | 5143 | 3006 | 366/2932 | 3463/4583 | 1 | 306560 | True | 0 | 30 | 0.944 (67/71) | NAO_MEDIDO | 0.175 | 0 | 11/0 | -1/NA | 62200/49080/11436 | 0/37/0/0 | ORT | FORA:LAG |
| 04-vermelho | v3Turbo | HYBRID | F-LIVE-C3.pcm | default | 1 | 2031 | 5068 | 3037 | 206/3996 | 2896/4321 | 1 | 352000 | True | 0 | 76 | 1.322 (78/59) | NAO_MEDIDO | 0.179 | 0 | 8/0 | -1/NA | 61000/60000/10347 | 0/27/0/0 | ORT | FORA:LAG |
| 04-vermelho | v3Turbo | HYBRID | F-LIVE-C5.pcm | default | 1 | 2050 | 5163 | 3113 | 580/3329 | 4512/5620 | 1 | 352000 | True | 0 | 35 | 0.192 (51/266) | NAO_MEDIDO | 0.128 | 0 | 18/0 | 1/CAUDA_OK | 122800/121005/20157 | 0/60/0/0 | ORT | FORA:LAG |
| 04-vermelho | v3Turbo | HYBRID | F-LIVE-C5.pcm | default | 1 | 2038 | 5109 | 3071 | 568/3387 | 4404/5634 | 1 | 352000 | True | 0 | 28 | 0.192 (51/266) | NAO_MEDIDO | 0.126 | 0 | 18/0 | 1/CAUDA_OK | 122800/121005/20041 | 0/59/0/0 | ORT | FORA:LAG |
| 04-vermelho | v3Turbo | HYBRID | c1_75s.pcm | default | 1 | 2139 | 5204 | 3065 | 569/3602 | 3316/6466 | 1 | 361600 | True | 0 | 89 | 0.950 (96/101) | NAO_MEDIDO | 0.162 | 0 | 11/0 | -1/NA | 77700/73960/13221 | 0/37/0/0 | ORT | FORA:LAG |
| 04-vermelho | v3Turbo | HYBRID | c1_75s.pcm | default | 1 | 2142 | 5115 | 2973 | 571/3326 | 3252/6445 | 1 | 361600 | True | 0 | 68 | 0.950 (96/101) | NAO_MEDIDO | 0.162 | 0 | 11/0 | -1/NA | 77700/73960/13101 | 0/37/0/0 | ORT | FORA:LAG |
| 04-vermelho | v3Turbo | HYBRID | c1_75s.pcm | default | 1 | 2135 | 5220 | 3085 | 231/3384 | 3344/6453 | 1 | 361600 | True | 0 | 71 | 0.950 (96/101) | NAO_MEDIDO | 0.163 | 0 | 11/0 | -1/NA | 77800/73960/13373 | 0/37/0/0 | ORT | FORA:LAG |
| 04-vermelho | v3Turbo | NPU | F-LIVE-C2.pcm | default | 1 | 2139 | 4032 | 1893 | 560/2750 | 3062/4123 | 1 | 306560 | True | 0 | 80 | 0.944 (67/71) | NAO_MEDIDO | 0.164 | 0 | 11/0 | -1/NA | 61800/49080/8381 | 37/0/0/0 | ORT | FORA:LAG |
| 04-vermelho | v3Turbo | NPU | F-LIVE-C2.pcm | default | 1 | 2117 | 3858 | 1741 | 516/2782 | 2913/4047 | 1 | 306560 | True | 0 | 35 | 0.944 (67/71) | NAO_MEDIDO | 0.160 | 0 | 11/0 | -1/NA | 61800/49080/8266 | 37/0/0/0 | ORT | FORA:LAG |
| 04-vermelho | v3Turbo | NPU | F-LIVE-C2.pcm | default | 1 | 2140 | 4065 | 1925 | 581/2749 | 3068/4082 | 1 | 306560 | True | 0 | 29 | 0.944 (67/71) | NAO_MEDIDO | 0.161 | 0 | 11/0 | -1/NA | 61700/49080/8455 | 37/0/0/0 | ORT | FORA:LAG |
| 04-vermelho | v3Turbo | NPU | F-LIVE-C3.pcm | default | 1 | 2046 | 3906 | 1860 | 492/2821 | 2408/3744 | 1 | 352000 | True | 0 | 28 | 1.424 (84/59) | NAO_MEDIDO | 0.158 | 0 | 8/0 | -1/NA | 60700/60000/7209 | 31/0/0/0 | ORT | NAO_MEDIDO:DWER |
| 04-vermelho | v3Turbo | NPU | F-LIVE-C3.pcm | default | 1 | 2036 | 3734 | 1698 | 504/2808 | 2372/3748 | 1 | 352000 | True | 0 | 38 | 1.424 (84/59) | NAO_MEDIDO | 0.171 | 0 | 8/0 | -1/NA | 60800/60000/7091 | 31/0/0/0 | ORT | NAO_MEDIDO:DWER |
| 04-vermelho | v3Turbo | NPU | F-LIVE-C5.pcm | default | 1 | 2037 | 3744 | 1707 | 474/2888 | 4387/5232 | 1 | 352000 | True | 0 | 73 | 0.233 (62/266) | +3.8pp | 0.114 | 0 | 18/0 | 1/CAUDA_OK | 122400/121005/13901 | 66/0/0/0 | ORT | FORA:LAG,WER(+3.8pp) |
| 04-vermelho | v3Turbo | NPU | F-LIVE-C5.pcm | default | 1 | 2021 | 3894 | 1873 | 481/2923 | 4388/5211 | 1 | 352000 | True | 0 | 36 | 0.233 (62/266) | +3.8pp | 0.107 | 0 | 18/0 | 1/CAUDA_OK | 122400/121005/13984 | 65/0/0/0 | ORT | FORA:LAG,WER(+3.8pp) |
| 04-vermelho | v3Turbo | NPU | c1_75s.pcm | default | 1 | 2127 | 3942 | 1815 | 523/2909 | 2855/6264 | 1 | 361600 | True | 0 | 33 | 1.040 (105/101) | -13.9pp | 0.205 | 0 | 11/0 | -1/NA | 77300/73960/9334 | 41/0/0/0 | ORT | FORA:LAG |
| 04-vermelho | v3Turbo | NPU | c1_75s.pcm | default | 1 | 2146 | 3891 | 1745 | 499/2839 | 2837/6230 | 1 | 361600 | True | 0 | 55 | 1.040 (105/101) | -13.9pp | 0.192 | 0 | 11/0 | -1/NA | 77300/73960/9131 | 41/0/0/0 | ORT | FORA:LAG |
| 04-vermelho | v3Turbo | NPU | c1_75s.pcm | default | 1 | 2142 | 3872 | 1730 | 496/2848 | 2580/6204 | 1 | 361600 | True | 0 | 34 | 1.040 (105/101) | -13.9pp | 0.195 | 0 | 11/0 | -1/NA | 77000/73960/9174 | 41/0/0/0 | ORT | FORA:LAG |

## Tabela 2 — conformidade parcial §6.4.1 (ORT × hardware × modelo, insumo da T10)

| modelo | hw | fixture | metrica | classe | detalhe |
|---|---|---|---|---|---|
| base | CPU | F-LIVE-C5.pcm | D_UI | FORA | celula b3-b0-base-cpu-c5-r1 |
| base | CPU | F-LIVE-C5.pcm | LAG | FORA | celula b3-b0-base-cpu-c5-r1 |
| base | CPU | F-LIVE-C5.pcm | D_UI | FORA | celula b3-b0-base-cpu-c5-r2 |
| base | CPU | F-LIVE-C5.pcm | LAG | FORA | celula b3-b0-base-cpu-c5-r2 |
| base | CPU | c1_75s.pcm | D_UI | FORA | celula b3-b0-base-cpu-c1-r1 |
| base | CPU | c1_75s.pcm | LAG | FORA | celula b3-b0-base-cpu-c1-r1 |
| base | CPU | c1_75s.pcm | D_UI | FORA | celula b3-b0-base-cpu-c1-r2 |
| base | CPU | c1_75s.pcm | LAG | FORA | celula b3-b0-base-cpu-c1-r2 |
| base | NPU | F-LIVE-C5.pcm | D_UI | FORA | celula b3-b0-base-npu-c5-r1 |
| base | NPU | F-LIVE-C5.pcm | LAG | FORA | celula b3-b0-base-npu-c5-r1 |
| base | NPU | F-LIVE-C5.pcm | D_UI | FORA | celula b3-b0-base-npu-c5-r2 |
| base | NPU | F-LIVE-C5.pcm | LAG | FORA | celula b3-b0-base-npu-c5-r2 |
| base | NPU | c1_75s.pcm | D_UI | FORA | celula b3-b0-base-npu-c1-r1 |
| base | NPU | c1_75s.pcm | LAG | FORA | celula b3-b0-base-npu-c1-r1 |
| base | NPU | c1_75s.pcm | D_UI | FORA | celula b3-b0-base-npu-c1-r2 |
| base | NPU | c1_75s.pcm | LAG | FORA | celula b3-b0-base-npu-c1-r2 |
| small | CPU | F-LIVE-C5.pcm | D_UI | FORA | celula b3-b0-small-cpu-c5-r1 |
| small | CPU | c1_75s.pcm | D_UI | FORA | celula b3-b0-small-cpu-c1-r1 |
| small | NPU | F-LIVE-C5.pcm | D_UI | FORA | celula b3-b0-small-npu-c5-r1 |
| small | NPU | F-LIVE-C5.pcm | LAG | FORA | celula b3-b0-small-npu-c5-r1 |
| small | NPU | F-LIVE-C5.pcm | D_UI | FORA | celula b3-b0-small-npu-c5-r2 |
| small | NPU | F-LIVE-C5.pcm | LAG | FORA | celula b3-b0-small-npu-c5-r2 |
| small | NPU | c1_75s.pcm | D_UI | FORA | celula b3-b0-small-npu-c1-r1 |
| small | NPU | c1_75s.pcm | LAG | FORA | celula b3-b0-small-npu-c1-r1 |
| small | NPU | c1_75s.pcm | D_UI | FORA | celula b3-b0-small-npu-c1-r2 |
| small | NPU | c1_75s.pcm | LAG | FORA | celula b3-b0-small-npu-c1-r2 |
| tiny | CPU | F-LIVE-C5.pcm | D_UI | FORA | celula b3-b0-tiny-cpu-c5-r1 |
| tiny | CPU | F-LIVE-C5.pcm | LAG | FORA | celula b3-b0-tiny-cpu-c5-r1 |
| tiny | CPU | F-LIVE-C5.pcm | CAUDA | FORA | celula b3-b0-tiny-cpu-c5-r1 |
| tiny | CPU | F-LIVE-C5.pcm | D_UI | FORA | celula b3-b0-tiny-cpu-c5-r2 |
| tiny | CPU | F-LIVE-C5.pcm | LAG | FORA | celula b3-b0-tiny-cpu-c5-r2 |
| tiny | CPU | F-LIVE-C5.pcm | CAUDA | FORA | celula b3-b0-tiny-cpu-c5-r2 |
| tiny | CPU | c1_75s.pcm | LAG | FORA | celula b3-b0-tiny-cpu-c1-r1 |
| tiny | CPU | c1_75s.pcm | CHURN | FORA | celula b3-b0-tiny-cpu-c1-r1 |
| tiny | CPU | c1_75s.pcm | LAG | FORA | celula b3-b0-tiny-cpu-c1-r2 |
| tiny | CPU | c1_75s.pcm | CHURN | FORA | celula b3-b0-tiny-cpu-c1-r2 |
| tiny | NPU | F-LIVE-C5.pcm | D_UI | FORA | celula b3-b0-tiny-npu-c5-r1 |
| tiny | NPU | F-LIVE-C5.pcm | LAG | FORA | celula b3-b0-tiny-npu-c5-r1 |
| tiny | NPU | F-LIVE-C5.pcm | D_UI | FORA | celula b3-b0-tiny-npu-c5-r2 |
| tiny | NPU | F-LIVE-C5.pcm | LAG | FORA | celula b3-b0-tiny-npu-c5-r2 |
| tiny | NPU | c1_75s.pcm | D_UI | FORA | celula b3-b0-tiny-npu-c1-r1 |
| tiny | NPU | c1_75s.pcm | LAG | FORA | celula b3-b0-tiny-npu-c1-r1 |
| tiny | NPU | c1_75s.pcm | D_UI | FORA | celula b3-b0-tiny-npu-c1-r2 |
| tiny | NPU | c1_75s.pcm | LAG | FORA | celula b3-b0-tiny-npu-c1-r2 |
| v3Turbo | NPU | F-LIVE-C5.pcm | D_UI | FORA | celula b3-b0-turbo-npu-c5-r1 |
| v3Turbo | NPU | F-LIVE-C5.pcm | LAG | FORA | celula b3-b0-turbo-npu-c5-r1 |
| v3Turbo | NPU | F-LIVE-C5.pcm | D_UI | FORA | celula b3-b0-turbo-npu-c5-r2 |
| v3Turbo | NPU | F-LIVE-C5.pcm | LAG | FORA | celula b3-b0-turbo-npu-c5-r2 |
| v3Turbo | NPU | c1_75s.pcm | D_UI | FORA | celula b3-b0-turbo-npu-c1-r1 |
| v3Turbo | NPU | c1_75s.pcm | LAG | FORA | celula b3-b0-turbo-npu-c1-r1 |
| v3Turbo | NPU | c1_75s.pcm | D_UI | FORA | celula b3-b0-turbo-npu-c1-r2 |
| v3Turbo | NPU | c1_75s.pcm | LAG | FORA | celula b3-b0-turbo-npu-c1-r2 |
| base | CPU | F-LIVE-C2.pcm | LAG | FORA | celula b4-base-cpu-c2-r1 |
| base | CPU | F-LIVE-C2.pcm | D_UI | FORA | celula b4-base-cpu-c2-r2 |
| base | CPU | F-LIVE-C2.pcm | LAG | FORA | celula b4-base-cpu-c2-r2 |
| base | CPU | F-LIVE-C2.pcm | LAG | FORA | celula b4-base-cpu-c2-r3 |
| base | CPU | F-LIVE-C3.pcm | LAG | FORA | celula b4-base-cpu-c3-r1 |
| base | CPU | F-LIVE-C3.pcm | CHURN | FORA | celula b4-base-cpu-c3-r1 |
| base | CPU | F-LIVE-C3.pcm | LAG | FORA | celula b4-base-cpu-c3-r2 |
| base | CPU | F-LIVE-C3.pcm | CHURN | FORA | celula b4-base-cpu-c3-r2 |
| base | CPU | F-LIVE-C5.pcm | LAG | FORA | celula b4-base-cpu-c5-r1 |
| base | CPU | F-LIVE-C5.pcm | WER(+14.3pp) | FORA | celula b4-base-cpu-c5-r1 |
| base | CPU | F-LIVE-C5.pcm | LAG | FORA | celula b4-base-cpu-c5-r2 |
| base | CPU | F-LIVE-C5.pcm | WER(+14.3pp) | FORA | celula b4-base-cpu-c5-r2 |
| base | CPU | c1_75s.pcm | LAG | FORA | celula b4-base-cpu-c1-r1 |
| base | CPU | c1_75s.pcm | WER(+28.7pp) | FORA | celula b4-base-cpu-c1-r1 |
| base | CPU | c1_75s.pcm | CHURN | FORA | celula b4-base-cpu-c1-r1 |
| base | CPU | c1_75s.pcm | LAG | FORA | celula b4-base-cpu-c1-r2 |
| base | CPU | c1_75s.pcm | WER(+28.7pp) | FORA | celula b4-base-cpu-c1-r2 |
| base | CPU | c1_75s.pcm | CHURN | FORA | celula b4-base-cpu-c1-r2 |
| base | CPU | c1_75s.pcm | LAG | FORA | celula b4-base-cpu-c1-r3 |
| base | CPU | c1_75s.pcm | WER(+28.7pp) | FORA | celula b4-base-cpu-c1-r3 |
| base | CPU | c1_75s.pcm | STOP | FORA | celula b4-base-cpu-c1-r3 |
| base | NPU | F-LIVE-C2.pcm | faltam:DWER | NAO_MEDIDO | celula b4-base-npu-c2-r1 |
| base | NPU | F-LIVE-C2.pcm | faltam:DWER | NAO_MEDIDO | celula b4-base-npu-c2-r2 |
| base | NPU | F-LIVE-C2.pcm | faltam:DWER | NAO_MEDIDO | celula b4-base-npu-c2-r3 |
| base | NPU | F-LIVE-C3.pcm | faltam:DWER | NAO_MEDIDO | celula b4-base-npu-c3-r1 |
| base | NPU | F-LIVE-C3.pcm | faltam:DWER | NAO_MEDIDO | celula b4-base-npu-c3-r2 |
| base | NPU | F-LIVE-C5.pcm | LAG | FORA | celula b4-base-npu-c5-r1 |
| base | NPU | F-LIVE-C5.pcm | WER(+8.3pp) | FORA | celula b4-base-npu-c5-r1 |
| base | NPU | F-LIVE-C5.pcm | LAG | FORA | celula b4-base-npu-c5-r2 |
| base | NPU | F-LIVE-C5.pcm | WER(+8.3pp) | FORA | celula b4-base-npu-c5-r2 |
| base | NPU | c1_75s.pcm | LAG | FORA | celula b4-base-npu-c1-r1 |
| base | NPU | c1_75s.pcm | WER(+5.0pp) | FORA | celula b4-base-npu-c1-r1 |
| base | NPU | c1_75s.pcm | LAG | FORA | celula b4-base-npu-c1-r2 |
| base | NPU | c1_75s.pcm | WER(+5.0pp) | FORA | celula b4-base-npu-c1-r2 |
| base | NPU | c1_75s.pcm | LAG | FORA | celula b4-base-npu-c1-r3 |
| base | NPU | c1_75s.pcm | WER(+5.0pp) | FORA | celula b4-base-npu-c1-r3 |
| small | CPU | F-LIVE-C2.pcm | faltam:DWER | NAO_MEDIDO | celula b4-small-cpu-c2-r1 |
| small | CPU | F-LIVE-C2.pcm | faltam:DWER | NAO_MEDIDO | celula b4-small-cpu-c2-r2 |
| small | CPU | F-LIVE-C3.pcm | faltam:DWER | NAO_MEDIDO | celula b4-small-cpu-c3-r1 |
| small | CPU | F-LIVE-C5.pcm | WER(+9.0pp) | FORA | celula b4-small-cpu-c5-r1 |
| small | CPU | F-LIVE-C5.pcm | STOP | FORA | celula b4-small-cpu-c5-r1 |
| small | NPU | F-LIVE-C2.pcm | LAG | FORA | celula b4-small-npu-c2-r1 |
| small | NPU | F-LIVE-C2.pcm | LAG | FORA | celula b4-small-npu-c2-r2 |
| small | NPU | F-LIVE-C2.pcm | LAG | FORA | celula b4-small-npu-c2-r3 |
| small | NPU | F-LIVE-C3.pcm | LAG | FORA | celula b4-small-npu-c3-r1 |
| small | NPU | F-LIVE-C3.pcm | CHURN | FORA | celula b4-small-npu-c3-r1 |
| small | NPU | F-LIVE-C3.pcm | LAG | FORA | celula b4-small-npu-c3-r2 |
| small | NPU | F-LIVE-C3.pcm | CHURN | FORA | celula b4-small-npu-c3-r2 |
| small | NPU | F-LIVE-C5.pcm | LAG | FORA | celula b4-small-npu-c5-r1 |
| small | NPU | F-LIVE-C5.pcm | WER(+6.0pp) | FORA | celula b4-small-npu-c5-r1 |
| small | NPU | F-LIVE-C5.pcm | LAG | FORA | celula b4-small-npu-c5-r2 |
| small | NPU | F-LIVE-C5.pcm | WER(+6.0pp) | FORA | celula b4-small-npu-c5-r2 |
| small | NPU | c1_75s.pcm | LAG | FORA | celula b4-small-npu-c1-r1 |
| small | NPU | c1_75s.pcm | LAG | FORA | celula b4-small-npu-c1-r2 |
| small | NPU | c1_75s.pcm | LAG | FORA | celula b4-small-npu-c1-r3 |
| tiny | CPU | F-LIVE-C2.pcm | faltam:DWER | NAO_MEDIDO | celula b4-tiny-cpu-c2-r1 |
| tiny | CPU | F-LIVE-C2.pcm | CHURN | FORA | celula b4-tiny-cpu-c2-r2 |
| tiny | CPU | F-LIVE-C2.pcm | faltam:DWER | NAO_MEDIDO | celula b4-tiny-cpu-c2-r3 |
| tiny | CPU | F-LIVE-C3.pcm | faltam:DWER | NAO_MEDIDO | celula b4-tiny-cpu-c3-r1 |
| tiny | CPU | F-LIVE-C3.pcm | faltam:DWER | NAO_MEDIDO | celula b4-tiny-cpu-c3-r2 |
| tiny | CPU | F-LIVE-C5.pcm | LAG | FORA | celula b4-tiny-cpu-c5-r1 |
| tiny | CPU | F-LIVE-C5.pcm | D_UI | FORA | celula b4-tiny-cpu-c5-r2 |
| tiny | CPU | F-LIVE-C5.pcm | LAG | FORA | celula b4-tiny-cpu-c5-r2 |
| tiny | CPU | c1_75s.pcm | LAG | FORA | celula b4-tiny-cpu-c1-r1 |
| tiny | CPU | c1_75s.pcm | WER(+10.9pp) | FORA | celula b4-tiny-cpu-c1-r1 |
| tiny | CPU | c1_75s.pcm | LAG | FORA | celula b4-tiny-cpu-c1-r2 |
| tiny | CPU | c1_75s.pcm | WER(+10.9pp) | FORA | celula b4-tiny-cpu-c1-r2 |
| tiny | CPU | c1_75s.pcm | LAG | FORA | celula b4-tiny-cpu-c1-r3 |
| tiny | CPU | c1_75s.pcm | WER(+10.9pp) | FORA | celula b4-tiny-cpu-c1-r3 |
| tiny | NPU | F-LIVE-C2.pcm | faltam:DWER | NAO_MEDIDO | celula b4-tiny-npu-c2-r1 |
| tiny | NPU | F-LIVE-C2.pcm | faltam:DWER | NAO_MEDIDO | celula b4-tiny-npu-c2-r2 |
| tiny | NPU | F-LIVE-C2.pcm | faltam:DWER | NAO_MEDIDO | celula b4-tiny-npu-c2-r3 |
| tiny | NPU | F-LIVE-C3.pcm | CHURN | FORA | celula b4-tiny-npu-c3-r1 |
| tiny | NPU | F-LIVE-C3.pcm | CHURN | FORA | celula b4-tiny-npu-c3-r2 |
| tiny | NPU | F-LIVE-C5.pcm | LAG | FORA | celula b4-tiny-npu-c5-r1 |
| tiny | NPU | F-LIVE-C5.pcm | WER(+7.9pp) | FORA | celula b4-tiny-npu-c5-r1 |
| tiny | NPU | F-LIVE-C5.pcm | LAG | FORA | celula b4-tiny-npu-c5-r2 |
| tiny | NPU | F-LIVE-C5.pcm | WER(+7.9pp) | FORA | celula b4-tiny-npu-c5-r2 |
| tiny | NPU | c1_75s.pcm | LAG | FORA | celula b4-tiny-npu-c1-r1 |
| tiny | NPU | c1_75s.pcm | LAG | FORA | celula b4-tiny-npu-c1-r2 |
| tiny | NPU | c1_75s.pcm | LAG | FORA | celula b4-tiny-npu-c1-r3 |
| v3Turbo | CPU | F-LIVE-C2.pcm | D_UI | FORA | celula b4-turbo-cpu-c2-r1 |
| v3Turbo | CPU | F-LIVE-C2.pcm | STOP | FORA | celula b4-turbo-cpu-c2-r1 |
| v3Turbo | CPU | F-LIVE-C2.pcm | D_UI | FORA | celula b4-turbo-cpu-c2-r2 |
| v3Turbo | CPU | F-LIVE-C2.pcm | STOP | FORA | celula b4-turbo-cpu-c2-r2 |
| v3Turbo | CPU | F-LIVE-C3.pcm | D_UI | FORA | celula b4-turbo-cpu-c3-r1 |
| v3Turbo | CPU | F-LIVE-C3.pcm | STOP | FORA | celula b4-turbo-cpu-c3-r1 |
| v3Turbo | CPU | F-LIVE-C5.pcm | D_UI | FORA | celula b4-turbo-cpu-c5-r1 |
| v3Turbo | CPU | F-LIVE-C5.pcm | FILA_IDX | FORA | celula b4-turbo-cpu-c5-r1 |
| v3Turbo | CPU | F-LIVE-C5.pcm | STOP | FORA | celula b4-turbo-cpu-c5-r1 |
| v3Turbo | CPU | c1_75s.pcm | D_UI | FORA | celula b4-turbo-cpu-c1-r1 |
| v3Turbo | CPU | c1_75s.pcm | STOP | FORA | celula b4-turbo-cpu-c1-r1 |
| v3Turbo | CPU | c1_75s.pcm | D_UI | FORA | celula b4-turbo-cpu-c1-r2 |
| v3Turbo | CPU | c1_75s.pcm | STOP | FORA | celula b4-turbo-cpu-c1-r2 |
| v3Turbo | HYBRID | F-LIVE-C2.pcm | LAG | FORA | celula b4-turbo-hybrid-c2-r1 |
| v3Turbo | HYBRID | F-LIVE-C2.pcm | LAG | FORA | celula b4-turbo-hybrid-c2-r2 |
| v3Turbo | HYBRID | F-LIVE-C2.pcm | LAG | FORA | celula b4-turbo-hybrid-c2-r3 |
| v3Turbo | HYBRID | F-LIVE-C3.pcm | LAG | FORA | celula b4-turbo-hybrid-c3-r1 |
| v3Turbo | HYBRID | F-LIVE-C5.pcm | LAG | FORA | celula b4-turbo-hybrid-c5-r1 |
| v3Turbo | HYBRID | F-LIVE-C5.pcm | LAG | FORA | celula b4-turbo-hybrid-c5-r2 |
| v3Turbo | HYBRID | c1_75s.pcm | LAG | FORA | celula b4-turbo-hybrid-c1-r1 |
| v3Turbo | HYBRID | c1_75s.pcm | LAG | FORA | celula b4-turbo-hybrid-c1-r2 |
| v3Turbo | HYBRID | c1_75s.pcm | LAG | FORA | celula b4-turbo-hybrid-c1-r3 |
| v3Turbo | NPU | F-LIVE-C2.pcm | LAG | FORA | celula b4-turbo-npu-c2-r1 |
| v3Turbo | NPU | F-LIVE-C2.pcm | LAG | FORA | celula b4-turbo-npu-c2-r2 |
| v3Turbo | NPU | F-LIVE-C2.pcm | LAG | FORA | celula b4-turbo-npu-c2-r3 |
| v3Turbo | NPU | F-LIVE-C3.pcm | faltam:DWER | NAO_MEDIDO | celula b4-turbo-npu-c3-r1 |
| v3Turbo | NPU | F-LIVE-C3.pcm | faltam:DWER | NAO_MEDIDO | celula b4-turbo-npu-c3-r2 |
| v3Turbo | NPU | F-LIVE-C5.pcm | LAG | FORA | celula b4-turbo-npu-c5-r1 |
| v3Turbo | NPU | F-LIVE-C5.pcm | WER(+3.8pp) | FORA | celula b4-turbo-npu-c5-r1 |
| v3Turbo | NPU | F-LIVE-C5.pcm | LAG | FORA | celula b4-turbo-npu-c5-r2 |
| v3Turbo | NPU | F-LIVE-C5.pcm | WER(+3.8pp) | FORA | celula b4-turbo-npu-c5-r2 |
| v3Turbo | NPU | c1_75s.pcm | LAG | FORA | celula b4-turbo-npu-c1-r1 |
| v3Turbo | NPU | c1_75s.pcm | LAG | FORA | celula b4-turbo-npu-c1-r2 |
| v3Turbo | NPU | c1_75s.pcm | LAG | FORA | celula b4-turbo-npu-c1-r3 |

## Tabela 3 — ORT (T09) × Whisper.cpp (T04), mesma fixture+perfil, informativa

| modelo | fixture | hw ORT | Δ_ui ORT p50 | Δ_ui CPP p50 | lag ORT p95 | lag CPP p95 | stop ORT | stop CPP | WER ORT | WER CPP |
|---|---|---|---|---|---|---|---|---|---|---|
| base | c1_75s.pcm | CPU+NPU FP16 | 209 | 22519 | 13494 | 6150 | 60 | 71186 | 1.267 | 1.311 |
| base | c1_75s.pcm | CPU+NPU FP16 | 209 | 23363 | 13494 | 6229 | 60 | 75362 | 1.267 | 1.311 |
| base | F-LIVE-C5.pcm | CPU+NPU FP16 | 214 | 9656 | 6362 | 4389 | 52 | 14074 | 0.261 | 0.139 |
| base | c1_75s.pcm | CPU+NPU FP16 | 209 | 11570 | 13494 | 3615 | 60 | 17589 | 1.267 | 1.300 |
| base | c1_75s.pcm | CPU+NPU FP16 | 209 | 11630 | 13494 | 3396 | 60 | 17577 | 1.267 | 1.300 |
| base | F-LIVE-C5.pcm | CPU+NPU FP16 | 214 | 13548 | 6362 | 4418 | 52 | 5534 | 0.261 | 0.150 |
| base | F-LIVE-C5.pcm | CPU+NPU FP16 | 214 | 13638 | 6362 | 4414 | 52 | 6026 | 0.261 | 0.147 |
| small | c1_75s.pcm | CPU+NPU W8A16 | 211 | 57878 | 10323 | 47 | 1076 | 281848 | 0.990 | 1.122 |
| small | F-LIVE-C5.pcm | CPU+NPU W8A16 | 210 | 32451 | 9036 | 41 | 672 | 190943 | 0.199 | 0.071 |
| small | c1_75s.pcm | CPU+NPU W8A16 | 211 | 25116 | 10323 | 59 | 1076 | 80303 | 0.990 | 1.122 |
| small | c1_75s.pcm | CPU+NPU W8A16 | 211 | 25257 | 10323 | 66 | 1076 | 79608 | 0.990 | 1.211 |
| small | F-LIVE-C5.pcm | CPU+NPU W8A16 | 210 | 14787 | 9036 | 62 | 672 | 21224 | 0.199 | 0.068 |
| small | F-LIVE-C5.pcm | CPU+NPU W8A16 | 210 | 14735 | 9036 | 58 | 672 | 31689 | 0.199 | 0.071 |
| tiny | c1_75s.pcm | CPU+NPU FP16 | 211 | 12840 | 9274 | 46 | 48 | 6525 | 1.287 | 1.389 |
| tiny | c1_75s.pcm | CPU+NPU FP16 | 211 | 12944 | 9274 | 38 | 48 | 7040 | 1.287 | 1.389 |
| tiny | F-LIVE-C5.pcm | CPU+NPU FP16 | 217 | 14003 | 5365 | 55 | 40 | 4566 | 0.455 | 0.237 |
| tiny | F-LIVE-C5.pcm | CPU+NPU FP16 | 217 | 13744 | 5365 | 41 | 40 | 4028 | 0.455 | 0.237 |
| tiny | c1_75s.pcm | CPU+NPU FP16 | 211 | 11828 | 9274 | 59 | 48 | 1961 | 1.287 | 1.500 |
| tiny | c1_75s.pcm | CPU+NPU FP16 | 211 | 12462 | 9274 | 51 | 48 | 1940 | 1.287 | 1.389 |
| tiny | F-LIVE-C5.pcm | CPU+NPU FP16 | 217 | 13288 | 5365 | 1188 | 40 | 4036 | 0.455 | 0.244 |
| tiny | F-LIVE-C5.pcm | CPU+NPU FP16 | 217 | 13456 | 5365 | 51 | 40 | 1379 | 0.455 | 0.226 |
| base | F-LIVE-C5.pcm | CPU+NPU FP16 | 214 | 4120 | 6362 | 2377 | 52 | 24667 | 0.261 | 0.256 |
| base | F-LIVE-C5.pcm | CPU+NPU FP16 | 214 | 4213 | 6362 | 3485 | 52 | 25131 | 0.261 | 0.263 |
| tiny | F-LIVE-C5.pcm | CPU+NPU FP16 | 217 | 2683 | 5365 | 7329 | 40 | 7080 | 0.455 | 0.331 |
| tiny | F-LIVE-C5.pcm | CPU+NPU FP16 | 217 | 2816 | 5365 | 6988 | 40 | 9040 | 0.455 | 0.338 |
| tiny | F-LIVE-C5.pcm | CPU+NPU FP16 | 217 | 3007 | 5365 | 6968 | 40 | NAO_MEDIDO | 0.455 | 0.312 |
| base | c1_75s.pcm | CPU+NPU FP16 | 209 | 12610 | 13494 | 3567 | 60 | 86344 | 1.267 | 1.344 |
| base | c1_75s.pcm | CPU+NPU FP16 | 209 | 11594 | 13494 | 3660 | 60 | 85489 | 1.267 | 1.344 |
| base | F-LIVE-C2.pcm | CPU+NPU FP16 | 236 | 14594 | 3840 | 35 | 54 | 77201 | 1.085 | 1.222 |
| base | F-LIVE-C2.pcm | CPU+NPU FP16 | 236 | 14932 | 3840 | 36 | 54 | 80012 | 1.085 | 1.222 |
| base | c1_75s.pcm | CPU+NPU FP16 | 209 | 6733 | 13494 | 2087 | 60 | 26690 | 1.267 | 1.344 |
| base | c1_75s.pcm | CPU+NPU FP16 | 209 | 6588 | 13494 | 5073 | 60 | 28201 | 1.267 | 1.333 |
| base | F-LIVE-C2.pcm | CPU+NPU FP16 | 236 | 6197 | 3840 | 62 | 54 | 16091 | 1.085 | 1.204 |
| base | F-LIVE-C2.pcm | CPU+NPU FP16 | 236 | 6220 | 3840 | 441 | 54 | 7534 | 1.085 | 1.222 |
| base | F-LIVE-C3.pcm | CPU+NPU FP16 | 214 | 3870 | 8878 | 6884 | 62 | 9061 | 1.831 | 2.436 |
| base | F-LIVE-C5.pcm | CPU+NPU FP16 | 214 | 5146 | 6362 | 2386 | 52 | 25574 | 0.261 | 0.229 |
| base | F-LIVE-C5.pcm | CPU+NPU FP16 | 214 | 4228 | 6362 | 4269 | 52 | 26356 | 0.261 | 0.226 |
| small | c1_75s.pcm | CPU+NPU W8A16 | 211 | 27007 | 10323 | 10519 | 1076 | 332755 | 0.990 | 1.167 |
| small | F-LIVE-C2.pcm | CPU+NPU W8A16 | 215 | 47644 | 14955 | 24934 | 45 | 410849 | 1.183 | 1.204 |
| small | F-LIVE-C5.pcm | CPU+NPU W8A16 | 210 | 28790 | 9036 | 5360 | 672 | 473429 | 0.199 | 0.105 |
| small | c1_75s.pcm | CPU+NPU W8A16 | 211 | 16676 | 10323 | 60 | 1076 | 105563 | 0.990 | 1.167 |
| small | c1_75s.pcm | CPU+NPU W8A16 | 211 | 13248 | 10323 | 4008 | 1076 | 85861 | 0.990 | 1.144 |
| small | F-LIVE-C2.pcm | CPU+NPU W8A16 | 215 | 18742 | 14955 | 10429 | 45 | 135082 | 1.183 | 1.204 |
| small | F-LIVE-C2.pcm | CPU+NPU W8A16 | 215 | 17870 | 14955 | 10432 | 45 | 133585 | 1.183 | 1.241 |
| small | F-LIVE-C5.pcm | CPU+NPU W8A16 | 210 | 11934 | 9036 | 2004 | 672 | 148571 | 0.199 | 0.150 |
| small | F-LIVE-C5.pcm | CPU+NPU W8A16 | 210 | 11880 | 9036 | 1985 | 672 | 137898 | 0.199 | 0.113 |
| tiny | c1_75s.pcm | CPU+NPU FP16 | 211 | 5078 | 9274 | 5427 | 48 | 10551 | 1.287 | 1.278 |
| tiny | c1_75s.pcm | CPU+NPU FP16 | 211 | 5056 | 9274 | 5016 | 48 | 10048 | 1.287 | 1.278 |
| tiny | F-LIVE-C2.pcm | CPU+NPU FP16 | 278 | 7109 | 3613 | 3855 | 35 | 20086 | 1.268 | 1.407 |
| tiny | F-LIVE-C2.pcm | CPU+NPU FP16 | 278 | 7088 | 3613 | 3915 | 35 | 19071 | 1.268 | 1.407 |
| tiny | F-LIVE-C3.pcm | CPU+NPU FP16 | 278 | 8064 | 3668 | 8685 | 30 | 18562 | 2.119 | 3.051 |
| tiny | c1_75s.pcm | CPU+NPU FP16 | 211 | 3332 | 9274 | 4323 | 48 | 2976 | 1.287 | 1.278 |
| tiny | c1_75s.pcm | CPU+NPU FP16 | 211 | 2882 | 9274 | 6335 | 48 | 3045 | 1.287 | 1.289 |
| tiny | F-LIVE-C2.pcm | CPU+NPU FP16 | 278 | 2232 | 3613 | 5116 | 35 | 9044 | 1.268 | 1.537 |
| tiny | F-LIVE-C2.pcm | CPU+NPU FP16 | 278 | 3425 | 3613 | 3888 | 35 | 2172 | 1.268 | 1.556 |
| tiny | F-LIVE-C3.pcm | CPU+NPU FP16 | 278 | 4020 | 3668 | 6623 | 30 | 17127 | 2.119 | 3.077 |
| tiny | F-LIVE-C5.pcm | CPU+NPU FP16 | 217 | 2718 | 5365 | 5726 | 40 | 2630 | 0.455 | 0.312 |
| tiny | F-LIVE-C5.pcm | CPU+NPU FP16 | 217 | 2704 | 5365 | 7270 | 40 | 2332 | 0.455 | 0.308 |
| base | c1_75s.pcm | CPU+NPU FP16 | 209 | 15499 | 13494 | 37 | 60 | 132665 | 1.267 | 1.378 |
| base | c1_75s.pcm | CPU+NPU FP16 | 209 | 14865 | 13494 | 3656 | 60 | 89303 | 1.267 | 1.344 |
| base | c1_75s.pcm | CPU+NPU FP16 | 209 | 14332 | 13494 | 2923 | 60 | 109103 | 1.267 | 1.244 |
| base | F-LIVE-C5.pcm | CPU+NPU FP16 | 214 | 10602 | 6362 | 7262 | 52 | 150264 | 0.261 | 0.207 |
| base | F-LIVE-C5.pcm | CPU+NPU FP16 | 214 | 8847 | 6362 | 7316 | 52 | 163584 | 0.261 | 0.229 |
| base | F-LIVE-C5.pcm | CPU+NPU FP16 | 214 | 8907 | 6362 | 7711 | 52 | 171488 | 0.261 | 0.229 |
| base | c1_75s.pcm | CPU+NPU FP16 | 209 | 7188 | 13494 | 59 | 60 | 34218 | 1.267 | 1.389 |
| base | c1_75s.pcm | CPU+NPU FP16 | 209 | 5782 | 13494 | 5228 | 60 | 28219 | 1.267 | 1.344 |
| base | c1_75s.pcm | CPU+NPU FP16 | 209 | 5634 | 13494 | 3994 | 60 | 16099 | 1.267 | 1.244 |
| base | F-LIVE-C5.pcm | CPU+NPU FP16 | 214 | 5842 | 6362 | 3308 | 52 | 5548 | 0.261 | 0.173 |
| base | F-LIVE-C5.pcm | CPU+NPU FP16 | 214 | 4099 | 6362 | 7378 | 52 | 26211 | 0.261 | 0.222 |
| base | F-LIVE-C5.pcm | CPU+NPU FP16 | 214 | 4242 | 6362 | 5387 | 52 | 20483 | 0.261 | 0.226 |
| small | c1_75s.pcm | CPU+NPU W8A16 | 211 | 14330 | 10323 | 2918 | 1076 | 155740 | 0.990 | 1.222 |
| small | c1_75s.pcm | CPU+NPU W8A16 | 211 | 13405 | 10323 | 4036 | 1076 | 94566 | 0.990 | 1.144 |
| small | c1_75s.pcm | CPU+NPU W8A16 | 211 | 13688 | 10323 | 3875 | 1076 | 131699 | 0.990 | 1.100 |
| small | F-LIVE-C5.pcm | CPU+NPU W8A16 | 210 | 11709 | 9036 | 2168 | 672 | 139500 | 0.199 | 0.128 |
| small | F-LIVE-C5.pcm | CPU+NPU W8A16 | 210 | 11854 | 9036 | 2000 | 672 | 137908 | 0.199 | 0.120 |
| small | F-LIVE-C5.pcm | CPU+NPU W8A16 | 210 | 11882 | 9036 | 1997 | 672 | 137819 | 0.199 | 0.120 |

## Tabela 4 — paridade do ao vivo ORT (§6.4.4e)

> Controle positivo do instrumento + medicao + veredito por item.

| item | instrumento (controle +) | medicao ORT | veredito |
|---|---|---|---|
| 5.1 `LiveSegmentTime` → committer | `live_commit` com `segments[]` presente/omitido (mesmo produto) | janelas KIND_SEG=1179, KIND_EST=0 | PARIDADE_OK |

> Itens 5.2–5.5 calculados no relatorio §5 a partir dos JSONs (parciais,
> previewCancelled, telemetria campo a campo vs T04).

