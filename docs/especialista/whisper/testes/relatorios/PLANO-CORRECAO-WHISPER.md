# PLANO DE CORRECAO — Whisper (21 fichas WCPP + ORT, sem codigo, sem mudar default/release)

Plano host-only de correcao, pos-T10. Nao altera defaults do §4 nem release/pacote/R2.
Nao executa celula device; B segue BLOQUEADO (ADB). Lab != producao sempre.
Validacao futura em producao: so definida, nunca executada (nao usar como evidencia).

Catalogo (verbatim T10): 21 fichas WCPP-001..014 + ORT-001..007; ORT-007 candidato
causa aberta; semente de paridade != DEF-ORT-002; rotulo `Hardware: indisponivel`
(ORT-006) != roteamento (motor provado por recibo `ort-route-*`).

Ordem de ondas (dependencias):

- O1 integridade/roteamento primeiro (sem ela, nada acima e confiavel):
  DEF-WCPP-002/007/008/009/011 + DEF-ORT-001/003/006.
- O2 erro/recusa/estabilidade depois (depende de O1 integra para distinguir falha real):
  DEF-WCPP-001/006/012/013 + DEF-ORT-002/005/007.
- O3 qualidade/silencio/polimento por ultimo (depende de O1+O2 estaveis p/ medir delta):
  DEF-WCPP-003/004/005/010/014 + DEF-ORT-004.

Gate universal pos-correcao (4 gates, todos Quiet quando aplicavel):
testDebugUnitTest, lintDebug, validate-agent-harness -Quiet, check-module-map -Quiet.
RED = reproduz no runner/headless ou unitario dedicado; GREEN = criterio abaixo + 4 gates verdes.
Sem codigo neste plano (so assert em linguagem natural). Sem mudar default/release.

---

O1 — INTEGRIDADE / ROTEAMENTO (8 fichas; dependencia: nenhuma; libera O2/O3)

O1-DEF-WCPP-002 — Criterio de aceite: nenhuma escrita em trecho COMMITTED por reparo
de regiao retida. Regressao RED->GREEN: assert exato = 0 reescritas COMMITTED em serie
de arquivo com reparo forcado; negativo = injeta reparo sobre COMMITTED e espera rejeicao;
positivo = edicao em regiao aberta aplica normal; fronteira = reparo exatamente na borda
COMMITTED/aberto preserva COMMITTED. 4 gates.

O1-DEF-WCPP-007 — Criterio: limpar tela + sentinela + novo job com resumo/export
pos-limpar integros. Regressao: assert exato = pos-limpar, resumo e export refletem so o
novo job; negativo = export apos limpar sem novo job nao ressuscita texto antigo;
positivo = novo job apos limpar transcreve e exporta; fronteira = limpar durante job ativo
nao mistura textos. 4 gates. Gap atual: resumo/export pos-limpar nao medidos (S04).

O1-DEF-WCPP-008 — Criterio: recreate/background preservam job, tela e lastSession/Export.
Regressao: assert exato = pos-recreate, tela + lastSession + export do job LONGO intactos;
negativo = kill-9 continua BLOQUEADO anti-wipe (nao vira PASS); positivo = recreate com job
CURTO restaura; fronteira = recreate exatamente no finalize preserva ou recusa explicito. 4 gates.

O1-DEF-WCPP-009 — Criterio: texto integro por rota + lastSession/output_file_name/export
provados no runner. Regressao: assert exato = 3/3 rotas com texto integro e artefatos
conferiveis; negativo = output_file_name ausente gera erro explicito, nao silencio;
positivo = cada rota grava e reabre; fronteira = nome maximo/acentuado nao quebra vinculo. 4 gates.

O1-DEF-WCPP-011 — Criterio: idem 002 (zero reescrita COMMITTED; 47/95 reps hoje).
Regressao: assert exato = 0/95 reescritas em serie de referencia; negativo/positivo/fronteira
como em 002, com C5 incluido. 4 gates. Depende de 002 (mesma vacina pode cobrir ambas; manter
asserts separados).

O1-DEF-ORT-001 — Criterio: gatilho B deterministico (com pacotes: Pronto/Gravando 3/3 por mic;
sem pacote ativo: bloqueio `Instale ou ative...` 2/3 modelos). Regressao: assert exato = matriz
pacote x mic x modelo conforme acima; negativo = sem pacote nao abre gravacao; positivo = com
pacotes abre; fronteira = ativa/desativa pacote entre jobs troca o gatilho sem travar. 4 gates.

O1-DEF-ORT-003 — Criterio: HYBRID arquivo com rota_efetiva=CPU sempre com recibo e motivo;
tela branca sem conversao observavel documentada. Regressao: assert exato = tiny/base/small x
HYBRID arquivo => recibo cpu + motivo; negativo = rotulo CPP com recibo ort-route rejeitado
(CN1); positivo = NPU pedido/NPU efetivo com recibo htp; fronteira = HYBRID sem chunk htp
registra NPU->CPU sem mascarar. 4 gates.

O1-DEF-ORT-006 — Criterio: rotulo Hardware do cartao-resumo ao vivo reflete recibo
(nao mente em 100% das rotas ORT). Regressao: assert exato = cartao == rota_efetiva do recibo
em CPU/NPU/HYBRID; negativo = recibo cpu com rotulo NPU falha; positivo = cada rota exibe o
proprio hw; fronteira = fallback silencioso NPU->CPU exibe CPU com motivo. 4 gates. Nao e
roteamento (motor ja provado).

O2 — ERRO / RECUSA / ESTABILIDADE (7 fichas; dependencia: O1 verde)

O2-DEF-WCPP-001 — Criterio: erro explicito e acionavel em condicao invalida (sem job fantasma).
Regressao: assert exato = cada entrada invalida => erro nomeado; negativo = entrada valida nao
erra; positivo = matriz de invalidos cobre todos; fronteira = vazio x 1 byte. 4 gates.

O2-DEF-WCPP-006 — Criterio: OpenCL segue vetado com recusa limpa (sem ANR); reativacao so com
prova dedicada. Regressao: assert exato = pedido OpenCL => RECUSADO sem ANR; negativo = forcar
carga OpenCL nao trava UI; positivo = CPU/Vulkan seguem OK; fronteira = toggle rapido de
backend nao vaza sessao. 4 gates.

O2-DEF-WCPP-012 — Criterio: v3Turbo ao vivo segue marcado inviavel (RTF ~15x, stalls, PSS 2,3 GB)
com recusa/guia; sem promessa de tempo real. Regressao: assert exato = pedido live turbo =>
aviso/recusa + alternativa arquivo; negativo = nao inicia live silencioso; positivo = arquivo
turbo segue; fronteira = fixture maxima de arquivo nao derruba sessao. 4 gates.

O2-DEF-WCPP-013 — Criterio: modelo invalido gera erro explicito (nunca silencio/vazio).
Regressao: assert exato = cada modelo corrompido => erro nomeado; negativo = modelo valido nao
erra; positivo = lista de invalidos cobre checksum/tamanho/header; fronteira = 0 bytes x header
truncado. 4 gates.

O2-DEF-ORT-002 — Criterio: causa de erro/recusa ORT distinguivel de semente de paridade
(semente != ficha). Regressao: assert exato = cada classe de falha ORT mapeada a erro proprio;
negativo = paridade texto-igual nao mascara erro; positivo = cada erro forjado aparece;
fronteira = timeout-limite classifica corretamente. 4 gates.

O2-DEF-ORT-005 — Criterio: v3Turbo x CPU ao vivo sem fila monotonia (lag p95/stop delimitados
ou recusa por desenho). Regressao: assert exato = lag p95 e stop dentro do SLO ou recusa
explicita; negativo = injeta atraso e espera descarte/recusa, nao acumulo ~100 s; positivo =
CURTO ao vivo dentro do SLO; fronteira = LONGO no limite recusa ou degrada com aviso. 4 gates.
Insumo T10 (sem celula T09b).

O2-DEF-ORT-007 (candidato, causa aberta) — Criterio: live NPU v3Turbo em fixture longa (C1 75 s)
ou inicia com recibo htp/cpu motivado ou falha com erro nomeado (nunca `sem Ouvindo` mudo);
C4 (28 s) com fallback documentado. Regressao: assert exato = C1 => inicio-recibo ou erro
nomeado; negativo = `sem Ouvindo` sem recibo/erro falha; positivo = base NPU abre nas mesmas
condicoes; fronteira = C4 x C1 delimita o ponto de nao-inicio. 4 gates. Requer motivo+escopo+
roota antes de replay (regra HYBRID). 2 pulls turbo T09b pendentes no aparelho.

O3 — QUALIDADE / SILENCIO / POLIMENTO (6 fichas; dependencia: O1+O2 verdes)

O3-DEF-WCPP-003 — Criterio: delta de qualidade com B0 equivalente e dicionario de marcadores
estavel (sem deriva ALFA-SETE->facete sem motivo). Regressao: assert exato = WER/CER com B0
pareado e dwer_provado so com B0 equivalente; negativo = sem B0 nao declara delta; positivo =
par rapido/padrao com B0 mostra delta; fronteira = empate estatistico declara inconclusivo. 4 gates.

O3-DEF-WCPP-004 — Criterio: cauda de parada preservada (0 CAUDA_PERDIDA). Regressao: assert exato
= serie de paradas => CAUDA_OK ou CAUDA_TROCA, 0 PERDIDA; negativo = corte meio-fala nao some;
positivo = EOF limpo preserva; fronteira = parada exatamente no ultimo frame preserva. 4 gates.

O3-DEF-WCPP-005 — Criterio: base-CPU acompanha tempo real ou declara FORA com idx_peak/stop
delimitados (stop_finalize 150-171 s hoje). Regressao: assert exato = base-CPU live dentro do
SLO ou FORA com motivo; negativo = nao declara DENTRO sem gates; positivo = arquivo base-CPU
rapido; fronteira = fixture-limite do SLO documentada. 4 gates.

O3-DEF-WCPP-010 — Criterio: sessoes/export estaveis sem vazamento (20 sessoes ref) e transicoes
12/12 sem fallback. Regressao: assert exato = serie de sessoes sem vazamento + transicoes sem
fallback; negativo = injeta leak e espera deteccao; positivo = alternancia de motores OK;
fronteira = sessao maxima suportada documentada. 4 gates.

O3-DEF-WCPP-014 — Criterio: silencio puro tratado (nunca alucinacao como transcricao valida).
Regressao: assert exato = F-SILENCIO => vazio ou marcador de silencio, nao frase; negativo =
silencio nao gera frase confiante; positivo = fala baixa ainda transcreve; fronteira = SNR-limite
documentado. 4 gates. Reproduz no ORT (28/28 nao-vazio hoje; textura propria por modelo).

O3-DEF-ORT-004 — Criterio: loop deterministico tiny x CPU x F-PAR-B eliminado (WER 27,75 vs
NPU 0,562 hoje; 2/2 ORT). Regressao: assert exato = F-PAR-B tiny-CPU sem loop identico entre
reps; negativo = injeta repeticao e espera quebra; positivo = NPU segue 0,562; fronteira =
texto de 444 palavras sem repeticao espuria. 4 gates.

Fechamento: cada ficha so fecha com RED registrado + GREEN com os 4 gates + evidencia em
disco; nenhuma mudanca de default/release neste plano.
