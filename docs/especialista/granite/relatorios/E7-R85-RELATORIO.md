# E7 R85 — verificador de custódia que prova o que declara e selo do pacote operacional

**28/11/2026 · F10 · tentativa `E7-R85-20261128` · exclusivamente PC, zero ADB, sem instalação, sem execução no aparelho. UTF-8 estrito.**
Base: [parecer R84](../pareceres/PARECER-E7-R84-20261128.md), [relatório R84](E7-R84-RELATORIO.md),
[ordem R85](../prompts/PROMPT-GRANITE-E7-R85-20261128.md).
Preservados intactos e sem alterações: originais R84 (`granite-lab/build/E7-R84-resultados-20261127/`,
inclusive `host/`), snapshots selados, controle `e6r23/12`, F01, Whisper e SIG de produção.
**Nenhum `adb devices`, `adb shell`, restauração ou instalação por esta ordem. Não recompilar nem alterar o app:**
o candidato continua `E7-R84-candidato.apk` (11.284.967 B, `d2d83758…8932a7`); só conferido que o arquivo não mudou.
`P1+acc4` segue como base; P4/B, F01, Whisper, produção e E8/E9 fora.

> **Resultado:** os quatro pontos do [parecer R84 §12–29](../pareceres/PARECER-E7-R84-20261128.md) foram fechados
> no verificador PC, sem tocar no app: (1) os seis artefatos de custódia (controle e6r23/12, grafo acc0, grafo acc4,
> `.data`, WAV 1512, WAV 1520) são conferidos por caminho da fonte única com arquivo existente + tamanho exato +
> SHA-256 completo — ausente, divergente de tamanho ou de SHA ⇒ RC ≠ 0; o candidato R84 também é conferido por
> tamanho e SHA; (2) removidas as comparações tautológicas de prefixo — prefixo nunca aprova nada; (3) em plano,
> runbook e matriz, todo hex de 64 passa a pertencer ao conjunto de pins da fonte única (inclui `.so`) — qualquer
> outro ⇒ erro, cobrindo as duas grafias erradas da R83 e as futuras; (4) o plano é carregado com rejeição de chave
> duplicada em qualquer nível e de `NaN`/`Infinity` ⇒ erro. RED R84 reproduzido (7 falsos RC 0 em tmp);
> GREEN R85 21/21 no esperado. Pacote operacional selado em `evidencias/E7-R85/`.
> **Nenhuma variante promovida. Nenhuma restauração executada.**
> Compilado ≠ testado com dublês ≠ medido no Android.

## A. Tabela de decisão

| Item | Verificador | Resultado |
|---|---|---|
| Falsos RC 0 R84 reproduzidos (R85 §1) | cópias temporárias, originais intactos | **7 FALSOS RC 0**: mesmo-prefixo controle/acc0/`.data` (pins+runbook) RC 0; bytes errado e arquivo inexistente de controle/acc0 RC 0 |
| Custódia total R85 (R85 §1) | caminho da fonte única; arquivo + bytes + SHA-256 dos seis; candidato R84 | **PASSA** (base RC 0; 6 pin-truncado RC 1; 6 mesmo-prefixo RC 1; bytes/inexistente RC 1) |
| Hex genérico R85 (R85 §1) | todo `[0-9a-f]{64}` em plano/runbook/matriz ∈ conjunto de pins (inclui `.so`) | **PASSA** (runbook com cada grafia errada R83 RC 1; base sem hex estranho) |
| Plano estrito R85 (R85 §1) | `object_pairs_hook` + rejeição de `NaN`/`Infinity`; admissão R84 mantida | **PASSA** (runs duplicado `"1"`+`1` RC 2; admissão 2 jobs intacta) |
| Runbook PC-incapaz (R85 §1) | nenhum `adb` ativo; `campo_habilitado=False` trava de escopo | **PASSA** (adb ativo RC 1; lock nunca prova posse) |
| Candidato R84 | tamanho + SHA, sem instalar, sem recompilar | **SELADO** (11284967 B `d2d8375…` inalterado) |
| Errata R83 | duas grafias com arquivo+linha, sem reescrever selo | **DETALHADA** em `pins-R85.json` (A ×3, B ×2 posições) |
| Pacote operacional | `evidencias/E7-R85/` + manifesto (JSON primeiro, Markdown coberto) | **SELADO** (UTF-8 estrito; schema v3 0 erros positivo / 1 negativo) |

## B. Base, isolamento e pins

- `E7-R85-resultados-20261128/host/` montado por cópia de R84 sem alterar nenhum original R84:
  `pins-R84.json` → `pins-R85.json` (reescrito com errata detalhada + candidato), plano
  `e7r84-a01` → `e7r85-a01` (batch/nonce/IDs e `wav: e7r85/in/…`, mesmos pins e rotas),
  runbook R84 → R85 (cabeçalho R85, candidato pinado, errata A+B, sem `adb` ativo),
  `verificar-plano-R84.py` preservado como `-orig` (não executado como prova) e reescrito como R85.
  WAVs 1512/1520 e acc4 copiados para `host/` R85 e conferidos por SHA+tamanho.
- Sem Gradle: o app não muda; suítes JVM e build ficam seladas na R84 e não são reexecutadas.
- Pins R85 (fonte única `host/pins-R85.json`, 64 hex completos):
  controle e6r23/12 APK 11195563 B `f4bc3435…391f4` ✓;
  grafo acc0 2221414 B `6bbefb7b…9ec60` ✓;
  WAV 1512 896684 B `b62e125c…468de4` ✓; WAV 1520 875564 B `6cfefe38…51de64` ✓;
  grafo acc4 2227877 B `68669a57…085c68` ✓;
  `.data` 1657409536 B `9e7102e3…090ce2` ✓;
  candidato R84 11284967 B `d2d83758…8932a7` ✓ (conferido, sem instalar);
  `libonnxruntime.so` `f1caf544…7a32c`, `libonnxruntime4j_jni.so` `2483a05b…0c6e` (conjunto genérico).

## C. O que mudou no verificador (sem tocar no app)

- Seção 2 reescrita: os seis artefatos são resolvidos pelo caminho da fonte única
  (`arquivo` absoluto ou `arquivo_host` relativo ao `host/`) e conferidos por
  existência + `bytes` + `sha256_file == pin`. Seção 2b nova para o candidato R84.
  Excluídas as comparações tautológicas de prefixo da R84 (linhas 164–168).
- Seção 3b nova: `re.findall(r"[0-9a-fA-F]{64}")` sobre plano, runbook e matriz;
  cada ocorrência precisa estar no conjunto de pins (9 SHAs: seis + candidato + 2 `.so`).
  Continua a exigência de pins completos no runbook (seis + candidato) e a rejeição de `adb` ativo.
- Carregamento do plano com `object_pairs_hook=reject_dup` (qualquer nível) e
  `parse_constant` que rejeita `NaN`/`Infinity`/`-Infinity` ⇒ `BLOQUEADO … RC 2`.
  Admissão R84 preservada na íntegra (global `true` estrito, 2 objetos `type job`,
  `runs` inteiro `1`, batch/nonce/IDs, rotas canonicamente idênticas, WAVs antes do 1º `load`).
- Saída `host/e7r85-validacao-plano.json`, schema `sig-granite-e7r85-validacao-plano/v1`,
  `campo_habilitado=False` como trava de escopo; lock nunca prova posse/exclusividade/liberação.

## D. Provas RED/GREEN (cópias temporárias, originais intactos)

- RED R84 (lógica intacta, só `BASE` redirecionada ao tmp): base RC 0; **7 falsos RC 0** —
  mesmo-prefixo acc0/controle/`.data` (pins+runbook) RC 0, bytes errado acc0/controle RC 0,
  arquivo inexistente acc0/controle RC 0. Runbook com grafia B RC 1, mas só por pin ausente
  (a checagem específica de grafia da R84 cobria só a variante A).
- GREEN R85 21/21 no esperado: base RC 0; pin truncado (8) de cada um dos seis RC 1
  (`pin_fonte_invalido`); mesmo prefixo dos seis RC 1 (`sha_diverge` / `wav_pin_invalido`);
  bytes errado e arquivo inexistente de controle/acc0 RC 1 (`tamanho_diverge` / `bruto_ausente`);
  runbook com grafia A e com grafia B RC 1 (`runbook_sem_pin_completo_acc0` + `hex_estrangeiro`);
  plano com runs duplicado RC 2 (`BLOQUEADO plano_json_invalido: chave_duplicada:runs`);
  runbook com `adb` ativo RC 1 (`runbook_comando_ativo_linha_31`).
- Log único com comando, caso e RC em `evidencias/E7-R85/E7-R85-SUITE-NEGATIVA-LOG.txt`.

## E. Sem JVM/Build (app inalterado)

- Por ordem, nenhum Gradle nesta rodada. Valem os selos R84: core 306 (305 ✓ + H0 fixtures),
  app 52/52 ✓, `assembleDebug` RC 0 — sem reexecução e sem nova compilação.
- Candidato `E7-R84-candidato.apk` reconferido no PC por tamanho (11284967 B) e SHA-256
  (`d2d83758a80dfbe9d7f5fdb4ebb0367770565994366c703d2ae8f7a7658932a7`): **inalterado**.

## F. Custódia (somente registros locais; errata sem reescrever selo)

- Conferência física R85 (SHA-256 completo + bytes, RC 0 na base): 6/6 artefatos + candidato ✓.
- **Errata R83 detalhada** (`pins-R85.json → errata_R83_detalhada`, evidências R83 não reescritas):
  pin correto `6bbefb7b…9ec60`; grafia errada **A** (`…61bb1e7159…`)
  em `verificar-plano-R83.py:28`, `e7r83-validacao-plano.json:17` e `E7-R83-RELATORIO.md:129`;
  grafia errada **B** (`…61bb1ee7159…`) em `runbook-portao-A-R83.ps1:11` e `E7-R83-MATRIZ-A.md:49`.
  O verificador R85 rejeita qualquer hex fora do conjunto (cobre A, B e futuras).
- Busca passiva: autorização da janela, posse/liberação da trava
  (`build/.travas-e7/aparelho-100_108_27_64_5555.lock`), exclusividade, AC efetiva e
  hashes pós-restauração: **não comprovado**. `campo_habilitado=False` é trava de escopo;
  lock presente nunca prova posse/exclusividade/liberação; `force-stop` ≠ restauração;
  tamanho remoto não substitui SHA.

## G. Matriz/plano A (planejados, NÃO executados)

- Ver [E7-R85-MATRIZ-A.md](../evidencias/E7-R85/E7-R85-MATRIZ-A.md) e
  `host/planos/e7r85-a01-portao-A.json` (validado seco RC 0, sem disparo; global `true`,
  rotas idênticas sem flag, 2 jobs `runs=1`, WAVs/acc4/`.data` de `pins-R85.json`).
- Campo exige nova revisão, nova ordem, aprovação explícita dos SHAs exatos e janela
  exclusiva no OnePlus 15. **Portão B bloqueado.** A e restituição são ordens distintas;
  nenhuma autorizada aqui.

## H. Entrega e manifesto

- `evidencias/E7-R85/`: `E7-R85-report.json` (primeiro no manifesto), `pins-R85.json`,
  `e7r85-a01-portao-A.json`, `runbook-portao-A-R85.ps1`, `verificar-plano-R85.py`,
  `e7r85-validacao-plano.json`, `E7-R85-SUITE-NEGATIVA-LOG.txt`, `E7-R85-MATRIZ-A.md`,
  `E7-R85-report-validation.txt`, `E7-R85-schema-check.log` — todos no manifesto
  `E7-R85-SHA256.txt`, mais `relatorios/E7-R85-RELATORIO.md` (Markdown coberto). UTF-8 estrito.
- Schema v3 (`FormatChecker`, `Draft202012Validator`): positivo 0 erros
  (`status=concluida_para_revisao`); negativo `bloqueada_para_campo` 1 erro (fora do enum).

## I. Limitações e decisão

- Compilado ≠ testado com dublês ≠ medido no Android. Sem paridade ARM64, sem
  memória recuperada por ter chamado o JNI, sem tempo ganho, sem promoção de P4.
- H0 segue bloqueado por fixture ausente (fora do escopo, selado na R84); E8/E9 fora; P7 arquivada.
- **Decisão: pacote operacional R85 selado no PC — verificador que prova o que declara,
  errata detalhada e suíte RED/GREEN executada; APK NÃO liberado para campo; campo (A ou B)
  só com revisão, nova ordem e nova autorização específica; restituição só com ordem e
  aprovações próprias.** Relatado mesmo em bloqueio (campo `bloqueada_para_campo` no
  verificador negativo do schema).
