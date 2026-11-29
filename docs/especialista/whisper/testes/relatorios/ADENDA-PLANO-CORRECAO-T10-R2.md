# Adenda R2 ao plano de correção (21 fichas completas, sem código, sem defaults, sem release)

Catálogo 21 fichas `DEF-WCPP-001..014` + `DEF-ORT-001..007` 100% alinhado ao
`defeitos/INDICE-DEFEITOS.md`. Lab ≠ produção. Seis gates da campanha futura;
nesta R2 host-only os gates Android são **não aplicáveis** (sem build por ordem do prompt).
Sem promoção ou release. Diagnóstico separado de hipótese.

## Errata de mapeamento do PLANO-CORRECAO-WHISPER.md (T10)

| Ficha | O que o plano T10 dizia (trocado) | Correção R2 (conforme INDICE-DEFEITOS) |
|---|---|---|
| DEF-WCPP-001 | entrada inválida | parada meio-fala terminando como “parcial — pipeline recusou leitura” (13/17 meio-fala, 0/73 EOF; T04) |
| DEF-WCPP-003 | dicionário de marcadores | rótulo ambíguo dos 3 relógios no cartão ao vivo (eficiência=áudio/decode; 95 reps T04 reconciliados, rótulos seguem ambíguos) |
| DEF-WCPP-004 | cauda de parada | baixa qualidade PT-BR (WER/CER) de `tiny`/`base` (T01/T04 branco+vermelho; base curto WER 0,526, 0/6 marcador) |
| DEF-WCPP-010 | vazamento em 20 sessões | `output_file_name` oculto após o sucesso (ponto cego de verificação; 100% passos pós-sucesso T03) |
| DEF-ORT-002 | semente de paridade | `files/` root-owned → “espaço insuficiente” fictício na provisão ORT (4 ORT 0–1 ms, reparo chown+chmod; distinta da semente de paridade do plano §9, fechada como NAO_REPRODUZIDO NO LAB na T09) |

Decisões da revisão T10 preservadas: DEF-WCPP-002 (coesão sessão/geração/fixture em todas
as saídas; Export antigo observado; sem declarar ORT livre de stale), DEF-WCPP-011
(invariância COMMITTED; 47/95 reps T04), DEF-ORT-001 (pacote instalado/inativo → ação de
ativar/preparar na UI do mic, sem redownload), DEF-ORT-003 (HYBRID inválido → recusa
explícita ou nova escolha, nunca CPU automático), DEF-ORT-006 (resumo reflete recibo,
sem legitimar fallback), DEF-ORT-007 (hipótese aberta; sem concluir leak/causa térmica).

## Gates obrigatórios da campanha futura (por ficha)

1. `:app:testDebugUnitTest`
2. `:app:lintDebug`
3. `:app:assembleDebug`
4. `-PwhisperLab=true :app:assembleDebug`
5. `scripts/tests/validate-agent-harness.tests.ps1 -Quiet`
6. `scripts/check-module-map.ps1 -Quiet`

Nesta R2: gates Android **não aplicáveis** (host-only, sem build). Na correção futura:
RED registrado + GREEN com 6 gates + evidência em disco; nenhuma mudança de default/release.

## O1 — integridade/roteamento (8 fichas; dependência: nenhuma; libera O2/O3)

### DEF-WCPP-002 — Texto exibido possivelmente não é o da transcrição recém-feita (S2)
- Onda: O1. Observável: T03 97 passos, 70 OK; caminho normal não mistura; retenção de
clipboard (cancel/Limpar/restart), EXPORT_STALE pós-Limpar, ARQUIVO≠TELA pós-recreate,
EXPORT≠TELA em rotas vivas sem sessão (3/3 cada). Oráculo 5 fontes OK 176/218 em T02.
- RED: sessão/geração/fixture atual diverge entre tela/arquivo/copiar/compartilhar/exportar.
- Positivo: troca A→B/modelo/backend/bg-fg/morte-reabertura/arquivo↔live mantém coesão.
- Negativo: limpar/cancelar/recriar sem invalidar/recuperar estado correto do app.
- Fronteira: Export após Limpar sem novo job não ressuscita texto antigo; clipboard global
pré-existente não vira resultado novo.
- GREEN: 5 fontes coerentes e da fixture certa por célula (OK, sem STALE/MISTURA/TRUNCADO).
- Regressões menores: tiny/base/small/turbo.
- Escopo APK: lab (correção) → produção (aceite).

### DEF-WCPP-007 — LIMPAR limpa só a View (S2)
- Onda: O1. Observável: T03 S04 3/3 `EXPORT_STALE`; lastSession/status/resumo sobrevivem.
- RED: Export após Limpar entrega texto anterior.
- Positivo: novo job após limpar transcreve e exporta só o novo.
- Negativo: export após limpar sem novo job não ressuscita antigo.
- Fronteira: limpar durante job ativo não mistura textos.
- GREEN: pós-limpar, tela+sentinela+novo job com resumo/export íntegros.
- Regressões menores: todos os modelos.
- Escopo APK: lab → produção.

### DEF-WCPP-008 — Pós-recreate texto órfão sem sessão (S3)
- Onda: O1. Observável: T01 S7 + T03 S06A 3/3 `ARQUIVO≠TELA`; Copiar/Compartilhar OK,
Export morto porém visível.
- RED: pós-recreate tela restaurada sem sessão, Export morto visível.
- Positivo: recreate com job CURTO restaura tela+sessão.
- Negativo: kill-9 continua BLOQUEADO anti-wipe (não vira PASS).
- Fronteira: recreate exatamente no finalize preserva ou recusa explícita.
- GREEN: pós-recreate/background, job+tela+lastSession/Export do job LONGO intactos.
- Regressões menores: tiny/base.
- Escopo APK: lab → produção.

### DEF-WCPP-009 — Rotas ao vivo sem sessão de arquivo (S3)
- Onda: O1. Observável: T03 S08/S09 3/3 `EXPORT≠TELA`/`ARQUIVO≠TELA`; T04 branco 22/22
coerente sem re-teste de export; ORT S08/S09 texto íntegro 3/3 por rota, lastSession/export não medidos.
- RED: Export em rota viva morre em silêncio ou entrega arquivo obsoleto.
- Positivo: cada rota grava e reabre artefatos conferíveis.
- Negativo: output_file_name ausente gera erro explícito, nunca silêncio.
- Fronteira: nome máximo/acentuado não quebra vínculo.
- GREEN: texto íntegro por rota + lastSession/output_file_name/export provados no runner.
- Regressões menores: tiny/base.
- Escopo APK: lab → produção.

### DEF-WCPP-011 — Reparo de região retida reescreve COMMITTED (S2)
- Onda: O1. Observável: T04 47/95 reps (T03 S10 0/937); dreno final + reparo.
- RED: reparo sobre COMMITTED aceito.
- Positivo: edição em região aberta aplica normal.
- Negativo: reparo sobre COMMITTED rejeitado.
- Fronteira: reparo exatamente na borda COMMITTED/aberto preserva COMMITTED.
- GREEN: 0 reescritas COMMITTED em série de referência (inclui C5).
- Regressões menores: base/small (pesados).
- Escopo APK: lab → produção.

### DEF-ORT-001 — “Instale ou ative modelo no Onnx RT…” (S1)
- Onda: O1. Observável: T07 causa raiz dupla (ort-model separado + active único);
branco 4/4 bloqueia, troca IDENTIDADE 3/3+default, Pronto 4/4, N1–N4 + recuperação 100%,
smoke arquivo 8/8 sem fallback; T09b gatilho B revalidado (com pacotes Pronto/Gravando 3/3;
sem pacote bloqueio 2/3 modelos).
- RED: pacote instalado porém inativo bloqueia sem ação de ativar.
- Positivo: com pacotes abre gravação; matriz pacote×mic×modelo conforme.
- Negativo: sem pacote não abre gravação.
- Fronteira: ativa/desativa pacote entre jobs troca gatilho sem travar.
- GREEN: gatilho B determinístico (com pacotes Pronto/Gravando; sem pacote bloqueio nomeado).
- Regressões menores: tiny/base/small/turbo.
- Escopo APK: lab → produção.

### DEF-ORT-003 — HYBRID em modelo menor cai para CPU sem recusa (S2)
- Onda: O1. Observável: T08 controle tiny×HYBRID rota_efetiva=CPU silenciosa com mesmo
texto_sha; T09b arquivo tiny/base/small×HYBRID→CPU com recibo (b8-s01-hyb*); tela branca
sem conversão observável; T09 turbo×HYBRID honrou NPU→CPU (htp-cpu 100%), escopo corrigido
para modelos menores.
- RED: HYBRID inválido vira CPU automático “com recibo”.
- Positivo: NPU pedido/NPU efetivo com recibo htp.
- Negativo: rótulo CPP com recibo ort-route rejeitado (CN1).
- Fronteira: HYBRID sem chunk htp registra NPU→CPU sem mascarar.
- GREEN: HYBRID arquivo com rota_efetiva=CPU sempre com recibo+motivo; tela sem conversão documentada.
- Regressões menores: tiny/base/small.
- Escopo APK: lab → produção.

### DEF-ORT-006 — Hardware indisponível no cartão-resumo (S3/UI)
- Onda: O1. Observável: T09 b4-turbo-hybrid-c5-r1 + T09b b6-* CPU/NPU 100% rótulo mente;
motor provado por recibo `ort-route-*`, só rótulo erra.
- RED: cartão == NPU com recibo cpu (ou vice-versa).
- Positivo: cada rota exibe próprio hw.
- Negativo: recibo cpu com rótulo NPU falha.
- Fronteira: fallback silencioso NPU→CPU exibe CPU com motivo.
- GREEN: cartão == rota_efetiva do recibo em CPU/NPU/HYBRID.
- Regressões menores: todas as rotas.
- Escopo APK: lab → produção (rótulo).

## O2 — erro/recusa/estabilidade (7 fichas; depende de O1 verde)

### DEF-WCPP-001 — Parar meio-fala vira “parcial — pipeline recusou leitura” (S2)
- Onda: O2. Observável: T01 semente + T04 13/17 meio-fala (76%), 0/73 EOF; cartão×status contradiz.
- RED: entrada inválida sem erro nomeado (job fantasma).
- Positivo: entrada válida não erra.
- Negativo: matriz de inválidos cobre todos.
- Fronteira: vazio×1 byte.
- GREEN: cada condição inválida → erro explícito e acionável.
- Regressões menores: tiny/base.
- Escopo APK: lab → produção.

### DEF-WCPP-006 — ANR MainThread worked timeout ColorOS em OpenCL (S3)
- Onda: O2. Observável: T02 5/5 (3 curtas + 2 longas, 31,7 min sem amostra); main presa em
`HardwareRenderer.nSyncAndDrawFrame`; T01 3 + T02 14 RECUSADO por guarda.
- RED: pedido OpenCL trava UI (ANR).
- Positivo: CPU/Vulkan seguem OK.
- Negativo: forçar carga OpenCL não trava.
- Fronteira: toggle rápido de backend não vaza sessão.
- GREEN: OpenCL segue vetado com recusa limpa (sem ANR); reativação só com prova dedicada.
- Regressões menores: turbo (OpenCL).
- Escopo APK: lab.

### DEF-WCPP-012 — v3Turbo ao vivo trava main e não termina janela longa (S2)
- Onda: O2. Observável: T04 C4 VK RTF≈15×, PSS 2,3 GB, 33 main_stall; C1 VK e C4 CPU censuradas.
- RED: pedido live turbo inicia silencioso e estola.
- Positivo: arquivo turbo segue.
- Negativo: não inicia live silencioso.
- Fronteira: fixture máxima de arquivo não derruba sessão.
- GREEN: live turbo marcado inviável com aviso/recusa + alternativa arquivo.
- Regressões menores: turbo.
- Escopo APK: lab (guia) → produção (recusa).

### DEF-WCPP-013 — Modelo ausente/vazio/truncado sem erro explícito (S2)
- Onda: O2. Observável: T05 M1–M4 × arquivo/vermelho × CPU/Vulkan 16/16 estaciona em
“Mídia selecionada.”/“tiny pronto.”, sem crash/ANR, restore 16/16 SHA OK; `isComplete` só-tamanho.
- RED: modelo inválido estaciona em silêncio/vazio.
- Positivo: lista de inválidos cobre checksum/tamanho/header.
- Negativo: modelo válido não erra.
- Fronteira: 0 bytes × header truncado.
- GREEN: cada modelo corrompido → erro nomeado (nunca silêncio).
- Regressões menores: todos.
- Escopo APK: lab → produção.

### DEF-ORT-002 — files/ root-owned aborta provisão (“espaço insuficiente” fictício) (S2)
- Onda: O2. Observável: T07 4 ORT falharam 0–1 ms, 660 GB livres; reparo `chown 10534:10534
+ chmod 771`; 3 passaram no retry + turbo no 2º retry (1× SocketTimeout). Distinta da semente
de paridade (fechada NAO_REPRODUZIDO NO LAB na T09).
- RED: classe de falha ORT sem erro próprio (mascara como paridade).
- Positivo: cada erro forjado aparece com nome.
- Negativo: paridade texto-igual não mascara erro.
- Fronteira: timeout-limite classifica corretamente.
- GREEN: causa de erro/recusa ORT distinguível da semente de paridade.
- Regressões menores: todos ORT.
- Escopo APK: lab (provisão).

### DEF-ORT-005 — v3Turbo×CPU ao vivo com fila monotônica (S2)
- Onda: O2. Observável: T10 insumo (sem célula T09b); lag p95 ~100 s, stop ~96 s.
- RED: atraso injetado acumula ~100 s sem descarte/recusa.
- Positivo: CURTO ao vivo dentro do SLO.
- Negativo: injeta atraso e espera descarte/recusa.
- Fronteira: LONGO no limite recusa ou degrada com aviso.
- GREEN: lag p95/stop dentro do SLO ou recusa explícita por desenho.
- Regressões menores: turbo.
- Escopo APK: lab → produção.

### DEF-ORT-007 — live NPU v3Turbo não inicia em fixture longa (candidato S2, causa aberta)
- Onda: O2. Observável: T09b C1 75 s 2× `sem Ouvindo` + 1 DEF + 1 check C4 lido, pulls
pendentes; C4 28 s com fallback silencioso para CPU (recibo cpu, sem HTP); base NPU abre normal.
- RED: C1 sem início-recibo e sem erro nomeado (`sem Ouvindo` mudo).
- Positivo: base NPU abre nas mesmas condições.
- Negativo: `sem Ouvindo` sem recibo/erro falha.
- Fronteira: C4×C1 delimita ponto de não-início.
- GREEN: C1 → início com recibo htp/cpu motivado ou erro nomeado (nunca mudo); C4 fallback documentado.
- Regressões menores: turbo vs base.
- Escopo APK: lab (hipótese aberta; sem conclusão leak/térmica).

## O3 — qualidade/silêncio/polimento (6 fichas; depende de O1+O2 verdes)

### DEF-WCPP-003 — Cartão ao vivo com “Tempo de processamento” vs “Ao vivo N s” (S3)
- Onda: O3. Observável: T01 semente + T04 95 reps relógios reconciliados (eficiência=áudio/decode 100%).
- RED: rótulo ambíguo sem explicar diferença.
- Positivo: par rápido/padrão com B0 mostra delta.
- Negativo: sem B0 não declara delta.
- Fronteira: empate estatístico declara inconclusivo.
- GREEN: delta de qualidade com B0 equivalente e dicionário de marcadores estável (sem deriva ALFA-SETE→facete sem motivo).
- Regressões menores: tiny/base.
- Escopo APK: lab → produção (cosmético).

### DEF-WCPP-004 — tiny/base PT-BR de baixa qualidade (S3)
- Onda: O3. Observável: T01/T04 branco tiny 0,105/base 0,368/small 0,211/turbo 0,105;
vermelho C1 WER≈1–1,3, C5 tiny 0,24/base 0,14/small 0,07; T02 base curto 0,526 (pior) e longo 0,094.
- RED: corte meio-fala some (cauda perdida).
- Positivo: EOF limpo preserva.
- Negativo: corte meio-fala não some.
- Fronteira: parada exatamente no último frame preserva.
- GREEN: cauda de parada preservada (0 CAUDA_PERDIDA), WER/CER com B0 pareado.
- Regressões menores: tiny/base/small.
- Escopo APK: lab → produção.

### DEF-WCPP-005 — Chunk definitivo CPU base com RTF≈1 (S3)
- Onda: O3. Observável: R05/R06b + T04 base-CPU ~6,5 s decode por janela; C5 janelas curtas
degradam 10× vs B0 (idx 10, stop 150–171 s).
- RED: base-CPU live declara DENTRO sem gates.
- Positivo: arquivo base-CPU rápido.
- Negativo: não declara DENTRO sem gates.
- Fronteira: fixture-limite do SLO documentada.
- GREEN: base-CPU acompanha tempo real ou declara FORA com idx_peak/stop delimitados.
- Regressões menores: base.
- Escopo APK: lab.

### DEF-WCPP-010 — output_file_name oculto pós-sucesso (S4)
- Onda: O3. Observável: T01 obs + T03 100% passos pós-sucesso; ponto cego de auditoria.
- RED: sessão/export instável sem detecção.
- Positivo: alternância de motores OK.
- Negativo: injeta leak e espera detecção.
- Fronteira: sessão máxima suportada documentada.
- GREEN: sessões/export estáveis sem vazamento (20 sessões ref) e transições 12/12 sem fallback.
- Regressões menores: todos.
- Escopo APK: lab → produção.

### DEF-WCPP-014 — Alucinação sistemática em silêncio puro (S3)
- Onda: O3. Observável: T05 F-SILENCIO 28/28 não-vazias (tiny `[MÚSICA]`, base `[MÚSICA DE FUNDO]`,
small `[Som de fio]`); T09b ORT 28/28 não-vazio com textura própria (loops/frases; base loop 1183 determinístico).
- RED: silêncio gera frase confiante.
- Positivo: fala baixa ainda transcreve.
- Negativo: silêncio não gera frase confiante.
- Fronteira: SNR-limite documentado.
- GREEN: silêncio puro → vazio ou marcador de silêncio (nunca transcrição válida).
- Regressões menores: tiny/base/small/turbo.
- Escopo APK: lab → produção.

### DEF-ORT-004 — Loop determinístico tiny×CPU×F-PAR-B (S2)
- Onda: O3. Observável: T09b `b8-s01-tinycpu-r1/r2` texto idêntico (444 palavras, WER 27,75 vs NPU 0,562); reproduzido 2/2 ORT.
- RED: repetição injetada não quebra (loop idêntico entre reps).
- Positivo: NPU segue 0,562.
- Negativo: injeta repetição e espera quebra.
- Fronteira: texto 444 palavras sem repetição espúria.
- GREEN: F-PAR-B tiny-CPU sem loop idêntico entre reps.
- Regressões menores: tiny vs base/small.
- Escopo APK: lab → produção.

Fechamento: cada ficha só fecha com RED registrado + GREEN com 6 gates + evidência em disco;
nenhuma mudança de default/release neste plano.
