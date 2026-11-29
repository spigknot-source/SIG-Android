# DEF-ORT-009 — Rota vermelha ORT: o cartão do resumo mostra `Hardware: indisponível`

| Campo | Valor |
|---|---|
| **ID** | `DEF-ORT-009` |
| **Título** | No microfone vermelho com o motor **Onnx RT**, o cartão do resumo mostra `Hardware: indisponível` em vez da composição efetiva por trechos |
| **Severidade** | **S3** (informação faltando: não há resultado ambíguo, mas o cartão deixa de dizer em que hardware o job rodou) |
| **Motor** | `Onnx RT` (rota ao vivo / microfone vermelho) |
| **Modelo / hardware** | `base`, pedido `NPU` (medido no PAB110, célula **J4-b**) |
| **Rodada** | O1-R3 (2026-11-28) — célula **J4**, passo `j4-cartao` |
| **Estado** | **aberto** — 1/1 reproduzido |

## 1. O que acontece

No vermelho com `whisper_engine_cpp=false`, o cartão publica:

```
Modelo: base
Hardware: indisponível
Áudios transcritos: 1 (Streaming)
Total de áudio transcrito: 9,0 s
Tempo de processamento: 1,5 s
Eficiência: 6,054x
Status: Concluído
```

O esperado (O1-R1 B4 + O1-R3 B3.2) é a composição **ordenada pela rota
dominante com contagem de trechos** — por exemplo
`NPU (HTP FP16) · 1 trecho` ou `NPU (HTP FP16) · 3 trechos + CPU · 1 trecho`.

## 2. Por que acontece (leitura do código, sem correção)

- `hardwareEfetivoLiveParaCartao()` (`WhisperActivity.kt:4052-4058`) compõe a
  partir de `liveRotasEfetivas`.
- O único ponto que alimenta esse conjunto é o `onRotaEfetiva` do laço do
  **`Whisper.cpp`** (`WhisperActivity.kt:6744`). A rota **ORT ao vivo** não
  publica rota efetiva por trecho, então `liveRotasEfetivas` fica vazio e a
  composição devolve `indisponível` (comportamento correto de
  `WhisperResumo.comporHardware` para "sem recibo").
- A regra de composição em si está certa e coberta por teste
  (`WhisperHardwareUiO1R3Test`: `NPU (HTP FP16) · 2 trechos + CPU · 1 trecho`).

## 3. Impacto

- O usuário não vê no cartão qual hardware rodou o job ao vivo em ORT — e o
  resumo é justamente o lugar de "entender o que aconteceu" (objetivo da O1).
- Nenhum texto é perdido nem trocado: é informação faltando (S3).

## 4. Reprodução

Célula J4 do runner novo (arquivo novo, sem tocar runners históricos):

```
adb -s 100.114.88.45:5555 shell "am instrument -w -r \
  -e class br.gov.sp.pcsp.launcher.O1R3DeviceTest#j4 -e o1r3_run_id o1r3-r2 \
  br.gov.sp.pcsp.whisperlab.test/androidx.test.runner.AndroidJUnitRunner"
```

Evidência: `evidencias/O1-R3/aparelho/J4/o1r3-r2-j4.json` (check
`j4_cartao_hardware`, campo `cartao`) e a sessão
`o1r3-r2-j4-sessao.jsonl`.

## 5. Correção proposta (O2)

Publicar a rota efetiva por trecho também na rota ORT ao vivo: o laço já
conhece o hardware de cada chunk (`WhisperOrtRoute`/`liveSettings`), basta
chamar `liveRotasEfetivas.add(rotuloEfetivo)` no ponto em que o chunk é aceito
e manter o cartão como está. Ficha para a O2; **não corrigida nesta rodada**
(escopo da O1-R3 = B1..B5 + regressão/aceite).
