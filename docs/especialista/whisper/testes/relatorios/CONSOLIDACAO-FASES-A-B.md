# CONSOLIDACAO FASES A+B — Whisper no SIG Android (T01–T10, rodada T10 host-only)

Rodada T10 · puramente host/documental, 100% host, sem adb, sem tocar T01–T09b, sem git write.
Consolidador: `scripts/t10_consolidar.py` (PASS 47/47 em `evidencias/T10/t10_consolidar_checks.txt`).
Fontes seladas lidas do disco (ledger + 9+ CSVs oficiais + checks R1 T08/T09/T09b).
Formato espelha `CONSOLIDACAO-FASE-A.md` §§1–2.

Estado da campanha: Fase A consolidada (T01–T05); Fase B parcial (T08 ORT velocidade,
T09 branco/live/texto/VAD, T09b oraculos/paridade/silencio/texto). T02/T03 entregues,
aguardam revisao formal do especialista (sem parecer selado). Producao nunca validada.
Lab != producao, sempre.

Seccao B (device) BLOQUEADA por ADB: PJA110 100.114.88.45:5555 `unauthorized` em
2 tentativas (02:30 BRT 28/11/2026); CPH2747 presente mas proibido para Whisper.
2 pulls turbo T09b seguem pendentes no aparelho.

---

## 1. Velocidade x Qualidade (consolidado T10)

Benches: `benchmarks/BENCH-WHISPER-T10-VELOCIDADE.md` (151 linhas) e
`benchmarks/BENCH-WHISPER-T10-CONFORMIDADE.md` (44 linhas).

- Grupos: 115 grupos N>0 + 2 NAO_MEDIDO explicitos = 117 grupos totais
  (`VELOCIDADE.csv`); N por motor (grupos com N>0): ORT 75, WCPP 40.
- Checks de precedencia (lidos do disco): T08 PASS 17/17, T09 PASS 9/9, T09b PASS 10/10.
- Consolidacao: 47/47 checks PASS; 18 testes OK (controles + varreduras + joins).
- Medianas-ancora T10 (citacao exata):
  - WCPP `base/cpu -> CPU / F-CURTO / padrao / fria` N=9: RTF 0.495, WER 0.526
    (origem T01 + T02; t_load_med 295, t_tr_med 5981, t_tot_med 6232).
  - ORT `whisper-base / CPU -> CPU / CURTO / arquivo-headless / quente` N=5:
    RTF 0.095, WER 0.263 (origem T08; t_load_med 0, t_tr_med 1143, sessao_provada).
- Regras T10 aplicadas: warmups/invalidos/duplicados/parciais fora das medianas
  (mantidos no ledger); inferencia x e2e em colunas distintas; cache de sessao
  provado x processo reaproveitado; threads reais ORT = NAO_MEDIDO (nunca estimado).
- Exclusoes das medianas (ledger): T01 status!=PASS 3 (RECUSADO OpenCL turbo);
  T02 BLOQUEADO 2 + RECUSADO 14 + warmup 29; T08 controle 1 + warmup 24.
- Leitura: ORT quente com sessao provada e o melhor RTF do corpus (0.095 base/CPU
  CURTO); WCPP arquivo frio recarrega sempre (produto libera modelo ao fim do job,
  218/218 T02) — sem "quente" por reuso de contexto. Vulkan ganha em base/small/turbo
  no curto (Fase A); tiny CPU ainda vence no curto. `threads=8` clampado p/ 7;
  tiny satura em 4–6. OpenCL vetado (DEF-WCPP-006). v3Turbo ao vivo inviavel
  (RTF ~15x, DEF-WCPP-012). F-LONGO dilui t_load (RTF cai ~metade vs curto).
- VAD: perfil com `strategy_desc` provado por rep; `balanced` nao prova
  texto/cauda/descarte; WER sem B0 equivalente nao da delta; C1/C5 com bytes
  diferentes = descritivo.

## 2. Texto x UX (oraculos, branco, paridade ORT)

- Oraculos T03 (texto/arquivo): 70/97 passos (estavel Fase A; sem revalidacao T10).
- Branco T04 (microfone branco): 22/22 `clipboard==tela` (DENTRO integridade).
- ORT parciais: DEF-WCPP-007 parcial no ORT (S04: tela limpa + clip sentinela +
  novo job OK; resumo/export pos-limpar nao medidos — gap de instrumento);
  DEF-WCPP-008 parcial no ORT (S06 v3Turbo CPU: tela restaurada pos-recreate,
  job sobreviveu background/foreground; lastSession/Export pos-recreate e
  background com job LONGO sem prova nova — mesma barreira da T09).
- DEF-WCPP-009/010 nao revalidadas no ORT (S08/S09: texto integro por rota 3/3;
  lastSession/export/output_file_name nao medidos no runner — gap de instrumento).
- Paridade ORT (T09b S2): semente de paridade != DEF-ORT-002 (nao confundir);
  DEF-ORT-004 loop deterministico tiny x CPU x F-PAR-B reproduzido 2/2 no ORT.
- Rotulo `Hardware: indisponivel` (DEF-ORT-006) != roteamento: 100% das rotas ORT
  medidas com motor provado por recibo `ort-route-*`, so o rotulo mente.
- ORT-007 candidato causa aberta (live NPU v3Turbo nao inicia em fixture longa;
  a confirmar na T10 com motivo+escopo+roota).
- Validacao futura em producao: so definida, nunca executada. Lab != producao.

## 3. Conformidade §6.4.1 (por rep, com VAD provado)

Bench: `benchmarks/BENCH-WHISPER-T10-CONFORMIDADE.md` (Totais N=269).

- 269 linhas por rep (+planejados NAO_MEDIDO): DENTRO 2, FORA ~213, NAO_MEDIDO ~54
  (ordem de grandeza T10; vide tabela por motor x hw_pedido x modelo no bench).
- Regra de agregacao §6.4.1 (verbatim do bench): violacao comprovada -> FORA;
  sem violacao mas sem evidencia -> NAO_MEDIDO; DENTRO so com todos os gates
  demonstrados. `balanced` nao prova texto/cauda/descarte; WER sem B0 equivalente
  nao da delta; C1/C5 com bytes diferentes = descritivo.
- B0 (T04 agregada + T09 por rep): referencia de delta, sem classe;
  dwer_provado=False sem B0 equivalente.
- Turbo HYBRID com htp-cpu comprovado: ADMITIDO (DEF-ORT-003/007); replay so com
  motivo+escopo+roota. Recusa por desenho e BLOQUEADO anti-wipe na coluna motivo
  (ex.: Bloco 7 turbo, S07 kill-9).
- Controles negativos (todos REJEITADO como prova — OK 6/6):
  CN1 cpp-com-recibo-ort (troca INVALIDA), CN2 ui-inf-sem-recibo (motor NAO provado),
  CN3 npu-pedido-cpu-efetivo (DIVERGENCIA fallback), CN4 saida-vazia-job-nao-exec
  (NAO_MEDIDO), CN5 aa-nao-detecta-stale (frescor NAO provado), CN6
  balanced-sem-meio-fala (NAO prova cauda meio-fala).
- Varreduras: NPU pedido/CPU efetivo = 1 linha (com motivo fallback, nenhuma
  mascarada); branco/live ORT so contam motor_ort com recibo ort-route
  (T08 138/138, T09 186/186, T09b 75/75). Mismatches explicitos = 0 (nunca dobrados).

## 4. Limites e nao-afirmacoes (o que a T10 NAO prova)

- Turbo-NPU 0/8 ambiente (Bloco 7: sem condicao de medida; recusa por desenho).
- Threads reais ORT = NAO_MEDIDO (coluna nunca estimada; headless =
  processo_reaproveitado_sem_prova salvo sessao_provada com cache_hit=True).
- T02/T03 aguardam revisao formal (CSV/JSONL + erratas T03/T04 valem como insumo,
  nao como parecer).
- Producao nao validada (validacao futura so definida, nunca executada).
- Lab != producao sempre (fixture/headless/runner nao equivalem a campo).
- Sem celula device na T10; B1/B2/B3 BLOQUEADOS (ADB unauthorized). Nenhum
  T02/T08/T09 repetido na T10. Zero publicacao, zero dado de producao.
