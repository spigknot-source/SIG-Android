# PROMPT — T10-B · Diligências focais no PJA110 (B1 → B2 → B3)

Você é o **executor** da campanha de diagnóstico do Whisper no SIG Android. O fechamento quantitativo host-only foi concluído e aprovado em [REVISAO-WHISPER-TESTES-T10-R2.md](../revisoes/REVISAO-WHISPER-TESTES-T10-R2.md), e o transporte ADB do **PJA110** (`100.114.88.45:5555`) está **autorizado**. Sua tarefa é executar **somente** as diligências focais **B1 → B2 → B3** que restaram da [T10](PROMPT-WHISPER-TESTES-T10.md) para fechar as dúvidas de diagnóstico antes da campanha de correção. **Não** repita as baterias T02/T08/T09/T10-R2, **não** corrija código de produção, **não** mude defaults e **não** publique APK. O usuário não toca no aparelho.

## 0. Limites e governança (invioláveis)

- **Dispositivo único:** PJA110 / SM8550, sempre `adb -s 100.114.88.45:5555`. **Proibido usar CPH2747** (`100.108.27.64:5555`). Um driver por vez no PJA110; não usar `adb kill-server`, reboot, wipe nem mexer em serviços/permissões globais ou root para forçar resultado. Sem áudio ou dados reais — usar apenas fixtures sintéticas com SHA conferido.
- **Escopo de instrumentação:** somente `br.gov.sp.pcsp.whisperlab` / `.test` (`adb install -r` no `.test` apenas se criar runner novo `T10bOrtSondasTest.kt`, sem editar runners históricos T01–T09b). Proibidos `uninstall`, `pm clear` e `connectedDebugAndroidTest` no `br.gov.sp.pcsp.launcher`. Produção permanece **somente leitura / não validada funcionalmente**.
- **Selados intactos:** todos os arquivos cobertos pelos manifestos T01–T10-R2 (incluindo `MANIFESTO-T10-R2.sha256`, `BENCH-WHISPER-T10-R2-*.{md,csv}`, `ADENDA-PLANO-CORRECAO-T10-R2.md`, fichas `DEF-*` e `REVISAO-WHISPER-TESTES-T10-R2.md`) ficam **byte a byte intactos**. Criar somente arquivos novos `*T10-B*` / `t10b_*` / `T10b*Test.kt` e pasta `evidencias/T10-B/`.
- **Preservação do WIP:** capturar `evidencias/T10-B/git-status-antes.txt` (`git status --porcelain -uall`) antes de escrever e `git-status-depois.txt` após os entregáveis e antes do manifesto. Zero edição em `app/src/main/**`, nativas, pacotes, versões ou ZIPs. Sem stage, commit, push, assinatura ou upload.
- **Gates térmicos e telemetria:** antes de cada célula/repetição, confirmar bateria `< 38 °C`, skin HAL `< 38 °C` (não cached) e status `< 3`. Configurar `logcat -G 32M` no pré-voo. Timeout explícito por comando e por célula; `run_id` novo a cada retry; PID/job/geração vinculados à evidência. Coletar primeiro JSON/JSONL e depois logcat filtrado e limitado, com exit codes reais.
- **Vacinas de prova:** nenhum `PASS` por texto não vazio, por preferência pedida, por clique ou por ausência de log; zero `check(..., True, ...)` ou tautologias no analisador; zero `UI-inf` creditado como recibo de motor/EP; igualdade A/A não prova frescor; `balanced=true` não prova cauda meio-fala nem texto.

## A. Pré-voo no PJA110 (obrigatório antes de B1)

1. Coletar somente leitura e arquivar em `evidencias/T10-B/00-prevoo/`: modelo/serial, `ro.sys.boot_id`, pacotes instalados (`launcher`, `whisperlab`, `.test`) com `versionCode`/`versionName`/SHA-256, `libsig_whisper.so` e QAIRT, modelos ggml/ORT/NPU e identidades, `active` atual em `ort-model/`, prefs relevantes do lab (`whisper_engine_cpp`, `ort_hardware`, `whisper_threads`, modelo selecionado), dono/permissões de `files/`, bateria/skin/status térmico e espaço livre (`df`).
2. Se houver drift de APK, hashes ou pacotes em relação ao lab da T09b, registrar o novo estrato explicitamente (sem misturar silenciosamente com T09/T09b).
3. Ao final de B1–B3, se o lab alterou `active` ou prefs, restaurar aos valores observados no pré-voo pelo fluxo suportado e comprovar no snapshot final.
4. Se a conexão ADB cair, fazer no máximo **2 tentativas** de reconexão com timeout explícito; persistindo a queda, preservar parciais, marcar as células restantes como `BLOQUEADO (ADB)` e encerrar no host.

## B. Diligências focais (ordem estrita P0 → P1)

### B1 — A tela mostra a transcrição que acabou de ser feita? (P0, primeiro)

1. **A → B → A na UI real do lab** com fixtures sintéticas verificadas e distintas (`F-PAR-A` / `F-PAR-B`): iniciar em `base` ORT em rota funcional, incluindo **controle negativo** de tela previamente preenchida com A (provando que B substitui A). Aguardar estado terminal do job atual antes de comparar. Repetir transição em **arquivo → branco → vermelho** com fontes distintas e origem lab por fixture (sem microfone ambiente); registrar explicitamente qualquer controle não exercitável por UI.
   - Conferir vínculo `jobId`/`gen` + SHA da fixture de entrada e separar as **6 famílias de oráculo** do plano: (1) resultado nativo/JSONL do motor, (2) `live_transcript_text` + spans/`committed_end`, (3) `uiautomator dump`, (4) bytes do arquivo salvo (`output_file_name`), (5) clipboard com sentinela pré-gravada + payload do Share capturado sem envio + export sintético isolado, (6) cartão/resumo + status.
   - Não usar texto igual A/A para afirmar frescor; com marcadores (`BRAVO-TRES` / `DELTA-CINCO`), comparar texto bruto e normalizado. Se B não concluiu, não emitir `PASS`. Classificar cada fonte como `OK`, `STALE`, `MISTURA`, `TRUNCADO`, `DUPLICADO`, `ARQUIVO≠TELA`, `CLIPBOARD≠TELA`, `SHARE≠TELA`, `EXPORT_STALE`, `UI_DUMP≠VIEW`, `RESUMO_ERRADO` ou `NAO_MEDIDO`.
2. **Ida e volta real ORT → CPP → ORT pela UI**, com fixtures distintas entre jobs adjacentes; provar motor e hardware por recibo/telemetria real de cada passo (nunca só rótulo). Se o passo `CPP` registrar `ort-route-*` (como no S02 da T09b), invalidar a prova de troca e distinguir erro do instrumento de divergência da UI. Havendo suspeita positiva de defeito de texto, repetir até 3× sob a mesma condição (sem expandir matriz).

### B2 — Bloqueio no microfone (`DEF-ORT-001`) e hardware herdado (`DEF-ORT-003`) (P0)

1. **Controle focal `tiny` (`DEF-ORT-001`):** com pacote `tiny` instalado porém inativo (`active` apontando para outro modelo), registrar cliques reais no **branco** e no **vermelho** (mensagem exata, seleção visível, estado); ativar `tiny` pelo **fluxo real de arquivo** sem redownload, confirmar `Pronto(versionKey)` e repetir os cliques no branco e no vermelho com a mesma seleção, fixture injetada e recibo terminal (nunca equiparar `Pronto`/`Gravando`/`Carregando` a transcrição). Separar branco, vermelho, falta de nativo e `IDENTIDADE`. Estender a `base` somente se o par antes/depois em `tiny` divergir. No mesmo fluxo, sondar idioma `auto` uma vez se instrumentável: registrar recusa ou aceite terminal explícito (sem extrapolar o menu).
2. **`HYBRID` herdado em modelo menor (`DEF-ORT-003`):** com preferência `HYBRID` herdada do turbo e `tiny` ativo no ORT, sondar uma vez no **branco** e uma vez no **vermelho** pela UI (sem anular a preferência artificialmente). Conferir preferência gravada, seleção visível na UI e recibo real de hardware por inferência: `ROTA_INVALIDA` explícita, rebaixamento silencioso provado, ou `NAO_MEDIDO`. Não substituir por arquivo headless (já comprovado na T08/T09b).

### B3 — `DEF-ORT-007` (turbo NPU ao vivo) e cauda verdadeira meio-fala (P1, orçamento limitado)

1. **Rota `v3Turbo` NPU (`DEF-ORT-007`):** executar no máximo **4 células curtas** — (a) `base` NPU C4 controle, (b) `v3Turbo` NPU C4 em processo novo do lab, (c) uma repetição `v3Turbo` NPU C4 em processo reaproveitado (se estável), (d) `v3Turbo` NPU C1 apenas se C4 honrar NPU com térmico válido. Correlacionar pref, validade do pacote, hardware entregue ao dispatcher, abertura ORT/HTP, terminal (`CPU (pedido)` vs `NPU`), recibos por chunk, replay (se ocorrer) e timeout local vs perda de transporte. Sem matriz de perfis turbo; não diagnosticar leak DSP a partir de `sem Ouvindo`.
2. **Cauda verdadeira meio-fala + Cancelar (se sobrar orçamento):** em `base` NPU C4, acionar `<PARAR>` **antes do EOF, durante a fala**, registrando relógio/offset exato do PCM e a referência do prefixo realmente alimentado; parear com `<CANCELAR>` no mesmo ponto, conferindo spool drenado e sessão seguinte sem texto reaproveitado. Se o mesmo runner já capturar overflow/`scrollY` e spans, arquivar; caso contrário manter `NAO_MEDIDO`. Silêncio (`UI-inf` T09b): no máximo repetir `small` branco CPU e NPU com terminal novo e recibo independente de motor/EP (sair sem veredito de EP quando não houver prova).

## C. Entregáveis, gates e critério de parada

Produza somente arquivos novos `T10-B`:
- Runner novo (se necessário): `app/src/androidTest/java/br/gov/sp/pcsp/launcher/T10bOrtSondasTest.kt`
- Scripts de host: `scripts/t10b_driver.py` e `scripts/t10b_analisar.py` (0 `check(..., True, ...)`)
- Tabela das sondas: `benchmarks/BENCH-WHISPER-T10-B-SONDAS.{md,csv}`
- Adenda diagnóstica (impacto nas fichas existentes/abertas, sem editar fichas seladas nem T10-R2): `relatorios/ADENDA-SONDAS-T10-B.md`
- Evidências: `evidencias/T10-B/` (`00-prevoo/`, `01-b1-texto/`, `02-b2-mic-hybrid/`, `03-b3-turbo-cauda/`, `git-status-antes.txt`, `git-status-depois.txt`, `t10b-ledger.jsonl`, `t10b-checks.txt`, `INDEX.md`)
- Relatório completo (relido do disco, sem `[truncated`, com os **10 itens obrigatórios do §8** em `## 1.` a `## 10.`): `relatorios/RELATORIO-WHISPER-TESTES-T10-B.md`
- Manifesto re-hash do disco após todas as gravações, validado 100 % (excluindo o próprio manifesto): `manifestos/MANIFESTO-T10-B.sha256`

**Gates obrigatórios:** se criar ou editar `T10bOrtSondasTest.kt` (ou qualquer arquivo sob `app/`), executar e arquivar stdout e exit codes reais dos **6 gates do plano (§3)**:
1. `.\gradlew.bat :app:testDebugUnitTest --console=plain`
2. `.\gradlew.bat :app:lintDebug -Dorg.gradle.jvmargs="-Xmx3g -XX:MaxMetaspaceSize=768m" --console=plain`
3. `.\gradlew.bat :app:assembleDebug --console=plain`
4. `.\gradlew.bat -PwhisperLab=true :app:assembleDebug --console=plain`
5. `& .\scripts\tests\validate-agent-harness.tests.ps1 -Quiet`
6. `& .\scripts\check-module-map.ps1 -Quiet`

(Não chamar `BUILD SUCCESSFUL` de prova funcional; se não tocar em `app/`, declarar explicitamente na §6.)

**Itens obrigatórios do relatório (`## 1.` a `## 10.`):**
1. Resumo executivo (5–10 linhas) e veredito da rodada.
2. Estado inicial e final do aparelho e do lab (pacotes, versões, SHAs, `.so`, modelos/identidades, `active`, prefs, dono de `files/`, bateria/temperatura, armazenamento livre).
3. O que foi executado, célula por célula (B1/B2/B3), com status `PASS`/`FAIL`/`RECUSADO`/`TIMEOUT`/`BLOQUEADO`/`NAO_MEDIDO` e motivo.
4. Tabelas de métricas/oráculos e links para `BENCH-WHISPER-T10-B-SONDAS.{md,csv}`, com classe §6.4.1 e perfil VAD quando aplicável.
5. Achados: impacto nas fichas `DEF-*` (sem editar seladas) e eventuais novos defeitos com severidade.
6. Comandos relevantes e exit codes reais (builds, instalações, instrumentações, analisador e os 6 gates).
7. Desvios do prompt e justificativas.
8. Confirmações: anti-wipe, zero alteração em `app/src/main/**`, selados T01–T10-R2 intactos, WIP preservado, zero publicação.
9. Pendências finais e recomendações objetivas para a campanha de correção (Onda O1), preservando `lab ≠ produção`.
10. Lista completa de arquivos produzidos e `manifestos/MANIFESTO-T10-B.sha256` verificado.

**Pare ao entregar T10-B** e aguarde revisão do especialista. Não iniciar correções de produto (Onda O1), mudança de defaults ou publicação.
