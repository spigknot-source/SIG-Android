# DEF-ORT-004 — Loop de repetição determinístico `tiny × CPU × F-PAR-B` (444 palavras, WER 27,75 vs NPU 0,562)

| Campo | Valor |
|---|---|
| **Severidade** | **S2** (resultado errado de transcrição em rota padrão CPU, reproduzível 3/3; texto entregue completo mas alucinado) |
| **Motor** | Onnx RT — decodificação do modelo `whisper-tiny` em CPU |
| **Modelo / hardware** | `whisper-tiny` × `CPU` em `F-PAR-B.pcm` (referência 16 palavras) |
| **Rota** | microfone branco ORT (Bloco 2), despacho headless com pacote tiny ativo |
| **Rodada em que foi visto** | **T09** Bloco 2 (2026-11-26/27, PJA110 `100.114.88.45:5555`, pacote `br.gov.sp.pcsp.whisperlab`) |
| **Estado** | **PROVADO em runtime** (3/3 reps, determinístico). **Sem correção de código nesta campanha.** |

## 1. Resultado esperado × obtido

| | Esperado | Obtido (3/3 reps) |
|---|---|---|
| `tiny` × `CPU` × `F-PAR-B` | ~16 palavras, WER < 1,0 (cf. NPU 0,562) | **444 palavras**, WER **27,750 (444/16)**, texto idêntico nas 3 reps (`texto_sha` igual) — loop `"o próximo ponto é o que é o que é..."` |
| `tiny` × `NPU` × `F-PAR-B` (controle) | — | WER 0,562 (9/16), sem loop |
| `base`/`small`/`turbo` × `F-PAR-B` (CPU e NPU) | — | WER 0,188–0,562, sem loop |

Medidas (Bloco 2, `BENCH-WHISPER-T09-BRANCO.md`): `t_transcribe` med 7 952 ms [7 631–8 027], RTF med 0,663.

## 2. Causa raiz (hipótese, sem correção)

Loop de decodificação gananciosa do modelo tiny em CPU nesta fixture (auto-reforço de n-grama). Determinístico (3/3 texto idêntico) e específico de `tiny×CPU` (NPU e modelos maiores não reproduzem). Não é instrumento (oráculo 6 fontes `clipboard==tela`, `a11y⊇tela` 3/3; motor ORT provado 3/3).

## 3. Reprodução

```
adb -s 100.114.88.45:5555 shell am instrument -w \
 -e class br.gov.sp.pcsp.launcher.T09OrtLiveTest#celulaT09 \
 -e t09_run_id b2-tiny-cpu-par-b-r1 -e t09_cena BRANCO \
 -e t09_model tiny -e t09_hw CPU -e t09_pcm F-PAR-B.pcm \
 br.gov.sp.pcsp.whisperlab.test/androidx.test.runner.AndroidJUnitRunner
# => texto ~444 palavras, WER 27,75; NPU => WER 0,562
```

## 4. Justificativa da severidade S2 (não S1/S3)

Resultado de transcrição errado em rota padrão (CPU), reproduzível 3/3 — viola o invariante de fidelidade do texto. Não é S1 porque não há perda de áudio, crash ou trava (texto entregue completo, job conclude com `SUCCESS`, recibo ORT presente). Não é S3 porque não é degradação marginal: WER 27,75 vs 0,562 no NPU é erro grosseiro e determinístico, visível ao usuário final.

## 5. Revalidação na T09b — Bloco 8 (TEXTO S01 `tiny` × `CPU` × `F-PAR-B`)

`b8-s01-tinycpu-r1/r2` (arquivo, pacote tiny ativo, recibo ORT): S01-B com **444 palavras** (`O próximo ponto é o que é o que é…`, texto **idêntico r1==r2**, determinístico) vs referência de 15 palavras; S01-A normal (14 palavras). **Reproduz no ORT 2/2** (independente do motor). Ficha mantida S2; sem correção.
