# E7 R81 — portão A fail-closed no PC, sem abrir P4 em campo (selagem)

**27/11/2026 · F10 · tentativa `E7-R81-20261127` · só PC, zero ADB, sem instalação, sem execução no aparelho. UTF-8 estrito.**
Base: [parecer R80](../pareceres/PARECER-E7-R80-20261127.md), [parecer R76](../pareceres/PARECER-E7-R76-20261127.md),
[matriz R80](../evidencias/E7-R80/E7-R80-MATRIZ-FUTURA.md).
Preservados intactos: snapshots selados (`E6-R23`, `E7-R68`..`E7-R80`), controle
`e6r23/12`, F01, Whisper e SIG de produção. **APK `232d5852…00e6d` não instalado.**
`P1+acc4` é a base do Lab; E8/E9 fora.

> **Resultado:** os dois bloqueios da R80 foram corrigidos no caminho efetivamente
> chamado pelo motor e pela bancada, com o MESMO validador/laco em produção
> e testes (sem copiar laço/predicado): (1) trava real entre as duas células no
> modo explícito do portão A (resultado estruturado, recibo gravado/fechado antes
> de decidir, só `OK`+identidade+fechamento/purga+memória+ambiente liberam a próxima;
> `failed`/exceção/ausente/gravação/dado/portão bloqueiam antes do próximo `load`,
> sem retry, com `aborted` e sem `done`); (2) guarda de PID terminal também no motor
> (recusa `load` antes de mutar/carregar/limpar, nenhum `catch` fecha com worker vivo,
> sem reset no mesmo PID; despachante não inicia nada após terminal).
> 25 testes JVM novos verdes (RED R80 reprovada, GREEN R81). APK candidato compilado
> e auditado (pins ORT+JNI conferem; heap só build-id). Matriz A planejada sem
> executar; B bloqueado. **Nenhuma variante promovida.** Compilado ≠ testado com
> dublês ≠ medido no Android.

## A. Tabela de decisão

| Item | Portão | Resultado |
|---|---|---|
| Trava entre células (R80 §portão A) | explícito fail-closed; `OK`+identidade+purga+mem+ambiente; `aborted` sem `done` | **PASSA** (8 testes `BatchR81` no mesmo `loopPortaoA`) |
| Parse/fronteira/plano A (R81 §2.3) | `VmHWM` estrito 1 linha; triagem `2935808`, teto `3145728` cumulativo; bateria válida+AC; `t400=false/null` | **PASSA** (13 testes `GateR81`) |
| PID terminal (R80 §2 + R81 §2.4) | barreira real; `release` recusa sem close/purga; `load` recusa antes de mutar; sem reset | **PASSA** (4 testes `EngineR81`) |
| `release()`/purga (R76) | token `batch/nonce/cél/PID/starttime` (não contador); `applied=true`, `rss/pss` válidos; limpeza `null` separada | **PASSA** (gate+engine+batch) |
| JVM granite-core | 306 testes | **305 PASSAM**; 1 falha pré-existente H0 (fixtures, idêntica R68/R79/R80) |
| JVM app | 22 testes | **22 PASSAM** |
| Build `assembleDebug` | zero ADB | **SUCCESSFUL** |
| APK candidato | `E7-R81-candidato.apk` 11276659 B, SHA-256 `4bb0e8d32b30d4c00547c1682221a853975fe3e7f4e24d083d9709a44bcc5cd2` | **SELADO, sem instalar** |
| Auditoria 3 `.so` | presença + pins | **3/3 conferem** (RC 0; heap só build-id) |
| Matriz A | portão A planejado, sem executar; B bloqueado | **PLANEJADA** (nova ordem+janela exigidas) |

## B. Base, isolamento e pins

- `lab-isolado` copiado em leitura de `E7-R80` para `E7-R81` (sem reciclar
  saídas/caches: `build/`, `.gradle/`, `.kotlin/`, `.git/`, `.cxx/` removidos;
  baseline pós-cópia 0 diff). R68 usada como referência independente.
- Inventário fonte em [E7-R81-DIFF.txt](../evidencias/E7-R81/E7-R81-DIFF.txt):
  **93 → 97 arquivos**: +`GraniteE7R81Gate.kt`, +`GraniteE7R81GateTest.kt`,
  +`GraniteE7R81EngineTest.kt`, +`GraniteE7R81BatchTest.kt`;
  M `GraniteNarEngine.kt` (255200 B) e `GraniteE6R1Bench.kt` (93740 B).
- Intactos: `GraniteEncoderTuning.kt`, pesos/janelas/bucket/`PRESERVE`/prepack/threads
  do editor/`accuracy_level`, `app/build.gradle` (`externalNativeBuild`). P4 segue
  opt-in (`pipeline_t400=false` idêntico ao P1 no plano A). P7 arquivada; sem P6/E8/E9.
- Pins nesta rodada: `libonnxruntime.so` `f1caf544…7a32c` ✓;
  `libonnxruntime4j_jni.so` `2483a05b…0c6e` ✓;
  `libgranite_lab_heap.so` 5272 B, deltas de 20 B só em 736–755 (build-id) vs R80.

## C. O que mudou no motor (caminho real)

1. **Vedação terminal no `load`**: `deveRecusarLoadTerminal()` (mesmo predicado dos
   testes) recusa antes de `logSink`, nativos ou `release()` de limpeza; segundo
   refusal no ponto de fechamento, sem reset no PID; `catch` não chama
   `closeSessions()` com terminal (defesa compartilhada, não qualifica P4).
2. **Token inequívoco**: `ultimoReleaseToken` (`batch/nonce/cél/PID/starttime`) +
   `tokenCelulaAtual`; limpeza interna do `load` usa `null` (nunca prova a anterior).
   `release()` carimba token + `rss/pss` antes/depois (válidos, nunca só JNI).
   `CAPTURE release_heap` publica `token/rss/pss`.
3. **Fronteira estrita**: `GraniteE7R81Gate.parseVmHwmEstrito` (1 linha
   `VmHWM: <int> kB`, sem dígitos de lixo/JSON); triagem/teto cumulativos;
   bateria válida + AC (não sensor 95).

## D. O que mudou na bancada (mesmo validador/laco)

- Rota: `portao_a_explicito` (default false; hot path normal inalterado sem opção) +
  `pipeline_t400`/`intra_op` pinados (`false/null`, rejeita diferente antes de inferir).
- Recibo por célula: `token/release_token/identidade/herdado/rss/pss/bateria/ac/
  fronteira/terminal` + `release_heap` da própria célula.
- Despacho: `loopPortaoA` (mesmo decisor dos testes) — `failed`/exceção/ausente/
  gravação/herdado/`VmHWM`/bateria/AC/terminal bloqueiam antes do próximo `load`,
  sem retry; `aborted` com motivo/parou/não-iniciou, nunca `done`. Despachante
  não inicia nada após terminal. Lote explícito exige exatamente 2 jobs `runs=1`.
- Parser de log/supervisor que só lê depois do batch não é trava primária.

## E. Provas JVM (mesmos objetos da produção)

- `GraniteE7R81GateTest` (13): estrito (lixo/JSON/multi => null); triagem/teto
  exatas; bateria/AC; plano A; avanço trava em cada motivo; token exige tupla.
- `GraniteE7R81EngineTest` (4): worker vivo => `TimeoutTerminal`; `release()`
  recusa sem close/purga; `load` recusa via mesmo predicado sem reset; token e
  limpeza `null` separados.
- `GraniteE7R81BatchTest` (8): duas válidas `load→infer→release` 2x com `done`;
  primeira falha (`false`/JNI/exceção/herdado/gravação/`VmHWM`/bateria/AC/`null`/
  terminal/fronteira) => zero 2º `load`, sem `done`; RED R80 (2 cargas) vs GREEN R81.
- RED/GREEN: R80 (2ª carga indevida) REPROVADA; R81 (fail-closed) APROVADA.
- Totais: core 306 (305 ✓ + H0 fixtures, idêntica R68/R79/R80 — suite NÃO marcada
  verde; nenhuma falha nova); app 22/22 ✓. Logs+XMLs em `evidencias/E7-R81/`.

## F. Build, APK e auditoria física

- `:granite-core:testDebugUnitTest` RC 1 (só H0); `:app:testDebugUnitTest` RC 0;
  `:app:assembleDebug` RC 0 (`BUILD SUCCESSFUL`).
- `E7-R81-candidato.apk`: **11276659 B**,
  SHA-256 `4bb0e8d32b30d4c00547c1682221a853975fe3e7f4e24d083d9709a44bcc5cd2`
  (brutos+APK em `granite-lab/build/E7-R81-resultados-20261127/`). Sem instalar.
- ZIP físico RC 0, exatamente 3 `.so` em `lib/arm64-v8a/`: heap 5272 B
  (`1053d7cd…`), ORT 23990744 B (pin ✓), JNI 111504 B (pin ✓).
  Heap vs R80: 20 B só no build-id (736–755); sem divergência de código.

## G. Matriz A (planejada, NÃO executada)

Ver [E7-R81-MATRIZ-A.md](../evidencias/E7-R81/E7-R81-MATRIZ-A.md).
**Portão A** (P4 off): par mínimo `release → load` no mesmo PID (duas células reais
com nova carga), `runs=1`, PID fresco, identidade comum, `acc4` pinado
(`68669a57…`, `.data` `9e7102e3…`), par `de_de_1512 → de_de_1520` (SHAs no campo),
`release_heap.applied=true`, `VmRSS`/`Pss_Anon` antes/depois e `VmHWM` por célula
(triagem `2935808`, duro `3145728`), bateria `≤36,0 °C`, AC, abortos honestos,
custódia SHA e trava exclusiva. **Portão B bloqueado** (sem P4/F01/promoção).
Campo exige nova revisão + SHAs exatos + janela exclusiva no OnePlus 15.

## H. Limitações e decisão

- Compilado ≠ testado com dublês ≠ medido no Android. Sem paridade ARM64, sem
  memória recuperada por ter chamado o JNI, sem tempo ganho, sem promoção de P4.
- H0 segue bloqueado por fixture ausente (fora do escopo); E8/E9 fora; P7 arquivada.
- Gates de fronteira não garantem ausência de pico futuro durante a inferência.
- **Decisão: pacote R81 selado no PC como protótipo corrigido; APK NÃO liberado
  para campo.** Próximo passo só com revisão + aprovação dos SHAs exatos + janela
  exclusiva (portão A primeiro, B bloqueado).
