# Granite E7 R43 — a residência paga o tempo, mas estoura 3 GiB

**25/11/2026 · F10 · tentativa `E7-R43-20261125` · status: concluída para revisão (coleta focal completa; triagem reprovada por memória).** Janela confirmada pelo Gustavo; OnePlus 15 CPH2747 com AC, trava cooperativa exclusiva e o APK `e6r23/12` com SHA conferido. 6 lançamentos, 12/12 WAVs concluídos, 0 falhos, 0 retries. [Parecer R42](<../pareceres/PARECER-E7-R42-20261125.md>) · [Ordem R43](<../prompts/PROMPT-GRANITE-E7-R43-20261125.md>) · [Tempos](<../evidencias/E7-R43/E7-R43-TEMPOS.csv>) · [Paridade](<../evidencias/E7-R43/E7-R43-PARIDADE.csv>) · [Ledger](<../evidencias/E7-R43/E7-R43-LEDGER.json>)

## 0. Abertura — a triagem em uma frase

| Pergunta | Resposta |
|---|---|
| **A residência mede ganho no WAV de 40 s?** | **Sim, e grande.** Mediana pareada B1×A no segundo WAV: **+27,74%** (par 1: **+27,08%**; par 2: **+28,39%**), mesma direção nos dois pares, **ciclo dos dois WAVs sem penalidade** (+23,49% e +22,34%). Acima da triagem de 20%. |
| **De onde vem o ganho?** | **Da residência, não da remoção da sonda.** B1−B0: **+28,35% / +28,63%**. B0−A (tirar sonda/purge T200): **−1,77% / −0,33%** — sem ganho de tempo algum. |
| **A residência é comprovada?** | **Sim, por identidade de sessão.** B1 abriu o editor **1 vez** e não o fechou nos dois WAVs (sessão 2 atravessa tudo); A e B0 abriram **4** e fecharam **3** (sessões 2/4/6/8). Mesmo PID não foi usado como prova. |
| **Passa em memória?** | **Não.** Pico VmHWM de B1: **3.435,1 / 3.422,1 MiB** contra o teto de **3 GiB (3.072 MiB)** — reprovado nos dois pares. O salto é **+979 MiB** num único ponto: a abertura do encoder t200 com o editor residente. |
| **Paridade** | **Exata** nos 12 WAVs: mesmo SHA de texto (`e268a466…`), mesmo SHA de CTC (`2f835924…`), mesma assinatura de geometria de trechos (`2219bbb8…`), 7 trechos / 640.000 amostras cobertas / 0 lacunas / 538 caracteres. |
| **Medido / estimado / bloqueado** | Medido: tudo acima, nos dois pares. Estimado: nada. Bloqueado: nada — nem curto, F01 ou HTP foram repetidos. |

**Decisão:** a hipótese de residência do editor **é encerrada por memória**, não por desempenho — o tempo passou em todos os critérios, o teto não. Perfil devolvido abaixo para a próxima otimização; HTP do editor, 4-bit, Vulkan, E8 e E9 permanecem fechados.

## 1. Portão — fechado em janela confirmada

| Item | Verificação |
|---|---|
| Janela | Confirmada explicitamente pelo Gustavo nesta sessão ("pronto, pode começar"). |
| Aparelho | OnePlus 15 CPH2747 `100.108.27.64:5555`, único alvo; o PJA110 (Whisper) não foi usado. |
| AC | `AC powered: true` antes e depois de **todos** os 6 blocos. |
| Térmico | Bateria **35,6–36,0 °C** no início de cada bloco (≤36 °C); diferença máxima entre braços do mesmo par: **0,4 °C** (limite 2 °C); `thermal_status=0` sempre; sem necessidade de espera de resfriamento. |
| APK | `e6r23/12`, SHA `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4` — conferido no aparelho, sem rebuild, reinstalação ou troca de pesos. |
| Insumo | Recorte selado de 40 s SHA `2da798ea…` conferido **no host e no aparelho**. |
| Trava | `build/.travas-e7/aparelho-100_108_27_64_5555.lock` adquirida em modo exclusivo; liberada ao fim, só a própria. |
| Foco | GraniteLabActivity no topo em todos os blocos; nenhum app do usuário fechado. |
| Contrato | Omissão → `null` na célula `jobs`, `PURGE_KEEP_EDITOR` purga sem fechar, `CONTROL` T200 não contorna a guarda — tudo confirmado no snapshot E6-R23 **antes** de qualquer ADB ([Contrato](<../evidencias/E7-R43/E7-R43-CONTRATO.json>)). |

**Orçamento:** lista fechada de 6 lançamentos gerada e validada antes de qualquer ADB (validador rejeita `runs=1`, múltiplas células, braço errado e excesso). Ledger final: **planejados 6 · reservados 6 · iniciados 6 · concluídos 6 · falhos 0** (12 WAVs planejados/reservados/iniciados/concluídos, 0 falhos). Um bug de sintaxe no driver falhou **antes** do primeiro ADB (nenhum WAV consumido) e foi corrigido sem impacto no orçamento.

## 2. Desenho — três políticas, uma variável por comparação

| Braço | T200 heap | Fechamento editor na descida | T400 heap |
|---|---|---|---|
| **A** — referência | `PURGE_ALL` | ligado | `PURGE_CLOSE_EDITOR` |
| **B0** — sem sonda/purge T200 | chave **omitida** | ligado | `PURGE_CLOSE_EDITOR` |
| **B1** — candidato residente | chave **omitida** | **desligado** | `PURGE_KEEP_EDITOR` |

Ordens espelhadas: **p1 A→B0→B1**, **p2 B1→B0→A**; 1 célula `runs=2` por lançamento (dois WAVs consecutivos no mesmo processo). H1 estrito T200/T400 sem fallback, projetor CPU, editor W8 CPU 6 threads, 8 s/2 s, `PRESERVE`, `bucket_swap_close_both_first=true` preservado nos três braços.

**Provas nos recibos:**

- **Trocas nas duas direções:** A registra sonda T200 (`PURGE_ALL`, `applied=true`) na descida e sonda T400 (`PURGE_CLOSE_EDITOR`, `applied=true`) na subida, nos dois WAVs. B0/B1 sem evento T200 (chave omitida → `null`), B0 com `PURGE_CLOSE_EDITOR` na subida, B1 com `PURGE_KEEP_EDITOR` **`editor_resident=true`** — o purge T400 ocorreu com o editor vivo, sem `IllegalStateException`.
- **Identidade do editor:** B1 = **1 abertura, 0 fechamentos** (sessão 2 única nos dois WAVs); A e B0 = **4 aberturas, 3 fechamentos** (sessões 2→4→6→8), com os eventos `fechando llm editor (sessao=N)` nas trocas T400→T200 e T200→T400.
- **Contadores:** editor opens/closes e encoder opens por bloco em [TEMPOS](<../evidencias/E7-R43/E7-R43-TEMPOS.csv>); purges presentes/ausentes conforme a política de cada braço.

## 3. Tempo — o ganho existe e é da residência

**Segundo WAV (WAV→texto), ms:**

| Par | A | B0 | B1 | B1×A | B1×B0 | B0×A |
|---|---:|---:|---:|---:|---:|---:|
| p1 | 41.415 | 42.149 | 30.199 | **+27,08%** | +28,35% | −1,77% |
| p2 | 41.769 | 41.906 | 29.909 | **+28,39%** | +28,63% | −0,33% |
| **Mediana** | | | | **+27,74%** | +28,49% | −1,05% |

**Ciclo dos dois WAVs (inclui carga/liberação):** A 81.253 / 79.747 ms; B1 62.170 / 61.929 ms → **+23,49% / +22,34%** — sem penalidade, pelo contrário. `load` 523–756 ms, `release` 89–125 ms, registrados por bloco.

**Onde o ganho está (stages, par 1):** o `editor` cai de **25.140 → 17.647 ms** no frio e de **26.548 → 14.650 ms** no quente; o primeiro texto do quente cai de **11.951 → 6.419 ms**. Encoder, CTC e projetor não mudam de política entre os braços.

**Atribuição:** B0−A ≈ 0 (retirar a sonda/purge T200 não muda tempo) e B1−B0 ≈ B1−A — **todo o ganho vem da residência do editor**. Pelo lado da memória, o oposto: sem o purge T200 o pico **sobe** (B0 3.046,6 / 2.820,7 MiB contra A 2.492,6 / 2.453,7 MiB) — o purge era o que segurava o pico.

## 4. Memória — o teto que reprova a hipótese

| Braço | p1 VmHWM | p2 VmHWM | ≤3 GiB? |
|---|---:|---:|---|
| A | 2.492,6 MiB | 2.453,7 MiB | sim |
| B0 | 3.046,6 MiB | 2.820,7 MiB | sim (p1 com **25 MiB** de folga) |
| **B1** | **3.435,1 MiB** | **3.422,1 MiB** | **NÃO** (3,35 / 3,34 GiB) |

**Causa raiz, localizada nos marcos de memória do log:** em B1 o pico sobe **+979 MiB num único salto**, exatamente no `fim_abrir_encoder` do **encoder t200 com o editor residente** — o processo carrega simultaneamente o editor (~750 MiB de RSS após abrir) e a nova sessão do encoder. Em A o editor **fecha antes** dessa abertura, por isso o pico fica em 2,49 GiB. PSS pontual ao fim: B1 2.204,9 / 2.200,9 MiB (dentro); o estouro é de **pico**, não de estado estável — e é o pico que julga o teto (critério da R41/R42: pico de execução completa, nunca de execução interrompida).

## 5. Decisão

| Critério da triagem | Resultado |
|---|---|
| Mediana B1×A ≥20% no 2º WAV | **+27,74%** ✓ |
| Mesma direção nos dois pares | ✓ (+27,08% / +28,39%) |
| Sem penalidade no ciclo pareado | ✓ (+23,49% / +22,34%) |
| **RSS ≤3 GiB** | **✗ 3.435,1 / 3.422,1 MiB** |
| Paridade (texto, CTC, geometria) | ✓ exata nos 12 WAVs |
| Pares válidos | 2 de 2 (triagem conclusiva, não inconclusiva) |

**Encerrar a hipótese de residência do editor.** A ordem é explícita: se o residente não passar por memória, encerra-se a hipótese e devolve-se o perfil — mesmo com ganho. O desempenho não é o problema; a **coexistência editor residente + encoder t200 aberto** é.

**Perfil devolvido para a próxima otimização:**

1. **Corpo do editor por trecho** continua dominante: **14.650 ms de 30.199 (48,5%)** no quente de B1 (A: 64%). É o maior alvo restante — mesmo com a residência poupando as reaberturas.
2. **O pico de 3,4 GiB** é o bloqueio da residência: qualquer reanimação da hipótese precisa primeiro quebrar a coexistência na troca T400→T200 (ex.: liberar parte do editor antes de abrir t200 e reabrir só o necessário) — **isso é decisão de ordem nova**, não desta rodada.
3. **O purge T200 é benéfico para memória** (−554 MiB no p1): não remover de novo; B0 mostrou que ele não custa tempo.
4. **Vedado:** HTP do editor, 4-bit ([E4 R1](<../pareceres/PARECER-E4-R1-20261120.md>)), Vulkan, E8, E9. Não repetir curto, F01 ou corte HTP.

**Não confundir:** resultado descritivo da bancada na configuração medida; não é aceite de produto. E8 exige decisão e ordem próprias; E9 permanece fora.

## 6. Custódia

- **Preservados:** R39–R42 intactos; F01 e fila de escuta inalterados; nenhum modelo trocado; raiz nova `E7-R43-resultados-20261125` usada nesta rodada.
- **Entregue em `evidencias/E7-R43/`:** `E7-R43-PLANO.json` (6 lançamentos, 12 WAVs, validado antes de qualquer ADB), `E7-R43-ROTAS.json`, `E7-R43-LEDGER.json` (6/6/6/6/0), `E7-R43-CONTRATO.json`, `E7-R43-VALIDACAO-PLANO.txt`, `E7-R43-TEMPOS.csv` (6 blocos), `E7-R43-PARIDADE.csv` (6 blocos), `logs/` (driver, execução, 6 recibos completos), `E7-R43-report.json` (schema v3, **0 erros**), `E7-R43-report-validation.txt`, `E7-R43-SHA256.txt` (**41 arquivos, report JSON na primeira linha**).
- **Limitações:** teto julgado pelo pico VmHWM de execuções completas (mesmo critério da R42); o sampler ao vivo não monitorava o VmHWM do processo — o estouro foi avaliado nos recibos após cada bloco e não interrompeu a coleta; dois pares; `loadavg` ~8 durante a coleta; B0 p1 sem folga de memória; o valor do hash de entrada não é publicado no recibo (paridade usa a assinatura de geometria de trechos).

## 7. Evidências

[Relatório JSON](<../evidencias/E7-R43/E7-R43-report.json>) · [Tempos](<../evidencias/E7-R43/E7-R43-TEMPOS.csv>) · [Paridade](<../evidencias/E7-R43/E7-R43-PARIDADE.csv>) · [Plano](<../evidencias/E7-R43/E7-R43-PLANO.json>) · [Ledger](<../evidencias/E7-R43/E7-R43-LEDGER.json>) · [Contrato](<../evidencias/E7-R43/E7-R43-CONTRATO.json>) · [Validação schema v3](<../evidencias/E7-R43/E7-R43-report-validation.txt>) · [Manifesto](<../evidencias/E7-R43/E7-R43-SHA256.txt>) · [Driver](<../evidencias/E7-R43/logs/rodar_r43.py>) · [Execução](<../evidencias/E7-R43/logs/execucao-e7r43.json>)

Devolvido para parecer.
