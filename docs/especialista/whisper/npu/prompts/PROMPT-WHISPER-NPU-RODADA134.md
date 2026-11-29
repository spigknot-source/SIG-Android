# Ordem R134 — fechar B1 no código e as pendências de aceite no SM8550, sem publicar

Projeto `D:\Projetos\SIG`. **Cinco tarefas, T01–T05.** Leia a [revisão R133](<../revisoes/REVISAO-WHISPER-NPU-RODADA133.md>) e a [auditoria](<../revisoes/revisao-rodada133-2026-11-23/AUDITORIA-INDEPENDENTE-R133.json>). Os 9 pares de `tiny`/`base`/`small`, a falha isolada e B2–B6/N1/N2/N4/N5 já fecharam na R133; faltam corrigir **B1** no manifesto real do turbo e nos menores e fechar as pendências de aparelho (`S1`, `S2/small`, `S3`, `turbo v3`, `turbo v2`, `capacidade` e `cancelamento`). Não requalifique modelo nem republique pacote.

## Regra permanente — to-do list do harness (obrigatória a partir da R134)

Use a **to-do list do harness** durante toda a rodada, mantendo **um item por tarefa ou célula** (T01, T02/B1, T03/S1, T03/S2-small, T03/S3, T04/turbo-v3, T04/turbo-v2, T04/capacidade-1, T04/capacidade-2, T05), atualizado a cada avanço ou bloqueio.

## Onde guardar o que você produzir

A pasta `docs/especialista/whisper/npu/` é organizada por tipo de documento; o critério está no [INDEX](<../INDEX.md>) e no [MAPA-ORGANIZACAO.csv](<../MAPA-ORGANIZACAO.csv>). **Nada na raiz da pasta.**

| Documento | Pasta |
|---|---|
| Pasta da rodada (`T01/`…`T05/`, `comum/`, ledger, manifesto, lista SHA, sidecar e `SELO-R134.json`) | `evidencias/evidencias-rodada134-<data>/` |
| Espelho da EV R132 (se ainda ausente em `D:\Projetos\SIG`) | `evidencias/evidencias-rodada132-2026-11-22/` |
| Cópia plana do relatório `.md`/`.txt` | `relatorios/` |
| Adendo, errata ou nota solta (`ADENDO-*`, `ERRATA-*`, `NOTA-*`) | `adendos/` |
| Handoff, se houver (`HANDOFF-*`) | `handoffs/` |
| Manifesto ou lista SHA fora da pasta da rodada (`MANIFESTO-*`, `SHA256-*`) | `manifestos/` |

Dentro da pasta da rodada vale o layout selado de sempre; o selo fica nela, como nas R129–R133. Os scripts (`scripts/…`) e o código ficam no repositório, não em `docs/`. Não crie pasta nova de tipo nem mova arquivos existentes; se algo não couber na tabela, pergunte.

## Pinos, limites e regra de tentativa

- `main = origin/main = cd6fc00709b5d869fc8ee980c73dd8daf6103674` (82 / 1.519; APK publicado `03b613b07ffdc1f1468ce75aefcb234fc49cdc6a7ab715250c7dab6aafee9d2b`). Base: `bbd97febc4ed8620e3b7f654421b7fd37f5a44af` (`npu/r133-aceite-sm8550`). Prove a ancestralidade `cd6fc00` → `a9b1877` → `bbd97fe` e crie `npu/r134-fecho-aceite-sm8550` em `D:\tmp\r134\wt`, **sem tocar nas worktrees R131/R132/R133 nem em nenhuma evidência selada**.
- **Só PJA110**: aceite `100.114.88.45:5555` ou serial `1164a04` **somente** após ler `ro.product.model=PJA110` e SoC SM8550; recuse `CPH2747` (`100.108.27.64`) por nome. ORT `1.29.0`, QAIRT `2.49.0.260730`. Activity de lab visível; se o aparelho estiver em uso, pare e registre. Escrita só no sandbox `br.gov.sp.pcsp.whisperlab` e diretório exclusivo da rodada. Sem root, `pm clear`, uninstall, mudança global ou logcat global; no produto, só leitura via `adb exec-out` (nunca `adb shell cat`).
- Sem alterar gerenciadores Native/QAIRT, código nativo, Granite, `AGENTS.md`/`.hermes-*`, pacotes ou pinos publicados; sem R2, merge, push, bump, assinatura ou release. Nunca instale APK de produto. Não contorne o pre-commit. Texto transcrito só em recibo de qualidade.
- **Contas mecânicas.** Use `scripts/whisper-lab-orcamento.py` em ledger novo da R134 (`T05/EVENTOS-R134.jsonl`): todo Gradle (inclusive hook), toda instalação de APK individual e toda sessão `am instrument` passam por ele, que grava a linha **antes** de lançar e **recusa** no teto. Tetos: **Gradle 8 + 2; APKs individuais 4 + 2; sessões 10 + 3; 6 h**. Autorização extra só vale como arquivo com o texto literal do usuário e o horário, anexado ao ledger antes do uso. Plano: 2 Gradle de testes focais (vermelho + verde), 1 gate + commit pelo hook, 1 par de lab em árvore limpa; 2 APKs do par; 8 sessões (3 em T03, 5 em T04).
- **Uma tentativa por cenário.** A primeira execução válida de uma célula é o resultado do cenário. Máximo de uma correção (da reserva), mantendo a falha no relatório. Mudar preferência, pacote, modelo ou fluxo cria **outro** cenário, com outro nome.

## T01 — Base limpa, runner fechado e baseline 82

1. Crie a worktree `D:\tmp\r134\wt` a partir de `bbd97fe` (`npu/r134-fecho-aceite-sm8550`) e prove a ancestralidade `cd6fc00` → `a9b1877` → `bbd97fe`.
2. Corrija duas lacunas do runner da R133:
   - grave a baseline somente leitura da 82 **após TODA instalação de par** (`T05/baseline-depois-install/BASELINE-depois-install-N.json`, nunca omitindo a 2ª instalação);
   - grave `apk_sha256` (`pm path` + `sha256sum`) e `logcat-threadtime-pid.log` (PID único) **em todas as células de T03 e T04**, sem exceção.
3. Baseline **só leitura** da 82 (antes de qualquer instalação, depois de cada instalação e no fim), sempre com `adb exec-out`: APK `03b613b0…`, `1.519`, `shared_prefs/whisper.xml` (`0511056c…`), `whisper_ort_htp.xml`, `files/ort-model/active`, `no_backup/whisper-npu` e `no_backup/qairt`. Se o pacote NPU do produto estiver ausente ou inválido, pare e avise o usuário; não restaure.

## T02 — Fechar B1 (turbo real + menores) com vermelho→verde na própria branch

Rode os testes focais na própria `D:\tmp\r134\wt` (nunca grave arquivo em worktree antiga): 1 Gradle vermelho antes da correção, 1 Gradle verde depois.

1. **B1 no turbo (v2 e v3 reais):** `WhisperNpuSnapshot.verificar` (ou caminho dedicado ao turbo) deve aceitar o schema real do `manifest.json` de `WhisperOrtNpuPacote` (v2 e v3, sem exigir o campo `modelo` inexistente) e congelar `dir`, `versao`, `shaItens`, `identidade` (SHA inteiro do pino da versão) e `geracao`. Garanta também que a conferência rápida (`Conferencia.Ok`) capture/disponibilize o snapshot antes de abrir, de modo que `abrir()` não caia silenciosamente para `dirPacote`/`dirAtivo` sem `snapshot`. No PJA110, o logcat do turbo deve mostrar `snapshot=ok` (zero `snapshot=recusado motivo=snapshot:manifesto:modelo_trocado`).
2. **B1 nos menores (`tiny`, `base`, `small`):** `WhisperOrtHtpRota.abrirPorModelo` passa `snapshot` para `abrirFloat` e `abrirSmall`. Ambos conferem `snapshot.mudou()` e abrem a partir de `snapshot.dir`; divergência lança `RecusaIdentidade` (replanejamento para CPU sem contar falha).
3. **Testes JVM vermelho→verde:**
   - JSON real de manifesto v3 do turbo (sem campo `modelo`) → `WhisperNpuSnapshot.verificar` devolve `Ok` com `identidade` inteira do v3 (vermelho antes, verde depois); idem para v2;
   - barreira nos menores (`tiny` e `small`): snapshot congelado abre `snapshot.dir`; diretório alterado depois da admissão devolve `RecusaIdentidade` sem contar falha.
4. **Gate e par de lab em árvore limpa:** rode `:app:testDebugUnitTest :app:lintDebug :app:assembleDebug`, faça commit pelo hook (arquive a saída via `-EvidencePath`) e construa o par de lab **a partir do commit, com árvore limpa**, fixando commit, árvore e SHA dos dois APKs.

## T03 — Fechar as três pendências de tela, download e rollback no PJA110

Todas as sessões de T03 gravam token único, `apk_sha256`, `logcat-threadtime-pid.log` (PID único = PID do recibo) e `ort-rota pedida`/`efetiva` em todo job.

1. **S1 (`tiny`, 1 sessão):** raiz de teste sem pacote do `tiny` (mover com backup SHA antes e restaurar no fim). Abrir diálogo do modelo efetivo com bytes do contrato (declarar via no recibo se porta fixa) → `AGORA NÃO` (0 bytes) → `BAIXAR` → medir progresso **> 0 bytes no cache de download ou texto do diálogo** → `Cancelar` antes do commit (nada promovido, sem NPU gravado) → `BAIXAR` completo pela URL pública → `Pronto` verificado → 1 job `NPU FP16` (`ort-rota pedida=htp`, `ort-rota efetiva=htp`, `rota=htp-float`, `snapshot=ok`). CPU explícita não baixa; `NPU→CPU` é inválido no menor.
2. **S2 (`small`, 1 sessão):** o `base` já provou download público real na R133 (101,4 s). Mova o pacote do `small` antes (com backup SHA) e prove a **instalação pública completa real do `small`** pela URL pública, com SHA do ZIP, geração/verificação dos derivados `-i16` e `Pronto` → 1 job `NPU W8A16` (`rota=htp-w8a16`, `snapshot=ok`).
3. **S3 (rollback `small`, 1 sessão):** rodar a célula corrigida (`3ea0918`, verificador falso recusando apenas o pacote novo) sobre anterior válido: (a) falha após rename → `REVERTIDO` com anterior restaurado e hashes antes/depois conferidos; (b) cenário `REVERTIDO_FALHOU` provando B5+B6 (backup preservado em disco e caminho exibido no diálogo, sem virar "cancelado").

## T04 — Fechar turbo v3, turbo v2 e capacidade/cancelamento no PJA110

Os 9 pares (`tiny`/`base`/`small`) e a falha isolada já estão `APTOS` na R133 e não precisam ser repetidos (os jobs de T03/S1 e T03/S2 já revalidam `tiny` e `small` com B1 corrigido).

1. **Turbo v3 (1 sessão + 1 prova de processo frio se necessário):**
   - Registre no bruto por que a conferência rápida respondeu `Reverificar(motivo=sessao_anterior)` na R133; aguarde a revalidação terminar (`Pronto` + `snapshot=ok` no logcat) e rode com `probe.wav` (`a2e9c1d1…`, PCM `5c99c3eb…`), em jobs separados no mesmo processo: (a) sem preferência → `NPU W8A16` (`rota=htp-ponta-a-ponta`, `snapshot=ok`), (b) `HYBRID` → `NPU→CPU` (`rota=htp-cpu`, `decoders_cpu_threads=4`), (c) CPU explícita → `CPU`, (d) oferta `USAR TURBO INSTALADO` **clicada na interface** a partir de outro modelo → `NPU W8A16`.
   - Em um processo novo com o marcador já atualizado (ou no início da sessão seguinte), comprove `conferencia rapida ok` abrindo `NPU W8A16` já no 1º job.
2. **Turbo v2 (1 sessão):** materializar o pacote v2 pinado (`ec25399a…`, 677 MB) no sandbox do lab sem o v3 (reusando cópia local verificada por SHA se existir no host, ou baixando do R2 público sem alterar o produto), com o ORT do turbo ativo. Rodar no mesmo processo, em jobs separados: `v2-sem-preferencia` (nenhuma preferência gravada) e `v2-HYBRID`. Se `v2-sem-preferencia` não der `NPU→CPU` (regra da 82), registrar como **regressão bloqueante**. Conferir `snapshot=ok` e `decoders_cpu_threads=4` no logcat. Restaurar o v3 no lab ao final.
3. **Capacidade — replay real no produtor (1 sessão):** áudio longo real pré-registrado (SHA, duração, VAD, referência CPU do mesmo modelo); 198 válido, 199 limite e 200 controle **no produtor real com gatilho de teste** disparando o **replay automático na CPU do mesmo pedido** (`replay_na_cpu=true`, motivo no recibo e no logcat, texto igual à referência CPU sem truncamento nem duplicação). **Regra fechada:** `falhas:<identidade>` **não** deve incrementar (`depois == antes`).
4. **Capacidade 2 — cancelamento (1 sessão):** cancelamento em voo e cancelamento antes do replay → `CANCELLED`, sem `SUCCESS` tardio e sem mexer no contador de falhas.

## T05 — Fecho

Ledger completo (`T05/EVENTOS-R134.jsonl`) gerado pelo contador, reconciliado com logs, relatório e selo. Baseline da 82 antes, depois de **cada** instalação e no fim. Tabela consolidada R133 + R134 por modelo e cenário (`APTO`, `PENDENTE`, `REPROVADO`). EV em `evidencias/evidencias-rodada134-<data>/` e relatório `.md`/`.txt` byte-idênticos, com cópia plana em `relatorios/`; lista SHA, manifesto `sha256sum -c`, sidecar e **um** `SELO-R134.json` por último, sem ciclo de hash. **Candidata apta à decisão de release somente se T02–T04 fecharem sem lacuna**; caso contrário, `PARCIAL`, com bloqueio nomeado. Não oculte `tiny`/`base`; `small` segue no escopo. **Não publica:** aceite → autorização e release pelo procedimento do repositório → Vulkan → OnePlus 15. QAIRT 2.51 em rodada própria.
