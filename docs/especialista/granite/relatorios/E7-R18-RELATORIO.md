# E7-R18 — despacho restaurado da R15 com trava R14; só PC, campo não executado

**23/11/2026 · F10 · revisão `20261123.02` · tentativa `E7-R18-20261123` · Granite Lab.**

Status: **host pronto para parecer** (não é autorização de campo). Esta rodada restaurou
o despacho a partir de cópia do driver R15 (`e7r15_driver.py` linhas 287–508: framing,
`CadenciaAquisicao`, `sup.decidir`, prova de `running` ligado ao `COLD`) e da trava R14
por serial (`e7r10_trava.py` linhas 230–361), em cópia isolada em
`D:/Projetos/granite-lab/build/E7-R18-resultados-20261123/host/` — não partiu do
`executar_cell` da R17. Da R16/R17 trouxe só autorização por ato, destino, journal e
parser. Resultado: **zero ADB real, zero launch, zero forward, zero force-stop, zero
mutação no aparelho, zero reserva real**. Nenhuma autorização foi pedida; a trava real
`build/.travas-e7` não foi tocada; R1–R17 preservadas. Nada nesta ordem autoriza campo.

## 1. Gates da ordem, com RED (R17 preservada) e GREEN (mesmo main R18)

| Gate | RED (R17 preservada, subprocesso) | GREEN (CLI/caminho R18) | Prova |
|---|---|---|---|
| 1. Despacho pelo loop existente, guard sem injeção | `done` sem `running` fechava `done_validado/closure=true` no `main` R17; emissor chamado para PID 9999 nunca vinculado ao job | `main(argv, injecao=...)` recusa CLI sem transporte/relogio/coletor/caminhos e nunca constrói transporte real, nem com JSON válido; sem adaptador, nada de COLD/monitor/BEGIN/END/worker/identidade é inventado; nominal passa pelo `launch` + `sup.decidir`/`CadenciaAquisicao` da R15, com `argv` e módulos registrados; parser só depois do loop | `saidas/ensaio-r18/red-green-r18.json` · `saidas/ensaio-r18/ensaio-r18.json` (A, B) |
| 2. Autorização, trava, pré-voo, reserva e destino novo | trava nomeada por dono/tentativa/lote (dois lotes, duas chaves); `liberar()` apagava token alheio; pré-voos sem intervalo medido | autorização por ato (neural 1×, retirada própria, contenção própria), janela exclusiva, **mesma chave física por serial** (token divergente/expirado veda efeitos e liberação de outro dono; sem override de raiz); dois pré-voos formais ≥20 s medidos, mesmas regras, ausência estrita dupla, AC/bateria/temperatura/carga/MemAvailable; APK e pins de fato (não rótulo R23); WAV novo + plano por último, hashes independentes, sem sobrescrita; 1 slot/3 forwards, 1 launch contabilizado, sem retry | `ensaio-r18.json` (C, H2/H3, I1–I3, J, L) |
| 3. Nominal pelo mesmo `main`/despacho | retorno `-W` tardio e gap rotulado sem medição | **1 `am start -W` simulado, 0 paradas**; cronômetro/coletor na emissão, amostragem inclusive durante `-W`; COLD ligado ao novo processo + `running` com foco 0/u0 e identidade simultânea antes de `done=1/1`; 5 s entre fins válidos (sem piso), H1 ≤180 s desde a emissão, limites térmicos/energia/memória/VmHWM; `done` sozinho não é aceite | `ensaio-r18.json` (A: `launch_confirmado_s=1.4`, `primeira_running_s=1.4`) |
| 4. Aborto e retirada no mesmo handler | pedido incerto repetido; journal ilegível virava vazio; retirada sem revalidação | posse congelada (launch+START); revalidação de ato/janela/token/posse **antes** do único emissor falso, causa+pedido persistidos antes do transporte; divergência/offline/indeterminação ⇒ 0 pedidos; 2 ausências estritas posteriores no mesmo boot; journal ilegível bloqueia; parar não aceita `done`; retirada só de plano/WAV próprios com bytes arquivados e SHA; `rm`/listagem sem fechar ⇒ neural × `closure=false` separados; nunca remove trava/tarefa alheia | `ensaio-r18.json` (D–H, K) · `A/.../PARADA.json` |
| 5. Coleta sem atalhos (parser R16/R17) | recibo com `nonce`, `reason="swap"`, fronteiras `0,1`, CTC sem escopo final, texto sem hash, `warm` tolerado | recibo **sem nonce**, troca `reason="troca de bucket"` (encoder **e projetor** T400 antes de qualquer T200), fronteiras **`1,2`**, CTC nos seis pares `(chunk, encoder/final)` conciliados, texto+hash por trecho e final, `PRESERVE` sem reparos, `warm={}` compatível, `expected_forwards` só metadado; segunda leitura SHA independente; sentinelas/worker/boot sem defaults | `tests/test_e7r18_coleta.py` (38) · `ensaio-r18.json` (A coleta completa) |
| 6. Cronologia desde o 1º forward | `START.ts_ms` como âncora; âncoras ausentes aprovadas | âncoras independentes epoch↔elapsed do aparelho, mesmo boot, fonte/escala documentadas, bracketing do 1º begin, erro propagado, sem salto/ordem ambígua; foco display 0/u0 antes da menor borda possível do 1º forward, contínuo ao terminal; sem prova ⇒ **terminal observado, célula não validada** | `ensaio-r18.json` (A: erro 42 ms) · `fixtures/FIXTURES-E7R18.md` |

**Replay e formato.** O gap de **6,1 s** é medido entre fins de amostras válidas pelo
relógio injetado (amostra 1 do launch), não `falha_classe` pronta; 36,3 °C com `done`
dá a primeira causa térmica. Geometria H1-8 `pt_br_1550`: posse
`[0,128000)`, `[128000,224000)`, `[224000,233280)`; T400→T400→T200, frames
400/400/129, pad 0/0/71, duas sobreposições de 32.000. Trechos 0/1 no formato/bytes do
H1 R3; terceiro trecho e âncoras, sintéticos explícitos.

## 2. O que foi simulado, e o que não foi

- **Simulado:** transporte (respostas brutas), relógio, coletor e caminhos temporários
  injetados no ensaio A–L + K/J unitários; trace/recibo no formato do APK com trechos
  0/1 do H1 R3 e 3º trecho modelado; foco 0/u0 e âncoras sintéticas documentadas.
  Nenhuma execução neural.
- **Não executado:** qualquer ADB real, `am start`, `push`, `force-stop`, forward neural,
  troca T400→T200 em hardware, `PRESERVE` real, texto/CTC do clipe em campo, `verify`,
  rebuild/APK, áudio/modelo novo, CPU REF real, C86, E6 R26, F2, SIG ou publicação.
- **Zero** operações de transporte sem autorização/janela/trava; no positivo A, **uma
  única** chamada ao transporte falso (launch) e **zero** pedidos de parada; nos abortos
  com posse, **um único** pedido journalizado (`D`, `G`).

## 3. Provas no host

| Prova | Resultado |
|---|---|
| py_compile (despacho, ensaio, red, evidências, duble) | passou |
| suite de coleta agent-2 (formato, 34 mutações isoladas, regressões R10/R11) | **38/38** (+109) |
| ensaio integrado 16/16 (mesmo main/despacho, guard, destino, supervisão, abortos, trava/journal) | `ensaio-ok` |
| RED R17 × GREEN R18 (done-sem-running; emissor-para-PID-não-vinculado) | `red-green` (2/2 + matriz R17 rc=0) |
| gates agregados | `host_passa=true`, `host pronto para parecer` |

Contagem por operação, `argv`/imports, relógio e respostas de transporte/monitor, log de
foco/âncoras, controles, ledger/journal e diffs das mutações selados nos cenários — não
só booleanos. `host_passa` exige esses gates, não apenas a suíte.

## 4. Limites preservados (não inferir campo)

- **F10.01/.02 parciais** (só PC); **F10.03–.08 não executadas**.
- Vínculo fonte→build **parcial**; `config_id` confirmatório **não congelado**.
- **886 forwards projetados** e **202 revisões humanas pendentes** intactos.
- H1-8 em `pt_br_1550` continua o único candidato de campo (três forwards previstos,
  não observados); CPU REF, F01, matriz e publicação fora do escopo.
- R1–R17 não foram reabertas; trava real intacta.

## 5. Evidências e próximo passo

- `docs/especialista/granite/relatorios/E7-R18-RELATORIO.md` (este)
- `docs/especialista/granite/evidencias/E7-R18/E7-R18-report.json` (schema v3,
  `Draft202012Validator` + `FormatChecker`), `E7-R18-report-validation.txt`,
  `E7-R18-GATES.json`, `E7-R18-SHA256.txt` (report JSON na primeira linha)
- brutos, código e testes no host isolado R18 (`saidas/`, `tests/`, `fixtures/`).

**Devolver para parecer.** Um campo posterior exige **ordem nova** com (a) autorização
escrita e exclusiva para a sonda neural, (b) autorização separada de retirada do
plano/WAV e de contenção do processo, (c) confirmação de que a trava do aparelho está
livre. Nada nesta tentativa autoriza reexecução, `verify` novo ou mudança de APK/modelo.
