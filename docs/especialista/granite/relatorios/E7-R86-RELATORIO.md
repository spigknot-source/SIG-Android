# E7 R86 — inspeção comprovou R81+acc4; restituição pendente por gate térmico

**28/11/2026 · F10 · tentativa `E7-R86-20261128` · UTF-8 estrito.**
Ordem: [PROMPT-GRANITE-E7-R86-20261128](../prompts/PROMPT-GRANITE-E7-R86-20261128.md) ·
Base: [parecer R85](../pareceres/PARECER-E7-R85-20261128.md) + [R82:74–86](E7-R82-MATRIZ-A-RELATORIO.txt#L74-L86).
Preservados intactos: originais R84/R85, candidato R84 (não instalado), Whisper, SIG de produção,
`.data`, planos/recibos antigos (nonces não consumidos).

> **Resultado:** com janela exclusiva autorizada por escrito por Gustavo, a leitura remota
> comprovou no destino os dois artefatos em **estado conhecido divergente**: APK `4bb0…`
> (R81, 11276659 B — esperado controle `f4bc…` 11195563 B) e grafo `68669a…` (acc4,
> 2227877 B — esperado acc0 `6bbefb…` 2221414 B). A raiz efetiva é a externa
> (`getExternalFilesDir`; interna inexistente via `run-as`), sem cópias divergentes.
> **Nenhuma escrita foi executada**: bateria 37,0 °C no pré e 38,2 °C no pós
> (teto 36,0 °C), AC efetivo, Lab inativo, launcher no topo. Sem retry automático,
> sem alterar tela/alimentação, sem limpar estado, sem reboot, sem launch/WAV/plano/
> inferência/benchmark/A/B. Status **`parcial`** (inspeção feita, restituição bloqueada).
> **Compilado ≠ testado com dublês ≠ medido no Android.** Esta rodada mede custódia,
> não o portão A, desempenho, qualidade ou purga.

## A. Tabela de decisão

| Item | Verificador | Resultado |
|---|---|---|
| Autorização e trava | confirmação escrita + lock próprio sem tomar trava alheia | **OK** (lock 03:21:25 −03:00, só serial exato) |
| Fontes locais | bytes + SHA-256 completos dos dois pins | **CONFEREM** (APK 11195563 `f4bc…`, acc0 2221414 `6bbefb…`) |
| Raiz efetiva do grafo | externa × interna (`run-as`) | **EXTERNA ÚNICA** (interna inexistente; sem divergência) |
| APK remoto | `stat` + `sha256sum` no `base.apk` do `pm path` | **DIVERGE conhecido**: 11276659 B `4bb0…` (R81), não controle |
| Grafo remoto | `stat` + `sha256sum` no destino externo | **DIVERGE conhecido**: 2227877 B `68669a…` (acc4), não acc0 |
| Gate térmico p/ escrita | `dumpsys battery` temperatura ≤ 36,0 °C | **FALHOU**: 37,0 °C → 38,2 °C; **zero escritas** |
| Restituição | só artefato divergente, troca no mesmo FS, sem `chmod -R` | **NÃO EXECUTADA** (bloqueada pelo gate; estados registrados) |
| Exclusividade/estado | `pidof` vazio + launcher no topo + AC | **PROVADOS** (Lab inativo, sem interferência) |
| Candidato R84 / A / B | não instalar, não lançar, não despachar | **INTOCADO** (R84 segue 11284967 B `d2d8375…` no PC) |

## B. Base, isolamento e pins

- Pins da ordem (SHAs completos): controle `f4bc3435…391f4` (11195563 B);
  acc0 `6bbefb7b…9ec60` (2221414 B); R81 `4bb0e8d3…bcc5cd2`;
  acc4 `68669a57…085c68` (2227877 B). Conferência física local RC 0 nos dois pins.
- `packageDir` (`GraniteNarEngine.kt:1065-1066`): `getExternalFilesDir(null)` primeiro,
  `filesDir` como fallback. Campo confirma: grafo só existe em
  `/sdcard/Android/data/<pkg>/files/granite_nar_models/` (e espelho
  `/storage/emulated/0/…`); `run-as … files/granite_nar_models/…` = inexistente.
- Nenhuma recompilação; nenhum Gradle; suítes JVM seladas na R84/R85 valem sem reexecução.

## C. Autorização, janela e trava

- Confirmação escrita de Gustavo ("Sim, autorizo janela exclusiva E7-R86") obtida
  **antes de qualquer ADB**, inclusive leitura; sem ela o destino seria
  `bloqueada_em_recurso` sem ADB.
- Operador `lead(E7-R86)`; intervalo previsto 03:21–04:00 −03:00 de 28/11/2026;
  pacote e grafo exatos; sem dados alheios nas evidências (só o alvo autorizado).
- Trava `build/.travas-e7/aparelho-100_108_27_64_5555.lock`: `Test-Path` False antes
  (livre), adquirida 03:21:25 −03:00 com titular/serial/modelo/pacote/autorização/
  operador/início/intervalo/escopo; **liberada ao fechar** (somente a própria —
  ver §H). Dispositivo Whisper (`100.114.88.45:5555`) jamais chamado.

## D. Provas remotas (só leitura; caminhos efetivos resolvidos)

- Modelo `CPH2747`; `pm path` do pacote exato →
  `/data/app/~~6vL4ikEcUfxTElvssmN8yQ==/br.gov.sp.pcsp.granitelab.e2r17-AxgSA2nVs0SLz51cOBLW-A==/base.apk`.
- APK: `11276659` B + `4bb0e8d32b30d4c00547c1682221a853975fe3e7f4e24d083d9709a44bcc5cd2`
  (R81 conhecido; `dumpsys package` diz `versionCode=12 versionName=e6r23` — o nome
  não distingue R81 do controle; o SHA distingue).
- Grafo externo: `2227877` B + `68669a578d4c8f35c37f2c7638beb432eb94a11094f76a6f5b7594de40085c68`
  (acc4 conhecido). Diretório com 17 arquivos; `.data` presente (1657409536 B), não movido.
- `pidof` vazio (RC 1); `topResumedActivity=com.android.launcher/.Launcher`;
  AC `true` o tempo todo. Saídas completas + RCs em `remoto-pre-pos-E7-R86.txt` e
  brutos `E7-R86-resultados-20261128/`.

## E. Sem escrita, sem launch, sem A/B (gate térmico)

- Pré `temperature 370` (37,0 °C, level 30) e pós `temperature 382` (38,2 °C,
  level 31): **acima do teto 36,0 °C**, em subida, com AC e carga rápida.
  Por ordem (§1/§2.3): parar; sem matar processos, alterar tela/alimentação,
  limpar estado ou reiniciar para "fazer passar"; sem retry automático.
- Consequência: `adb install -r`, `push/cp/staging`, `chmod`, `force-stop`,
  `stayon/locksettings`, `rm`, `am start` = **zero execuções**.
  R81+acc4 seguem instalados; controle+acc0 seguem pinados no PC.
  Prova final dos dois SHAs esperados no destino: **não alcançada** (pendente).
  Mesmo se restituído, A não iniciaria nesta rodada.

## F. Térmica e janela (gates de campo)

- Pré-dispatch: launcher no topo, Lab inativo, AC `true`, 37,0 °C.
- Pós: launcher no topo, Lab inativo, AC `true`, 38,2 °C (level 30→31).
- `thermal_zone0/temp 60800` registrado como contexto SoC (não é o gate).
- Nenhuma interferência de terceiros em primeiro plano durante a janela;
  nenhuma mudança imposta ao aparelho para resfriar.

## G. Saídas executadas (comandos e resultados)

1. `Test-Path` trava → `False`; aquisição 03:21:25 −03:00 (RC 0).
2. `Get-Item`/`Get-FileHash` host: APK 11195563 `F4BC…391F4` ✓; acc0 2221414 `6BBE…9EC60` ✓.
3. `adb devices -l` → alvo `100.108.27.64:5555 device` (RC 0; Whisper fora de escopo).
4. `getprop ro.product.model` → `CPH2747` (RC 0).
5. `pidof <pkg>` → vazio (RC 1 = inativo).
6. `dumpsys activity … | grep topResumedActivity` → `Launcher` (RC 0).
7. `dumpsys battery` pré → AC true, 30, 370 (RC 0); pós → AC true, 31, 382 (RC 0).
8. `pm path <pkg>` → `…/base.apk` (RC 0).
9. `dumpsys package` → `versionCode=12 versionName=e6r23` (RC 0; não distingue R81).
10. `stat`+`sha256sum base.apk` → 11276659 + `4bb0…` = R81 (RC 0).
11. `ls` externa do grafo (2 vistas) → 2227877 root 2026-11-27 21:16 (RC 0).
12. `run-as ls` interna → inexistente (raiz externa confirmada).
13. `stat`+`sha256sum` grafo externo → 2227877 + `68669a…` = acc4 (RC 0).
14. `ls granite_nar_models/` → 17 arquivos, `.data` presente (RC 0).
15. Nota: `grep` via pipe do `cmd` no Windows deu RC 255; repetido com `grep`
    dentro do shell do aparelho (RC 0). Sem efeito no aparelho.

## H. Entrega e manifesto

- Brutos: `D:/Projetos/granite-lab/build/E7-R86-resultados-20261128/`
  (`pre-*.txt`, `device-*.txt`, `pos-battery.txt`).
- Evidências `evidencias/E7-R86/`: `autorizacao-janela-E7-R86.txt`,
  `prova-trava-E7-R86.txt`, `conferencia-local-E7-R86.txt`,
  `remoto-pre-pos-E7-R86.txt`, `comandos-RCs-E7-R86.txt`, `E7-R86-report.json`
  (schema v3, `Draft202012Validator` + `FormatChecker`: 0 erros positivo;
  negativo `bloqueada_para_campo` 1 erro, fora do enum) e `E7-R86-SHA256.txt`
  (hash do JSON na primeira linha; este Markdown coberto).
- Trava própria **liberada** ao fechar em 2026-11-28 (verificar ausência do
  `.lock`); nada além da trava própria foi tocado para liberar.
- Limitações: sem prova de restituição (gate térmico); `versionName` não
  distingue R81/controle (só SHA); `.data`/WAVs não re-haseados no aparelho;
  sem medição de tempo/memória/paridade ARM64. Próximo passo: nova ordem +
  nova janela exclusiva com bateria ≤ 36,0 °C para restituir APK→controle e
  grafo→acc0 (estados atuais conhecidos) e comprovar os dois SHAs no destino
  antes de qualquer A. B/P4 seguem bloqueados.
