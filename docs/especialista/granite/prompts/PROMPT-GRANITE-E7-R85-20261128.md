# Granite Lab — E7 R85: verificador de custódia que prova o que declara e selo do pacote operacional

Primeiro crie `todo_write`: reproduzir os falsos RC 0 do verificador R84, corrigir verificador e errata, executar a suíte negativa, selar o pacote. **F10 · tentativa `E7-R85-20261128` · só PC, zero ADB.** Leia o [parecer R84](<../pareceres/PARECER-E7-R84-20261128.md>). **Não recompilar nem alterar o app:** o candidato continua `E7-R84-candidato.apk` (11.284.967 B, `d2d83758a80dfbe9d7f5fdb4ebb0367770565994366c703d2ae8f7a7658932a7`); só confira que o arquivo não mudou. Não instalar nada, não acessar o telefone nem para consulta. `P1+acc4` segue como base; P4/B, F01, Whisper, produção e E8/E9 fora.

## 1. Verificador R85 (cópia do R84, original intacto)

- Trabalhar em `D:/Projetos/granite-lab/build/E7-R85-resultados-20261128/host/`. Copiar de R84 `pins-R84.json` → `pins-R85.json`, plano, runbook e verificador, sem alterar os originais R84.
- O verificador deve ler o caminho de cada artefato da fonte única de pins e conferir **arquivo existente, tamanho exato e SHA-256 completo** dos seis: APK controle e6r23/12, grafo acc0, grafo acc4, `.data`, WAV 1512 e WAV 1520. Arquivo ausente, tamanho divergente ou SHA divergente ⇒ erro e RC ≠ 0. Também conferir o APK candidato R84 por tamanho e SHA.
- Remover as comparações tautológicas de prefixo. Em plano, runbook e matriz, todo hex de 64 caracteres tem de pertencer ao conjunto de pins da fonte única; qualquer outro ⇒ erro (cobre as duas grafias erradas da R83 e as futuras). Pins de `.so` entram no conjunto.
- Carregar o plano com rejeição de chave duplicada em qualquer nível (`object_pairs_hook`) e de `NaN`/`Infinity` ⇒ erro. Manter as regras de admissão R84 já presentes. `campo_habilitado=False` continua trava de escopo; lock presente nunca prova posse.

## 2. Errata e suíte negativa executada

- Corrigir a errata em `pins-R85.json`: listar as duas grafias erradas da R83 com o arquivo e a linha de cada uma (verificador:28 e validação:17 com `…61bb1e7159…`; runbook:11 com `…61bb1ee7159…`; conferir também relatório:129 e matriz:49), sem reescrever evidência selada.
- Executar a suíte negativa em **cópias temporárias** (nunca nos originais) e guardar comando, caso e RC: base intacta ⇒ 0; pin truncado (8) de cada um dos seis ⇒ ≠0; mesmo prefixo com conteúdo diferente, alterado **em pins e runbook juntos**, para controle, acc0, acc4, `.data` e cada WAV ⇒ ≠0; `bytes` errado e arquivo inexistente para controle/acc0 ⇒ ≠0; runbook com cada grafia errada da R83 ⇒ ≠0; plano com `runs` duplicado (`"1"` e `1`) ⇒ ≠0; runbook com `adb` ativo ⇒ ≠0. O verificador R84 deve aparecer na mesma tabela como RED, com os casos que devolviam 0.

## 3. Entrega

Copiar para `evidencias/E7-R85/` o pacote operacional (`pins-R85.json`, plano, runbook, verificador, JSON de validação e log da suíte negativa RED/GREEN) e incluí-lo no manifesto, com o hash do JSON primeiro e o Markdown coberto, em UTF-8 estrito. Entregar `relatorios/E7-R85-RELATORIO.md`, `E7-R85-report.json` e o schema v3 (`FormatChecker`, positivo, negativo com status fora do enum). Não rodar Gradle: o app não muda. Entregar também se bloqueada. Restituição e portão A são ordens futuras distintas, só com autorização explícita de Gustavo para os SHAs exatos e janela exclusiva no CPH2747; nenhuma é autorizada aqui. **Compilado ≠ testado com dublês ≠ medido no Android.**
