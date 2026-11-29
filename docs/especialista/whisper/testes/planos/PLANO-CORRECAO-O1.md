# Plano de correção — Onda O1 (integridade, mensagens e roteamento)

Base: [ADENDA-PLANO-CORRECAO-T10-R2](../relatorios/ADENDA-PLANO-CORRECAO-T10-R2.md) +
errata §3 da [revisão T10-R2](../revisoes/REVISAO-WHISPER-TESTES-T10-R2.md) +
[revisão T10-B](../revisoes/REVISAO-WHISPER-TESTES-T10-B.md) (`DEF-ORT-008`).
Aparelho: PJA110 / SM8550, apenas o lab `br.gov.sp.pcsp.whisperlab`. **Lab ≠ produção.**

## 1. Objetivo

O usuário tem que **entender o que aconteceu** (nada de mensagem engolida, rótulo
errado ou troca silenciosa de hardware) e tem que **ver na tela, no arquivo e nas
ações o texto da transcrição atual**. O1 não mexe em desempenho, qualidade de
modelo, silêncio nem defaults (isso fica para O2/O3).

## 2. Fichas da O1 (9) e divisão em rodadas

| Rodada | Fichas | Tema | Por que nesta ordem |
|---|---|---|---|
| **O1-R1** | `DEF-ORT-008`, `DEF-ORT-001`, `DEF-ORT-003`, `DEF-ORT-006` | Mensagem de recusa visível, ativação no próprio microfone, `HYBRID` sem troca silenciosa e rótulo de hardware real | Correções localizadas, causa-raiz já provada em código, maior impacto na sensação de “não funciona”; RED de aparelho já existe na T10-B |
| **O1-R2** | `DEF-WCPP-002`, `DEF-WCPP-007`, `DEF-WCPP-008`, `DEF-WCPP-009` (+ conserto do instrumento S02) | Vínculo sessão/geração/fixture entre tela, arquivo, Copiar, Compartilhar e Exportar; Limpar; recreate; rotas ao vivo | Precisa de runner novo que capture payload e bytes; depende da O1-R1 para o recibo de hardware/rota correto |
| **O1-R3** | `DEF-WCPP-011` + regressão e aceite da O1 | Invariância de `COMMITTED` no reparo; matriz de regressão das 9 fichas nos 4 modelos | Mais algorítmico e isolado (`LiveTextCommitter`); fecha a onda com aceite único |

## 3. Causas-raiz já localizadas (O1-R1)

| Ficha | Causa provada | Ponto de código |
|---|---|---|
| `DEF-ORT-008` | A recusa grava `status.text = "Erro no modelo: $reason"` e em seguida chama `stopLiveMicTranscription()`, cujo ramo sem snapshot **sobrescreve** com “Transcrição ao vivo finalizada.” | `WhisperActivity.kt:5894-5897` → `:5658-5660` |
| `DEF-ORT-001` | O branco só exibe texto (“Instale ou ative…”) sem a ação que o arquivo já oferece (`oferecerAtivarModeloOrt` / `oferecerDownloadModeloOrt`); o vermelho nem pré-checa o pacote e cai na recusa de `prepareLive` (engolida por `DEF-ORT-008`) | `WhisperActivity.kt:4804-4807`, `:5318-5325`, `:2288-2296`, `:2062` |
| `DEF-ORT-003` | `effectiveParaModelo` converte `HYBRID → CPU` nos modelos menores antes da rota; `ROTA_INVALIDA` só existe em `choiceParaModelo` | `WhisperSelectors.kt:~102-107`, `:~134-136`; `WhisperActivity.kt:1749-1756` |
| `DEF-ORT-006` | O resumo do vermelho recebe `"Onnx RT / ${hardware.label} (pedido)"`; `hardwareDe` não reconhece e devolve “indisponível” — e mesmo que reconhecesse seria o **pedido**, não o **efetivo** | `WhisperActivity.kt:5365`; `WhisperResumo.kt:65-83`; recibo efetivo em `WhisperOrtRoute.kt:~432` (`live ort-rota efetiva=`) |

## 4. Regras comuns às rodadas O

1. **TDD obrigatório por ficha:** teste novo que **falha** no código atual (RED, saída arquivada) → correção mínima → mesmo teste **passa** (GREEN) + negativo + fronteira. Regra de negócio vai para seam puro testável (fora da Activity), com linha no `MODULE-MAP.md` e KDoc.
2. **6 gates** ao fim de cada rodada, com stdout e exit code arquivados: `:app:testDebugUnitTest`, `:app:lintDebug` (`-Dorg.gradle.jvmargs="-Xmx3g -XX:MaxMetaspaceSize=768m"`), `:app:assembleDebug`, `-PwhisperLab=true :app:assembleDebug`, `scripts\tests\validate-agent-harness.tests.ps1 -Quiet`, `scripts\check-module-map.ps1 -Quiet`.
3. **WIP alheio:** a árvore já tem dezenas de arquivos modificados por terceiros, inclusive `WhisperActivity.kt` e `WhisperOrtRoute.kt`. Antes de editar, copiar cada arquivo que será tocado para `evidencias/O1-Rn/baseline/` com SHA-256; o patch próprio é calculado **contra essa cópia**, não contra o `HEAD`. Proibido reverter, formatar ou reorganizar código alheio. **Sem stage, commit, stash, push, assinatura ou publicação** (integração é decisão do Gustavo depois do aceite).
4. **Aparelho:** só `adb -s 100.114.88.45:5555`; CPH2747 proibido. Instalar apenas `whisperlab` (e `.test`) com `adb install -r`. Proibido `uninstall`, `pm clear`, `connectedDebugAndroidTest`/`connectedAndroidTest` e qualquer instalação no `br.gov.sp.pcsp.launcher`. Gates térmicos da campanha (bateria < 38 °C, skin HAL < 38 °C não cached, status < 3). Estado do lab (`active`, prefs, `whisper_ort_htp.xml`) lido no início e restaurado no fim, exceto o que a rodada declarar.
5. **Prova no aparelho:** RED de aparelho = evidência já selada (T10-B) ou execução no APK anterior; GREEN = mesma célula no APK novo. Nenhum `PASS` por texto não vazio, por clique ou por ausência de log; o motivo/rota vem do JSONL da sessão e do status visível (`uiautomator dump`).
6. **Escopo de mudança:** sem alterar defaults, contratos de pacote, nativas, ZIPs, `NativeDependencyManager.kt`, versão do app ou URLs. Sem promover APK de produção.
7. **Entrega:** relatório com os 10 itens do §8 do plano, ficha a ficha com `RED → GREEN`, patch próprio, ledger, checks e manifesto.

## 5. Critério de aceite da O1

As 9 fichas com RED + GREEN registrados, 6 gates verdes na mesma árvore, GREEN de
aparelho no lab nas rotas afetadas e **regressão nos 4 modelos** (`tiny`, `base`,
`small`, `v3Turbo`) nas rotas arquivo/branco/vermelho. Só depois disso a O2 abre.
Liberação de APK de produção é decisão separada do Gustavo.
