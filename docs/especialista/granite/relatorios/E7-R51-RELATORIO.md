# Granite E7 R51 — perfil ARM64 do editor W8 (S89+S130, 1 processo, 2 forwards)

**25/11/2026 · F10 · tentativa `E7-R51-20261125` · status: concluída para revisão (campo executado, 2/2 `ok`).**
Ordem: [PROMPT-GRANITE-E7-R51-20261125.md](../prompts/PROMPT-GRANITE-E7-R51-20261125.md) ·
[parecer R50](../pareceres/PARECER-E7-R50-20261125.md) ·
[relatório R50](E7-R50-RELATORIO.md).
**Campo executado com as duas autorizações desta conversa** (APK `484c3874…` + janela OnePlus). Um processo (PID 20770), no máximo dois forwards perfilados (S89 depois S130), sem warmup/segundo forward/retries/encoder/projetor. Sem CPU-2F, F01, ORT-CPU, A8, editor NPU, Vulkan, E8/E9.
Raiz de campo `D:/Projetos/granite-lab/build/E7-R51-resultados-20261125/`; R43–R50 e controle A preservados.

## 0. Abertura — 2/2 `ok` no OnePlus, cabeça <12%, NPU não volta

| Pergunta | Resposta |
|---|---|
| **Controle preservado/devolvido?** | **Sim.** Backup `f4bc3435…` (11.195.563 B) + `e6r1-*` antes; sonda `484c3874…` (11.231.287 B) conferida no aparelho; controle reinstalado e `f4bc3435…` reconferido no aparelho antes de encerrar. |
| **Hashes pré-forward no aparelho?** | **Sim, dentro do aparelho.** APK `484c…`, grafo `6bbefb7b…`, dados `9e7102e3…`, S89-embeds `b3ce59aa…922864` / pos `aa9383bf…`, S130-embeds `0b329571…` / pos `d27961ba…904e5a77…` — divergência recusaria antes do forward; plano novo, nonce novo, saídas inexistentes. |
| **S89 perfilada?** | **Sim.** 1 sessão CPU BASIC/6T, 1 `llm.run` perfilado, `open` 2.956 / `run` 1.256 / `mat` 214 / `ctc` 134 ms, 16 IDs, `VmHWM` 2.041.264 / PSS 1.886.591 KiB, perfil `56ab3797…` (5.809.052 B, 5.152 `Node` CPU). |
| **S130 perfilada?** | **Sim.** Mesmas condições, `open` 5.099 / `run` 2.073 / `mat` 506 / `ctc` 114 ms, 30 IDs, `VmHWM` 2.145.248 / PSS 1.951.276 KiB, perfil `40f73e38…` (5.826.654 B). Portão `VmHWM≤3.145.728` passou nas duas. |
| **Atribuição?** | Corpo `MatMulNBits` 71,21%/69,38%; `lm_head` 9,32%/8,86% (**<12% → baixa prioridade**); atenção 8,64%/10,99%; normas 2,65%/2,29%; RoPE ~0,02%; casts residuais ~1%; não atribuído 1,29%/1,11%. Sem i8mm/KleidiAI (sem dado de kernel). **NPU só com ganho líquido pós-abertura/ponte/sufixo — não volta; sem editor HTP.** |
| **O que segue sem prova?** | Paridade texto/CTC contra referência, latência de produto (tempos aqui são diagnósticos) e qualquer ganho HTP/NPU. |

**Decisão:** sem gargalo de cabeça; o corpo `MatMulNBits` domina e a atenção cresce com S. Nada autoriza NPU/HTP-SEG, A8 ou reabertura de frentes vedadas.

## 1. Campo (resumo; detalhe em evidências)

- Preflight: 63%, 32,7–33,5 °C (≤36 °C), `MemAvailable` 4,5–4,9 GiB, Launcher→Lab COLD PID 20770 no topo; fora do AC com janela confirmada (registrado). Whisper intocado.
- `enableProfiling` como prefixo: coletados os `profile_*.json` efetivos com SHA igual ao recibo; pastas homônimas vazias ignoradas.
- Export: recibos/env/start/progress + 2 perfis puxados com SHA idêntico ao aparelho; logcat device-side 5.099.520 B; controle `f4bc…` de volta.

## 2. Custódia e limitações

- Preservados: E6-R23, R43–R50, controle A, F01, modelos, APK controle `e6r23/12`, APK R49 (`d5f5b3a0…`, não serve), Lab e todas as evidências anteriores; pesos grandes por caminho/tamanho/SHA.
- Entregue em `evidencias/E7-R51/`: execução, atribuição, perfis-resumo, JSON schema v3 + `FormatChecker` e manifesto com o JSON na primeira linha, incluindo este Markdown. Perfis brutos (~5,8 MB cada) e logcat ficam em `D:/Projetos/granite-lab/build/E7-R51-resultados-20261125/` referenciados por SHA.
- Limitações: 1 aparelho/1 boot; fora do AC; `loadavg` 6–8; host x86 ≠ ARM64 para o resto; testes host não repetidos (sonda já GREEN na R50); `GraniteE2R13EditorBridgeTest` segue excluído por fixture ausente.

## 3. Evidências

[Execução](../evidencias/E7-R51/E7-R51-EXECUCAO.md) ·
[Atribuição](../evidencias/E7-R51/E7-R51-ATRIBUICAO.md) ·
[Perfis-resumo](../evidencias/E7-R51/E7-R51-PERFIS.json) ·
[Relatório JSON](../evidencias/E7-R51/E7-R51-report.json) ·
[Validação](../evidencias/E7-R51/E7-R51-report-validation.txt) ·
[Manifesto](../evidencias/E7-R51/E7-R51-SHA256.txt)

Devolvido para parecer. **Nada autoriza aparelho ou APK além desta coleta selada.**
