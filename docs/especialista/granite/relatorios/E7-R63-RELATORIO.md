# Granite E7 R63 — fechar o despacho CTC real, só no PC

**26/11/2026 · F10 · tentativa `E7-R63-20261126` · zero ADB.**
Ordem: `PROMPT-GRANITE-E7-R63-20261126` · [parecer R62](../pareceres/PARECER-E7-R62-20261126.md).
Raiz nova `D:/Projetos/granite-lab/build/E7-R63-resultados-20261126/`, isolado copiado
do snapshot E6-R23 e conferido (engine `1f8d98d3…` 152.999 B, bench `4bc57c9b…`
52.911 B iguais pós-cópia). Não partiu da árvore com CPU-2F.
Preservados H1 estrito, BASIC/6T, pesos, buckets 200/400, 8 s/2 s, `PRESERVE` e
fallback recusado. Sem JNI/NEON, mudança de rota, SIG, F01, EXTENDED/ALL/8T, W8A8,
NPU/HTP do editor, E8/E9 ou Whisper. Sem instalar ou pedir janela.

## 0. Tabela de decisão

| Pergunta da rodada | Resposta | Base |
|---|---|---|
| Leitor consome plano? | **sim** — Activity verifica `e7r63-plan.json` antes do legado; sem plano H1 igual; inválido recusa sem legado | [encadeamento](../evidencias/E7-R63/E7-R63-ENCADEAMENTO.md) |
| Modo `timing` | **opt-in, 9 fronteiras disjuntas** por chunk, sem export/hash | [plano timing](../evidencias/E7-R63/E7-R63-TIMING-PLAN.json) |
| Modo `capture` | **corrigido, 2 dumps com timing desligado**, geometria confere, 2º erro é terminal; plano separado sem autorização | [plano capture](../evidencias/E7-R63/E7-R63-CAPTURE-PLAN.json) |
| WAV curto | **congelado 3 s, 1 trecho** `7245f3cb…`, 96.044 B, bucket 200, 1/1/1 por despacho | [WAV](../evidencias/E7-R63/E7-R63-WAV.md) |
| Prova host | **8/8 PASS** no seam do leitor real, com `GraniteNarCtc` Kotlin original | [prova host](../evidencias/E7-R63/E7-R63-PROVA-HOST.md) |
| Contrato | **concreto** — 1/1/1 por despacho, `VmHWM≤3.145.728 KiB`, sem progressão auto | [contrato](../evidencias/E7-R63/E7-R63-CONTRATO-COLETA.json) |
| Memória | **bloqueado para campo** — 1 trecho não garante pico ≤ teto; 3.517.556 KiB históricos acima | [orçamento](../evidencias/E7-R63/E7-R63-ORCAMENTO-MEMORIA.md) |
| APK selado | **compilado só no isolado** `C58283A2…` 11.235.723 B, delta R63 provado, sem campo | [selo](../evidencias/E7-R63/E7-R63-APK.md) |
| Classificação | **`bloqueada_para_campo`** — despacho fecha no PC; campo só com nova ordem, APK exato e janela exclusiva | §1–§2 |

## 1. O que foi feito (sem somar etapas)

1. **Leitor R63 efetivamente chamado.** `GraniteLabActivity.autoBench()` verifica
   `e7r63-plan.json` primeiro; se presente, roda `GraniteE7R63Bench` (despacho único)
   e retorna sem tocar no legado. `GraniteE7R63Dispatch.despachar()` valida schema
   estrito `sig-granite-e7r63-plan/v1`, modo exclusivo, batch/nonce (`[A-Za-z0-9_-]+`),
   bytes/SHA do WAV e pinos H1 antes da execução; reserva `e7r63-reserva.json`
   persistente antes de abrir sessão. Plano inválido/nonce repetido/WAV errado →
   zero chamadas ao motor, sem cair no legado. Ligação real: plano validado →
   `e7r63Timing/e7r63Capture` → `load(htp, strict, editorCpuIntraOp=6)` →
   `transcribeFile(H1-8-R63, PRESERVE)` uma vez; sem outra tarefa na sequência.
2. **Modos fechados.** `timing` mede as 9 fronteiras R62 disjuntas e não exporta.
   `capture` exporta o par BPE + texto com timing desligado, por leitura absoluta
   em blocos, sob teto `linhas×vocab×4`, 2 arquivos, espaço livre e recusa de
   residual; bytes/shape/offset vêm da geometria observada e têm de coincidir com
   os pinos (`bpe==validBpe`, `text==S-validAudio`, `offset==textStart×vocab`,
   `vocab==100352`, H1) antes de publicar. Registra referência Kotlin (IDs e spans),
   metadados e SHA. `ok` terminal só com 2 dumps validados (capture) ou 9 fronteiras
   válidas (timing) + rota, 1/1/1 e `VmHWM` estrito. Falha no 2º export, chunk
   ausente ou erro de limpeza → falha terminal, sem par parcial; fechamento normal
   preservado (`finally`).
3. **WAV curto + orçamento.** WAV 3 s congelado (`7245f3cb…`) produz exatamente 1
   trecho na geometria H1 padrão; 150 frames → bucket 200, `validBpe=38`,
   `validAudio=30`, 1/1/1 por despacho. Proposto **somente `timing` primeiro**;
   `capture` é plano separado, sem autorização nem encadeamento automático.
   Orçamento conservador inclui buffers ORT, sessões residentes, outputs e
   temporários; confrontado com 3.517.556 KiB históricos (acima do teto 3.145.728 KiB;
   triagem 2.867 MiB). Sem alegar que 1 trecho garante pico baixo nem que portão
   pós-job previne o primeiro pico. Sem margem comprovada → **bloqueado para campo**.
4. **Prova e selo.** RED→GREEN em `GraniteE7R63DispatchTest` 8/8 no seam real:
   inválido/bytes/nonce → zero motor; timing → 1 chamada, 9 fronteiras, 0 dumps;
   capture sem timing → 2 dumps, offset e oráculo Kotlin; 2º falha/sem recibo/VmHWM
   inválida → nunca `ok`. Ramos com operações falsas; dublês ≠ sessão real.
   `assembleDebug` **só no isolado** BUILD SUCCESSFUL; APK imutável na raiz R63
   `C58283A2…` 11.235.723 B, pacote/ABI pinados, dex com `e7r63_*` + dispatch sob
   guarda e `collapseLogitsWithSpans` inalterado. Selados leitor, Activity, motor,
   diffs contra E6-R23, testes e logs. **Compilado ≠ testado com dublês ≠ medido no Android.**

## 2. Custódia e limites

- Só PC: zero launches, zero `verify`, zero forwards Android; nenhum APK instalado;
  Lab de referência e SIG intocados; H1 BASIC/6T preservado; sem matriz R43/R44, sem
  ALL/8T, sem NPU/HTP/Vulkan/E8/E9, sem CPU-2F, sem F01, sem adoção.
- Limites: snapshot E6-R23 `1f8d98d3…`; R43 `VmHWM=3.517.556 KiB` acima do teto —
  não serve como coleta nova; host JVM + JUnit (fora do laço); fixtures sintéticas;
  sem objeto ARM64 novo além do APK; sem dado novo de aparelho.
- Preservados: R43, R44, R60–R62 e cadeia anterior. Esta rodada acrescenta
  `relatorios/E7-R63-RELATORIO.md` + `evidencias/E7-R63/` (6 MD + 3 JSON + WAV +
  testes + JUnit + selo + build log + diffs + JSON do relatório + validação + manifesto).
- Campo só em ordem posterior com aprovação explícita do APK exato `C58283A2…`,
  nova janela exclusiva, AC/térmica/trava e restauração do controle por hash.
  Esta ordem não libera o aparelho.

## 3. Evidências

[Encadeamento](../evidencias/E7-R63/E7-R63-ENCADEAMENTO.md) ·
[Plano timing](../evidencias/E7-R63/E7-R63-TIMING-PLAN.json) ·
[Plano capture](../evidencias/E7-R63/E7-R63-CAPTURE-PLAN.json) ·
[Contrato](../evidencias/E7-R63/E7-R63-CONTRATO-COLETA.json) ·
[Orçamento](../evidencias/E7-R63/E7-R63-ORCAMENTO-MEMORIA.md) ·
[WAV](../evidencias/E7-R63/E7-R63-WAV.md) ·
[Prova host](../evidencias/E7-R63/E7-R63-PROVA-HOST.md) ·
[Testes](../evidencias/E7-R63/E7-R63-host-testes.txt) ·
[JUnit](../evidencias/E7-R63/E7-R63-host-junit.xml) ·
[Selo APK](../evidencias/E7-R63/E7-R63-APK.md) ·
[Build isolado](../evidencias/E7-R63/E7-R63-build-isolado.log) ·
[JSON relatório](../evidencias/E7-R63/E7-R63-report.json) ·
[Validação](../evidencias/E7-R63/E7-R63-report-validation.txt) ·
[Manifesto](../evidencias/E7-R63/E7-R63-SHA256.txt)

## 4. Próximo passo

Devolvido para parecer como **`bloqueada_para_campo`**. Campo (só `timing`, 1 trecho)
só com ordem própria, APK `C58283A2…` exato, janela exclusiva e contrato acima;
`capture` exige plano separado e nova autorização; sem automatizar progressão após
recibo ausente/recusado.
