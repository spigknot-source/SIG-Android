# E7 R80 — barreira de término + gate único P4/release no caminho real (PC, selagem)

**27/11/2026 · F10 · tentativa `E7-R80-20261127` · só PC, zero ADB, sem instalação, sem execução no aparelho. UTF-8 estrito.**
Base: [parecer R79](../pareceres/PARECER-E7-R79-20261127.md), [parecer R76](../pareceres/PARECER-E7-R76-20261127.md),
[plano E7 §4](../planejamento/PLANO-E7-OTIMIZACAO-EDITOR-20261125.md#L52-L76).
Preservados intactos: snapshots selados (`E6-R23`, `E7-R68`..`E7-R79`), controle
`e6r23/12`, F01, Whisper e SIG de produção. **APK `06442490…01cd1` não instalado.**

> **Resultado:** os dois bloqueios da R79 foram corrigidos no caminho efetivamente
> chamado pelo motor e pela bancada, com o MESMO coordenador/validador em produção
> e testes (sem copiar laço/predicado): (1) barreira de término com prova real
> (`GranitePipelineTermination`: admissão encerrada + sinal pelo caminho principal +
> `isTerminated`; timeout vira estado terminal do PID sem fechar/reusar sessões nem
> nova célula); (2) gate único de P4/release (`GraniteT400PipelineGate`: requested/
> eligible/active/no-op explícitos, overlap só com interseção positiva no mesmo
> relógio, purga travando sem `lib`/`applied`/`release.ok`/`VmHWM`/anti-herança).
> 22 testes JVM novos verdes (RED R79 reprovada, GREEN R80). APK candidato compilado
> e auditado (pins ORT+JNI conferem; heap só build-id). Matriz futura planejada sem
> executar. **Nenhuma variante promovida; E8/E9 fora.** Compilado ≠ testado com
> dublês ≠ medido no Android.

## A. Tabela de decisão

| Item | Portão | Resultado |
|---|---|---|
| Barreira de término (R79 §P4-vida útil) | espera/`cancel`/`isDone`/`await` NÃO valem; prova `isTerminated`; terminal sem fechar/reusar/nova célula | **PASSA** (8 testes `TerminationR80`) |
| Elegibilidade/overlap (R79 §P4-medição) | T400+HTP+CPU+P1+sessões; `Future.get` ok com interseção 0/ausente/trocado/no-op NÃO passa | **PASSA** (12 testes `GateR80` + 6 `IntegrationR80`) |
| `release()`/purga (R76) | após closes+arena, nunca com run vivo; `false`≠sucesso; trava sem lib/applied/ok/VmHWM/herança | **PASSA** (gate + bench `release_gate`) |
| JVM granite-core | 289 testes | **288 PASSAM**; 1 falha pré-existente H0 (fixtures, idêntica R68/R79) |
| JVM app | 14 testes | **14 PASSAM** |
| Build `assembleDebug` | zero ADB | **SUCCESSFUL** |
| APK candidato | `E7-R80-candidato.apk` 11.253.463 B, SHA-256 `232d58526414e3d476b8c7ecd3c54585a167f8b74ba9e44db5c9b39055700e6d` | **SELADO, sem instalar** |
| Auditoria 3 `.so` | presença + pins | **3/3 conferem** (RC 0; heap só build-id) |
| Matriz futura | portões A/B planejados, sem executar | **PLANEJADA** (nova ordem+janela exigidas) |

## B. Base, isolamento e pins

- `lab-isolado` copiado em leitura de `E7-R79` para `E7-R80` (sem reciclar
  saídas/caches: `build/`, `.gradle/`, `.kotlin/`, `.git/`, `.cxx/` removidos;
  baseline pós-cópia 0 diff). R68 usada como referência independente.
- Inventário fonte em [E7-R80-DIFF.txt](../evidencias/E7-R80/E7-R80-DIFF.txt):
  **88 → 93 arquivos**: +`GraniteT400PipelineGate.kt`, +`GranitePipelineTermination.kt`,
  +3 testes R80; M `GraniteNarEngine.kt` (249.015 B) e `GraniteE6R1Bench.kt` (69.013 B).
- Intactos: `GraniteEncoderTuning.kt`, pesos/janelas/bucket/`PRESERVE`/prepack/threads
  do editor/`accuracy_level`, `app/build.gradle` (`externalNativeBuild`). P4 segue
  opt-in (`pipeline_t400=false` idêntico ao P1). P7 arquivada; sem P6/E8/E9.
- Pins nesta rodada: `libonnxruntime.so` `f1caf544…7a32c` ✓;
  `libonnxruntime4j_jni.so` `2483a05b…0c6e` ✓ (corrigido, R68/R79 idênticos);
  `libgranite_lab_heap.so` 5.272 B, deltas de 20 B só em 736–755 (build-id).

## C. O que mudou no motor (caminho real)

1. **Elegibilidade estrita** em `submeterAcustica`: `pipelineHabilitado=true`
   hardcoded virou gate com T400 atual+previsto, HTP estrito, editor/projetor CPU,
   P1 elegível, sessões já abertas, base R79 como piso (nunca afrouxa). Erro de
   previsão propaga (sem `getOrNull`); erro de submissão (`RejectedExecution`, fila
   cap. 1) loga `pipeline_submit_error` e sobe — nunca engolido. Dreno emite motivo.
   Config efetiva do projetor atestada por sessão (`pipeline_session_config`).
2. **Intervalos monotônicos**: `llm.run(k)` puro (sem open/cópia/fila) e
   `enc+proj.run(k+1)` puros gravam `pipeline_llm_interval` /
   `pipeline_acoustic_interval` com PID/chunk/sessão. Parede ≠ soma; janela acústica
   inteira teria rótulo separado.
3. **Overlap pelo gate**: `Future.get()` ok conta `prefetched`; `overlap` só com
   `decideOverlap` = futuro ok + eventos presentes/não trocados + não no-op +
   interseção > 0. Caso contrário `pipeline_overlap_rejected` com motivo.
4. **`aoEditorAberto` sem `runCatching`**: falha de submissão limpa só o que o uso
   abriu e propaga a causa original; troca de bucket na secundária continua proibida.
5. **Checkpoints**: interrupção + `cancelaSePedido("encoder_run")` antes/depois de cada
   run acústico; `runCatching` engolidor após `proj.run` removido (fecha só o uso e
   relança). Interrupção e causa preservadas.
6. **Barreira pelo mesmo coordenador**: `encerrarComInterrupcao` (shutdown +
   sinal + prova `isTerminated`, preservando interrupção). Timeout vira
   `pipelineEstadoTerminal` + `CAPTURE pipeline_terminated ok=false`; `release()`
   recusa (sem tocar em sessões em uso, sem purgar com run vivo) e nova célula no
   PID é proibida (supervisor: `am force-stop` + PID fresco — documentado no erro).
7. **`release()`/purga**: carimbo `cell_id` anti-herança (zerado no `load`);
   `applied=false` do JNI força `purgeOk=false`; `debugExigirPurgaRelease` carrega a
   lib independente das sondas de swap (API < 34 vira `lib_indisponivel`, sem crash).

## D. O que mudou na bancada (mesmo validador)

- Rota: `exigir_purga_release` (default false) + `pipeline_t400`/`intra_op` estritos.
- Recibo por bloco: `pipeline_requested/eligible/active/noop_reason`,
  `prefetched` vs `overlap` vs `overlap_rejected`, `llm/acoustic_intervals`,
  `drains`, `session_config`; `release_heap` com `cell_id` da própria célula.
- Portão final: `release_gate` (só cobra com purga exigida; trava sem lib/applied/
  ok/VmHWM/herança) + `p4_gate` (`Future.get` ok com interseção 0/ausente/trocado/
  no-op NÃO passa) + blocos ok. `status=ok` exige os três; `reason` aponta o gate.

## E. Provas JVM (mesmos objetos da produção)

- `GraniteT400PipelineGateR80Test` (12): elegível estrito; cada válvula trava com
  motivo; breve/sem cauda = no-op; overlap com interseção 0/ausente/trocado/no-op/
  futuro falho reprova; `false` do JNI ≠ sucesso; herança trava.
- `GranitePipelineTerminationR80Test` (8): worker cooperativo termina; worker que
  ignora interrupção vira terminal sem fechar; espera interrompida preserva e exige
  `isTerminated`; `cancel+isDone` não vale; sinal falho vira terminal; checkpoints
  identificam `encoder_run`; capacidade 1 rejeita a 3ª; 0..6 callbacks + no-op.
- `GraniteT400PipelineR80IntegrationTest` (6): caminho feliz com overlap medido;
  cancel em prefetch/editor/cauda; worker preso com retry só em PID fresco;
  no-op; falso verde R79 reprovado no gate R80.
- RED/GREEN: `Future.get()` ok com interseção 0 contava overlap na R79 (falso verde)
  e `shutdownNow`+`await` ignorado liberava `close` — ambos REPROVADOS nos gates R80;
  o caminho R80 (interseção medida + barreira com prova) APROVA.
- Totais: core 289 (288 ✓ + H0 fixtures, idêntica à R68/R79 — suite NÃO marcada
  verde; nenhuma falha nova); app 14/14 ✓. Logs+XMLs em `evidencias/E7-R80/`.

## F. Build, APK e auditoria física

- `:granite-core:testDebugUnitTest` RC 1 (só H0); `:app:testDebugUnitTest` RC 0;
  `:app:assembleDebug` RC 0 (`BUILD SUCCESSFUL`).
- `E7-R80-candidato.apk`: **11.253.463 B**,
  SHA-256 `232d58526414e3d476b8c7ecd3c54585a167f8b74ba9e44db5c9b39055700e6d`
  (brutos+APK em `granite-lab/build/E7-R80-resultados-20261127/`). Sem instalar.
- ZIP físico RC 0, exatamente 3 `.so` em `lib/arm64-v8a/`: heap 5.272 B
  (`48999010…`), ORT 23.990.744 B (pin ✓), JNI 111.504 B (pin corrigido ✓).
  Heap vs R79/R68: 20 B só no build-id (736–755); sem divergência de código.

## G. Matriz futura (planejada, NÃO executada)

Ver [E7-R80-MATRIZ-FUTURA.md](../evidencias/E7-R80/E7-R80-MATRIZ-FUTURA.md).
**Portão A** (P4 off): par mínimo `release → load` no mesmo PID (duas células reais
com nova carga), `release_heap.applied=true`, `VmRSS`/`Pss_Anon` antes/depois e
`VmHWM` por célula (triagem `2.935.808 KiB`, duro `3.145.728 KiB`).
**Portão B** (só após A): parear P4 off/on no mesmo APK+`acc4`, threads iguais
(default ORT; `1`/`2` só pós-paridade bit a bit), WAV 40 s `6×T400+T200` + curto
no-op, AB/BA em PIDs frescos, texto/CTC bit a bit, hashes do projetor em prova
separada se custoso, overlap real, 1 open/WAV, 0 open/close na acústica, ciclo e
dispersão; cancelamento separado de timing. Portões térmicos/de recurso por bloco.
Campo exige nova ordem + SHA exatos + janela exclusiva no OnePlus 15.

## H. Limitações e decisão

- Compilado ≠ testado com dublês ≠ medido no Android. Sem paridade ARM64, sem
  memória recuperada por ter chamado o JNI, sem tempo ganho, sem promoção de P4.
- H0 segue bloqueado por fixture ausente (fora do escopo); E8/E9 fora; P7 arquivada.
- **Decisão: pacote R80 selado no PC como protótipo corrigido; APK NÃO liberado
  para campo.** Próximo passo só com revisão + aprovação dos SHAs exatos + janela
  exclusiva (portão A primeiro).
