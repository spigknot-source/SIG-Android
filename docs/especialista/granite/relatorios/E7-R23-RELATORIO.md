# E7 R23 — fronteira do transporte, fechamento fail-closed e 180 s medidos no mesmo `main`

**23/11/2026 · F10 · revisão de ordem `20261123.7` · tentativa `E7-R23-20261123` · status `parcial` (só PC).**

Rodada **100 % offline**: zero ADB real (inclusive leitura), zero janela/trava real, zero
reserva, launch, `forward`, `force-stop` ou retirada reais; nenhuma autorização pedida,
nenhum `verify`, rebuild/troca de APK, CPU REF, C86, E6 R26, F2, F01, SIG ou publicação.
Nenhuma árvore, selo, ledger ou trava antiga foi tocada: os selos R14–R22 foram conferidos
e continuam idênticos, com a única anomalia histórica R17
(`red-green-r17-execucao.txt`, esperado `13b39d12…`, atual `971f7b13…`) e o selo R22 em
**235/235**.

Base: cópia do código final R22 em `build/E7-R22-resultados-20261123/host`, preservada
integralmente em `build/E7-R23-resultados-20261123/host/r22-preservado/` para o RED. Todo o
trabalho foi feito na árvore nova `build/E7-R23-resultados-20261123/host` (módulos
`e7r23_*`), sem tocar no R22.

## 1. O que chegou ao mesmo `main`

**Um `main`, um supervisor.** Todas as provas chamam `e7r23_driver.main(argv, injecao=…)`
— o mesmo ponto de entrada da CLI — com transporte (`fake_bancada_r23`, que executa o
produtor de shell real em bash sobre árvore falsa), relógio virtual, coletor e caminhos
injetados. Nenhum cenário usa adaptador alternativo, transporte real ou relógio real
(varredura `sem_adb_real` verde).

| Prova | Resultado R23 |
|---|---|
| nominal A (1 reserva/1 COLD) | **verde**: 1 `am start -W`, 0 paradas, 3 `begin/out` ancorados, coleta completa, retirada provada, `closure=true` e `retirada_fecho` **presente no ledger** |
| D gap 5,7 s | **verde**: `limite_amostra`, 1 emissão, 1 parada confirmada, `closure=false` |
| G 36,3 °C com `done` | **verde**: primeira causa `termica`, sem verde |
| N2 real (perda da ACQ posterior) | **verde**: `rc=1`, terminal observado, célula **não** validada, `closure=false`, 0 retirada de nominal |
| Q2 (só o `rm` do WAV bloqueado) | **verde**: plano removido de fato, WAV intacto no pai correto (SHA `25f1ade4…`), item WAV e lote **não** fecham |
| F (`-W` pendente 181 s) | **verde**: 121 amostras, `launch_falhou` no `LAUNCH_MAX` de 120 s, sem `retorno_w` |
| K/L | **verde**: journal ilegível não vira vazio; reuso não devolve slot (1 reserva, 1 emissão) |

A matriz completa (26 cenários) fecha `veredito=true` em raiz nova
(`saidas/ensaio-r23-oficial`).

## 2. P0 — contenção depois do último I/O e reentrada passiva

**Ordem fixa do ponto de efeito** (`e7r23_guarda` + `e7r23_driver._emitir_force_stop`):
testes locais → I/O de identidade/journal → revalidação → **intenção durável (`fsync`)** →
**releitura** de posse/janela/ato/token/lease → **último teste local só no relógio** → UMA
chamada ao adaptador. Não existe `fsync` entre o último teste local e a chamada.

- **Intenção ≠ chamada.** `e7r23_parada` separa `intencao` (durável, consome a vaga, **não**
  declara chamada), `recusa_local`, `entrada_observada_adaptador`, `entrega` e
  `entrega_indeterminada`. `emissoes` conta **entradas observadas na trilha do adaptador**
  (`ADAPTADOR-ENTRADAS.jsonl`, escrita e `fsync`ada pelo próprio adaptador antes do efeito),
  nunca `intencao`/`pedido`/`chamada` escritos antes do transporte.
- **Reentrada passiva.** `reconciliar()` lê a trilha do adaptador: intenção sem desfecho +
  entrada presente ⇒ `entrega_indeterminada` com `entrada_observada=true`; sem entrada ⇒
  `false`; trilha ilegível ⇒ `null`. Nos três casos a vaga continua consumida e **não há
  segunda chamada** — nunca se inventa 0 nem 1.
- **Journal real.** O `leitor_journal` da guarda lê o arquivo em disco (linhas + SHA), não o
  `ilegivel` em memória.
- **Limite residual declarado:** `force-stop` é por pacote (sem atomicidade), a trava só
  exclui cooperantes e não há atomicidade entre ler a identidade e despachar. Em campo, se o
  adaptador não expuser a trilha de entrada, a chamada fica `entrega_indeterminada` — o
  contrato não promete o que não observa.

**RED medido na cópia R22** (`p1-commit`): expirando janela/lease no retorno da escrita+
`fsync` do registro pré-transporte, a R22 chamou o transporte — **1 `am force-stop`** e
journal `pedido,latch,chamada,entrega`. **GREEN na R23**: **0 `am force-stop`**, journal
`intencao`+`recusa_local`, `closure=false`. A reentrada (`p1-reentrada`) na R22 reconstrói a
linha `chamada` como prova de chamada (`emissoes=1`); na R23 reconcilia como indeterminada
com entrada observada e sem segunda chamada.

## 3. P0 — retirada confirmada não é fechamento persistido

Três estados separados em `retirar_celula`: **validação neural** (registrada, não autoriza
fechamento), **resultado físico** (`rm` com rc real + listagens integrais de cada pai) e
**commit de fechamento** (journal **e** ledger, ambos fail-closed). `closure=true` exige os
três. Registro **autoritativo**: `ledger:retirada_fecho`; o journal corrobora. Sem
`except: pass` nos commits decisivos.

- Falha de `flush`/`fsync` do `RETIRADA-JOURNAL` ⇒ `journal_commit=false`, `closure=false`,
  `rc!=0`, status `fechamento_pendente`; **não** se escreve no mesmo journal uma linha de
  `closure=false` para "provar" o negativo.
- Falha do commit do ledger ⇒ `ledger_commit=false`, `closure=false`, `rc!=0`.
- Reabertura (`ler_fecho_retirada`): linha visível pós-`flush` **não** é commit durável;
  journal truncado ⇒ `indeterminado`; ledger sem `retirada_fecho` ⇒ `pendente`; journal ×
  ledger divergentes ⇒ `conflito`. Nos três casos o verde é recusado.
- **Achado novo e concreto:** na R22 o commit `retirada_fecho` **nunca era tentado** — o
  `nonce` do fechamento não existia no método e o `except Exception: pass` engolia o
  `NameError`. O ledger do nominal R22 não tem `retirada_fecho` (verificado no bruto). A R23
  define o `nonce` e o commit aparece no ledger do nominal.
- **Q isolado (Q2):** bloqueando **somente** o `rm` do WAV, o plano é removido de fato e
  `pt_br_1550.wav` permanece no pai correto com o SHA esperado; item WAV e lote não fecham.
- **K/L:** a segunda passada compara campos **não vazios** (≥ 3), **efeitos efetivos** e
  **estado reaberto** (journal de parada + ledger), recusando comparação vazia.

**RED medido na R22:** `p2-fsync-retirada` devolveu `rc=0`/`closure=true` com o `fsync` do
journal falhando; `p2-ledger` mostrou o commit nunca tentado. **GREEN na R23:** `rc!=0`,
`closure=false`, `journal_commit=false`/`ledger_commit=false` conforme a falha injetada.

## 4. P0 — 180 s com sessão em execução, sem pular guardas

- O relógio da célula (`t0`) é a **entrada efetiva no adaptador de launch** (monotônico,
  registrado pelo adaptador e lido de volta); a **ACQ pré-emissão tem trilha própria**
  (`acq_pre_emissao_trilha`) e não consome o prazo da célula.
- A agenda avança por **respostas enquadradas e completas em sequência ≤ 5 s** até a borda
  (37 amostras), com `COLD`+`running` estabelecidos **antes de 120 s** (10,0 s no bruto).
- O `timeout_estourado` é calculado pelo **driver** com o `t_s` **bruto** (sem arredondar); o
  timeout do adaptador é o **menor saldo real** entre cadência e teto global desde a emissão,
  sem piso.
- **Bordas pelo próprio `main`:** 179,999 s e 180,000 s chegam ao terminal válido (regra
  inclusiva); **180,0004 s** e **180,001 s** param com causa H1 **`timeout`**, sem terminal.
  A recusa antes da consulta é nomeada pelo teto global, registra a última leitura válida e
  **0 consultas** depois do orçamento.

**RED medido na R22:** a mesma agenda de 180,0004 s terminou com `rc=0` e terminal aceito —
`round(t_s, 3)` apagava o excesso de 0,4 ms. **GREEN na R23:** `timeout`, sem terminal.

## 5. Custódia, mapa e verificador

- Mapa `cenário → bruto → SHA-256 → função → gate` em `E7-R23-MAPA.json`, incluindo a
  **trilha do adaptador** (`ADAPTADOR-ENTRADAS.jsonl`) e os journals de parada/retirada.
- **Custódia:** R14–R22 conferidos (R17 40/41, anomalia histórica intacta; R22 235/235);
  schema v3 validado (`Draft202012Validator` + `FormatChecker`, 343 artefatos, caminhos
  resolvidos únicos); suítes 29 focais + 8 de borda pela CLI + 37 de unidade.
- Verificador com os quatro negativos exigidos (hash divergente, manifesto ausente, caminho
  duplicado, módulo ativo fora do selo) e o positivo — **0 módulos ativos fora do selo**.
- Segunda passada em raiz nova (A, L, K, N2, Q, Q2) com comparação não vazia de campos,
  efeitos e estado reaberto.

## 6. O que não foi feito

- F10.01/.02 **parciais** (só PC); F10.03–.08 **não executadas**; ligação fonte→build
  **parcial**; `config_id` confirmatório **não** congelado; F01 segue com **886 forwards**
  projetados e **202 revisões** humanas pendentes.
- Vinculação epoch↔BOOTTIME, precisão e custos **no aparelho** seguem **não medidos**; a
  hipótese do contrato ACQ permanece explícita e não foi confirmada.
- O receptor de produção, a cronologia física da contenção e a atomicidade de `force-stop`
  não foram exercitados. A trilha de entrada do adaptador é a do dublê: em campo o adaptador
  precisa expor a mesma trilha durável.
- **PC verde não autoriza campo.** Devolver para parecer; qualquer sonda futura é
  **não executável** sem autorização escrita nova e separada.
