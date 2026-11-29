# DEF-WCPP-004 — `tiny` (e `base`) produzem texto PT-BR de baixa qualidade

| Campo | Valor |
|---|---|
| **Severidade** | **S3** (degradação de qualidade — não bloqueia uso, mas entrega texto errado se o usuário confiar nele) |
| **Motor** | Whisper.cpp |
| **Modelo / hardware** | `tiny` e `base`; medido na CPU, Vulkan e OpenCL |
| **Rota** | arquivo pronto (`F-CURTO`, PT-BR, 12,090 s) |
| **Rodada em que foi visto** | semente (screenshot CPH2747) · **T01** (medido com WER/CER) · **T02** (varredura) · **T04** (branco + vermelho: WER por modelo × fixture) |
| **Estado** | **CONFIRMADO e MEDIDO** |

## 1. O que o usuário vê

Com `tiny` na configuração padrão do produto (`beam_size=5`, `best_of=5`), o
texto em português sai truncado e com trocas de palavra. Trecho real medido na
T01 (célula `m-tiny-cpu`, repetição 1):

> `registro do plantar de hoje, ocorrência na rua das aquégeos, 240, código alfa sete confirmado no despacho.`

Referência (`ref-F-CURTO.txt`):

> `Registro do plantão de hoje. Ocorrência na rua das Acácias, duzentos e quarenta. Código ALFA-SETE confirmado no despacho.`

Três classes de erro visíveis no MESMO trecho:

| Item | Referência | Saída `tiny` |
|---|---|---|
| `plantão` | plantão | `plantar` |
| `Acácias` | acácias | `aquégeos` |
| `240` | duzentos e quarenta | `240` (dígitos, não por extenso) |

## 2. Números medidos (T01)

Fonte: `benchmarks/BENCH-WHISPER-T01-SMOKE.md` §3 (gerado do CSV, não escrito à mão).

| Modelo | Backend | WER | CER | Marcador `ALFA-SETE` reconhecido |
|---|---|---:|---:|---|
| `tiny` | **CPU** | **0,263** | 0,162 | **sim** (9/9) |
| `tiny` | **Vulkan / OpenCL** | **0,263** | 0,162 | **sim** (6/6) |
| `base` | CPU / Vulkan / OpenCL | **0,526** | 0,190 | **NÃO** (0/9) |
| `small` | CPU / Vulkan / OpenCL | **0,363** | 0,163 | **sim** (9/9) |
| `v3Turbo` | CPU / Vulkan | **0,263** | 0,151 | **sim** (7/7) — OpenCL recusado |

> **WER 0,421 com o marcador presente** é a leitura correta: o modelo identifica
> a palavra-marcadora (que não existe na língua, portanto alucinaria se não
> tivesse ouvido) mas erra uma fração grande das palavras comuns. **A qualidade
> ruim é DADO, não falha do teste** (plano §6.2 e prompt §Frente E.4).
>
> O mesmo texto, em CPU e em OpenCL, com WER idêntico até a terceira casa, é
> evidência de que a diferença de qualidade **não** vem do backend — vem do
> modelo.

## 3. Reprodução por ADB

```bash
S=100.114.88.45:5555
python docs/especialista/whisper/testes/scripts/t01_harness.py --serial $S \
    matriz --somente m-tiny-cpu,m-tiny-vulkan,m-tiny-opencl
python docs/especialista/whisper/testes/scripts/t01_harness.py --serial $S analisar
```

## 4. Evidências

- `evidencias/T01/celulas/m-tiny-cpu/*__tela.txt` — o texto integral de cada repetição.
- `benchmarks/BENCH-WHISPER-T01-SMOKE.csv` — `wer`, `cer`, `veredito` por repetição.
- `fixtures/ref-F-CURTO.txt` — referência usada no cálculo.

## 5. Hipótese de causa (arquivo:linha)

- Modelo: `ggml-tiny.bin` (77.691.713 B) e `ggml-base.bin` (147.951.465 B) são os
  menores do catálogo oficial (`WhisperActivity.kt:3784-3798`). Nenhum ajuste de
  decodificação compensa a capacidade do modelo.
- Os padrões do produto (`WhisperActivity.kt:7590-7591`, `DEFAULT_BEAM_SIZE = 5`,
  `DEFAULT_BEST_OF = 5`) são os **mais caros** e não os que produzem melhor texto
  em PT-BR curto — a varredura `beam=1,best_of=1` é a candidata da T02
  (`BENCH-T02-VELOCIDADE`), e a comparação de qualidade por perfil fica para lá.
- Números por extenso: o texto de referência usa `duzentos e quarenta` e o
  modelo devolve `240`. Isso é comportamento do tokenizer/modelo, não do app —
  e **quebra a normalização do WER** se a referência fosse escrita em dígitos.
  Por isso a referência é por extenso, como o plano §6.2 exige.

## 7. Números medidos na T04 (branco + vermelho)

Fontes: `benchmarks/BENCH-WHISPER-T04-BRANCO.md` (todas `clipboard==tela`) e
`BENCH-WHISPER-T04-LIVE-B0.md` (medianas B0).

**Branco (F-CURTO, 12 s):** `tiny` WER 0,105 · `base` 0,368 · `small` 0,211 ·
`v3Turbo` 0,105 (Vulkan e CPU idênticos até a 3ª casa — qualidade é do modelo,
não do backend, como na T01).

**Vermelho:** `F-LIVE-C1` (75 s) WER ≈ 1,0–1,3 em **todos** os modelos
(`tiny` 1,22 / `base` 1,16 / `small` 0,99 — fala contínua rápida com
compressão de marcadores é dura para todos); `F-LIVE-C5` (121 s) bem melhor:
`tiny` 0,237 / `base` 0,139–0,148 / `small` 0,070–0,071. Qualidade depende mais
da fixture (ritmo/dicção) que do tamanho do modelo no ao vivo.

## 8. Sem correção (mantido)

Não se altera modelo, `beam`/`best_of` nem prompts nesta campanha. A
recomendação de default por modelo pertence à T02/T06.
