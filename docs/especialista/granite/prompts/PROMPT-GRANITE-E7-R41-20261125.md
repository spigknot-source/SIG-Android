# Granite Lab — E7 R41: medir o arquivo de 40 s e fechar o parecer

**F10 · tentativa `E7-R41-20261125`.** Leia o [parecer R40](<../pareceres/PARECER-E7-R40-20261125.md>) e crie `todo_write`: portão; medição pareada; reconciliação crítica; entrega. Esta é uma coleta focal, não uma nova matriz. Preserve R39/R40. Não abra E8, E9, Vulkan, NPU integral nem o protocolo das R15–R37.

## 1. Portão

**Não acesse o aparelho antes de o Gustavo confirmar a janela.** Sem confirmação, não faça nem leitura de estado ou staging. Quando confirmada, use exclusivamente o OnePlus 15 CPH2747 `100.108.27.64:5555`, ligado ao AC, livre de outros fluxos e sem pressão forte de memória. Use a trava cooperativa do aparelho, adquirida exclusivamente; libere apenas a sua. Confirme o APK `e6r23/12`, pacote `br.gov.sp.pcsp.granitelab.e2r17`, SHA `f4bc3435cf0b6787d0a50f1b46629093db71014d4ef37b0f304975ca835391f4`, e os insumos de F2/H1 já preparados. Pode copiar o WAV derivado de 40 s para a pasta do Lab, conferindo o SHA no destino. Não reinstale, não altere modelos, não feche apps do usuário nem mexa no SIG. Perda de AC/exclusividade ou ambiente incerto interrompe a coleta.

## 2. Tempo e memória

- Use exclusivamente o [recorte selado da R40](<../evidencias/E7-R40/insumos/E7-R40-RECORTE-40S.json>) (L125, offset 33 s, 640.000 amostras, SHA `2da798ea97963cfbea8b8734a244bb2bbf0a8300eb3c78cc0ecd3498a6699abc`) e `ptbr-conf_1515.wav` (5,16 s, SHA `97680cde8941777497510358694a30a812a5706080f4a2041679a33d2a8efe6c`). Não recorte novamente nem repita os 202 clipes, L125 ou C86 integrais.
- Reuse CPU F2 e H1 estrita da R39: janelas internas **8 s/2 s**, T200/T400, `PRESERVE`, reparos desligados, editor CPU `int8b-blk128` 6 threads e projetor CPU. F2 FP32 ORT BASIC 4 threads; H1 sem fallback. Verifique a rota e a geometria efetivas nos recibos. O arquivo de 40 s não é um trecho T2000.
- Para cada entrada e rota, primeira célula em PID novo e até três subsequentes no mesmo processo. Alterne a ordem das rotas entre as entradas. Diferencie processo já iniciado de sessão/modelo efetivamente reutilizados. Se não houver prova de reuso, não chame a série de sessão quente nem a use como prova direta da meta de sessão quente.
- Antes de cada bloco, bateria ≤36 °C por `dumpsys battery`; se não atingir em até 10 min, bloqueie o braço, sem iniciar quente. Registre AC, temperatura de bateria e `thermalservice` separadamente antes/depois de cada execução, junto de carga e memória disponível. Sem leitura completa, o resultado é descritivo, não elegível. Preserve o aquecimento ao longo da série nos dados; não use `thermal_*` do recibo como temperatura de bateria.
- Grave PID, tempos WAV→texto e até primeiro texto, carga e instrumentação separadas, RTF, `VmHWM` e PSS pontual. Reporte medidas diretamente no WAV de 40 s frente a 10 s na melhor rota, 20 s em CPU e pico RSS ≤3 GiB; não extrapole por RTF. Declare lacunas e mantenha a decisão de produto inconclusiva onde faltar prova.

## 3. Reconciliação crítica e entrega

Com as saídas já coletadas, separe **clipes com falha** de **ocorrências** e reporte o total por rota e por tipo (números e negações). Preserve `ptbr-test_1986` (109→199 no H1, além da duplicação compartilhada) e `ptbr-conf_1618` (troca de valor no CPU); não declare aprovação semântica pelo simples empate por clipe. Se restarem casos sem adjudicação, marque pendente e preserve a [fila focal de 15](<../evidencias/E7-R40/E7-R40-FILA-ESCUTA.csv>); não altere a referência F01.

**Relatório obrigatório, mesmo em bloqueio:** `D:/Projetos/SIG/docs/especialista/granite/relatorios/E7-R41-RELATORIO.md`. Abra com metas medidas/não medidas, memória e decisão de candidatura. Em `evidencias/E7-R41/`, entregue tempos e telemetria com recibos se medidos, reconciliação crítica, relatório JSON validado em schema v3 com `FormatChecker` e manifesto SHA-256 com o JSON na primeira linha de hashes. Em bloqueio, indique a causa e não fabrique medições. E8 exige decisão e ordem próprias.
