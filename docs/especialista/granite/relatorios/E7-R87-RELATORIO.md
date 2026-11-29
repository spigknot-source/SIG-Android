# E7 R87 — controle e acc0 restituídos e comprovados no destino

**28/11/2026 · F10 · tentativa `E7-R87-20261128` · UTF-8 estrito.**
Ordem: [PROMPT-GRANITE-E7-R87-20261128](../prompts/PROMPT-GRANITE-E7-R87-20261128.md) ·
Base: [parecer R86](../pareceres/PARECER-E7-R86-20261128.md) + [relatório R86](E7-R86-RELATORIO.md).
Preservados intactos: originais R84/R85/R86, candidato R84 (não instalado), Whisper,
SIG de produção, `.data`, planos/recibos antigos (nonces não consumidos).

> **Resultado:** com nova janela exclusiva autorizada por escrito por Gustavo, a
> leitura inicial confirmou o estado de partida conhecido (APK R81 `4bb0…` e
> grafo acc4 `68669a…`). O gate da primeira escrita falhou por AC desligado e a
> rodada esperou 315 s sem tocar o aparelho; com o carregador ligado (AC true,
> 33,9 °C) os cinco gates passaram e a restituição foi executada: `install -r`
> do controle e staging + `mv` atômico do acc0. A prova final comprova os dois
> SHAs no destino. Status **`concluida_para_revisao`** (custódia restaurada;
> portão A depende de outra ordem e outra autorização).
> **Compilado ≠ testado com dublês ≠ medido no Android.** Esta rodada mede custódia,
> não o portão A, desempenho, qualidade ou purga.

## A. Tabela de decisão

| Item | Verificador | Resultado |
|---|---|---|
| Autorização e trava | nova confirmação escrita + lock próprio sem tomar trava alheia | **OK** ("autorizo" ~07:01:39; lock 07:02:10 −03:00; só serial exato) |
| Fontes locais | bytes + SHA-256 completos dos dois pins | **CONFEREM** (APK 11195563 `f4bc…`, acc0 2221414 `6bbefb…`) |
| Estado inicial remoto | `pm path` + `stat` + `sha256sum` dos dois artefatos | **DIVERGÊNCIA conhecida** (R81 + acc4, iguais à tabela da ordem) |
| Gate térmico/AC p/ escrita | `dumpsys battery` AC true + ≤ 36,0 °C antes de cada escrita | **01 FALHO (AC)** → espera 315 s → **02–05 PASSAM** (33,9–34,2 °C) |
| Restituição APK | `install -r` do backup pinado, dados preservados | **Success** (RC 0; sem `-d`, sem desinstalar) |
| Restituição grafo | staging mesmo FS + SHA staged + `mv` + `chmod` unitário | **OK** (staged = destino = acc0; sem `-R`) |
| Prova final | tamanho + SHA de **ambos** nos caminhos re-resolvidos | **RESTAURADO** (controle `f4bc…` + acc0 `6bbefb…`) |
| Candidato R84 / A / B | não instalar, não lançar, não despachar | **INTOCADO** |

## B. Base, isolamento e pins

- Pins da ordem (SHAs completos): controle `f4bc3435…391f4` (11195563 B);
  acc0 `6bbefb7b…9ec60` (2221414 B); R81 `4bb0e8d3…bcc5cd2`;
  acc4 `68669a57…085c68`. Conferência física local RC 0 nos dois pins.
- `packageDir` (`GraniteNarEngine.kt:1065-1066`): `getExternalFilesDir(null)`
  primeiro, `filesDir` como fallback. Campo confirma: grafo só existe na raiz
  externa; `run-as … files/granite_nar_models/…` = inexistente.
- Nenhuma recompilação; nenhum Gradle; suítes JVM seladas na R84/R85 valem sem reexecução.

## C. Autorização, janela e trava

- Nova confirmação escrita de Gustavo ("autorizo", em resposta à pergunta de
  janela exclusiva vigente) obtida **antes de qualquer ADB**, inclusive leitura;
  a autorização da R86 não foi reutilizada.
- Operador `lead(E7-R87)`; intervalo previsto 07:02–07:45 −03:00 de 28/11/2026;
  pacote e grafo exatos; sem dados alheios nas evidências (só o alvo autorizado).
- Trava `build/.travas-e7/aparelho-100_108_27_64_5555.lock`: `Test-Path` False antes
  (livre), adquirida 07:02:10 −03:00 com titular/serial/modelo/pacote/autorização/
  operador/início/intervalo/escopo; **liberada ao fechar** (somente a própria —
  ver §H). Dispositivo Whisper (`100.114.88.45:5555`) jamais chamado.

## D. Provas remotas e restituição (caminhos efetivos resolvidos)

- Modelo `CPH2747`; `pm path` inicial →
  `/data/app/~~6vL4ikEcUfxTElvssmN8yQ==/br.gov.sp.pcsp.granitelab.e2r17-AxgSA2nVs0SLz51cOBLW-A==/base.apk`.
- Estado inicial: APK `11276659` B + `4bb0…` (R81); grafo externo `2227877` B +
  `68669a…` (acc4); `dumpsys package` → `versionCode=12 versionName=e6r23`
  (o nome não distingue R81 do controle; o SHA distingue).
- gate-01: AC false, 35,1 °C → falha por AC, zero escritas, espera passiva de
  315 s sem alterar carga/tela/stayon/processos. gate-02: AC true, 33,9 °C,
  level 100 → passa (carregador ligado durante a espera; executor nada alterou).
- `install -r` → Success; `push` staging (0,018 s) → staged `2221414` B +
  `6bbe…`; `mv` + `chmod 644` unitário → destino `2221414` B + `6bbe…`.
- Prova final no `pm path` re-resolvido
  (`…/~~HJwL-T0hNjsAisrPtz0R5A==/…-p_d22JcNRS_SUWRd87Df3g==/base.apk`, hash do
  caminho muda no reinstall — esperado): APK `11195563` B + `f4bc…` = controle;
  grafo `2221414` B + `6bbe…` = acc0. Diretório com 18 arquivos, sem staging
  residual; `.data` presente (1657409536 B), não movido.
- `pidof` vazio (RC 1) em todas as checagens; `topResumedActivity` era
  `com.sig.harness/.MainActivity` (Lab inativo, sem contenção no pacote alvo;
  nada operado fora do pacote autorizado). Saídas completas + RCs em
  `remoto-pre-pos-E7-R87.txt` e brutos `E7-R87-resultados-20261128/`.

## E. Sem launch, sem A/B (quatro escritas autorizadas, resto intacto)

- Escritas executadas: `install -r` (W1), `push` staging (W2), `mv`+`chmod 644`
  unitário (W4) — cada uma com gate AC+termia imediatamente anterior e RC 0.
  Sem `force-stop`, `stayon/locksettings`, `rm`, `am start`, sem retry, sem `-d`,
  sem desinstalar ou limpar dados, sem `chmod -R`.
- Pós: AC true, 34,4 °C, level 100. Planos/recibos antigos não tocados, nonces
  não consumidos, sem plano residual. Mesmo restituído, A não iniciou nesta rodada.

## F. Térmica e janela (gates de campo)

- Pré: AC false, 35,1 °C, level 100. gate-01 falho por AC.
- Espera passiva 315 s → gate-02: AC true, 33,9 °C (passa).
- Pré-install: AC true, 33,9 °C. Pré-push: AC true, 34,2 °C. Pré-mv: AC true, 34,2 °C.
- Pós: AC true, 34,4 °C, level 100.
- Nenhuma mudança imposta ao aparelho para resfriar ou alimentar; nenhuma
  interferência de terceiros no pacote alvo durante a janela.

## G. Saídas executadas (comandos e resultados)

1. `Test-Path` trava → `False`; aquisição 07:02:10 −03:00 (RC 0).
2. `Get-Item`/`Get-FileHash` host: APK 11195563 `F4BC…391F4` ✓; acc0 2221414 `6BBE…9EC60` ✓.
3. `adb devices -l` → alvo `100.108.27.64:5555 device` (RC 0; Whisper fora de escopo).
4. `getprop ro.product.model` → `CPH2747` (RC 0).
5. `pidof <pkg>` → vazio (RC 1 = inativo, pré e gate-03).
6. `dumpsys activity … | grep topResumedActivity` → `com.sig.harness/.MainActivity` (RC 0).
7. `dumpsys battery` gate-01 → AC false, 100, 351 (RC 0). GATE FALHO por AC.
8. `pm path <pkg>` → `…/~~6vL4…/…-AxgSA…/base.apk` (RC 0).
9. `dumpsys package` → `versionCode=12 versionName=e6r23` (RC 0; não distingue R81).
10. `stat`+`sha256sum base.apk` → 11276659 + `4bb0…` = R81 (RC 0).
11. `ls` externa do grafo (2 vistas) → 2227877 root 2026-11-27 21:16 (RC 0).
12. `run-as ls` interna → inexistente (RC 1; raiz externa confirmada).
13. `stat`+`sha256sum` grafo externo → 2227877 + `68669a…` = acc4 (RC 0).
14. `ls granite_nar_models/` → 18 arquivos, `.data` presente (RC 0).
15. Espera passiva 315 s (RC 0); `dumpsys battery` gate-02 → AC true, 100, 339 (RC 0).
16. gate-03 (AC true, 339) → `install -r` → Success (RC 0).
17. gate-04 (AC true, 342) → `push` staging → `stat`/`sha` staged 2221414 + `6bbe…` (RC 0).
18. gate-05 (AC true, 342) → `mv` + `chmod 644` unitário → destino 2221414 + `6bbe…` (RC 0).
19. `pm path` re-resolvido → novo caminho `…/~~HJwL…/…-p_d22…/base.apk` (RC 0).
20. `stat`+`sha256sum` novo base.apk → 11195563 + `f4bc…` = controle (RC 0).
21. `stat`+`sha256sum` grafo externo → 2221414 + `6bbe…` = acc0 (RC 0).
22. `ls … | wc -l` → 18 arquivos; staging ausente (RC 1 esperado); `dumpsys battery`
    pós → AC true, 100, 344 (RC 0).

## H. Entrega e manifesto

- Brutos: `D:/Projetos/granite-lab/build/E7-R87-resultados-20261128/`
  (pré, gates 01–05, restituição, prova final, `validar-report-R87.py`).
- Evidências `evidencias/E7-R87/`: `autorizacao-janela-E7-R87.txt`,
  `prova-trava-E7-R87.txt`, `conferencia-local-E7-R87.txt`,
  `remoto-pre-pos-E7-R87.txt`, `comandos-RCs-E7-R87.txt`, `E7-R87-report.json`
  (schema v3, `Draft202012Validator` + `FormatChecker`: 0 erros positivo;
  negativo `bloqueada_para_campo` 1 erro, fora do enum) e `E7-R87-SHA256.txt`
  (hash do JSON na primeira linha; este Markdown coberto).
- Trava própria **liberada** ao fechar em 2026-11-28 (verificar ausência do
  `.lock`); nada além da trava própria foi tocado para liberar.
- Limitações: `versionName` não distingue R81/controle (só SHA); reinstall muda
  o hash do caminho do `base.apk` (prova usou caminho re-resolvido); `.onnx`
  final root:root 644 (legível pelo app, SHA comprova conteúdo); `.data`/WAVs
  não re-haseados; sem medição de tempo/memória/paridade ARM64. Próximo passo:
  outra ordem + outra autorização para qualquer A. B/P4 seguem bloqueados.
