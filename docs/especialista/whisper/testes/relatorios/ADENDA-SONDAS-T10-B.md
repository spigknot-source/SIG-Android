# Adenda diagnóstica T10-B — impacto nas fichas (sem editar seladas nem T10-R2)

Base: BENCH-WHISPER-T10-B-SONDAS.{csv,md} (40 linhas), t10b-checks.txt (13/14),
t10b-ledger.jsonl (16 linhas), evidencias/T10-B/01,02,03. Lab ≠ produção.
Nenhuma correção de produto, mudança de default ou release.

## O1 — integridade/roteamento

### DEF-WCPP-002 (texto exibido possivelmente não é o da transcrição recém-feita) — reforço parcial
- B1 S01 base CPU arquivo A→B (F-PAR-A→F-PAR-B, SHAs 925ff6…/1fae0e… conferidos no
  aparelho): tela_depois A 120 chars (bravo/haste), B 109 chars (delta/haste), recibos
  ort-route-…/1 e …/2 (jobId/gen distintos), sem MISTURA (B sem bravo, A sem delta),
  resumo Modelo whisper-base Hardware CPU. Classe OK-HASTE (haste fixture-específica,
  não só texto não vazio). Prova que B substitui A em arquivo base ORT.
- S03: S03-A e S03-B ambos F-PAR-A (mesma fixture por desenho do runner histórico)
  → veredito STALE (tela igual). Correto: igualdade A/A não prova frescor (§B.1.1).
  Ações: copiar True, clip_igual_tela True (120 chars), sentinel substituída
  (clip_reteve_sentinela False = cópia funcionou); share click True com status
  ORT (payload sem captura, NAO_MEDIDO); export NPE Activity destruída (NAO_MEDIDO,
  falha de instrumento, não produto). 6 famílias: (1) JSONL motor OK, (2) tela OK,
  (3) dump OK, (4) bytes arquivo NAO_MEDIDO (output_file não puxado neste runner),
  (5) clipboard OK / share NAO_MEDIDO / export NAO_MEDIDO, (6) cartão/resumo OK.
- S08 tripla arquivo→branco→vermelho (mesma F-PAR-A por desenho histórico):
  arquivo 120 chars bravo, branco 124 chars bravo (Proto-colo bravo), vermelho 149
  chars bravo (live, trechos=3). Todos concluem (resumo Concluído / ORT lendo /
  Ao vivo sucesso). Frescor cross-rota NAO_MEDIDO (mesma fixture, sem marcadores
  distintos) — desvio declarado vs §B.1.1 que pedia fontes distintas; distinctness
  coberta por S01 A→B. Sem MISTURA cross-rota (todos bravo, esperado).
- Impacto: reforça que caminho normal arquivo base ORT não mistura (S01), mas não
  fecha A→B→A completo (falta terceiro A) nem distinctness em branco/vermelho.
  Ficha permanece aberta para O1 (falta prova A→B→A com fixtures distintas em todas
  as rotas + share/export payload + bytes arquivo).

### DEF-ORT-001 (bloqueio mic com pacote inativo) — reproduzido gatilho B, ativação provada
- b2-tela-inativo (active=base f05b…, tiny instalado porém inativo): branco tiny
  “Instale ou ative whisper-tiny no Onnx RT pelo fluxo de arquivo antes de gravar.”
  job False (4/4 esperado, aqui 1/1); vermelho tiny mesmo? Vermelho tiny
  “Transcrição ao vivo finalizada.” job False (não Gravando, sem transcrição).
  Base ativo: branco/vermelho “Gravando (fonte de laboratório injetada)…” job True.
  Small inativo: “small pronto.” / “ORT: lendo áudio” job False (estado sem job,
  sem bloqueio explícito, mas sem transcrição). Mensagem exata, seleção visível
  (tela tiny/base/small), estado terminal (job False vs True) separados por mic.
- b2-ativa-tiny (S01 tiny CPU F-PAR-A→F-PAR-B): garantirActive base→tiny
  (f05b…→a76c…), recibos ort-route-…/1 e …/2, textos (S01-A “colobravo…” pobre,
  S01-B loop “O próximo ponto é o que é…” — ver DEF-ORT-004). Ativação via fluxo
  real de arquivo sem redownload, Pronto implícito (active=tiny + recibos).
  Ilha: tiny CPU qualidade pobre já conhecida (não novo defeito).
- b2-tela-ativo (active=tiny a76c…): branco/vermelho tiny “Gravando…” job True
  (2/2). Mesma seleção, fixture injetada (F-PAR-A.pcm/F-CURTO.pcm), recibo terminal
  (job True + status Gravando, nunca só Pronto/Gravando como transcrição — TELA
  nunca conclui transcrição, sem recibo de texto; classificado GRAVANDO, não OK).
- Idioma auto: “OK (selectedLanguage=auto)” em 3/3 TELAs + HYBRID (rótulo auto),
  sem recusa; um idioma fora (fr) não sondado (NAO_MEDIDO, sem extrapolar menu).
- Impacto: gatilho B reproduzido no branco (mensagem exata) e estendido ao vermelho
  (sem job, mensagem distinta); ativação via arquivo provada com recibos; sem
  redownload. Ficha mantém S1 para O1 (falta gatilho B oferecer ativação no branco,
  como arquivo faz). Estender a base somente se par antes/depois em tiny divergir —
  não divergiu (tiny pobre nos dois, mas bloqueio→gravação diverge; base não estendida).

### DEF-ORT-003 (HYBRID em modelo menor cai para CPU sem recusa) — escopo tela confirmado sem conversão
- b2-hyb-tiny (active=tiny, pref HYBRID herdada do turbo, sem anular):
  prefs gravadas pref_hw HYBRID, engine_cpp false; seleção visível tiny;
  branco/vermelho tiny “Gravando…” job True (2/2), sem ROTA_INVALIDA, sem recibo
  de hardware (TELA nunca conclui, NAO_MEDIDO por desenho, não substituído por
  headless já provado T08/T09b). Nenhuma conversão observável na tela (branco não
  consulta effectiveParaModelo para recusa/conversão; despacho headless já provou
  CPU silenciosa em T08/T09b b8-s01-hyb*). Idioma auto OK.
- Impacto: confirma escopo T09b (vale para arquivo/headless; na tela branca inexiste
  conversão observável, só bloqueio por pacote inativo ou gravação). Ficha mantém S2
  para O1 (despacho deveria surfar Refused ou tela limpar/confirmar preferência).
  Não diagnosticar a partir de sem Ouvindo (B3).

### DEF-ORT-006 (hardware indisponível no cartão) — novo exemplo
- S08-vermelho: resumo “Modelo: base Hardware: indisponível” com live OK
  (trechos=3, Ao vivo 13,5s sucesso). Motor provado? Live sem recibo ort-route
  neste runner (NAO_MEDIDO hardware), mas status prova execução; rótulo mente
  (indisponível vs execução real). Soma-se a T09 b4-turbo-hybrid-c5-r1 e T09b b6-*.
- Impacto: reforça S3/UI para O1 (cartão deve refletir rota_efetiva do recibo).

### DEF-ORT-004 (loop tiny×CPU F-PAR-B) — reproduzido
- b2-ativa-tiny S01-B tiny CPU F-PAR-B: “O próximo ponto é o que é o que é…” (loop),
  idêntico ao padrão T09b b8-s01-tinycpu-r1/r2 (444 palavras, WER 27,75). 1/1 aqui.
- Impacto: reforça O3 (não novo defeito, sem contagem de severidade nova).

## O2 — erro/estabilidade

### DEF-ORT-007 (live NPU v3Turbo não inicia) — candidato mantido, 2× sem Ouvindo
- b3-base-npu-c4 controle (base NPU C4 28s): Ouvindo ok, htp 16/16, backend NPU
  (pedido), t_total 31s, stop 42ms, motor_ort_provado true. Base abre normal nas
  mesmas condições (prova de controle).
- b3-turbo-npu-c4-novo/reuso (v3Turbo NPU C4, processo novo e reaproveitado):
  2/2 ERRO “sem Ouvindo: Transcrição ao vivo finalizada.” (sessão nem inicia,
  sem recibo htp/cpu, sem erro nomeado). Térmico válido (batt ~20 °C, HAL ~22 °C,
  status 0). Sem matriz turbo, sem conclusão de leak DSP (prompt proíbe).
- b3-turbo-npu-c4 C1 não executado (condição C4 honrar NPU não atendida).
- Cauda verdadeira meio-fala (base NPU C4, stop 10s em 28s, durante fala):
  b3-cauda-parar (parar) e b3-cauda-cancelar (cancelar) ambos OK-HTP (htp, t_total
  ~? , stop_finalize_ms medido, status_final Ao vivo sucesso/Cancelada). Relógio/
  offset PCM exato (t_stop_ms, pcm_dur_ms 28s, espera 10s) e prefixo alimentado
  (F-LIVE-C4.pcm SHA no aparelho) registrados; spool drenado (status_final sem
  texto reaproveitado no próprio job). Sessão seguinte sem reaproveito NAO_MEDIDO
  (runner não executa job seguinte automaticamente; sem afirmar). Overflow/scrollY
  e spans NAO_MEDIDO (runner não captura; arquivado como NAO_MEDIDO).
- Silêncio small branco CPU/NPU não repetido (T09b 28/28 já mede alucinação;
  orçamento priorizou cauda; sem veredito EP).
- Impacto: mantém candidato S2 para O2 (C1 → início com recibo htp/cpu motivado ou
  erro nomeado, nunca mudo; C4 fallback documentado). Sem distinguir transporte vs
  timeout local (ambos sem Ouvindo mudo); sem afirmar leak.

## O3 — qualidade/polimento

Sem novas medições WER/CER (fora do escopo B1–B3). Observação: S02-B-CPP com mesma
F-PAR-A transcreve “O próprio colobravo…” (qualidade CPP pobre em F-PAR-A, sem
baseline pareada; não confundir com DEF-WCPP-004 que é tiny/base WCPP).

## Veredito da adenda

B1 prova B→A sem mistura em arquivo base, mas S02 invalida prova de troca ORT→CPP
(ort-route no passo CPP, erro de instrumento). B2 fecha gatilho B e ativação.
B3 mantém turbo NPU mudo e prova cauda parar/cancelar em base. Nenhuma ficha fechada
nesta rodada; O1→O2→O3 seguem com 6 gates na correção futura.
