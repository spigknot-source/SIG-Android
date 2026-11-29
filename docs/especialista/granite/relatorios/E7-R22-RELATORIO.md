# E7 R22 — guardas de ponto de efeito, durabilidade e provas offline

**23/11/2026 · F10 · revisão de ordem `20261123.6` · tentativa `E7-R22-20261123` · status `parcial` (só PC).**

Rodada **100 % offline**: zero ADB real (inclusive leitura), zero janela/trava real, zero
reserva, launch, `forward`, `force-stop` ou retirada reais; nenhuma autorização pedida,
nenhum `verify`, rebuild/troca de APK, CPU REF, C86, E6 R26, F2, F01, SIG ou publicação.
Nenhuma árvore, selo, ledger ou trava antiga foi tocada — os selos R14–R21 foram
conferidos **antes e depois** e os R14–R21 continuam idênticos, com a única anomalia R17
já documentada (`red-green-r17-execucao.txt`, esperado `13b39d12…`, atual `971f7b13…`).

Base: cópia do código final R21 em `build/E7-R21-resultados-20261123/host`, preservada
integralmente em `build/E7-R22-resultados-20261123/host/r21-preservado/` para o RED.
Todo o trabalho foi feito na árvore nova `build/E7-R22-resultados-20261123/host`
(módulos `e7r22_*`), sem tocar no R21.

## 1. O que chegou ao mesmo `main`

**Um `main`, um supervisor.** Todas as provas chamam `e7r22_driver.main(argv, injecao=…)`
— o mesmo ponto de entrada da CLI — com transporte (`fake_bancada_r22`, que executa o
produtor de shell real em bash sobre árvore falsa), relógio virtual, coletor e caminhos
injetados. Nenhum cenário usa adaptador alternativo, transporte real ou relógio real
(varredura `sem_adb_real` verde).

| Prova | Resultado R21 (cópia preservada) | Resultado R22 |
|---|---|---|
| nominal A (1 reserva/1 COLD) | verde | **verde**: 1 `am start -W`, 0 paradas, 3 `begin/out` ancorados, coleta completa, retirada provada, `closure=true` |
| p1 último quadro AUSENTE | `am force-stop` emitido | **0 chamadas de efeito**; journal `pedido,latch,recusa_guarda` |
| p1 nonce divergente | 1 `entrega`, parada "confirmada" | **0 chamadas**; recusa por nonce observado ≠ congelado |
| p1 janela expira na leitura | `am force-stop` emitido | **0 chamadas**; janela revalidada depois do I/O |
| p2 janela expira ao voltar do probe | 2 pushes + 2 publicações | **0 push/0 publicação/0 limpeza** |
| p3 `fsync` da reserva falha | reserva devolvida como sucesso (rc=0) | `LedgerNaoDuravel` propagada; 0 `am start`; sem `dispatch_start` |
| N2 histórico (ACQ íntegro) | fecha nominal e fabrica `rc=1` | **RED nomeado** (`p4-n2-atual`, código R21 preservado) |
| N2 real (perda da ACQ posterior) | aceitava o mesmo nominal | `rc=1` real, terminal observado, célula **não** validada, `closure=false`, 0 retirada de nominal |
| N2 variantes | — | boot/RC divergente numa borda → inválido; validade vencendo na ACQ pré → 0 `am start` |

## 2. Efeitos observados (versus intenção)

- **Contenção**: a única chamada de efeito passa por `e7r22_guarda.Guarda` (ato
  explícito, janela absoluta, endpoint/serial, tentativa/lote/nonce, token e lease,
  posse demonstrada). Ordem fixa: locais → **I/O de identidade/journal** →
  revalidação → últimos testes locais. Contenção exige **presença estrita**
  (`presenca == presente`), PID único, starttime e **nonce do próprio job lidos do
  START** (`e6r1-bench-start.json` passou a ser enquadrado na consulta de identidade —
  na R21 ele não era lido). Ausente/ambíguo, nonce trocado, lease revogado, leitura
  que consumiu a janela ou timeout ⇒ **0 chamadas**. Em D/G reais, com posse
  comprovada, o caminho mantém 1 chamada efetiva falsa e duas ausências posteriores
  independentes no mesmo boot (não exercitado nesta rodada: sem aparelho).
- **Contrato de validade documentado** (`e7r22_guarda`, cabeçalho): não há atomicidade
  de `force-stop` por pacote; a exclusão mútua depende da trava por serial (um dono por
  aparelho); documento em memória não é revogação observada — a guarda relê
  janela (com `expira_em` contra o relógio autorizado, que a R21 não comparava) e o
  lease/token da trava em três pontos; journal ilegível recusa o ato.
- **Intenção ≠ entrega**: `e7r22_parada` separa `pedido` (durável), `recusa_guarda`,
  `chamada` (registro durável imediatamente antes do adaptador), `entrega` e
  `entrega_indeterminada`. `emissoes` conta **`chamada`**, nunca `pedido`; recusa na
  guarda não vira "entrega incerta"; reinício reconstrói o latch e não reemite.
- **Staging**: guarda antes de cada `mkdir`, probe, push, publicação e limpeza; sonda
  `set -C` em nome exclusivo do nonce da tentativa (sem `rm` de nome fixo); se a
  validade expirar após o probe, 0 pushes/publicações/limpezas e pendência sem retry.
  `set -C` não é tratado como publicação atômica — SHA remoto conferido depois.
- **Retirada**: posse por observação estrita (presente só se for o do job; ausente só
  com leitura íntegra, mesmo boot e política do artefato demonstrada), guarda antes de
  **cada** `rm`, bytes arquivados + SHA independente; falha de um item não apaga o
  outro; falha ⇒ `retirada_pendente`, `closure=false` no meta **e** no ledger.

## 3. Persistência provada

- `e7r7_ledger.Ledger.registrar` falha **fechado**: `flush`+`fsync` e, em `OSError`,
  `LedgerNaoDuravel` — o chamador para antes do efeito (reserva: 0 `am start`).
  Leitura após reabertura prova o commit; truncamento numa cópia levanta
  `LedgerIlegivel`. **Não** se promete resistência a perda física, nem recuperação por
  retry/limpeza. Limite medido e registrado: a linha do evento chega ao arquivo pelo
  `flush` antes do `fsync` falhar; ela não é dada como commitada, e remover a linha
  seria "limpeza" (proibida nesta rodada).
- `e7r22_parada` propaga falha de journal (`PersistenciaNaoDuravel`); nenhum
  `except …: pass` em commit decisivo.

## 4. Limites na CLI (relógio injetado + supervisor real)

`tests/test_e7r22_limites.py` (7 testes, 8 subtestes, todos pela CLI):

- **fim→fim 5 s**: 4,999 / 5,000 seguem e chegam ao terminal; 5,0005 / 5,001 param com
  `limite_amostra`. Falha real encontrada e corrigida: `Cadencia.registrar` aceitava
  `intervalo <= limite + 1e-9` e o driver R21 decidia por `round(t_s,3)` — 5,0005 s
  "desaparecia". Agora a decisão é em float cru, com o bruto preservado
  (`intervalo_entre_amostras_bruto_s`); arredondamento só na apresentação.
- **H1 já em `running` aos 179,999 / 180,000 / 180,001 / 180,0004 s**: as duas primeiras
  não param, as duas últimas param com `timeout` (o excesso de 0,4 ms não desaparece no
  arredondamento). A borda de 180 s é provada no mesmo `sup.decidir`, com os débitos
  reais da execução (amostras, atrasos, alarmes, custo, margem do comando) — fato
  nomeado: a decisão por prazo de célula não consome a acumulação de débito.
- **F separado**: `-W` pendente agendado para 181 s ⇒ recusa pelo `LAUNCH_MAX` de
  120 s, 1 emissão, sem terminal.
- **ACQ pré-emissão** medida antes do launch (ordem no adaptador) e prazo pelo saldo
  real, sem piso.
- **36,3 °C concorrendo com `done`** ⇒ causa `termica`; **coletor morto** ⇒ causa
  `coletor`; **N1** sem ACQ pré ⇒ 0 launches.

## 5. Custódia, mapa e verificador

- Mapa `cenário → bruto → SHA-256 → função → gate` em `E7-R22-MAPA.json` (23 cenários,
  brutos de cada `run_meta`, `monitor`, ACQ, `PRE-VOO`, `STAGING-DESTINO`, `PARADA`,
  `RETIRADA-CELULA`, planilha/START/ENV/progresso/recibos/log, ledger e journals).
- Verificador testado com os quatro negativos exigidos: hash divergente, manifesto
  ausente, caminho duplicado e **módulo ativo fora do selo** — cada um reprova com o
  motivo nomeado, e o manifesto real aprova.
- Selos R14–R21 antes × depois iguais (R17 40/41, anomalia histórica intacta).
- Reinício: segunda passada em raiz nova (A/L/K/N2) com os mesmos valores estáveis.

## 6. O que não foi feito

- F10.01/.02 **parciais** (só PC); F10.03–.08 **não executadas**; ligação fonte→build
  **parcial**; `config_id` confirmatório **não** congelado; F01 segue com **886
  forwards** projetados e **202 revisões** humanas pendentes.
- Vinculação epoch↔BOOTTIME, precisão e custos **no aparelho** seguem **não medidos**;
  a hipótese do contrato ACQ permanece explícita e não foi confirmada.
- O receptor de produção, a cronologia física da contenção e a atomicidade de
  `force-stop` não foram exercitados.

## 7. Próximo passo (proposta NÃO executável)

Próxima verificação **somente leitura** no aparelho, em ordem futura e **separada de
qualquer sonda neural**, condicionada a autorização expressa nova: (1) confirmar trava
livre e boot; (2) medir a fonte ACQ (duas leituras ≥ 20 s, offset e largura no aparelho);
(3) medir custos de consulta e de `pidof`/`proc` no mesmo boot; (4) só então a proposta
de célula, com autorização escrita exclusiva. **Sem `verify` e sem launch neste plano.**

**PC verde não autoriza campo.**
