# BENCH WHISPER T09b — integridade do texto no ORT (Bloco 8)

> Gerado por `scripts/t09b_analisar.py`. Toda celula exige `job_aceito=true`
> e texto nao vazio (regras 10-11). `STALE` em S03/S08 (mesma fixture) e texto
> igual esperado, nao stale: veredito valido OK.

## Tabela 1 — Bloco 8 por cenario

| sub | descricao | N | job_aceito | veredito valido | DEF-WCPP | nota |
|---|---|---|---|---|---|---|
| S01 | A→B no arquivo (oraculo de 6 fontes) | 8 | 8/8 | OK | texto-basico | texto A→B integro 8/8; revalidacao DEF em §5 |
| S02 | troca modelo/HW/motor ORT↔CPP entre execucoes | 3 | 3/3 | OK | motor-swap (STALE/MISTURA/RESUMO_ERRADO) | sem STALE/MISTURA/RESUMO_ERRADO 3/3; revalidacao DEF em §5 |
| S03 | Copiar/Compartilhar/Exportar + sentinela real no clipboard | 3 | 3/3 | OK (mesma fixture, texto igual esperado) | clipboard-oraculo | clip==tela; share/export clicados (conteudo export nao verificado) 3/3; revalidacao DEF em §5 |
| S04 | Limpar + novo Copiar + novo job (DEF-WCPP-007 no ORT) | 3 | 3/3 | OK | DEF-WCPP-007 | tela limpa + clip sentinela + novo job OK (DEF-007 parcial: resumo/export pos-limpar nao medidos) 3/3; revalidacao DEF em §5 |
| S05 | cancelar B no meio + C (callback tardio de B) | 3 | 3/3 | OK | callback-tardio | B cancelado + C integro, sem mistura observada 3/3; revalidacao DEF em §5 |
| S06 | recreate() (DEF-WCPP-008) + background/foreground | 1 | 1/1 | OK | DEF-WCPP-008 | sem dados 1/1; revalidacao DEF em §5 |
| S07 | kill -9 com job ORT em andamento (BLOQUEADO anti-wipe) | 1 | 0/1 | NAO_MEDIDO (BLOQUEADO anti-wipe) | kill-9 (BLOQUEADO) | NAO_MEDIDO |
| S08 | arquivo→branco→vermelho na mesma Activity (DEF-WCPP-009/010) | 3 | 3/3 | OK (mesma fixture, texto igual esperado) | DEF-WCPP-009/010 | texto integro por rota (DEF-009/010 sessao/export nao medidos) 3/3; revalidacao DEF em §5 |
| S09 | vermelho→branco→arquivo na mesma Activity (DEF-WCPP-009/010) | 3 | 3/3 | OK | DEF-WCPP-009/010 | texto integro por rota (DEF-009/010 sessao/export nao medidos) 3/3; revalidacao DEF em §5 |
| S10 | troca de active entre jobs (texto do modelo novo?) | 3 | 3/3 | OK | troca-active | jobs concluidos apos troca de active (conteudo do modelo novo: ver §5) 3/3; revalidacao DEF em §5 |

## Apendice A — Bloco 1 (tela real DEF-ORT-001/003, idioma auto)

| run_id | modelos×mic | mensagens (resumo) | job_iniciado | oferece_ativar | idioma |
|---|---|---|---|---|---|
| b1-branco-r1 | 4 passos | menu:tiny // mic_branco/tiny:Gravando (fonte de laboratório injetada)... // mic_branco/base:base pronto. // mic_branco/small:small pronto. | False | NAO_MEDIDO | OK (selectedLanguage=auto) |
| b1-branco-r2 | 4 passos | menu:tiny // mic_branco/tiny:Gravando (fonte de laboratório injetada)... // mic_branco/base:base pronto. // mic_branco/small:small pronto. | False | NAO_MEDIDO | OK (selectedLanguage=auto) |
| b1-branco-r3 | 4 passos | menu:tiny // mic_branco/tiny:Gravando (fonte de laboratório injetada)... // mic_branco/base:base pronto. // mic_branco/small:ORT: lendo áudio… | False | NAO_MEDIDO | OK (selectedLanguage=auto) |
| b1-hyb-branco-r1 | 4 passos | menu:tiny // mic_branco/tiny:Instale ou ative whisper-tiny no Onnx RT pelo fluxo de arqui // mic_branco/base:Instale ou ative whisper-base no Onnx RT pelo fluxo de arqui // mic_branco/small:Gravando (fonte de laboratório | False | NAO_MEDIDO | OK (selectedLanguage=auto) |
| b1-hyb-vermelho-r2 | 4 passos | menu:tiny // mic_vermelho/tiny:Transcrição ao vivo finalizada. // mic_vermelho/base:Transcrição ao vivo finalizada. // mic_vermelho/small:Carregando modelo para tempo real... (decode: beam=5 bestOf= | False | NAO_MEDIDO | OK (selectedLanguage=auto) |
| b1-vermelho-r1 | 4 passos | menu:tiny // mic_vermelho/tiny:tiny pronto. // mic_vermelho/base:base pronto. // mic_vermelho/small:small pronto. | False | NAO_MEDIDO | OK (selectedLanguage=auto) |
| b1-vermelho-r2 | 4 passos | menu:tiny // mic_vermelho/tiny:tiny pronto. // mic_vermelho/base:base pronto. // mic_vermelho/small:small pronto. | False | NAO_MEDIDO | OK (selectedLanguage=auto) |
| b1-vermelho-r3 | 4 passos | menu:tiny // mic_vermelho/tiny:tiny pronto. // mic_vermelho/base:base pronto. // mic_vermelho/small:small pronto. | False | NAO_MEDIDO | OK (selectedLanguage=auto) |
| b1-vermelho-r4 | 4 passos | menu:tiny // mic_vermelho/tiny:Carregando modelo para tempo real... (decode: beam=5 bestOf= // mic_vermelho/base:Transcrição ao vivo finalizada. // mic_vermelho/small:Transcrição ao vivo finalizada. | False | NAO_MEDIDO | OK (selectedLanguage=auto) |
| b1-vermelho-r5 | 4 passos | menu:tiny // mic_vermelho/tiny:Carregando modelo para tempo real... (decode: beam=5 bestOf= // mic_vermelho/base:Transcrição ao vivo finalizada. // mic_vermelho/small:Transcrição ao vivo finalizada. | False | NAO_MEDIDO | OK (selectedLanguage=auto) |
| b1-vermelho-r6 | 4 passos | menu:tiny // mic_vermelho/tiny:Carregando modelo para tempo real... (decode: beam=5 bestOf= // mic_vermelho/base:Transcrição ao vivo finalizada. // mic_vermelho/small:Transcrição ao vivo finalizada. | False | NAO_MEDIDO | OK (selectedLanguage=auto) |

