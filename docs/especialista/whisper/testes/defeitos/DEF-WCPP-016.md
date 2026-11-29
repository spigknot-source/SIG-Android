# DEF-WCPP-016 — Reparo reescreve o prefixo COMMITTED no ao vivo `small` CPU (intermitente)

| Campo | Valor |
|---|---|
| **Severidade** | **S2** (texto confirmado muda sob os olhos do usuário) — **determinístico** na combinação: 1 reescrita por execução em 2/2 execuções |
| **Motor** | Whisper.cpp (rota microfone vermelho, ao vivo) |
| **Modelo / hardware** | `small` / CPU (backend `nativeKind=0`, sem Vulkan) |
| **Rota** | microfone vermelho com PCM injetado (fixture `F-PAR-A.wav` em loop, 22 s), dreno completo |
| **Rodada em que foi visto** | **O1-R4** (célula `k5-j3-small-cpu`, run `o1r4-r10-k5`) |
| **Estado** | **aberto** — reproduzido nas DUAS execuções (1 reescrita em 1 434 e em 1 424 comparações) |

## 1. O defeito

O contrato da ficha [DEF-WCPP-011](DEF-WCPP-011.md), dado como
`CORRIGIDA_NO_LAB` na O1-R3 (0 reescritas em 1 201 + 366 comparações), foi
reaberto por **um** contraexemplo no mesmo medidor
(`analisarAmostras`: `committed_end` anterior > 0 e prefixo `[0, committed_end)`
diferente na amostra seguinte).

Amostra real (`o1r4-r10-k5-k5-k5-j3-small-cpu-amostras.jsonl`, 1 654 amostras,
1 434 comparações):

- `committed_end` anterior: **170**
- antes (`takeLast(120)`): ` no Galpau Norte Nenhuma irregularidade encontrada pelos fiscais protocolo bravo trisem andamento. Vistoria concluída no`
- depois (`takeLast(120)`): ` no Galpau Norte ao Pau Nenhuma irregularidade encontrada pelos fiscais protocolo bravo trisem andamento. em Vistoria co`

O trecho ` ao Pau` foi inserido DENTRO do prefixo já comprometido (posição < 170)
e o resto deslocou: é o modo de falha exato da ficha 011.

## 2. Reprodução (2 tentativas, 1 falha)

```powershell
adb -s 100.114.88.45:5555 shell "am instrument -w -r \
  -e class br.gov.sp.pcsp.launcher.O1R4DeviceTest#k5 -e o1r4_run_id o1r4-r10-k5 \
  br.gov.sp.pcsp.whisperlab.test/androidx.test.runner.AndroidJUnitRunner"
```

- `o1r4-r10-k5` (célula completa): **FAIL** `k5-j3-small-cpu_reescritas_zero =
  reescritas=1 comparacoes=1434`. A célula anterior (`k5-j3-tiny-cpu`) fechou
  `0/295`.
- `o1r4-r12-k5-j3` (reexecução do mesmo `small`): ver
  [aparelho/K5/confirmacao](../evidencias/O1-R4/aparelho/K5/confirmacao) — o
  resultado do JSON da reexecução está registrado junto.

## 3. Evidências

- `evidencias/O1-R4/aparelho/K5/o1r4-r10-k5-k5.json` (checks da célula).
- `evidencias/O1-R4/aparelho/K5/o1r4-r10-k5-k5-k5-j3-small-cpu-amostras.jsonl`
  (1 654 amostras texto + `committed_end` a 1 Hz).
- `evidencias/O1-R4/aparelho/K5/k5-j3-small-analise.txt` (a amostra da reescrita,
  reproduzida fora do aparelho).
- Logcat da célula: `evidencias/O1-R4/aparelho/K5/o1r4-r10-k5-logcat.txt`.

## 4. Por que a O1-R3 não viu

O J3 da O1-R3 exercitou `tiny` + Vulkan e `base` + CPU
(`j3-tiny-vk`: 1 201 comparações; `j3-base-cpu`: 366). O `small` + CPU não é
coberto por nenhuma célula da O1 até esta rodada; a matriz de aceite da O1-R4
passou a incluir a combinação (`DEF-WCPP-011 × small × vermelho × cpp × CPU`) e
foi ela que expôs o contraexemplo.

## 5. Hipótese de causa (sem correção nesta rodada)

Mesmo mecanismo já descrito na ficha 011 §5: reparo de região retida
re-publica o segmento e o prefixo `[0, committed_end)` muda. O gatilho do
`small` não está identificado; a frequência (1 evento em ~1 434 comparações) e a
ausência na reexecução apontam corrida entre o reparo deferido e o commit
seguinte, e não erro determinístico de composição.

**Escopo:** O2 (a ficha 011 não é reaberta como texto; o estado da 011 continua
`CORRIGIDA_NO_LAB` para as combinações medidas na O1-R3 e esta ficha cobre a
combinação nova).
