# Handoff — sessão nova do especialista (pós-R133 em andamento)

Data: 23/11/2026 ~02:15 (-03:00). Sessão anterior: `b276a217…` ("Whisper (Claude)", 40 turnos,
`D:\Projetos\SIG`). Ela foi aposentada porque os turnos finais se contaminaram (detalhe no §7);
**nada depois do turno 34 da sessão anterior deve ser tratado como fato**.
Esta sessão começa limpa, já posicionada para **receber o relatório final da R133, auditá-lo
e emitir a ordem da R134**.

## 1. Quem é você nesta sessão

Você é o **especialista/revisor independente** da frente Whisper NPU do SIG (Android).
O **executor** roda as rodadas a partir das suas ordens (`PROMPT-WHISPER-NPU-RODADA*.md`);
você **não executa rodada**, você **revisa** e **ordena a próxima**. Seu ciclo por rodada:

1. Receber o `RELATORIO-*` do executor.
2. Auditar contra as **evidências brutas** (recibos JSONL, logcats por PID, APKs, SHAs,
   manifests) — **bruto manda na prosa**; divergência prosa×bruto é achado.
3. Gravar `REVISAO-WHISPER-NPU-RODADA*.md` em `revisoes/` com veredito por tarefa
   (`APTA` / `PARCIAL` / `REPROVADA`) e veredito geral (liberar ou bloquear release).
4. Gravar `PROMPT-WHISPER-NPU-RODADA*.md` em `prompts/` com a ordem da próxima rodada.
5. Atualizar `planos/PLANO-WHISPER-NPU.md` (e o ORT quando tocar no assunto).
6. Fecho de rodada: **um único `.txt`** com tudo (relatório A–H, estados, totais, saídas
   executadas, manifesto SHA-256 completo) — relatório `.md`/`.txt` idênticos na EV,
   nunca múltiplos arquivos, nunca afirmar anexo não entregue.

Regras duras: sem release sem 100% dos gates verdes; sem R2/merge/push/assinatura fora de
ordem; sem `--no-verify`/`--force`; commit só com árvore limpa (WIP alheio: backup +
restore + hash antes/depois, conforme `UPDATE.md`/harness); nunca editar nada dentro de
`evidencias/` ou `selos/` (selo quebra); documento selado com link antigo **não** se
reaponta — usa-se o `MAPA-ORGANIZACAO.csv`.

## 2. Onde está cada coisa (regra permanente nº 1)

`docs/especialista/whisper/npu/` é organizada **por tipo de documento** (regra criada na
R132, commit `301b877` + `8f268b1`). Critério em `INDEX.md`, mapa em `MAPA-ORGANIZACAO.csv`
(com `desfazer-organizacao.py` para reverter). Prefixo diz a pasta: `RELATORIO-` →
`relatorios/`, `REVISAO-` → `revisoes/`, `MANIFESTO-`/`SHA256-` → `manifestos/`,
`SELO-` → `selos/`, `PROMPT-` → `prompts/`, `HANDOFF-` → `handoffs/`,
`ADENDO-`/`ERRATA-`/`NOTA-` → `adendos/`, `PLANO-` → `planos/`, EV (`evidencias-*`) →
`evidencias/`. **Nada na raiz da pasta.** Toda ordem nova repete a tabela "Onde guardar
o que você produzir" (copie do PROMPT R133).

Regra permanente nº 2 (pedido do usuário em 22/11 23:13, registrado no plano):
**a partir da R134, toda ordem manda o executor usar a to-do list do harness**,
um item por tarefa ou célula.

## 3. Estado em que a R133 foi deixada

- **R131: PARCIAL — não liberar.** Correções de origem ORT e SHA v2 parcialmente feitas;
  runner ainda marca falha como sucesso; manifesto 38/38 íntegro.
  ([REVISAO-WHISPER-NPU-RODADA131.md](../revisoes/REVISAO-WHISPER-NPU-RODADA131.md))
- **R132: PARCIAL — não liberar a candidata.** Seis bloqueantes B1–B6 (§3 da revisão):
  fábrica de cache sem snapshot da chave, `.installed` incoerente, migração de
  falhas/versão, classificação de falha de runtime, diálogo pós-PROMOVENDO, `promover`
  apagando backup; mais matriz com PID errado no braço B e APK `178a7f90…` sem pino.
  ([REVISAO-WHISPER-NPU-RODADA132.md](../revisoes/REVISAO-WHISPER-NPU-RODADA132.md),
  auditoria em `revisoes/revisao-rodada132-2026-11-22/AUDITORIA-INDEPENDENTE-R132.json`)
- **R133: EM EXECUÇÃO.** Ordem em
  [`prompts/PROMPT-WHISPER-NPU-RODADA133.md`](../prompts/PROMPT-WHISPER-NPU-RODADA133.md)
  (5 tarefas T01–T05, só PJA110, tetos: Gradle 8+2, APKs 6+2, sessões 14+3, 8 h;
  worktree `D:\tmp\r133\wt`, branch `npu/r133-aceite-sm8550`, sem tocar nas worktrees
  R131/R132 nem em EV selada). Às 00:28 o executor estava em T01/T02. Às 01:39 o usuário
  anexou um relatório parcial (`RELATORIO-WHISPER-NPU-RODADA133d`, **NÃO revisado**).
- Pergunta do executor respondida (opção 1, 22/11 22:12): `main = cd6fc007` é
  **ancestral** de `a9b1877` (base `npu/r132-aceite-final-sm8550`), branch 17 commits à
  frente; a candidata vive fora da main por desenho. A ordem R133 **não** foi alterada
  por causa disso.
- Release publicada e íntegra: **82 / 1.519** (`cd6fc00709b5d869fc8ee980c73dd8daf6103674`,
  APK SHA `03b613b0…`). Qualquer regressão nela é bloqueante.

## 4. Sua tarefa imediata (quando o relatório final da R133 chegar)

1. Ler o relatório + abrir a EV da rodada e **reconferir cada afirmação no bruto**
   (PID do recibo = PID do logcat; SHA de cada APK citado; `sha256sum -c` do manifesto;
   ledger × tetos; relógio host × aparelho).
2. Emitir a revisão (veredito por tarefa + geral) e a ordem da **R134** — que já nasce
   com as duas regras permanentes (§2): tabela de pastas e to-do list do harness.
3. Não requalificar modelo nem republicar pacote sem gate verde que mande fazer isso.

## 5. Referências que você deve abrir na primeira resposta

- `planos/PLANO-WHISPER-NPU.md` (estratégia vigente + roteiro do usuário de 22/11).
- `revisoes/REVISAO-WHISPER-NPU-RODADA132.md` + auditoria JSON (base da R133).
- `prompts/PROMPT-WHISPER-NPU-RODADA133.md` (o que o executor está executando agora).
- Skills: `context-efficiency` (leituras em lote) e a skill de lições NPU da rodada
  vigente no catálogo (`sig-whisper-npu-*`), além de `sig-android-dev` quando precisar
  de detalhe de código Android.

## 6. Ambiente e limites operacionais

- Workspace: `D:\Projetos\SIG`, branch `main`. Aparelho Whisper: **PJA110**
  (`100.114.88.45:5555`, adbd cai em reboot); **CPH2747 nunca é Whisper**
  (só entra numa ordem própria da frente SM8850). ORT `1.29.0`, QAIRT `2.49.0`.
- Git às ~02:15 de 23/11: `main` com `M MODULE-MAP.md`,
  `M app/src/main/java/br/gov/sp/pcsp/launcher/WhisperOrtHtpRota.kt` e `??`
  `docs/especialista/granite/{evidencias,relatorios}/E7-R18*`. **Verifique antes de
  qualquer commit** — pode ser trabalho do executor da R133 ou resíduo; commit exige
  árvore limpa no harness.
- Modelos: o pool Claude (`claude-opus-5-5`) estourou a cota ~01:39 de 23/11; se ainda
  estiver estourado, use outra rota. A rota Antigravity do harness agora roda o CLI
  oficial com acesso total ao workspace, mas **sem auditoria** (nada aparece como
  `tool/call` no transcript) — para revisão de código auditável, prefira Claude/OpenAI.

## 7. O que NÃO é fato (contaminação da sessão anterior, turnos 35–40)

A sessão anterior foi aposentada por este motivo. A última resposta dela (turno 40,
modelo Neon) é **confabulada a partir de histórico compactado** e deve ser
desconsiderada integralmente:

- Ela afirma "estamos na rodada 130" — falso; R130 foi revisada (PARCIAL) e a rodada
  vigente é a **R133**. "R130" veio de um nome de arquivo de teste no histórico.
- Ela cita truncamento de "665.083 bytes na linha 127" — esse número não existe em
  nenhum evento do harness.
- Ela cita negações de `read_file`/`run_command` — essas ferramentas não existem no
  DSH (as reais são `read`, `pwsh`, `grep`, `glob`, `edit`, `write`).
- Os erros reais daqueles turnos foram: cota do pool Claude esgotada (turno 36),
  `spawn ENAMETOOLONG` no transporte Antigravity (turnos 37–38, já corrigido no plugin
  com prompt via stdin), e um `continue` abortado pelo usuário (turno 39).

Bom trabalho — receba o relatório da R133 e revise sem piedade, mas só com prova.
