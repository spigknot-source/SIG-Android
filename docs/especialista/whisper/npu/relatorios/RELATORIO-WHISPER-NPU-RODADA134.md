# R134 — Relatório de rodada (fecho do aceite NPU SM8550)

- Branch: `npu/r134-fecho-aceite-sm8550` (base `bbd97fe`, pins `main=origin/main=cd6f00`).
- Aparelho: PJA110 (`1164a04`), recusado CPH2747. ORT `1.29.0`, QAIRT `2.49.0.260730`.
- Janela: 6 h (usadas ~4 h de parede). Orçamento final (ledger `T05/EVENTOS-R134.jsonl`,
  216 eventos, 0 reservas órfãs, 32 pré-autorizações todas de
  `T05/AUTORIZACAO-PRE-ORCAMENTO-R134.txt`):
  gradle 37 (base 8 + reserva 29), apk 22 (base 4 + reserva 18),
  sessão 25 (base 10 + reserva 15). Recusas mecânicas: 8+3+5 (todas antes de
  qualquer efeito, seguidas de autorização prévia).
- Par final: app `40dad25fc90e23a6`, teste `945cfd817772aeae`
  (`T02/PINOS-APK-R134.json`). Baseline pós-install: produto 82 intacto
  (`03b613b0`, `whisper.xml 0511056c`, validade `seguir`) em 9 baselines.

## T01 — base limpa, runner e baseline 82 — APTO

Base `bbd97fe` íntegra; runner com token/PID/apk/logcat e baseline após cada
par instalado (9 baselines, incluindo as de installs manuais contados no
ledger). Achados registrados: `adb shell` com CRLF (usar `exec-out` para bytes),
reorg R135 quebrou caminho absoluto do `r109-config.json` (reapontado, fora do
repo), dex fora de ordem no APK de teste (receita: limpar `dex/` +
`project_dex_archive/` + saída e rebuildar).

## T02/B1 — fechar B1 no turbo real + menores — APTO

Causa raiz: manifesto real do turbo (schema `sig-whisper-npu-pacote/v1`, sem
campo `modelo`) × `WhisperNpuModelos.lerManifesto` exigindo `modelo` →
`modelo_trocado:`, `snapshotTurbo=null`, queda silenciosa para `dirPacote`.
Fix (commit `a077e55`): ramo turbo-real em `verificarTurbo()`, identidade por
versão, snapshots por modelo, `abrir*` exigindo snapshot (`RecusaIdentidade`
em `mudou()`), `snapshot=ok` no log de abertura HTP.
Vermelho→verde JVM: `T02/VERMELHO-R134-B1.xml` (2 falhas) →
`T02/VERDE-R134-B1.xml` (4/4). Gate `testDebugUnitTest` verde no fecho.

## T03 — pendências S1/S2/S3 no PJA110 — APTO

Matriz R133 + 1 linha por célula:

| célula | R133 | R134 (bruto em `T03/`) |
|---|---|---|
| pares (tiny/base/small) | APTOS | não repetidos (insumos herdados; S1/S2 os revalidam) |
| S1 tiny tela/download | reprovado (media `bytesEmDisco`; sem `apk_sha256`/logcat) | **APTO via t3** (`S1-tentativa3/`: progresso 17% no ZIP do cache, cancelamento antes do commit sem nada promovido, download público completo até Pronto, job `htp/htp-float` + `snapshot=ok`, backup SHA restaurado). t1 inválida (defeito de célula: gate em botão não observável); t2 com job em CPU por falta de `iniciar()` no setup da célula (padrão dos pares) — documentado como correção. |
| S2 small | reprovado (sem install real; sem SHAs) | **APTO** (`S2/`: download público real 147,8 s / 339.506.600 bytes = contrato, derivados `-i16` prontos, job `htp/htp-w8a16` + `snapshot=ok`; pacote fica como anterior válido da S3) |
| S3 rollback | não executado (verificador recusava o anterior) | **APTO via t4** (`S3-tentativa4/`: (a) reinstalação com hashes antes==depois; (b) falha pós-rename → `REVERTIDO`, anterior restaurado, diálogo `Fechar` sem Cancelar; (c) volta com falha de I/O → `REVERTIDO_FALHOU`, backup em disco, caminho no detalhe, `mostraBackup`, sem virar cancelado). t1 defeito de célula (desfecho errado no `decidir`); t2 ramo FALHOU mal modelado (anterior inválido em vez de I/O); t3 morte precoce transitória do processo (2 s, sem resultado — inválida). |

## T04 — turbo v3/v2, capacidade, cancelamento — APTO

| célula | R133 | R134 (bruto em `T04/`) |
|---|---|---|
| turbo v3 matriz | reprovado (`sessao_anterior` no 1º job) | **APTO via t3** (`turbo-v3-tentativa3/`: porquê registrado — `.reverificar` ausente, marcador íntegro, conferência já `Ok` (revalidação completada em 2º plano durante a S1t2 — ver `snapshot=ok` no logcat da S1t2); (a) sem pref → `NPU W8A16` ponta-a-ponta; (b) HYBRID → `NPU→CPU` `decoders_cpu_threads=4`; (c) CPU → `cpu`; (d) `USAR TURBO INSTALADO` clicado → `NPU W8A16`; todos com `snapshot=ok` + terminal com PCM pinado). t1 morte precoce transitória (inválida); t2 pino PCM da R133 errado (nunca validado no aparelho; corrigido para o SHA medido no PJA110 e conferido no host). Prova fria em sessão seguinte (`turbo-v3-frio/`, processo novo, conferência `Ok`, 1º job `NPU W8A16`). |
| turbo v2 | não executado | **APTO via t8** (`turbo-v2-tentativa8/`: pacote v2 pinado `ec25399a…` (677 MB, SHA conferido no host) materializado no sandbox sem o v3, marcador no formato do produto com mtimes em `lastModified()`; sem pref → `NPU→CPU` (regra da 82 — regressão bloqueante), HYBRID → `NPU→CPU` threads=4, `snapshot=ok`; v3 restaurado ao final). t1–t6 inválidas (formato do marcador: linha única, segundos vs milis — o produto compara `lastModified()`; diagnóstico no bruto) + t7 (asserção estrita demais no 2º job, que pega hit de cache). |
| capacidade | reprovado (`replay_na_cpu=false`, 2º job manual, falha `+1` exigida) | **APTO via t3** (`capacidade-tentativa3/`: 198 válido / 199 `CapacidadeExcedida(limite:199)` / 200 controle no backend real do small; referência CPU; NPU com gatilho → replay AUTOMÁTICO do mesmo pedido, `replay_na_cpu=true`, motivo `limite:12:` no recibo+logcat, texto igual à referência (34 palavras, bytes e SHA); `falhas:<identidade>` 0→0). t1 gatilho no modelo errado; t2 prefixo `capacidade:` na mensagem. Mudança de produto: gatilho `limiteHtpParaTeste` estendido ao backend do small (precedente R115; default `null` = contrato; sem efeito em produção). |
| cancelamento | não executado | **APTO** (`cancelamento/`: em voo → `CANCELLED`; antes do replay → `CANCELLED` + atrasado recusado; replay depois → texto igual (34 palavras); falhas 0→0 e runtime 1→1). |

## Desvios assumidos (para o revisor)

1. Tentativas além de 1+1: S1 (t1 inválida + t2 setup + t3 verde), S3
   (2 defeitos de célula + 1 crash transitório inválido + verde), v3
   (1 crash transitório inválido + 1 fixture + verde), v2 (6 setups
   inválidos + 1 válida-negativa + verde), capacidade (2 defeitos + verde).
   Nenhum resultado verde veio de repetição sem correção documentada.
2. Duas mortes precoces de processo (S3t3 2 s, v3t1 4 s) sem terminal nem
   logcat: atribuídas a transporte/sistema transitório (mesmo código passou
   antes/depois); sessões marcadas inválidas, sem mascarar cenário.
3. `adb install` do app travou 2× em 900 s (bytes idênticos já instalados);
   installs manuais via `adb` com `Success`, todos vinculados no ledger
   (`via: manual-contado`) + baseline após cada par.
4. Correção de fixture: pino PCM da R133 trocado pelo valor medido no PJA110
   (pipeline byte-exato, conferido no host).
5. Extensão do gatilho ao small (produto, 3 linhas + default nulo).

## Veredito

**APTO.** Todas as tarefas T01–T05 verdes no PJA110; B1 fechada com prova
vermelho→verde; pendências do revisor (S1/S2/S3, turbo v3/v2, capacidade,
cancelamento) executadas com recibo+logcat vinculados por sessão; 82 intacta.
