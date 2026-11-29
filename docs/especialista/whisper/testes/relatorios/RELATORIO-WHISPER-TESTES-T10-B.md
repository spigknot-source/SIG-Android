# RELATORIO-WHISPER-TESTES-T10-B — Diligências focais B1→B2→B3 no PJA110

Executor: harness (lead). Transporte autorizado PJA110 100.114.88.45:5555; CPH2747
proibido e não usado. Usuário não tocou no aparelho. Lab ≠ produção.

## 1. Resumo executivo e veredito

B1 prova em arquivo base ORT que B (DELTA-CINCO, haste delta sem bravo) substitui A
(BRAVO-TRES, haste bravo sem delta) sem MISTURA, com recibos ort-route/jobId/gen
distintos (S01 2/2 OK-HASTE). S02 ORT→CPP invalida prova de troca (passo CPP com
ort-route-…, erro de instrumento, não divergência de UI). S03 mostra que A/A não
prova frescor (STALE correto) e clipboard OK. S08 tripla conclui nas 3 rotas com
mesma fixture (frescor cross-rota NAO_MEDIDO). B2 reproduz DEF-ORT-001 gatilho B
(tiny inativo bloqueia com mensagem exata no branco) e prova ativação via arquivo
sem redownload (active base→tiny, recibos), com tiny ativo gravando; HYBRID+tiny
grava sem conversão observável na tela (hardware NAO_MEDIDO). B3: base NPU C4
honra HTP 16/16 (controle OK); v3Turbo NPU C4 2/2 sem Ouvindo (mudo, sem recibo);
C1 não executado (condição não atendida); cauda meio-fala parar/cancelar em base
NPU conclui (OK-HTP). Veredito: sondas P0 executadas com 1 FAIL esperado
(invalidação S02); nenhum PASS por texto não vazio; nenhuma ficha fechada; O1
mantida. Pare e aguarde revisão; sem correção, default ou publish.

## 2. Estado inicial e final do aparelho e do lab

Inicial (00-prevoo/, somente leitura, rc=0 em 20/20):
- PJA110 / OP5943L1, Android 13 SDK 33, SM8550; boot_id 3c9054f0-… (reboot vs T09b
  df63a671-…, novo estrato declarado, sem drift de APK).
- launcher 1.519/82 (2026-11-24), whisperlab 1.519-lab/82 (2026-11-26 13:37:05),
  .test 0/null (2026-11-27); pm-path com 2 níveis (Android 13) preservado.
- active 773ded06d55ed782 (turbo), versions 4 (773ded…, a76c7fc…, c760de…, f05b73…);
  prefs whisper.xml: ort_hardware NPU, whisper_engine_cpp true, whisper_threads 4,
  best_of 5, beam 5, resto idem.
- libsig_whisper.so e937ed6b… 64570368 B + libc++/libomp; QAIRT v1 (libQnn*,
  skels v73/75/79/81); whisper-npu/3 + float tiny/base (manifests presentes);
  ggml/ORT em files/ort-model + fixtures F-PAR-A 925ff6…/371622 B e F-PAR-B
  1fae0e…/384056 B conferidos no aparelho (diff 0 vs MANIFESTO-FIXTURES).
- files/ dono u0_a534 (10534), sem root-owned; bateria 100% 20,4 °C status 5;
  skin HAL 22,2 °C (cached 37,6 °C descartada), Thermal Status 0; df 641G livres;
  logcat -G 32M (rc=0).
Final (snapshot após B1–B3, antes do manifesto):
- active restaurado a 773ded… (turbo) via fluxo real de arquivo (b0-restaura-turbo
  S01 v3Turbo CPU, sem redownload, recibo ort-route), prefs NPU/true/4 intactas
  (diff 0 vs pré-voo). Comprovado por `run-as … cat active` + `whisper.xml`.
- Bateria/thermal finais dentro do gate (últimas células batt ~20–21 °C, HAL ~22 °C,
  ts 0). Sem wipe, sem uninstall/pm clear, sem reboot adicional.

## 3. O que foi executado, célula por célula

Legenda: OK = concluiu com recibo/terminal; OK-HASTE = OK por haste
fixture-específica; FAIL = prova inválida por regra; ERRO = sem terminal/recibo;
BLOQUEADO = gate/anti-wipe; NAO_MEDIDO = instrumento não mede (sem PASS).

B1 — texto/tela (base ORT, F-PAR-A/B verificadas):
- b1-s01-base-cpu (TEXTO S01 base CPU arquivo A→B): OK. S01-A 120c bravo/haste,
  recibo …/1 CPU; S01-B 109c delta/haste, recibo …/2 CPU; sem MISTURA; resumo
  Hardware CPU. Negativo A preenchida substituída por B provado.
- b1-s03-base-cpu (TEXTO S03 base CPU + acoes): OK (veredito runner STALE por
  A/A, correto). S03-A/B ambos bravo (mesma fixture); copiar True/igual True/120c
  sentinel substituída; share click True (payload NAO_MEDIDO); export NPE
  instrumento (NAO_MEDIDO). 6 famílias: JSONL OK, tela OK-HASTE, dump OK, arquivo
  NAO_MEDIDO, clipboard OK/share NAO_MEDIDO/export NAO_MEDIDO, cartão OK.
- b1-s02-ort-cpp (TEXTO S02 base→tiny CPP): FAIL (prova inválida). S02-A-ORT bravo
  CPU recibo ort-route; S02-B-CPP “colobravo…” com recibo ort-route-…/2 (deveria
  ser CPP sem ort-route). Invalida prova de troca; erro de instrumento, não UI.
- b1-s08-tripla (TEXTO S08 base CPU arquivo→branco→vermelho): OK (conclusão).
  Arquivo 120c bravo, branco 124c bravo, vermelho 149c bravo (live trechos=3,
  Ao vivo 13,5s sucesso). Mesma fixture (desvio §7); frescor cross-rota NAO_MEDIDO;
  cartão vermelho “Hardware: indisponível” (DEF-ORT-006).
- b0-restaura-turbo (TEXTO S01 v3Turbo CPU): OK (restauração §A.3). Ativa turbo,
  recibos, sem redownload. Não conta como B1, só restore.

B2 — mic/HYBRID (DEF-ORT-001/003):
- b2-tela-inativo (TELA active=base): OK. Branco tiny bloqueia com mensagem exata
  job False; base Gravando job True; small “pronto” job False. Vermelho tiny
  finalizada job False; base Gravando job True. Idioma auto OK. Gatilho B
  reproduzido no branco.
- b2-ativa-tiny (TEXTO S01 tiny CPU): OK. Ativa base→tiny (f05b…→a76c…), recibos
  …/1 …/2; S01-B loop “O próximo ponto é o que é…” (DEF-ORT-004). Prova ativação
  sem redownload.
- b2-tela-ativo (TELA active=tiny): OK. Branco/vermelho tiny Gravando job True;
  base/small sem job. Mesma seleção, fixture injetada, terminal Gravando (não
  transcrito; sem recibo de texto por desenho TELA).
- b2-hyb-tiny (TELA HYBRID+tiny): OK. Pref HYBRID gravada, seleção tiny, Gravando
  job True branco/vermelho; sem ROTA_INVALIDA, sem recibo hardware (NAO_MEDIDO,
  sem substituir por headless). Idioma auto OK.

B3 — turbo/cauda (orçamento limitado, térmica válida):
- b3-base-npu-c4 (LIVE base NPU C4 28s): OK-HTP. Ouvindo ok, rotas htp 16,
  backend NPU (pedido), t_total 31072ms, stop 42ms, motor_ort_provado true.
- b3-turbo-npu-c4-novo (LIVE v3Turbo NPU C4 processo novo): ERRO sem Ouvindo
  (“Transcrição ao vivo finalizada.” sem Ouvindo, sem recibo). Térmico válido.
- b3-turbo-npu-c4-reuso (repetição processo reaproveitado): ERRO sem Ouvindo
  (2/2). Mantém candidato DEF-ORT-007; sem diagnosticar leak.
- b3-turbo-npu-c4 C1: NAO_MEDIDO (não executado; condição C4 honrar NPU não
  atendida, conforme §B.3).
- b3-cauda-parar (LIVE base NPU C4 stop 10s/28s parar): OK-HTP. t_stop 10s
  durante fala, status_final Ao vivo sucesso, htp.
- b3-cauda-cancelar (mesmo ponto cancelar): OK-HTP. Status Cancelada, htp, sem
  texto reaproveitado no próprio job; sessão seguinte NAO_MEDIDO; overflow/scrollY
  /spans NAO_MEDIDO.
- Silêncio small branco CPU/NPU: NAO_MEDIDO (não repetido; T09b 28/28 já cobre;
  orçamento priorizou cauda).

## 4. Tabelas de métricas/oráculos e links

- BENCH-WHISPER-T10-B-SONDAS.csv (40 linhas) + .md (100% gerado por
  t10b_analisar.py): colunas run_id/sub/rotulo/cena/modelo/hw_ped/hw_ef/fixture/
  marker_raw/norm/haste/classe_tela/classe_clip/recibo/arquivo. Classes §6.4.1
  adaptadas: OK, OK-HASTE (haste bravo sem delta e vice-versa), STALE, MISTURA,
  TRUNCADO, BLOQUEIO_EXPLICITO, GRAVANDO, ESTADO-SEM-JOB, OK-HTP, FALLBACK-CPU
  (0 aqui), SEM-OUVIDO, RESUMO_ERRADO, CLIPBOARD≠TELA, EXPORT_STALE (via NAO_MEDIDO
  com motivo), UI_DUMP≠VIEW (0, dumps conferem), ARQUIVO≠TELA/SHARE≠TELA (NAO_MEDIDO
  com motivo), NAO_MEDIDO.
- VAD: perfil aplicado threads=4, vad_mode removido em LIVE (aplicarOrt remove);
  strategy padrão (sem perfis turbo); sem matriz de perfis por §B.3.
- Links: benchmarks/BENCH-WHISPER-T10-B-SONDAS.md (.csv ao lado); evidencias/T10-B/
  INDEX.md; t10b-ledger.jsonl (16 linhas); t10b-checks.txt (14 linhas, 13 PASS +
  1 FAIL esperado S02).

## 5. Achados e impacto nas fichas

Ver ADENDA-SONDAS-T10-B.md (sem editar seladas). Resumo:
- DEF-WCPP-002: reforço parcial (S01 sem mistura, S03 A/A STALE correto, S08
  conclui 3 rotas mas mesma fixture). Aberta O1.
- DEF-ORT-001 S1: gatilho B reproduzido + ativação provada. Mantida O1.
- DEF-ORT-003 S2: tela sem conversão observável (NAO_MEDIDO hardware). Mantida O1.
- DEF-ORT-006 S3: novo exemplo vermelho “indisponível”. Mantida O1.
- DEF-ORT-004: loop tiny F-PAR-B reproduzido (1/1). Mantida O3.
- DEF-ORT-007 candidato S2: 2× sem Ouvindo turbo C4 vs base HTP controle. Mantido.
- DEF-WCPP-001 cauda: parar/cancelar meio-fala concluem em base NPU (sem perda
  no próprio job). Contribui para O2, sem fechar (sessão seguinte NAO_MEDIDO).
- Novos defeitos: nenhum com severidade nova; S02 ort-route no CPP é erro de
  instrumento já conhecido (T09b S02), não nova ficha.

## 6. Comandos relevantes e exit codes reais

- Pré-voo somente leitura (adb -s 100.114.88.45:5555, timeout 30–60s, rc=0 em
  20/20, _exitcodes.txt): devices, getprop, boot_id, dumpsys package/pm path,
  battery/thermalservice/df, run-as ls/active/versions/prefs/nativas/qairt/
  modelos, sha256sum fixtures (F-PAR-A/B/CURTO diff 0), logcat -G 32M rc=0.
- Instrumentações (am instrument -w, timeout célula +60–180s, rc=0 em 12/12
  instrumentações; status de célula no JSON, não no rc):
  b1-s01/s03/s02/s08, b2-tela-inativo/ativa-tiny/tela-ativo/hyb-tiny,
  b3-base-c4/turbo-novo/turbo-reuso/cauda-parar/cauda-cancelar,
  b0-restaura-turbo. Pulls JSON primeiro (rc=0, validação `{` + json.loads,
  rejeita cat:/ls:/run-as:), depois logcat -d -t 30000 filtrado (T09bFLUX/T09LIVE).
- Analisador: `python …/t10b_analisar.py` → 40 rows, 13/14 PASS + 1 FAIL esperado
  (S02), exit 1 (falseável, sem True fixo). BENCH CSV/MD gerados do disco.
- Builds/instalações: nenhuma (sem runner novo, sem `adb install -r`, sem
  `connectedDebugAndroidTest` no launcher). Produção intacta.
- 6 gates do plano (§3): não aplicáveis — nenhum arquivo sob `app/` criado ou
  editado (declarado explicitamente; sem T10bOrtSondasTest.kt). Por isso sem
  `:app:testDebugUnitTest`, `lintDebug`, `assembleDebug`, `-PwhisperLab`,
  `validate-agent-harness`, `check-module-map` nesta rodada. Gates voltam na O1.

## 7. Desvios do prompt e justificativas

- S08 tripla com mesma F-PAR-A nas 3 rotas (runner histórico) vs “fontes distintas”
  §B.1.1: frescor cross-rota classificado NAO_MEDIDO; distinctness coberta por S01
  A→B. Sem novo runner para evitar gates e risco a selados; sem afirmar frescor
  indevido.
- S02 ORT→CPP mesma fixture + sem terceira perna de volta (runner histórico) vs
  “fixtures distintas” e “ida e volta”: invalidação registrada (FAIL esperado);
  terceira perna NAO_MEDIDO. Sem expandir matriz (até 3× só com suspeita positiva;
  CPP pobre sem suspeita de texto, só instrumento).
- B1 oráculos share/export/bytes arquivo NAO_MEDIDO (runner não captura payload
  sem envio nem bytes output_file; export NPE instrumento). Sem PASS nesses.
- B2 “estender a base se par tiny divergir”: par tiny bloqueio→gravação diverge
  (esperado), mas qualidade tiny pobre nos dois; base não estendida (sem divergência
  de bloqueio).
- B3 C1 e silêncio small não executados (condição/orçamento, §B.3). Sessão seguinte
  pós-cancelar, overflow/scrollY/spans NAO_MEDIDO (runner não captura).
- b1-s01-base-cpu executado 2× com mesmo run_id (segunda checagem pré-restore
  sobrescreveu JSON com novos recibos; ambos OK sem MISTURA; ledger preserva ambas;
  resto usa run_id novo). Restauração active turbo via b0-restaura-turbo (§A.3).
- ADB reconexões: 0 (transporte estável; sem `adb kill-server`/reboot/wipe).

## 8. Confirmações

- Anti-wipe: sem uninstall, pm clear, kill-9, force-stop, reboot, wipe; S07
  (kill) não executado por desenho (BLOQUEADO anti-wipe herdado).
- Zero alteração em app/src/main/**, nativas, pacotes, versões, ZIPs; sem stage,
  commit, push, assinatura, upload, publish. `git status` só mostra novos *T10-B*.
- Selados T01–T10-R2 intactos: MANIFESTO-T10-R2 17/17, T10-R1 17/17, T10 15/15,
  T08-R1 4/4, T09-R1 5/5, T09b 34/35 + INDEX (reverificados host, diff 0 no escopo
  T10-B; relatório relido do disco, sem `[truncated`).
- WIP preservado: git-status-antes.txt (1.037.294 B) → depois (antes do manifesto);
  nenhum WIP alheio tocado.
- Vacinas: nenhum PASS por texto não vazio (OK exige haste); A/A não prova frescor
  (S03 STALE); balanced não usado; UI-inf não creditada; zero `check True`;
  igualdade de recibo não confundida com frescor.

## 9. Pendências e recomendações para O1 (lab ≠ produção)

- O1 (8 fichas, sem mudar defaults sem aprovação): fechar DEF-WCPP-002 com runner
  A→B→A com fixtures distintas em arquivo/branco/vermelho + share payload sem envio
  + bytes output_file + dumps (novo runner T10b só se necessário, com 6 gates);
  corrigir S02 instrumento (CPP sem ort-route) antes de provar troca; fechar
  DEF-ORT-001 oferecendo ativação no branco; DEF-ORT-003 surfando ROTA_INVALIDA ou
  limpando pref; DEF-ORT-006 cartão = rota_efetiva.
- O2: DEF-ORT-007 com erro nomeado (nunca mudo) ou início HTP motivado; cauda com
  sessão seguinte automática; DEF-WCPP-001 com dreno provado.
- Não iniciar O1 sem autorização explícita; sem APK, sem release.

## 10. Arquivos produzidos e manifesto

- scripts/t10b_driver.py, scripts/t10b_analisar.py (0 `True` fixo)
- benchmarks/BENCH-WHISPER-T10-B-SONDAS.csv (40 linhas), .md (100% gerado)
- relatorios/ADENDA-SONDAS-T10-B.md, relatorios/RELATORIO-WHISPER-TESTES-T10-B.md
  (relido do disco, sem `[truncated`, ## 1. a ## 10. presentes)
- evidencias/T10-B/ (00-prevoo/27 arquivos + _exitcodes, 01-b1-texto/5 células +
  logs, 02-b2-mic-hybrid/4 células, 03-b3-turbo-cauda/5 células, INDEX.md,
  t10b-ledger.jsonl 16 linhas, t10b-checks.txt 14 linhas, git-status-antes
  1.037.294 B / depois 1.050.066 B)
- manifestos/MANIFESTO-T10-B.sha256 — 126/126 OK (re-hash após todas as gravações,
  validado 100% excluindo o próprio manifesto; selados T10-R2 17/17 e T10 15/15
  intactos, case-insensitive).
