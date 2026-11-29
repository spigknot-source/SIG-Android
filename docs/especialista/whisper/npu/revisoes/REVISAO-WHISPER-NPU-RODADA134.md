# Revisão independente — Whisper NPU — Rodada 134

- **Data:** 2026-11-23
- **Worktree / EV auditada:** `D:\tmp\r134\wt` (`npu/r134-fecho-aceite-sm8550`, `HEAD 2180ddff`, base `bbd97fe`), EV `evidencias-rodada134-2026-11-23`
- **Auditoria bruta (JSON):** [AUDITORIA-INDEPENDENTE-R134.json](<revisao-rodada134-2026-11-23/AUDITORIA-INDEPENDENTE-R134.json>)
- **Relatório auditado:** `D:\tmp\r134\wt\docs\especialista\whisper\npu\evidencias\evidencias-rodada134-2026-11-23\T05\comum\RELATORIO-R134.md` (`.txt` idêntico, SHA-256 `33c95238…`)
- **Veredito:** **ACEITA COM RESSALVAS DE GOVERNANÇA — aceite técnico no SM8550 (PJA110) FECHADO (R133 + R134).** Não é necessária nova rodada de testes no aparelho. Antes de qualquer integração/release, cumprir as ressalvas de governança (§4).

---

## 1. Parecer por tarefa (T01–T05)

| Tarefa | Parecer | Achados no bruto |
|---|---|---|
| **T01** | **Aceita com ressalva** | Ancestralidade `cd6fc00` → `a9b1877` → `bbd97fe` → `a077e55` → `2180ddf` comprovada; árvore limpa em `HEAD`. Produto 82 (`br.gov.sp.pcsp.launcher`) intacto em **10/10 baselines** (`BASELINE-ANTES-R134.json` às `03:42:49` + `BASELINE-depois-install-1..9.json` até `07:39:27`): APK `03b613b0…`, `1.519`, `whisper.xml` `0511056c…` via `adb exec-out`, `validade.ok=true`. Todas as 8 células vencedoras gravam token único, `apk_sha256` em todo recibo e `logcat-threadtime-pid.log` com PID único coincidente. **Ressalva:** faltou uma captura de baseline **após** a última sessão (`T04/cancelamento`, `07:42:10`). |
| **T02** | **Aceita com ressalva** | **B1 fechado no código (`a077e55`):** `WhisperNpuSnapshot.verificarTurbo()` aceita o schema real do turbo (`sig-whisper-npu-pacote/v1`, v2 e v3, sem `modelo`), `snapshotsMenores` congela cada modelo menor, `abrir()`/`abrirFloat()`/`abrirSmall()` exigem snapshot (sem fallback silencioso para `dirAtivo`/`dirPacote`) e lançam `RecusaIdentidade` em `mudou()`. Prova vermelho→verde JVM na própria branch (`VERMELHO-R134-B1.xml`: 4 testes / 2 falhas → `VERDE-R134-B1.xml`: 4/4). No PJA110: **0** `snapshot=recusado` e **`snapshot=ok`** em todas as aberturas HTP (`tiny`, `small`, `turbo v3`, `turbo v2`). Gate completo (`R134-T02-gate2`, 663 s) e commit pelo hook (`a077e55`) verdes. **Ressalva:** `2180ddf` adicionou 9 linhas de produção (`limiteHtp: Int? = null` no `WhisperOrtHtpSmallBackend`, default nulo = contrato, mesmo seam da R115) e o APK `40dad25f…` foi compilado sobre árvore suja antes do commit `2180ddf` (enquanto `PINOS-APK-R134.json` declara `a077e55` + `arvore_limpa: true`), com `T02-gate-final.log` rodando apenas `:app:testDebugUnitTest` (sem `lintDebug`/`assembleDebug` nem `-EvidencePath` do hook após a edição). |
| **T03** | **ACEITA (3/3 APTAS)** | **`S1` (`tiny`, `S1-tentativa3`, PID `17117`):** `Ausente` → diálogo (`via=porta-fixa`) → `AGORA NÃO` (0 bytes) → `BAIXAR` com progresso medido (`"Baixando: 17% (20,5 MB de 117,3 MB)"`) → `Cancelar` (`promovido=false`, `Ausente`) → `BAIXAR` completo → `Pronto` → job `htp-float` (`NPU FP16`, `snapshot=ok`) → backup restaurado (`sha_final_igual_backup=true`). **`S2` (`small`, `S2`, PID `19039`):** movido antes (`Ausente`) → download público real **147,8 s** (`339.506.600` B == contrato) → derivados `-i16` prontos → job `htp-w8a16` (`NPU W8A16`, `snapshot=ok`). **`S3` (`rollback small`, `S3-tentativa4`, PID `30604`):** reinstalação com SHAs antes == depois; falha pós-rename → `REVERTIDO` (`anterior_voltou=true`, `1cc40893…`, sem botão Cancelar); falha de I/O → `REVERTIDO_FALHOU` (`backup_existe_em_disco=true`, caminho no detalhe, `dialogo_mostra_backup=true`). |
| **T04** | **ACEITA (5/5 APTAS)** | **`turbo-v3` (`turbo-v3-tentativa3`, PID `10686`):** `conferencia rapida ok ms=2 versao=3`, `snapshot=ok`, porquê do `sessao_anterior` registrado; (a) sem preferência → `htp-ponta-a-ponta` (`NPU W8A16`); (b) `HYBRID` → `htp-cpu` (`NPU→CPU`, `decoders_cpu_threads=4`); (c) CPU explícita → `cpu`; (d) clique real pela UI (`UiDevice`) em `USAR TURBO INSTALADO` a partir de `medium` → `htp-ponta-a-ponta` (`NPU W8A16`), PCM pinado `5c99c3eb…`. **`turbo-v3-frio` (PID `12901`):** processo novo, `conferencia rapida ok ms=3`, 1º job `htp-ponta-a-ponta` (`snapshot=ok`). **`turbo-v2` (`turbo-v2-tentativa8`, PID `31198`):** v2 pinado `ec25399a…` sem o v3, `conferencia rapida ok versao=2`, `v2-sem-preferencia` → `htp-cpu` (`NPU→CPU`, `decoders_cpu_threads=4`, `snapshot=ok` — **regra da 82 preservada**), `v2-HYBRID` → `htp-cpu`; v3 restaurado (provado nas sessões seguintes). **`capacidade` (`capacidade-tentativa3`, PID `7175`):** `ptbr-test_1782.wav` (20,94 s, `dbebd378…`); 198 válido (196 passos), 199 `limite:199`, 200 controle ok; pedido NPU com gatilho → `ort-rota pedida=htp` → `rota=htp-w8a16 snapshot=ok` → **replay automático na CPU do mesmo pedido** (`replay=limite:12:`, `replay_na_cpu=true`), texto idêntico à referência CPU (34 palavras, SHA `25c1456f…`), `falhas:<identidade>` `0→0`. **`cancelamento` (`cancelamento`, PID `7915`):** em voo → `CANCELLED`; antes do replay → `CANCELLED` + `cancelamento_atrasado_recusado=true`; replay depois → texto idêntico (`25c1456f…`); `falhas_modelo` `0→0`, `falhas_runtime` `1→1`. |
| **T05** | **Aceita com ressalva** | Manifesto `T05/MANIFESTO-SHA256.txt`: **143 OK, 0 FAILED, 0 MISSING**, sem ciclo de hash. Relatório `.md`/`.txt` byte-idênticos (`33c95238…`). Ledger `T05/EVENTOS-R134.jsonl`: **216 eventos, 84 reservas, 84 fins, 0 órfãs, 16 recusas mecânicas** antes de efeito, **32 autorizações** todas respaldadas pelos dois arquivos literais do usuário (`AUTORIZACAO-2026-11-23-gradle2.txt` às `03:55:30` e `AUTORIZACAO-PRE-ORCAMENTO-R134.txt` às `03:57:00`). Janela de parede `03:49:05` → `07:40:08` (~3h51m, dentro das 6 h). **Ressalvas:** `SELO-R134.json` e `MANIFESTO-SHA256.txt` ficaram dentro de `T05/` em vez da raiz da pasta da rodada, e faltou a cópia plana do relatório em `docs/especialista/whisper/npu/relatorios/`. |

---

## 2. Matriz consolidada de aceite SM8550 (R133 + R134)

| Escopo / Cenário | Modelo | Rodada que fechou | Evidência bruta | Estado |
|---|---|---|---|---|
| B1 (snapshot congelado turbo real v2/v3 + menores) | `turbo`, `tiny`, `base`, `small` | R134 | `a077e55` + `VERMELHO/VERDE-R134-B1.xml` + `snapshot=ok` em 100% dos jobs HTP | **APTO** |
| B2–B6 e N1/N2/N4/N5 (derivados, migração, runtime, UI, backup) | todos | R133 | `79711e0` + 1.713 testes + `T03/S3-tentativa4` (R134) | **APTO** |
| 9 pares CPU × NPU (3 clipes × 3 modelos) | `tiny`, `base`, `small` | R133 | `T04/pares-menores` (18 `SUCCESS`, 21/21 rotas, 0 desvios) | **APTO** |
| Falha isolada (`small` vs `turbo` + `falhas:runtime`) | `small`, `turbo` | R133 | `T04/falha-isolada` | **APTO** |
| S1 — Tela, `AGORA NÃO`, progresso, `Cancelar`, `BAIXAR`, job `NPU FP16` | `tiny` | R134 | `T03/S1-tentativa3` (PID `17117`) | **APTO** |
| S2 — Download público real + derivados `-i16` + job `NPU W8A16` | `small` | R134 | `T03/S2` (PID `19039`, 147,8 s, 339.506.600 B) | **APTO** |
| S2 — Download público real (`base`) | `base` | R133 | `T03/S2` R133 (101,4 s) | **APTO** |
| S3 — Rollback `REVERTIDO` + `REVERTIDO_FALHOU` (B5+B6) | `small` | R134 | `T03/S3-tentativa4` (PID `30604`) | **APTO** |
| Turbo v3 matriz (sem pref / `HYBRID` / CPU / clique `USAR TURBO INSTALADO`) | `turbo` v3 | R134 | `T04/turbo-v3-tentativa3` (PID `10686`) | **APTO** |
| Turbo v3 processo frio (`conferencia rapida ok` no 1º job) | `turbo` v3 | R134 | `T04/turbo-v3-frio` (PID `12901`) | **APTO** |
| Turbo v2 (`v2-sem-preferencia` → `NPU→CPU`, `v2-HYBRID`, regra 82) | `turbo` v2 | R134 | `T04/turbo-v2-tentativa8` (PID `31198`) | **APTO** |
| Capacidade 198/199/200 + replay automático real (`falhas` 0→0) | `small` | R134 | `T04/capacidade-tentativa3` (PID `7175`) | **APTO** |
| Cancelamento em voo + antes do replay + sem `SUCCESS` tardio | `small` | R134 | `T04/cancelamento` (PID `7915`) | **APTO** |
| Isolamento do produto 82 (`1.519`, `03b613b0…`, `whisper.xml` `0511056c…`) | produto 82 | R133 + R134 | 10/10 baselines R134 (`validade.ok=true`) | **APTO** |

---

## 3. Ressalvas de governança (para fechar na etapa de integração/release)

1. **Gate completo sobre `2180ddf`:** antes de integrar `npu/r134-fecho-aceite-sm8550` à `main`, rodar o gate completo (`:app:testDebugUnitTest :app:lintDebug :app:assembleDebug` + `scripts/validate-agent-harness.ps1`) sobre o código final (que inclui as 9 linhas de `limiteHtp` no `WhisperOrtHtpSmallBackend`) e commitar pelo hook.
2. **Layout de `docs/especialista/whisper/npu/`:** entregar a cópia plana do relatório da R134 em `docs/especialista/whisper/npu/relatorios/` (sem alterar a EV selada em `D:\tmp\r134\wt`). Em todos os prompts futuros, reforçar ainda mais a tabela de pastas de `docs/especialista/whisper/npu/` (incluindo que `SELO-*.json` e `MANIFESTO-SHA256.txt` ficam na raiz da pasta da rodada e o relatório plano em `relatorios/`).
3. **Observação técnica menor (sem bloqueio):** `logcat-threadtime-pid.log` em sessões multi-job de T04 concatenou dumps acumulados do mesmo PID (linhas repetidas do mesmo timestamp); os eventos e PIDs são autênticos.
4. **Higiene de `D:\Projetos\SIG` antes da integração:** a `main` local tem 2 commits de reorganização (`301b877`, `8f268b1`) à frente de `origin/main` (`cd6fc00`) e WIP local de outras frentes (`granite`, `MODULE-MAP.md`, `WhisperOrtHtpRota.kt`) que precisam ser preservados conforme `UPDATE.md` / política de WIP alheio.

---

## 4. Próximo passo (aguardando autorização do usuário)

O aceite técnico no SM8550 (PJA110) está **fechado**. Seguindo a fila do plano (**aceite → autorização e release pelo procedimento do repositório → Vulkan → OnePlus 15**), aguardo sua decisão:

- **Opção A:** Emitir a ordem **R135** de integração na `main` (com gate completo, rebase/merge limpo sobre `8f268b1` e cópia da documentação nas subpastas corretas de `docs/especialista/whisper/npu/`), **sem publicar release ainda**; ou
- **Opção B:** Emitir a ordem **R135** já autorizando **integração + bump + release** conforme `UPDATE.md` (mantendo o R2 intocado, pois os pacotes de `tiny`/`base`/`small`/`turbo` já estão publicados e pinados).
