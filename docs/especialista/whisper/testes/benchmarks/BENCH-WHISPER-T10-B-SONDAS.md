# BENCH-WHISPER-T10-B-SONDAS (gerado por `scripts/t10b_analisar.py`)

Sondas focais B1 para B3 no PJA110. Classes por oraculo: OK, OK-HASTE, STALE, MISTURA, TRUNCADO, CLIPBOARD diferente de TELA, RESUMO_ERRADO, NAO_MEDIDO. Marcadores BRAVO-TRES (F-PAR-A) e DELTA-CINCO (F-PAR-B) em bruto, normalizado e haste (bravo sem delta e vice-versa).

| run_id | rotulo | modelo | hw_ped | hw_ef | fixture | raw | norm | haste | tela | clip | recibo |
|---|---|---|---|---|---|---|---|---|---|---|---|
| b0-restaura-turbo | S01-A | v3Turbo | CPU | CPU | F-PAR-A | 0 | 0 | 1 | OK-HASTE | OK | ort-route-19998411557266/1 |
| b0-restaura-turbo | S01-B | v3Turbo | CPU | CPU | F-PAR-B | 0 | 0 | 1 | OK-HASTE | OK | ort-route-20011164887209/2 |
| b1-s01-base-cpu | S01-A | base | CPU | CPU | F-PAR-A | 0 | 0 | 1 | OK-HASTE | OK | ort-route-19980661066960/1 |
| b1-s01-base-cpu | S01-B | base | CPU | CPU | F-PAR-B | 0 | 0 | 1 | OK-HASTE | OK | ort-route-19984787209875/2 |
| b1-s02-ort-cpp | S02-A-ORT | base | CPU | CPU |  |  |  |  | PRE_OK | OK | ort-route-19318812882942/1 |
| b1-s02-ort-cpp | S02-B-CPP | base | CPU | CPU |  |  |  |  | PRE_OK | OK | ort-route-19323128217419/2 |
| b1-s03-base-cpu | S03-A | base | CPU | CPU |  |  |  |  | PRE_OK | OK | ort-route-19298251776908/1 |
| b1-s03-base-cpu | acoes-S03 | base | CPU |  |  |  |  |  | STALE | OK |  |
| b1-s03-base-cpu | S03-B | base | CPU | CPU |  |  |  |  | PRE_OK | OK | ort-route-19307475307373/2 |
| b1-s08-tripla | S08-arquivo | base | CPU | CPU |  |  |  |  | PRE_OK | OK | ort-route-19339409726736/1 |
| b1-s08-tripla | S08-branco | base | CPU |  | F-PAR-A | 0 | 0 | 1 | OK-HASTE | OK |  |
| b1-s08-tripla | S08-vermelho | base | CPU |  |  |  |  |  | PRE_OK | OK |  |
| b2-ativa-tiny | S01-A | tiny | CPU | CPU | F-PAR-A | 0 | 0 | 1 | OK-HASTE | OK | ort-route-19449710137996/1 |
| b2-ativa-tiny | S01-B | tiny | CPU | CPU | F-PAR-B | 0 | 0 | 0 | TRUNCADO | OK | ort-route-19453573851068/2 |
| b2-hyb-tiny | mic_branco-tiny | tiny | HYBRID |  |  |  |  |  | GRAVANDO | NAO_MEDIDO | Gravando (fonte de laboratório injetada) |
| b2-hyb-tiny | mic_vermelho-tiny | tiny | HYBRID |  |  |  |  |  | GRAVANDO | NAO_MEDIDO | Gravando (fonte de laboratório injetada) |
| b2-hyb-tiny | mic_branco-base | base | HYBRID |  |  |  |  |  | ESTADO-SEM-JOB | NAO_MEDIDO | base pronto. |
| b2-hyb-tiny | mic_vermelho-base | base | HYBRID |  |  |  |  |  | ESTADO-SEM-JOB | NAO_MEDIDO | ORT: lendo áudio… |
| b2-hyb-tiny | mic_branco-small | small | HYBRID |  |  |  |  |  | ESTADO-SEM-JOB | NAO_MEDIDO | small pronto. |
| b2-hyb-tiny | mic_vermelho-small | small | HYBRID |  |  |  |  |  | ESTADO-SEM-JOB | NAO_MEDIDO | Transcrição ao vivo finalizada. |
| b2-hyb-tiny | idioma | tiny | HYBRID |  | auto |  |  |  | OK (selectedLanguage=auto) | NAO_MEDIDO | auto |
| b2-tela-ativo | mic_branco-tiny | tiny | CPU |  |  |  |  |  | GRAVANDO | NAO_MEDIDO | Gravando (fonte de laboratório injetada) |
| b2-tela-ativo | mic_vermelho-tiny | tiny | CPU |  |  |  |  |  | GRAVANDO | NAO_MEDIDO | Gravando (fonte de laboratório injetada) |
| b2-tela-ativo | mic_branco-base | base | CPU |  |  |  |  |  | ESTADO-SEM-JOB | NAO_MEDIDO | base pronto. |
| b2-tela-ativo | mic_vermelho-base | base | CPU |  |  |  |  |  | ESTADO-SEM-JOB | NAO_MEDIDO | ORT: lendo áudio… |
| b2-tela-ativo | mic_branco-small | small | CPU |  |  |  |  |  | ESTADO-SEM-JOB | NAO_MEDIDO | small pronto. |
| b2-tela-ativo | mic_vermelho-small | small | CPU |  |  |  |  |  | ESTADO-SEM-JOB | NAO_MEDIDO | Transcrição ao vivo finalizada. |
| b2-tela-ativo | idioma | tiny | CPU |  | auto |  |  |  | OK (selectedLanguage=auto) | NAO_MEDIDO | auto |
| b2-tela-inativo | mic_branco-tiny | tiny | CPU |  |  |  |  |  | BLOQUEIO_EXPLICITO | NAO_MEDIDO | Instale ou ative whisper-tiny no Onnx RT |
| b2-tela-inativo | mic_vermelho-tiny | tiny | CPU |  |  |  |  |  | ESTADO-SEM-JOB | NAO_MEDIDO | Transcrição ao vivo finalizada. |
| b2-tela-inativo | mic_branco-base | base | CPU |  |  |  |  |  | GRAVANDO | NAO_MEDIDO | Gravando (fonte de laboratório injetada) |
| b2-tela-inativo | mic_vermelho-base | base | CPU |  |  |  |  |  | GRAVANDO | NAO_MEDIDO | Gravando (fonte de laboratório injetada) |
| b2-tela-inativo | mic_branco-small | small | CPU |  |  |  |  |  | ESTADO-SEM-JOB | NAO_MEDIDO | small pronto. |
| b2-tela-inativo | mic_vermelho-small | small | CPU |  |  |  |  |  | ESTADO-SEM-JOB | NAO_MEDIDO | ORT: lendo áudio… |
| b2-tela-inativo | idioma | small | CPU |  | auto |  |  |  | OK (selectedLanguage=auto) | NAO_MEDIDO | auto |
| b3-base-npu-c4 | LIVE | base | NPU | htp | F-LIVE-C4.pcm |  |  |  | OK-HTP | NAO_MEDIDO | Ao vivo 29.4s — sucesso: trechos=4 falha |
| b3-cauda-cancelar | LIVE | base | NPU | htp | F-LIVE-C4.pcm |  |  |  | OK-HTP | NAO_MEDIDO | Ao vivo 10.1s — cancelado: trechos=2 fal |
| b3-cauda-parar | LIVE | base | NPU | htp | F-LIVE-C4.pcm |  |  |  | OK-HTP | NAO_MEDIDO | Ao vivo 10.9s — parcial: trechos=3 falha |
| b3-turbo-npu-c4-novo | LIVE | v3Turbo | NPU |  | F-LIVE-C4.pcm |  |  |  | SEM-OUVIDO | NAO_MEDIDO |  |
| b3-turbo-npu-c4-reuso | LIVE | v3Turbo | NPU |  | F-LIVE-C4.pcm |  |  |  | SEM-OUVIDO | NAO_MEDIDO |  |
