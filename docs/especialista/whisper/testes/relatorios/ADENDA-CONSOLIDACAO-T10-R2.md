# Adenda R2 à consolidação A+B (erratas R1-1 a R1-5 + totais corrigidos)

Derivada de `revisoes/REVISAO-WHISPER-TESTES-T10-R1.md`. Não edita nenhum selado; corrige
o instrumento (`scripts/t10_r2_consolidar.py`, testes, matrizes R2). Lab ≠ produção.
Todas as contagens abaixo saem das estruturas calculadas pelo script (checks 66/66).

## Errata R1-1 — classificação §6.4.1 fiel (sem rebaixar FORA, sem hardcode)

- `eh_pesado(motor,hw_efetivo,modelo_canon)` corrigido sem substring falsa: ORT pesado
é somente CPU puro com small/turbo/v3 (nunca NPU->CPU/HYBRID, rápido conforme
`t09_analisar.py:262-267`); WCPP pesado é CPU com small/turbo e turbo Vulkan (conforme T04).
Coluna `classe_motor` explicita `rapido` vs `pesado` por linha.
- Limites aplicados por classe (tabela §6.4.1 do plano):
rápidos TTFT≤3000, D50≤2500, D95≤4000, lag≤4000, idx≤2, stop≤3000;
pesados TTFT≤5000, D50≤4500, D95≤7500, idx≤3, stop≤6000, lag sem teto (exige série/não-deriva para DENTRO).
Ambas: perdidas==0, balanced==true, committed==0, churn<0.25, CAUDA_PERDIDA/PARCIAL→FORA,
DWER>+1,0pp pareado→FORA, divergência NPU→CPU ou HYBRID-menor→CPU→FORA.
Desempate: violação provada→FORA (com NAO_MEDIDO visíveis); senão gate sem prova→NAO_MEDIDO;
DENTRO só com todos provados. Removidos `if rid==...` hardcoded; apenas quarentena QAR
`b6-retry-tiny-cpu-c4` por política explícita de proveniência.
- Efeito medido: R1 EXEC FORA 136 / NAO_MEDIDO 82 → R2 EXEC FORA 194 / NAO_MEDIDO 24
(+QAR 1). As 49 execuções rebaixadas voltam a FORA pelas regras gerais, mais rápidos
com TTFT/D_UI/lag/stop além dos tetos de rápidos. `b4-small-cpu-c1-r1/r2` cai em
NAO_MEDIDO e `b6-turbo-npu-c4` em FORA pelas regras gerais (sem hardcode).

## Errata R1-2 — IDs canônicos únicos + Markdowns 100% gerados

- `BENCH-WHISPER-T10-R2-CONFORMIDADE.csv`: `id_canonico` inclui `run_id`+`rep`+bloco/cena,
motor, hw pedido/efetivo, modelo, fixture e VAD; check `len(set)==len(rows)` 219/219
(0 duplicatas em 219). EXEC 218 + QAR 1; B0 e PERFIS só referência/enriquecimento.
- `BENCH-WHISPER-T10-R2-VELOCIDADE.csv`: `id_canonico` inclui perfil+threads+origem/estrato;
101/101 únicos (0 duplicatas). Suplemento branco separado com 78 medições (Parar→resumo).
- `BENCH-WHISPER-T10-R2-CONFORMIDADE.md` 100% gerado: resumo motor×hw pedido×hw efetivo×modelo
com N_exec/DENTRO/FORA/NAO_MEDIDO/QAR, população EXEC/QAR/REF/ENR/PLAN, controles A3 com
listas nominais e detalhamento b4/b6. Zero número literal chumbado.
- `BENCH-WHISPER-T10-R2-VELOCIDADE.md` 100% gerado: tabela por estrato E1/E2/E3 com timer
original de rtf por fonte (T08 `t_total_ms/dur`, T01/T02 `t_transcribe_ms/dur`), mediana/min/max
e N válido por métrica, WER/CER com wer_n/cer_n/n_ref_med, preferência vs threads reais,
negativas/exclusões fora das medianas e tabela de comparações equivalentes (mesmo estrato,
mesmo cronômetro, mesma fixture; ORT E3 quente×WCPP E1/E2 fria não é speedup).

## Errata R1-3 — zero check True + A3/A5 sobre dados reais

- Zero `check(..., True, ...)` e zero tautologia (`>=0`, `in {}`) em `t10_r2_consolidar.py`;
toda linha PASS/FAIL vem de condição falseável sobre dados/artefatos (66/66).
- `htp_cpu_comprovado`: lê `motor_ort==True` + chunks htp/htp-cpu>0 do CSV T09 (9 reps
`b4-turbo-hybrid-*` COMPROVADO); CSV, MD e checks consistentes (FORA:LAG por prova própria).
- A3 UI-inf: JSONs `evidencias/T09b/09-silencio/` branco/vermelho → 12 IDs publicados em
`listas-a3.md` com rota=NAO_MEDIDO (sem crédito). S02 3 IDs com passo B CPP+recibo ORT
rejeitados; 14 replays inconclusivos listados; 1 vazio `b8-s07-r1` BLOQUEADO anti-wipe;
2 grupos A/A inconclusivos.
- A5 T08 `fonte_jsonl`: resolução recursiva sob `evidencias/T08/` 139/139 em disco com
caminho real registrado. A5 `verificar_manifesto`: resolve `app/...` e `docs/...` da raiz,
`MANIFESTO-T09b.sha256` 34/35 +1 divergente (`INDEX.md` global) e 0 ausentes.
- `trilha-entrada.jsonl`: 398 vínculos (219 conformidade + 101 velocidade + 78 suplemento)
com recibo/motor_provado ou `NAO_MEDIDO (motivo)`, T04 0/1 normalizado para CPU/Vulkan
com originais preservados, path+SHA-256 da origem.

## Errata R1-4 — testes de integração RED→GREEN pela pipeline real

- `scripts/t10_r2_consolidar.py` expõe `executar_pipeline(bench_dir,evid_dir,manif_dir,
out_bench_dir,out_evid_dir)`; testes usam `tempfile.TemporaryDirectory`, sem tocar reais.
- `scripts/t10_r2_consolidar_test.py`: 12 testes de integração copiam recorte real para tmp,
aplicam mutações (i)-(vii) + R1-1..R1-3 (duplicata, b4→FORA, S02 faltante, UI-inf incompleto,
balanced quebrado, F-LONGO fantasma, branco extra, oráculos extra, teto pesado em rápido,
vel duplicata, htp quebrado) e provam RED (rc!=0 ou check FAIL) e GREEN (reais rc==0,
66/66, 0 `check True`). Nenhum assert tautológico.

## Errata R1-5 — adenda do plano (ver ADENDA-PLANO-CORRECAO-T10-R2.md)

- Tabela e fichas completas para 21 fichas (DEF-WCPP-001..014, DEF-ORT-001..007) alinhadas
ao `INDICE-DEFEITOS.md`, sem duplicar entre O1/O2/O3, com errata das 5 fichas trocadas
do `PLANO-CORRECAO-WHISPER.md` e decisões da revisão T10 preservadas.

## Totais corrigidos R2 (gerados)

| Matriz | Legado T10 | R1 | R2 |
|---|---|---|---|
| Velocidade (arquivo pronto) | 117 grupos (incl. 27 branco + 1 fantasma) | 101 grupos + suplemento 78 | 101 grupos + suplemento 78 (ids únicos 101/101) |
| Conformidade | 269 linhas: DENTRO 2 / FORA 194 / NAO_MEDIDO 73 | 219: FORA 136 / NAO_MEDIDO 82 (+QAR 1) | 219: FORA 194 / NAO_MEDIDO 24 (+QAR 1) |
| DENTRO | 2 (falsos b4) | 0 (estrito) | 0 (estrito; todos sem série/cadência vinculada) |
| Replays admitidos | 14 (string não vazia) | 0 (14 INCONCLUSIVOS) | 0 (14 INCONCLUSIVOS, listados) |
| UI-inf creditados | 0 listados | 12 listados, sem crédito | 12 listados, sem crédito, rota NAO_MEDIDO |
| Checks | 47/47 (2 True fixo) | 57/57 (9 True fixo restantes) | 66/66 (0 True fixo, 0 tautologia) |
| Testes | 18 (sem pipeline) | 17 (sem pipeline) | 12 integração RED→GREEN via pipeline real em tmp |
