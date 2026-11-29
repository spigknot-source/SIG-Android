# DEF-ORT-003 — Pedido `HYBRID` (`NPU→CPU`) em modelo menor cai para `CPU` no despacho sem recusa (`ROTA_INVALIDA` nunca surfada)

| Campo | Valor |
|---|---|
| **Severidade** | **S2** (resultado errado de roteamento: pedido explícito de hardware é executado em hardware diferente com recibo de `SUCCESS`, sem recusa; ver Justificativa) |
| **Motor** | Onnx RT — resolução de hardware do despacho (`WhisperSelectors` + `WhisperOrtRoute`) |
| **Modelo / hardware** | `whisper-tiny` × `HYBRID` (`NPU→CPU`) em `F-CURTO.wav` (vale para `base`/`small`: `effectiveParaModelo` mapeia `HYBRID→CPU` em todos os menores) |
| **Rota** | transcrição de arquivo (despacho headless `despacharOrtParaTeste`, mesmo caminho da tela) |
| **Rodada em que foi visto** | **T08** controle negativo (2026-11-26, PJA110 `100.114.88.45:5555`, pacote `br.gov.sp.pcsp.whisperlab`) |
| **Estado** | **PROVADO em runtime** (comportamento repetido 2/2: driver + rerun manual). **Sem correção de código nesta rodada.** |

## 1. Resultado esperado × obtido

| | Esperado (prompt T08 §B + regra 10) | Obtido (2/2 runs) |
|---|---|---|
| `tiny` × `HYBRID` | `RECUSADO` (`ROTA_INVALIDA` / sem fallback silencioso) | `FAIL` com `fallback_detectado=true`: `rota_efetiva=CPU`, `outcome=SUCCESS`, texto idêntico ao `tiny`×`CPU` (`texto_sha=bde52c1b2f08` nos dois) |
| Sinal de recusa | `Refused(ROTA_INVALIDA)` | nenhum: `motivo_rota="admitido"` (a admissão HTP não objetou) e nenhum log de rota no caminho do arquivo |
| Assert do teste | `RECUSADO` | `ComparisonFailure: esperado RECUSADO, foi FAIL` (instrumento `FAILURES!!!`, T08-CEL com `status=FAIL`) |

## 2. Causa raiz (lida em código + provada em runtime)

1. `WhisperActivity.hardwareDoJob()` (`WhisperActivity.kt:1749`) resolve o hardware do job por `WhisperSelectors.effectiveParaModelo()` — e para os menores com pedido `HYBRID` salvo, a regra é `Hardware.HYBRID -> Hardware.CPU` (`WhisperSelectors.kt:102-107`, comentário: "Escolha híbrida salva é inválida aqui: CPU, sem regravar a preferência"). **Conversão silenciosa, sem log.**
2. `WhisperOrtRoute.rotaParaModelo(tiny, CPU)` devolve `ROTA_CPU` (`WhisperOrtRoute.kt:481`); o ramo que loga `"rota de … recusada"` (`:492-495`) só dispara se o hardware que CHEGA for `HYBRID` — o que nunca acontece, porque a conversão do item 1 já ocorreu antes. Por isso nenhum log de rota aparece no caminho do arquivo (grep vazio em `controle-hybrid-rota.txt` **explicado por leitura de código**, não usado como prova — regra 7).
3. O único produtor de `ROTA_INVALIDA` (`WhisperSelectors.choiceParaModelo`, `WhisperSelectors.kt:134-136`) é consultado **só** por `hardwareChoice()` — o menu da tela (`WhisperActivity.kt:1815`), que desabilita a opção (`setEnabled(reason == null)`). O **despacho nunca consulta** `choiceParaModelo`: com preferência `HYBRID` herdada (ex.: válida no turbo) + troca de modelo para `tiny`, o job roda em `CPU` com `SUCCESS`.

Evidências: `evidencias/T08/01-validacao-cache-ep/ctrl-tiny-hybrid-curto.jsonl` (`hardware_pedido=HYBRID, rota_efetiva=CPU, fallback_detectado=true, status=FAIL, recibo=ort-route-…`), `controle-hybrid-instrument.txt` (`ComparisonFailure`), `logcat-ctrl-tiny-hybrid-curto.txt`; refs `WhisperSelectors.kt:88-110,123-138`, `WhisperActivity.kt:1713-1722,1749-1756`, `WhisperOrtRoute.kt:476-503`.

## 3. Reprodução

```
adb -s 100.114.88.45:5555 shell am instrument -w \
 -e class br.gov.sp.pcsp.launcher.T08OrtBenchmarkTest#controleNegativo \
 -e t08_run_id ctrl-repro br.gov.sp.pcsp.whisperlab.test/androidx.test.runner.AndroidJUnitRunner
# => ComparisonFailure: esperado RECUSADO, foi FAIL; T08-CEL com fallback_detectado=true
```

## 4. Justificativa da severidade S2 (não S3)

O **resultado do roteamento está errado** diante do pedido: o usuário (ou a preferência herdada) pediu `NPU→CPU` e recebeu `CPU` com recibo de `SUCCESS`, sem recusa e sem registro — viola o invariante "zero troca silenciosa de motor/hardware" (plano §1 regra 10), que exige `FAIL` + ficha justamente neste caso. Não é S1 porque a transcrição em si está correta (mesmo `texto_sha` do `CPU`) e o menu da tela **impede seleção nova** de `HYBRID` nos menores (opção desabilitada com o motivo — `WhisperActivity.kt:1815-1818`); o caminho silencioso exige preferência `HYBRID` herdada de outro modelo. Não é S3 porque não é degradação de desempenho: é substituição de hardware sem sinal.

## 5. O que falta (fora do escopo da T08)

1. **T09 (tela):** verificar em runtime o que a tela mostra com `HYBRID` herdado + `tiny` (o rótulo efetivo `ortHardware()` deveria exibir `CPU`; prova de pixel/widget pendente — célula headless desta rodada registra `tela=NAO_MEDIDO`).
2. **Campanha de correção (não nesta campanha):** o despacho deveria surfar `Refused(ROTA_INVALIDA)` (ou a tela deveria limpar/confirmar a preferência ao trocar de modelo), em vez de converter em silêncio.

## 6. Revalidação na T09b — Bloco 1.3 (2026-11-27, lab `1.519-lab`)

**Arquivo (headless, recibo real):** `tiny`/`base`/`small` × `HYBRID` herdado → `rota_efetiva=CPU`, `outcome=SUCCESS`, recibo `ort-route-*` (1/1 cada; `08-texto/b8-s01-hyb{tiny,base,small}-r1`). Conversão silenciosa confirmada no despacho headless — **reproduz no ORT (escopo arquivo)**. Ficha mantida S2; escopo: despacho headless/arquivo.
**Tela branca:** com `HYBRID` salvo, `tiny`/`base` inativos bloqueiam (`Instale ou ative…`, gatilho B do `DEF-ORT-001`) e o `small` ativo grava — **nenhuma conversão observável na tela** (o branco não consulta `effectiveParaModelo` para recusa nem conversão; o `effectiveParaModelo(HYBRID→CPU)` do `WhisperSelectors.kt:102-107` atua no despacho, não no rótulo). `b1-hyb-branco-r1`.
**Tela vermelha:** `tiny`/`base`/`small` × `HYBRID` → `Transcrição ao vivo finalizada.` / `Carregando modelo…` (1/2 OK + 1 flake térmico FGS; `b1-hyb-vermelho-r2`; r1 com `ForegroundServiceDidNotStartInTimeException` sob HAL 37,8 °C, sem valor de produto).
**Conclusão de escopo:** `DEF-ORT-003` vale para **arquivo/headless**; na tela branca inexiste conversão observável (bloqueio por pacote inativo quando inativo; gravação quando ativo). Sem correção nesta campanha.
