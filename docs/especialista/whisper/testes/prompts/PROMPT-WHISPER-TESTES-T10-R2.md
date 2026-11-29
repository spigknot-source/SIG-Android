# PROMPT — T10-R2 · Fechamento quantitativo e plano de correção Whisper (host-only)

Você é o executor. O parecer [T10-R1](../revisoes/REVISAO-WHISPER-TESTES-T10-R1.md) reteve o fechamento quantitativo por 5 bloqueios objetivos (**R1-1 a R1-5**). Corrija **apenas o consolidador, a suíte de testes host, as matrizes R2 e as adendas R2**, sem tocar código do app. **Sem ADB nesta rodada**, sem reexecutar benchmarks no aparelho, sem usar CPH2747. B1/B2/B3 permanecem `BLOQUEADO (ADB unauthorized na T10)` até transporte PJA110 já autorizado; não diagnosticar autorização nem pedir interação no celular. Lab ≠ produção.

## 0. Limites invioláveis

- **Selados intactos:** todos os arquivos cobertos pelos manifestos T01–T10 e `MANIFESTO-T10-R1.sha256` ficam **byte a byte intactos**. Criar somente arquivos novos `*-T10-R2*` / `t10_r2_*` e pasta `evidencias/T10-R2/`. Antes de gravar, validar no script que nenhum alvo histórico/R1 pode ser sobrescrito.
- Preservar WIP (`git status --porcelain -uall` antes e depois). Não alterar `app/`, pacotes, APKs, defaults ou dependências; sem stash, stage, commit, push, assinatura ou publicação. Nenhum teste usa áudio real.
- **Zero dado inventado e zero literal chumbado:** todo número, contagem e tabela nos `.md` deve sair diretamente das estruturas calculadas pelo script. O que não tiver fonte primária fica `NAO_MEDIDO` com motivo e caminho consultado.

## A. Correções obrigatórias no consolidador (`scripts/t10_r2_consolidar.py`)

1. **Classificação §6.4.1 fiel, sem rebaixar `FORA` nem hardcode por `run_id` (R1-1).**
   - Definir `eh_pesado(motor, hw_efetivo, modelo_canon)` sem substring falsa: no ORT, pesado é somente **`CPU` puro** com `small` ou `turbo`/`v3` (nunca `NPU->CPU` / `HYBRID`, que é rápido conforme `t09_analisar.py:262-267`); no WCPP, pesado é `CPU` com `small`/`turbo` e `turbo` Vulkan (conforme T04). Confirmar explicitamente na coluna `classe_motor` (`rapido` vs `pesado`).
   - Aplicar todos os limites da [tabela §6.4.1](../planos/PLANO-TESTES-WHISPER.md#L173-L183) separando rápidos e pesados:
     - Rápidos: `TTFT ≤ 3000 ms`, `Δ_ui p50 ≤ 2500 ms`, `Δ_ui p95 ≤ 4000 ms`, `lag p95 ≤ 4000 ms`, `idx_peak ≤ 2`, `stop_finalize_ms ≤ 3000 ms`.
     - Pesados: `TTFT ≤ 5000 ms`, `Δ_ui p50 ≤ 4500 ms`, `Δ_ui p95 ≤ 7500 ms`, `idx_peak ≤ 3`, `stop_finalize_ms ≤ 6000 ms`, `lag` sem teto de 4 s (exige prova de não-deriva/série para `DENTRO`).
     - Ambas as classes: `perdidas == 0`, `balanced == true`, `committed_reescritas == 0`, `churn < 0.25`, `CAUDA_PERDIDA`/`CAUDA_PARCIAL` → `FORA`, `ΔWER > +1,0 pp` quando `dwer_pareado == True` → `FORA`, divergência de rota (`NPU` pedido / `CPU` efetivo, ou `HYBRID` em modelo menor com fallback) → `FORA`.
   - Regra de desempate estrita: se há **qualquer violação provada** → `FORA` (mantendo visíveis no motivo também os itens `NAO_MEDIDO`); senão, se há qualquer gate aplicável sem prova → `NAO_MEDIDO`; `DENTRO` somente com todos os gates aplicáveis provados. **Remover** os `if rid == ...` hardcoded de classificação (`b4-small-cpu-c1-r1/r2` deve cair em `NAO_MEDIDO` e `b6-turbo-npu-c4` em `FORA` pelas regras gerais; apenas quarentena `QAR` de `b6-retry-tiny-cpu-c4` fica identificada por política explícita de proveniência).

2. **IDs canônicos 100 % únicos e Markdowns completos gerados de dados (R1-2).**
   - `BENCH-WHISPER-T10-R2-CONFORMIDADE.csv`: incluir `run_id` (ou `bloco/cena` + `rep` único) no `id_canonico` e verificar por check que `len(set(id_canonico)) == len(rows)` (0 duplicatas em 219). Manter `EXEC=218 + QAR=1`, B0 e PERFIS apenas como referência/enriquecimento.
   - `BENCH-WHISPER-T10-R2-VELOCIDADE.csv`: incluir `perfil` e `threads` (e origem/estrato) no `id_canonico` e verificar 0 duplicatas. Manter `BENCH-WHISPER-T10-R2-BRANCO-SUPLEMENTO.csv` separado (78 medições, timer `Parar → resumo`).
   - `BENCH-WHISPER-T10-R2-CONFORMIDADE.md` (100 % gerado): publicar tabela-resumo por **motor × hardware pedido × hardware efetivo × modelo**, com colunas `N_exec`, `DENTRO`, `FORA`, `NAO_MEDIDO`, `QAR`, além da tabela de população (`EXEC`/`QAR`/`REF`/`ENR`/`PLAN`), dos controles A3 com listas nominais de IDs e do detalhamento de `b4-small-cpu-c1-r1/r2` e `b6-turbo-npu-c4`.
   - `BENCH-WHISPER-T10-R2-VELOCIDADE.md` (100 % gerado, **zero número literal chumbado**): publicar tabela completa dos grupos de arquivo pronto (ou por estrato E1/E2/E3), declarando o **timer original de `rtf`** por fonte (`T08`: `t_total_ms / dur`; `T01/T02`: `t_transcribe_ms / dur`), mediana/min/max e `N` válido por métrica, WER/CER com contagens (`wer_n` / `n_ref` quando disponível), preferência vs threads reais, negativas/exclusões preservadas fora das medianas (`RECUSADO` OpenCL turbo, ANR `DEF-WCPP-006`, warmups/controles) e **tabela de comparações equivalentes** (somente mesmo estrato, mesmo cronômetro e mesma fixture; explicitando por que ORT E3 quente × WCPP E1/E2 fria não é speedup controlado).

3. **Eliminação total de `check(..., True, ...)` e correção de A3/A5 sobre dados reais (R1-3).**
   - **Proibido** qualquer `check(cid, True, ...)` ou expressão tautológica (`>= 0`, `in {}`) em `t10_r2_consolidar.py`. Toda linha `[PASS]`/`[FAIL]` do arquivo de checks deve vir de uma condição falseável sobre os dados lidos ou artefatos gerados.
   - Corrigir `htp_cpu_comprovado`: ler o comprovante real da execução (`motor_ort == True` no CSV T09 + `chunks` `htp`/`htp-cpu > 0` + verificação nos JSONs `evidencias/T09/` quando presentes) para não passar `recibo=''` fixo e eliminar a contradição entre CSV, `.md` e `checks.txt` nas 9 reps `b4-turbo-hybrid-*`.
   - Corrigir A3 `UI-inf`: ler os JSONs de `evidencias/T09b/09-silencio/` (ou o critério real de `t09b_analisar.py:297-307`) para identificar e **publicar a lista nominal dos 12 IDs `UI-inf`** com rota inferida não creditada (`rota=NAO_MEDIDO`), além das listas nominais dos 3 `b8-s02-*` rejeitados (passo B CPP + recibo ORT), dos 14 replays inconclusivos, dos vazios sem execução e dos pares A/A.
   - Corrigir A5 `T08 fonte_jsonl`: resolver recursivamente sob `evidencias/T08/` (comprovando **139/139** em disco) e registrar o caminho real.
   - Corrigir A5 `verificar_manifesto`: resolver caminhos relativos à raiz do repositório (`app/...`, `docs/...`) e a `docs/especialista/whisper/testes/` quando aplicável, de modo que `MANIFESTO-T09b.sha256` acuse exatamente **34/35** conformes + 1 divergente (`INDEX.md` global, snapshot preservado) e 0 ausentes.
   - Corrigir `evidencias/T10-R2/trilha-entrada.jsonl`: cobrir **conformidade (219) e velocidade (grupos/origens)**, preencher `recibo`/`motor_provado` quando disponível (ou `'NAO_MEDIDO (motivo)'`, nunca vazio mudo), normalizar `0`/`1` da T04 para `CPU`/`Vulkan` preservando o valor original, e incluir path + SHA-256 do arquivo de origem.

4. **Testes de integração RED→GREEN por mutação da pipeline real (`scripts/t10_r2_consolidar_test.py`) (R1-4).**
   - Estruturar `t10_r2_consolidar.py` com função executável `executar_pipeline(bench_dir, evid_dir, manif_dir, out_bench_dir, out_evid_dir)` (padrão = caminhos reais do repo; testes apontam para diretórios temporários `tempfile.TemporaryDirectory`, sem nunca tocar arquivos reais).
   - Escrever testes de integração que copiam um recorte real (ou os CSVs reais) para `tmp`, aplicam **mutações sintéticas** que reintroduzem cada erro **(i)–(vii)** do [prompt T10-R1](PROMPT-WHISPER-TESTES-T10-R1.md#L16) + regressões **R1-1 a R1-3** (ex.: aplicar teto de pesado em rápido, duplicar `id_canonico`, marcar `b4-small-cpu-c1-r1` como `DENTRO`, reintroduzir `F-LONGO N=0`, misturar T09-branco em velocidade, quebrar `htp_cpu_comprovado`, injetar duplicata B0/PERFIS), e **provam RED** (a pipeline retorna `rc != 0` ou falha no check específico) e **GREEN** (sobre as entradas reais da campanha sem mutação, `rc == 0` com 0 `check(..., True, ...)`).
   - Proibido teste tautológico (`assertIn` com todas as classes, `set()` local, aritmética solta ou string literal sem chamar a pipeline).

## B. Adenda completa ao plano de correção (`relatorios/ADENDA-PLANO-CORRECAO-T10-R2.md`) (R1-5)

- Publicar **tabela e fichas completas para todas as 21 fichas** (`DEF-WCPP-001..014`, `DEF-ORT-001..007`), **100 % alinhadas ao [INDICE-DEFEITOS.md](../defeitos/INDICE-DEFEITOS.md)**, sem duplicar nenhuma ficha entre ondas (`O1`, `O2`, `O3`).
- Incluir seção explícita de **Errata de mapeamento do `PLANO-CORRECAO-WHISPER.md` (T10)** corrigindo as 5 fichas trocadas:
  1. `DEF-WCPP-001`: parada meio-fala terminando como “parcial — pipeline recusou leitura” (13/17 meio-fala, 0/73 EOF), não “entrada inválida”.
  2. `DEF-WCPP-003`: rótulo ambíguo dos 3 relógios no cartão ao vivo, não “dicionário de marcadores”.
  3. `DEF-WCPP-004`: baixa qualidade PT-BR (`WER`/`CER`) de `tiny`/`base`, não “cauda de parada”.
  4. `DEF-WCPP-010`: `output_file_name` oculto após o sucesso (ponto cego), não “vazamento em 20 sessões”.
  5. `DEF-ORT-002`: `files/` root-owned → “espaço insuficiente” fictício na provisão ORT (distinta da semente de paridade do plano §9, fechada como `NAO_REPRODUZIDO NO LAB` na T09).
- Preservar as decisões da [revisão T10](../revisoes/REVISAO-WHISPER-TESTES-T10.md#L20-L25) para `DEF-WCPP-002`, `011`, `ORT-001`, `ORT-003`, `ORT-006` e `ORT-007`.
- Para **cada uma das 21 fichas**, especificar: **Onda** (`O1`/`O2`/`O3`), **Observável real** (com evidência da campanha), **RED** (como reproduzir a falha), **Positivo**, **Negativo**, **Fronteira**, **GREEN** (critério objetivo de aceite), **Regressões nos modelos menores** (quando aplicável) e **Escopo de APK** (`lab` vs `produção`).
- Manter os **6 gates obrigatórios** da campanha futura (`:app:testDebugUnitTest`, `:app:lintDebug`, `:app:assembleDebug`, `-PwhisperLab=true :app:assembleDebug`, `scripts/tests/validate-agent-harness.tests.ps1 -Quiet`, `scripts/check-module-map.ps1 -Quiet`), registrando que os gates Android são **não aplicáveis** nesta R2 host-only.

## C. Entrega, verificação e parada

Produza somente arquivos novos R2:
- `scripts/t10_r2_consolidar.py` e `scripts/t10_r2_consolidar_test.py`
- `benchmarks/BENCH-WHISPER-T10-R2-VELOCIDADE.{md,csv}`, `benchmarks/BENCH-WHISPER-T10-R2-BRANCO-SUPLEMENTO.csv`, `benchmarks/BENCH-WHISPER-T10-R2-CONFORMIDADE.{md,csv}`
- `relatorios/ADENDA-CONSOLIDACAO-T10-R2.md` (erratas R1-1..R1-5 + totais corrigidos) e `relatorios/ADENDA-PLANO-CORRECAO-T10-R2.md` (21 fichas completas)
- `evidencias/T10-R2/` (`git-status-antes.txt`, `git-status-depois.txt`, `t10-r2-ledger.jsonl`, `t10_r2_consolidar_checks.txt`, `trilha-entrada.jsonl`, `listas-a3.md`, `INDEX.md`)
- `relatorios/RELATORIO-WHISPER-TESTES-T10-R2.md` (relido do disco, sem truncamento, sem `[truncated`, com os **10 itens do §8** em `## 1.` a `## 10.`)
- `manifestos/MANIFESTO-T10-R2.sha256` (re-hash do disco após todas as gravações, validado 100 %, excluindo o próprio manifesto)

Itens obrigatórios do relatório (`## 1.` a `## 10.`):

1. Resumo executivo e veredito.
2. Estado inicial/final do aparelho e do lab; sem consulta nesta R2, informações do aparelho marcadas como não verificadas.
3. O que executou por verificação de host e respectivos status/motivo; B1/B2/B3 permanecem bloqueados (ADB unauthorized na T10).
4. Métricas e links para tabelas R2, contagens exatas por motor × hardware pedido/efetivo × modelo, classes da §6.4.1 e perfil VAD comprovado ou não medido.
5. Achados `DEF-*` (catálogo 21 fichas, errata das 5 fichas trocadas) e, separadamente, defeitos do instrumento R1-1 a R1-5 sanados.
6. Comandos e exit codes efetivamente obtidos (incluindo suíte de mutação RED→GREEN e verificação de selados).
7. Desvios, limitações e recortes retidos.
8. Confirmações: anti-wipe, nenhuma edição de produção/publicação, zero `check(..., True, ...)` e preservação do WIP/histórico (T01–T10-R1 intactos).
9. Pendências: sondas B1→B2→B3 só com ADB já autorizado; critérios para a campanha de correção futura.
10. Arquivos produzidos e manifesto `MANIFESTO-T10-R2.sha256` verificado.

Pare ao entregar R2; aguarde revisão do especialista. Não abra nova rodada de aparelho, correção de código ou publicação.
