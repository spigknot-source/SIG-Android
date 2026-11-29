# DEF-ORT-002 — `files/` do whisperlab pertence a root → provisionamento ORT oficial aborta com "espaço insuficiente" fictício

| Campo | Valor |
|---|---|
| **Severidade** | **S2** (resultado errado: o instalador devolve diagnóstico falso de disco cheio e aborta; ver Justificativa) |
| **Motor** | Onnx RT — provisionamento (`WhisperOrtModelDownload` + staging em `files/`) |
| **Modelo / hardware** | os 4 pacotes ORT (`whisper-tiny`, `whisper-base`, `whisper-small`, `whisper-large-v3-turbo`); NPU/nativas/QAIRT não afetados (usam `no_backup/` e `cacheDir`) |
| **Rota** | transcrição de arquivo (provisão oficial do pacote) |
| **Rodada em que foi visto** | **T07** Bloco 2 (2026-11-26, PJA110 `100.114.88.45:5555`, pacote `br.gov.sp.pcsp.whisperlab`) |
| **Estado** | **PROVADO e REPARADO no sandbox** (permissão de diretório, não código de produção) |

## 1. Resultado esperado × obtido

| | Esperado | Obtido (1ª passagem, 4/4 ORT) |
|---|---|---|
| Download + install oficial | `Pronto(versionKey)` | `Falhou("espaço livre insuficiente: precisa de 67/121/372/1442 MB")` em 0–1 ms, com ~660 GB livres (`stat -f Available: 168918686 blocos × 4096`; gate `dataLivreMB=660775`) |
| Diagnóstico | causa real | mensagem falsa de disco cheio (máscara a causa: `EACCES` em `files/`) |

Taxas: 4/4 ORT falharam na 1ª passagem; 3/3 (tiny 23 s, base 36 s, small 317 s) passaram no retry pós-reparo; turbo exigiu 2º retry (1× `SocketTimeoutException` em `decoder_with_past` após 497 s — rede HF transitória, não produto) e fechou `PRONTO vk=773ded06d55ed782`.

## 2. Causa raiz (provada)

1. `files/` = `drwxr-xr-x root root` (desde a imagem de 2026-11-24), idem `files/whisperlab-libs`.
2. `mkdir` em `files/` negado ao UID do app (`run-as … mkdir files/probe-ort-t07b2` → `Permission denied`; vale para o UID da instrumentação `…whisperlab.test`).
3. `stagingDir.mkdirs()` falha sem exceção; `File.usableSpace` de path inexistente devolve 0 (libcore: `statvfs` lança → retorna 0); `0 < total` vira "espaço insuficiente".

Evidências: `evidencias/T07/03-inventario-pos-provisao/reparo-files-root.txt`, `DEF-ORT-FILESDIR-ROOT-proposta.txt`, `comandos-t07b2.txt` (itens 6–9, 13–15), `logcat-T07B2-ort-rerun.txt` (linha 282: `SocketTimeoutException … bytes=0` do turbo-1), `02-bloco1-diagnostico/logcat-bloco1.txt` (linhas 13–14: espelhos `EACCES`/`ENOENT` — mesmo root-cause).

## 3. Reprodução por ADB

```
adb -s 100.114.88.45:5555 shell "run-as br.gov.sp.pcsp.whisperlab ls -lad files"
# ANTES: drwxr-xr-x root root
adb -s 100.114.88.45:5555 shell "run-as br.gov.sp.pcsp.whisperlab mkdir files/probe-ort-t07b2"
# Permission denied
adb -s 100.114.88.45:5555 shell "run-as br.gov.sp.pcsp.whisperlab stat -f files"
# Available: 168918686 blocos × 4096 (≈ 661 GB livres)
```

## 4. Reparo aplicado (sandbox do lab; exige root/Magisk, sem tocar em código)

`su -c 'chown 10534:10534 files files/whisperlab-libs; chmod 771 files'` (UID numérico `10534` = `u0_a534`; `771` = `rwxrwx--x`, padrão do app para `no_backup`) → validado com `mkdir/rmdir probe-ort-t07b2` (`MKDIR_OK`/`RMDIR_OK`, sonda removida).

## 5. Justificativa da severidade S2 (não S1)

O efeito visível é um **diagnóstico errado** ("espaço insuficiente" com disco livre), não perda de dados nem corrupção: o instalador **abortou corretamente antes de publicar** (nenhum `versions/` parcial, nenhum `pacote-validado.json` falso). Não é S1 de produto porque em aparelho com `files/` íntegro (dono = app) o fluxo oficial funciona — é defeito do **ambiente/imagem do lab**, não do código de produção. Ação de produto sugerida (campanha de correção): distinguir `usableSpace==0` por path inexistente de disco realmente cheio.

## 6. O que falta

Nada nesta campanha (reparo validado, 4/4 ORT `Pronto`, `active` final = turbo). **Sem correção de código.**
