# E7-R19 — cronologia, posse e retirada provadas no PC; célula não validada em campo

**23/11/2026 · F10 · revisão `20261123.03` · tentativa `E7-R19-20261123` · Granite Lab.**

Status: **host pronto para parecer** (não é autorização de campo). Esta rodada corrigiu as
três fronteiras que o parecer R18 reprovou, sobre cópia isolada da R18 em
`D:/Projetos/granite-lab/build/E7-R19-resultados-20261123/host/`: (1) prova temporal com
fonte demonstrável, (2) guarda antes da primeira consulta, (3) destino/retirada sob os
atos com `closure` separado. **Zero ADB real, zero leitura real, zero janela/lock/launch/
forward/force-stop/reserva reais. Nenhuma autorização pedida; nada tocou a trava real.**

## 1. RED incontornável: o nominal R18 é recusado pela R19

| Prova | R18 (mesmos carimbos) | R19 (mesmo main/despacho) |
|---|---|---|
| `done = 1795359051980`; primeiro begin `1795359061003 ± 42 ms` | **aprovado** (`ancora` com `max(último begin, done)`, `done` comparado só a START) | **recusado** com `done_apos_ultimo_out` e `closure=false` |
| Inversão medida | — | **9.023 ms** (`red-green-r19.json`) |
| Foco da mesma classe em outro pacote | passava | reprova (componente exato) |
| Quantização/intervalo negativos | erro por segmento sem invalidar âncora | rejeitados no bruto (`rc`, ordem, finitude) |

O mesmo nominal (trace/recibo/controles R18) roda pelo parser R18 e é **aprovado**; o
cenário M o roda pelo `main` R19 e é **recusado**, ambos no PC. A prova está em
[`red-green-r19.json`](<D:/Projetos/granite-lab/build/E7-R19-resultados-20261123/host/saidas/ensaio-r19/red-green-r19.json>).

## 2. Fonte temporal: contrato ACQ, não arquivo plantado

O `e6r1-bench-anchors.jsonl` da R18 (que o APK pinado não produz) **saiu do caminho**.
A consulta do supervisor carrega a seção `ACQ`: `date +%s%3N` → `/proc/uptime` (1º campo,
10 ms) → `date +%s%3N`, com `rc` próprio, dentro da MESMA consulta e do MESMO boot. Cada
bruto é preservado em `e7r19-aquisicao.jsonl`; `e7r19_aquisicao` deriva
`offset ∈ [e0 − uptime − 10 ms, e1 − uptime]` por amostra, **intersecta** as amostras do
boot e rejeita campo ausente, não finito, negativo, ordem incerta, salto, intersecção vazia
e carimbo fora da cobertura. Não há `max(último begin, done)`, nem igualdade de durações, nem
START como calibração: START só precisa anteceder a menor borda do 1º begin; `done` precisa
ser posterior à borda **superior** do último `encoder_out`. O positivo declara os **três
trechos sintéticos** (`fixtures/FIXTURES-E7R19.md`), usa **todos** os seis carimbos
begin/out e uma única linha temporal com START, `running`, `done` e trace.
**Hipótese registrada:** deriva/passo do epoch do aparelho dentro dos intervalos não é
verificável offline; disponibilidade/qualidade da fonte **no aparelho não foram medidas**.

## 3. Guarda, destino e retirada

- **Primeira consulta sob guarda.** A CLI deixou de consultar o APK antes da trava; a
  primeira leitura de identidade acontece já sob a trava física por serial. A janela é
  documento pré-existente validado no relógio autorizado e **não é recriada/estendida** por
  `main`/`status` (o subcomando `janela` saiu). O lease da trava é conferido: token certo
  com lease expirado recusa. Pré-voo: duas amostras completas do mesmo boot ≥20 s, AC
  estável, bateria >50%, ≤36 °C, Δ≤0,3 °C, carga ≤12, MemAvailable ≥5.242.880 KiB; na
  execução, MemAvailable ≥1.048.576 KiB e VmHWM ≤3.145.728 KiB. APK `e6r23/12` pinado e os
  **insumos H1 reais** resolvidos por hash calculado no aparelho (T400/T200, projetor/editor
  e runtime da base R23): APK válido não substitui hash de insumo; pin sem prova ⇒ 0 reservas.
- **Destino de três estados.** Presente / ausente provado / indeterminado, sempre pelo pai
  exato (inclusive aninhado) e pelas duas raízes; só o segundo autoriza escrita. A
  publicação é staging da tentativa + `set -C` com **probe do mecanismo** e SHA remoto;
  destino que surge entre consulta e escrita falha fechado (cenário S).
- **Retirada provada.** Antes de cada `rm`: validade absoluta do ato, janela, token/lease e
  vínculo do item (plano selado, WAV pinado); bytes arquivados e SHA remoto. A ausência
  exige listagem íntegra (rc=0) de **cada pai**, inclusive `e7r19/inputs`, e das duas raízes.
  `rm` sem efeito (vazio, rc=0) e listagem pós-`rm` com rc=1 deixam `retirada_pendente`,
  **`closure=false` no meta e no ledger**, e o despacho retorna **não-sucesso**, preservando
  o resultado neural validado. `parada_confirmada` é estado separado, nunca `closure=true`.
  Uma única reserva durável fora do `--outdir` (1 slot, 3 forwards), contador antes de
  emitir, latch e nenhum retry.

## 4. O que passou no MESMO `main` (23/23 cenários, PC)

Nominal: **1 launch simulado, 0 paradas**, `COLD` ligado ao novo processo, `running`
observado durante a execução, 3 pares begin/out ancorados, `done` após o último out, foco
0/u0 do componente exato, coleta completa, retirada provada e `closure=true`. Negativos:
`done` sem `running`; 36,3 °C concorrendo com `done` (primeira causa térmica); gap de
**5,7 s medido** entre duas amostras completas (fins 21,0→26,7 s; é o mesmo gap que o
caso histórico R18 registrava aos 26,8→32,5 s, sem rótulo injetado); retorno
de `-W` aos **181 s** diferenciado de erro de launch; PID e lease trocados pós-launch com
**0 ações**; pin de insumo divergente e destino incerto com **0 reservas**; janela ausente/
expirada com **0 comandos**; journal ilegível; latch/slot; sem ACQ, `done` antes do último
out e foco em outro pacote (coleta parcial, “terminal observado, célula não validada”);
`rm` sem efeito e listagem rc=1 (`retirada_pendente`); destino que surge; coletor morto.

## 5. Custódia (anomalia R17 preservada)

- R18: **29/29** hashes do selo conferem. R14–R16 preservados.
- **R17: 1 hash divergente** — `saidas/red-green-r17-execucao.txt`, esperado
  `13b39d12…b86`, atual `971f7b13…f62`. A R18 chamou o runner RED com `cwd` do host selado
  R17 e regravou esse log. **Nada foi reescrito, regenerado ou resselado**; a divergência
  está documentada em `E7-R19-GATES.json` e no `red-green-r19.json`.
- Selos e brutos desta rodada foram lidos por SHA-256; o relatório JSON é a primeira linha
  do `E7-R19-SHA256.txt`.

## 6. Limites e pendências

- **Zero operações reais.** Nenhum resultado no aparelho foi observado; a célula continua
  **não validada em campo**.
- **Primeira pendência:** verificar a fonte ACQ **no aparelho** (disponibilidade, resolução
  e deriva do `/proc/uptime` contra o trace) antes de qualquer aceite de campo. Sem essa
  verificação, o gate de aceite temporal permanece segregado do gate de supervisão.
- **F10.01/.02 parciais** (só PC); **F10.03–F10.08 não executadas**; vínculo fonte→build
  **parcial** e `config_id` confirmatório **não congelado**.
- **F01** continua com **886 forwards projetados** e **202 revisões humanas pendentes**.
- H1-8 em `pt_br_1550` segue o único candidato de campo (3 forwards previstos, não
  observados). `verify`, CPU REF, C86, E6 R26, F2, SIG e publicação fora do escopo.
- A suíte histórica de coleta R18 continua **38/38** (não foi alterada); a focal R19 é
  **29/29**.

## 7. Evidências

- `docs/especialista/granite/relatorios/E7-R19-RELATORIO.md` (este)
- `docs/especialista/granite/evidencias/E7-R19/E7-R19-report.json` (schema v3,
  `Draft202012Validator` + `FormatChecker`), `E7-R19-report-validation.txt`,
  `E7-R19-GATES.json`, `E7-R19-SHA256.txt` (report JSON na primeira linha)
- brutos, código, testes e fixtures no host isolado R19 (`saidas/ensaio-r19/`,
  `tests/`, `fixtures/FIXTURES-E7R19.md`)

**Devolver para parecer. Não abrir campo, mesmo que o PC passe.** Um campo posterior exige
ordem nova com (a) autorização escrita e exclusiva da sonda neural, (b) autorização separada
de retirada do plano/WAV e de contenção do processo, (c) confirmação de que a trava do
aparelho está livre, e (d) verificação da fonte ACQ no aparelho.
