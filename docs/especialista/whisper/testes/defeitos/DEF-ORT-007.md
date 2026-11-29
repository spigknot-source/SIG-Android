# DEF-ORT-007 (candidato) — Live NPU do `v3Turbo` cai em silêncio para CPU (sem HTP) e recusa sessão longa

| Campo | Valor |
|---|---|
| **Severidade** | **S2 (proposta)** — rota silenciosamente diferente da pedida + recusa de sessão longa; texto entregue quando executa |
| **Motor** | Onnx RT — `whisper-large-v3-turbo` × NPU, ao vivo |
| **Modelo / hardware** | `v3Turbo` × `NPU` |
| **Rota** | microfone vermelho ao vivo (C4 28 s, C1 75 s) |
| **Rodada** | **T09b** Bloco 6 (`b6-turbo-npu-c4`) + Bloco 7 (`b7-v3Turbo-c1-*`, `b7-v3Turbo-c4-check-r1`) |
| **Estado** | **CANDIDATO** — 1 OK com fallback + 4 ERRO `sem Ouvindo`. Sem correção. |

## 1. Resultado esperado × obtido

| | Esperado | Obtido |
|---|---|---|
| `v3Turbo` × NPU ao vivo (C4) | recibo `htp*` (NPU), como na T09 (`15/0/0/0` chunks htp) | **recibo `cpu`** (`b6-turbo-npu-c4`, `logcat_rotas_distintas=['cpu']`, sem chunks HTP; transcrição OK, `CAUDA_OK`) — fallback silencioso NPU→CPU |
| `v3Turbo` × NPU ao vivo (C1 75 s) | sessão abre (base NPU abre normal) | **2× `sem Ouvindo` no host** (`b7-v3Turbo-c1-c1-r1`, `b7-v3Turbo-c1-DEF-r1`) **+ 2 lidas no aparelho** (`b7-v3Turbo-c1-c2_700-r1` + `b7-v3Turbo-c4-check-r1` confirmado ERRO; pulls pendentes — aparelho caiu) — a sessão sequer inicia |

## 2. Hipótese (sem correção)

Sessão HTP de streaming do turbo não se estabelece (grafo 1,6 GB?); o despacho cai para CPU EP sem aviso (C4) ou a abertura falha de vez (C1 longa e, ao fim da noite, até C4). Base NPU abre normal nas mesmas condições — específico do turbo. Possível leak de contexto DSP ao longo de muitas sessões (C4 OK às 21:48, recusas a partir das 23:0x).

## 3. Reprodução

Fogo-e-espera (sem `-w`): `am instrument -e class …T09OrtLiveTest#celulaT09 -e t09_run_id … -e t09_model v3Turbo -e t09_hw NPU …` + poll de `files/art-lab/t09b-0*/<run_id>__LIVE__r1.json`. C4: OK com rota `cpu`. C1: ERRO `sem Ouvindo` em ~2 min.

## 4. Impacto na T09b

Bloco 7 turbo 0/8 `NAO_MEDIDO (ambiente/instrumento)` com 4 evidências ERRO + 1 DEF (diagnóstico) + 1 check C4; base 8/8 OK carrega a matriz de perfis. Veredicto de severidade e correção ficam para a T10/campanha de correção.
