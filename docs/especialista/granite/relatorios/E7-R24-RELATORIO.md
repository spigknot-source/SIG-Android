# Granite Lab — E7 R24: protocolo de commit, trilha triestado e reentrada passiva

**23/11/2026 · F10 · revisão `20261123.8` · tentativa `E7-R24-20261123`.**
Somente PC: **zero ADB real, zero leitura/operação/janela de campo**, trava física
intacta, snapshots e selos R14–R23 preservados (R17 com a única divergência histórica
já registrada). Base de código: cópia isolada da R23 em raiz nova
(`D:\Projetos\granite-lab\build\E7-R24-resultados-20261123\host`), com `r23-preservado/` para o RED.

## A. O que a R23 deixou aberto e o que esta rodada fecha

| Bloqueio do parecer R23 | Sonda | R23 (RED, medida) | R24 (GREEN, medida) |
|---|---|---|---|
| `fsync` falha depois do `flush`; a releitura promove a commit | `p1-fsync-autoridade` | decisão da execução `closure=false` e releitura **`persistido`/`closure=true`** | execução termina em `fechamento_pendente` com `fecho.estado=indeterminado`; releitura **`indeterminado`, `closure=false`** |
| trilha ausente/truncada vira "sem entrada" | `p2-trilha-triestado` | `[]` nos dois casos → `entrada_observada=False` | `None` (`fonte_perdida`/`ilegivel`); `False` só com fonte íntegra e completa |
| leitor não é chamado após reinício | `p3-reentrada` (processo novo) | sem comando de reentrada | `indeterminado`, `closure=false`, 0 efeitos novos |
| expira só o ato de autorização | `p4-ato-expira` | 1 `am force-stop` | 0 `force-stop`, recusa nomeando o ato |

Detalhe da decisão antes/depois do caso decisivo (`E7-R24-DECISOES.json`):

- R23: `{'status': 'fechamento_pendente', 'closure': False, 'persistido_da_execucao': False, 'journal_commit': True, 'ledger_commit': False}` → releitura `{'estado': 'persistido', 'closure': True, 'motivos': []}`; linha decisiva visível =
  `True`, confirmação visível = `False`.
- R24: `{'status': 'fechamento_pendente', 'closure': False, 'persistido_da_execucao': False, 'journal_commit': True, 'ledger_commit': False}` → releitura `{'estado': 'indeterminado', 'closure': False, 'motivos': ['autoridade visivel SEM confirmacao: (a) fsync da autoridade falhou apos o flush e (b) processo morreu depois do fsync: indistinguiveis => indeterminado, nunca closure']}`; linha decisiva visível =
  `True`, confirmação visível = `False`.

## B. Protocolo de commit (P0-1)

Estágios, cada um só depois do `fsync` do anterior: **journal** `retirada_preparado` →
**ledger** `fecho_preparado` → **ledger** `retirada_fecho` (AUTORIDADE) → **ledger**
`fecho_confirmacao` (corrobora, não autoriza). Transação `tx_id` vinculada a
`nonce`/`lote`/`tentativa`/`boot_id` e ao **conjunto de bytes** dos itens
(`itens_sha256`); `journal_sha256` é o hash do arquivo; `prev` é o SHA-256 da linha
EXATA anterior. O leitor exige cadeia completa, `removido is True`, `closure is True`
(booleano de verdade), versão válida, campos presentes, framing completo, nenhuma
duplicata conflitante, nenhum journal de outro nonce e nenhum `dispatch_end` com
`closure` diferente de `True` depois da autoridade.

**Fronteira declarada:** `persistido` é verificação **pós-reinício**. A confirmação só
é escrita depois que o `fsync` da autoridade retornou; portanto, se ela existe, a
autoridade é durável. O que não se prova por bytes é o `fsync` do **último** registro
(por isso ele não carrega autoridade). Não se promete resistência a queda de energia.
`tx_id` leva o **instante** (`at`) como sal: duas tentativas com os mesmos
nonce/lote/tentativa/boot/itens nunca compartilham `tx_id`, e o leitor trata a colisão
com outro `tx_id` do mesmo nonce como `conflito`. **Limite declarado:** um journal e um
ledger COPIADOS de uma tentativa anterior são internamente coerentes e não têm contra o
que comparar — o sal impede colisão acidental entre tentativas, não defende contra
duplicação deliberada de arquivos (fora do modelo de falha desta rodada, que é
escrita parcial/queda/crash).
Casos cobertos: falha no `fsync` de journal, de ledger (autoridade) e do desfecho
final, linha completa pós-`flush`, linha truncada, journal alheio, `schema`/versão
inválidos, tipos errados, `itens_total` divergente, `closure="false"`, duplicata
conflitante (autoridade e confirmação), ledger sem LF final e ausência do registro
decisivo.

## C. Triestado do adaptador e reentrada (P0-2)

`e7r24_adaptador.ler_trilha` devolve `valida_sem_entrada` (False), `entrada_observada`
(True), `fonte_perdida`/`ilegivel`/`ambigua` (None). Valida `seq` contíguo, `tipo`,
`t`, `comando` e `nonce` ANTES de filtrar a operação; nonce nulo só é admitido em
`am_start`. `reentrada` no mesmo `main` é **passiva** (só lê) e devolve a decisão. A
proteção tem dois níveis: (1) a checagem de LOTE roda no início do comando, antes de
qualquer consulta ao transporte, leitura do plano, trava ou criação de diretório; (2) a
checagem por nonce roda em `dispatch_cell` antes de criar journal, trava, staging,
reserva ou `rm` — o plano já foi lido APENAS para obter o nonce (leitura de bytes, sem
comando). Com fechamento não persistido, recusa e **não limpa, não devolve reserva**. No
dossiê: reentrada em **processo novo** devolveu `indeterminado` e a segunda execução foi
recusada com efeitos novos `{'am_start': 0, 'push': 0, 'publicacao': 0, 'force_stop': 0, 'rm_de_item': 0}` e `reservas_no_ledger=1`.

Entrada, entrega, retorno e confirmação são separados por duas observações
independentes de ausência no mesmo boot (mantido da R23); nos modos de falha de trilha
(`antes`/`fsync`/`efeito`) só a ENTRADA é contada como chamada — nunca o efeito.

## D. Guarda e validade do ato

`Guarda` relê o documento do ato de autorização **do disco** depois do I/O e da
intenção, guarda a expiração e o **último teste local** (só relógio) compara ato,
janela e lease. Expirar só o ato, com janela e lease válidos, recusa com motivo que
nomeia o ato (`{'solicitada': False, 'confirmada': False, 'emissoes': 0, 'motivo_recusa': 'recusa no ponto de efeito: guarda do ponto de efeito recusou: ato de autorizacao invalido: autorizacao fora da validade (concedida 2026-11-22T09:00:00-03:00, expira 2026-11-22T09:30:00-0300, agora 2026-11-22T10:00:00-0300)'}`).

## E. Consolidação no mesmo `main` (sem reabrir a geometria)

Cenários reexecutados em raiz nova, todos verdes: A (1 reserva/1 COLD simulado,
`running`, 3 pares begin/out ancorados por ACQ, `closure=true`), D (gap de 5,7 s), G
(36,3 °C), F (`-W` pendente/120 s), N1 (sem launch), N2 (perda real pós-ACQ sem
validação/retirada), Q2 (só WAV remanescente), R (listagem inválida) e S (concorrência
de publicação). Pins da R23 preservados (CPH2747/SM8850, `e6r23/12`, ORT 1.29.0/QAIRT
v81, H1-8 `pt_br_1550` dev, `runs=1`, 1 slot até 3 forwards, T400→T400→T200, frames
400/400/129, pad 0/0/71, HTP estrito, projetor CPU, editor `int8b-blk128`, `PRESERVE`,
3 reparos desligados e 6 escopos CTC).

Bordas de 180 s desde a **entrada efetiva do launch**, com COLD+`running` antes de
120 s, amostras a ≤5 s e `timeout` nos excessos. Brutos individuais selados:

| Valor | Causa | Terminal aceito | Último `t_s` bruto | `limite.json` (sha) |
|---|---|---|---|---|
| 179.999 s | None | True | 179.999 | `979ed26f02bdcdb9` |
| 180.0 s | None | True | 180.0 | `725260b76d69c1cf` |
| 180.0004 s | timeout | False | 180.0 | `2a6e3b2087545a68` |
| 180.001 s | timeout | False | 180.0 | `2bd6e3cf8b825624` |

## F. Gates

`host_passa=True` · pendências: nenhuma.
Contagem: {"suite_focal_herdada": 29, "suite_unidades_r24": 55, "suite_limites_cli": 8, "ensaio_cenarios": 9}.
RED R23: `{"p1-fsync-autoridade": true, "p2-trilha-triestado": true, "p3-reentrada": true, "p4-ato-expira": true, "p5-trilha-antes": true, "p5-trilha-fsync": true, "p5-trilha-efeito": true, "p6-journal-ilegivel": true}`. GREEN R24: `{"p1-fsync-autoridade": true, "p2-trilha-triestado": true, "p3-reentrada": true, "p4-ato-expira": true, "p5-trilha-antes": true, "p5-trilha-fsync": true, "p5-trilha-efeito": true, "p6-journal-ilegivel": true}`.
Custódia R14–R23 verificada (R23 347/347; R17 40/41). Verificador testado com **cinco
negativos EXERCITADOS** — hash divergente, manifesto ausente, caminho duplicado, bruto
obrigatório ausente e módulo ativo **forçado** fora do selo (injeção real, não
condicional). Como o verificador roda depois do manifesto, o resultado dele é selado
num segundo manifesto (`E7-R24-SHA256-verificador.txt`) que encadeia, por hash, o
manifesto principal e `E7-R24-modulos-ativos.json`; a validação DESSE segundo manifesto
fica em `E7-R24-cadeia.json`, a folha da cadeia (que, por construção, não pode estar
selada no manifesto que valida).

## G. Limitações

- Nenhuma leitura/operação de campo; adaptador, transporte e relógio são o dublê.
- Custo/deriva de ACQ no aparelho e equivalência epoch↔BOOTTIME seguem hipótese.
- Em campo, a trava só exclui cooperantes; `force-stop` é por pacote e sem atomicidade.
- O adaptador de produção precisa expor a trilha durável (`seq`/`tipo`/`nonce`) para a
  prova de entrada; sem ela a chamada é indeterminada (nunca 0 nem 1).

## H. Próximos passos (nada autorizado nesta sessão)

F10.01/.02 parciais; F10.03–.08 não executadas; fonte→build parcial; `config_id`
confirmatório não congelado; F01 fora de escopo (886 forwards projetados, 202 revisões
pendentes). **PC verde não autoriza campo:** qualquer medição ACQ/ambiente exige ordem
escrita separada; nenhuma leitura no aparelho está autorizada.
