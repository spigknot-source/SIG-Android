# PROMPT — Rodada T03 · Integridade do Texto Exibido (Bateria Profunda — Whisper.cpp)

Você é o **executor** da campanha de testes do Whisper local do SIG Android no aparelho **PJA110 / SM8550** via ADB (`adb connect 100.114.88.45:5555`). **O usuário não vai tocar no celular.**

A **T02 foi aceita parcialmente** pelo especialista. **Esta é a Rodada T03** — bateria profunda de integridade do texto exibido no **Whisper.cpp**, incluindo as diligências de texto/UI do plano mestre do microfone vermelho.

---

## 0. Regras invioláveis (valem do início ao fim)

1. **Anti-wipe:** NUNCA rodar `adb uninstall`, `pm clear` ou `connectedDebugAndroidTest`/`connectedAndroidTest` contra `br.gov.sp.pcsp.launcher`. Só instrumentar `br.gov.sp.pcsp.whisperlab` / `.test` (`adb install -r` apenas no `.test`).
2. **Zero edição de produção:** NÃO alterar `app/src/main/**`, `app/src/main/cpp/**`, `NativeDependencyManager.kt`, pacotes nativos ou ZIPs. Código novo somente em `app/src/androidTest/**` (flavor `whisperlab`) e `docs/especialista/whisper/testes/scripts/`.
3. **Zero publicação / git write:** NÃO commitar, NÃO dar push, NÃO publicar nada. Preservar 100% do WIP alheio (`git status --porcelain` + `HEAD` antes/depois).
4. **Não sobrescrever T01 nem T02:** evidências novas exclusivamente em `docs/especialista/whisper/testes/evidencias/T03/` e manifesto próprio em `docs/especialista/whisper/testes/manifestos/MANIFESTO-T03.sha256`.
5. **Ausência de log não é evidência + zero fallback silencioso** de motor/hardware (sempre registrar `effectiveBackendKind()` + `native_params` + `so_sha16`).
6. **Sem tabelas digitadas à mão:** toda tabela de métricas do relatório deve ser gerada diretamente dos JSONs/CSV pelo script analisador.
7. **Sem áudio real:** usar apenas as fixtures já provisionadas (`F-CURTO`, `F-PAR-A`, `F-PAR-B`, `F-SILENCIO`, `c1_75s.pcm` = `F-LIVE-C1`).
8. **Parar ao fim da T03** após entregar o relatório obrigatório (§8 do plano) e aguardar revisão antes da T04.

---

## A. Pré-voo e saneamento rápido da T02 (sem reexecutar células da T02)

1. **Pré-voo do aparelho:** conferir `100.114.88.45:5555`, bateria (exigir ≥ 50% antes de iniciar), temperatura (< 38 °C), espaço livre, SHA-256 da `libsig_whisper.so` v15, pacotes instalados, modelos ggml e fixtures (`F-PAR-A` / `F-PAR-B` / `F-CURTO` / `F-LIVE-C1`). Salvar em `evidencias/T03/00-prevoo/`.
2. **Saneamento documental da T02 (sem reexecutar testes):**
   - Corrigir a tabela §3.5 de `relatorios/RELATORIO-WHISPER-TESTES-T02.md` para refletir os números finais de `benchmarks/BENCH-WHISPER-T02-VELOCIDADE.md` (errata de 1 linha no topo da §3.5, via script gerador — nunca transcrição manual).
   - Atualizar `defeitos/DEF-WCPP-006.md` para as 5 reproduções (incluir `l-small-opencl-padrao`) e alinhar todas as contagens.
   - Corrigir no runner da T03 a captura de `temp_pos_c` (que ficou vazia na T02): gravar `temp_fim_c` em processo + `temp_pos_c` no host por célula.

---

## B. Objetivo central da T03

Investigar a fundo o bug relatado pelo usuário (**`DEF-WCPP-002`**: *"o texto exibido na tela não corresponde à transcrição recém-feita"*) e validar todas as propriedades de integridade de texto, estado e UI, incluindo as diligências do plano mestre do microfone vermelho.

### Oráculo obrigatório de 6 fontes em cada passo

Em cada passo de cada cenário, capturar e comparar:

1. **Tela em processo:** `live_transcript_text.text` + contagem de spans `COMMITTED` vs `REVIEWABLE/DRAFT` + cores (`#FFB8F7FF` normal vs `#88B8F7FF` itálico) quando aplicável + visibilidade.
2. **Tela renderizada fora do processo:** árvore de acessibilidade serializada via `UiAutomation` (mesma fonte do `uiautomator dump`; comparação view×árvore char-exata) + screenshot nos casos críticos. Se `uiautomator dump` externo via shell colidir com a automação segurada, documentar e usar a árvore serializada como fonte 2 (com prova char-exata view×árvore).
3. **Arquivo de saída:** `lastSession.txtFile` (se existir).
4. **Resultado nativo / log da sessão:** `terminal_text` + JSONL do lab.
5. **Ações reais de saída:**
   - **Copiar:** clique real em `button_copy_live_transcript` → ler `ClipboardManager` (registrar se foi clicado um novo Copiar ou se o clipboard apenas reteve valor antigo; **não** classificar retenção pré-clique como defeito sem testar um novo Copiar).
   - **Compartilhar:** `SEND` direto com payload idêntico ao do produto + resolver do SO fotografado + BACK (se `createChooser`/`ActivityMonitor` não interceptar sob instrumentação, provar com 4 variantes e documentar; conteúdo provado, moldura do seletor é componente do SO).
   - **Exportar / Salvar em pasta:** fluxo real (`OPEN_DOCUMENT_TREE` funciona); validar arquivo gravado.
6. **Metadados da UI:** `resumo_text`, `status`, `output_file_name` (incluindo visibilidade `GONE`/`VISIBLE`).

Vereditos do oráculo: `OK`, `STALE`, `MISTURA`, `TRUNCADO`, `DUPLICADO`, `VAZIO`, `RESUMO_ERRADO`, `ARQUIVO≠TELA`, `CLIPBOARD≠TELA`, `EXPORT_STALE`, `EXPORT≠TELA`, `SHARE≠TELA`, `UI_DUMP≠VIEW`, `COMMITTED_REESCRITO`, `SCROLL_PUXADO`.

---

## C. Bateria de cenários obrigatórios (mínimo 3 reps por cenário)

Usar `tiny` (CPU) como baseline rápido e repetir cenários-chave com troca para `base`/`small` e `CPU ↔ Vulkan` para expor vazamentos entre backends/modelos. Instrumento: `T03TextIntegrityTest.kt` (oráculo de 6 fontes por passo) + `scripts/t03_driver.py` (células retomáveis por ledger, specs em `scripts/spec-t03-*.json`).

### Bloco 1 — Sequências e trocas de configuração (rota arquivo)

- **T3-S01 (A → B com uiautomator):** `F-PAR-A` seguido de `F-PAR-B` na mesma Activity; validar texto renderizado na árvore/screenshot.
- **T3-S02 (Troca de backend e idioma):** `F-PAR-A` em `tiny`/`CPU`/`pt` → `F-PAR-B` em `small`/`Vulkan`/`pt` → `F-PAR-A` em `tiny`/`CPU`/`auto`; checar texto, `resumo_text`, `effectiveBackendKind` e ausência de mistura.
- **T3-S03 (Copiar, Compartilhar e Exportar em sequência A → B):** após A, clicar Copiar, acionar Compartilhar (payload `EXTRA_TEXT`) e Exportar; rodar B; repetir Copiar/Compartilhar/Exportar e verificar se algum destino entrega texto de A, texto misturado ou metadado errado.
- **T3-S04 (Limpar + novo Copiar + novo job):** após A, clicar LIMPAR; verificar texto da tela, `status`, `resumo_text`, `lastSession`; o que acontece ao clicar **Copiar** imediatamente após Limpar (desabilita? copia vazio?); depois rodar B e validar todas as fontes.

### Bloco 2 — Cancelamento, ciclo de vida e morte de processo

- **T3-S05 (Cancelar B no meio + novo Copiar + rodar C):** concluir A, iniciar B, cancelar no meio (~1,2 s); checar tela, `status`, `lastSession`, comportamento do botão Copiar, e se callback tardio de B sobrescreve a tela após cancelar ou durante nova transcrição iniciada logo em seguida (condição de corrida de geração).
- **T3-S06 (Rotação / `recreate()` e background/foreground):**
  - **S06A (recreate pós-conclusão):** concluir A → `recreate()` (e/ou rotação real) → confirmar se o texto volta sem `lastSession` (`ARQUIVO≠TELA`), o que acontece ao clicar Copiar, Compartilhar e Salvar/Exportar nesse estado, e o que acontece ao rodar B depois.
  - **S06B (background/foreground durante job):** iniciar `F-CURTO` (em `small` CPU para durar ~18 s), mandar app para background (`KEYCODE_HOME`), aguardar 5 s, trazer de volta; checar texto/resumo/arquivo íntegros.
- **T3-S07 (Morte de processo com job em andamento e reabertura após conclusão):**
  - **S07A1:** iniciar job `F-CURTO` em `small` CPU, matar o processo no meio (`kill -9` no PID do lab) — desfecho esperado `PARCIAL`; promover parcial íntegro com marca `promovido_de_parcial`.
  - **S07A2:** reabertura pós-morte; inspecionar tela, `status`, `resumo_text`, `lastSession` e temporários/órfãos.
  - **S07B1/S07B2:** concluir A, fechar Activity e reabrir no mesmo processo e em processo novo; verificar se reaparece texto velho (`STALE`) ou se abre limpa.

### Bloco 3 — Cruzamento entre rotas (Arquivo ↔ Microfone Branco ↔ Microfone Vermelho)

- **T3-S08 (Arquivo A → Microfone Vermelho → Arquivo A):** executar arquivo `F-PAR-A`, em seguida sessão curta de microfone vermelho com PCM injetado (`c1_75s.pcm`), em seguida arquivo `F-PAR-A`; checar contaminação cruzada entre `liveText`, `LiveTextCommitter`, `lastSession`, `resumo_text`, Copiar e árvore.
- **T3-S09 (Microfone Branco ↔ Microfone Vermelho):** gravar/injetar no fluxo do microfone branco e alternar com microfone vermelho na mesma Activity; checar se texto/arquivo/resumo de um vaza para o outro.

### Bloco 4 — Integridade visual, `COMMITTED` e scroll manual no ao vivo (diligências do plano mestre)

- **T3-S10 (0 reescritas de `COMMITTED` + distinção visual + texto limpo):** durante transcrição ao vivo (`c1_75s.pcm`, `tiny` ou `base` CPU no lab), amostrar o `Spannable` de `live_transcript_text` a cada atualização: provar se trecho `COMMITTED` foi reescrito; verificar distinção visual real (`COMMITTED` `#FFB8F7FF` normal vs `REVIEWABLE/DRAFT` `#88B8F7FF` itálico); ao copiar/compartilhar durante e após a sessão, confirmar texto limpo.
- **T3-S11 (Preservação do scroll manual durante atualização incremental):** com texto suficiente para rolagem, rolar programaticamente para cima (fora do rodapé) enquanto novas atualizações do sufixo revisável chegam; medir `scrollY` ao longo de ≥ 12 atualizações e verificar se a UI puxa o scroll de volta (`SCROLL_PUXADO`) ou preserva a posição. Se o conteúdo não gerar overflow real (conteúdo ≤ view), declarar honestamente que scroll com overflow **não** foi exercitado (vira pendência da T04 com fixture longa).

### Bloco 5 — Sonda no app de produção (`br.gov.sp.pcsp.launcher`)

- **T3-P03 (Sonda real na produção, somente leitura/UI sem wipe):** abrir `br.gov.sp.pcsp.launcher` na tela Whisper, confirmar estado inicial limpo, e executar ao menos 1 fluxo A → B real se viável acionar o seletor de arquivo por ADB/uiautomator (com `F-PAR-A.wav` e `F-PAR-B.wav` em `/sdcard/Download/sig-test-t03/`, sem tocar em dados do usuário), capturando dump + screenshots + clipboard. Se o seletor do sistema bloquear automação confiável ou a engine em tela divergir (ex.: Onnx RT), documentar exatamente em qual passo bloqueou e classificar como `BLOQUEADO`, sem inventar resultado.

---

## D. Entregáveis obrigatórios da T03

Salvar tudo em `D:\Projetos\SIG\docs\especialista\whisper\testes\`:

1. `relatorios/RELATORIO-WHISPER-TESTES-T03.md` — contendo todos os 10 itens do plano §8, com tabelas geradas do JSON/CSV (nunca digitadas à mão).
2. `benchmarks/BENCH-WHISPER-T03-TEXTO.md` + `.csv` — matriz completa cenário × repetição × passo × veredito do oráculo.
3. `defeitos/DEF-WCPP-002.md` atualizada com a caracterização completa (o que reproduz 3/3, o que é não-bug, arquivo:linha exatos) + novas fichas `DEF-WCPP-007+` para cada defeito distinto encontrado + `defeitos/INDICE-DEFEITOS.md` atualizado.
4. `evidencias/T03/` com `INDEX.md`, `00-prevoo/`, `celulas/s01..s11/` + `p03-producao/`, JSONs por cenário/rep, dumps de acessibilidade, screenshots dos casos com falha/divergência, logcat filtrado, `t03_ledger.jsonl`, `t03_execucao.json`, `tabela-35-gerada.md`.
5. `manifestos/MANIFESTO-T03.sha256` (escopo próprio da T03) + atualização do `INDEX.md` da campanha.

Ao concluir, **pare** e devolva o caminho do relatório da T03 para revisão antes da T04.
