# DEF-ORT-001 — "Instale ou ative `<modelo>` no Onnx RT pelo fluxo de arquivo antes de gravar"

| Campo | Valor |
|---|---|
| **Severidade** | **S1** (bloqueia o uso da ferramenta) |
| **Motor** | Onnx RT (Fase B) |
| **Modelo / hardware** | qualquer modelo ORT (`whisper-tiny`, `whisper-base`, `whisper-small`, `whisper-large-v3-turbo`), CPU e NPU |
| **Rota** | microfone branco (grav → transcrever); ramificações em arquivo e ao vivo |
| **Rodada em que foi visto** | relato do usuário · **T07** (provado: causa raiz dupla) |
| **Estado** | **PROVADO na T07** — dois gatilhos independentes, ambos por desenho do fluxo |

## 1. Resultado esperado × obtido

| | Esperado | Obtido |
|---|---|---|
| Branco com modelo já baixado | gravar e transcrever | `Instale ou ative <modelo> no Onnx RT pelo fluxo de arquivo antes de gravar.` 4/4 (Bloco 1) |
| Branco com `active=tiny` pedindo outro modelo já instalado | gravar (ou oferecer ativação como o arquivo faz) | mesmo bloqueio 3/3, mesmo com `temVersaoInstalada=true` (Bloco 3) |
| Arquivo sem pacote | diálogo de download | `oferecerDownloadModeloOrt` (`Modelo ORT não instalado`) 4/4 |
| Arquivo com outro modelo ativo | diálogo de ativação | `oferecerAtivarModeloOrt` (`Modelo ORT já instalado` → `Usar <efetivo> instalado`) 3/3 |
| Vermelho sem pacote/nativas | recusa explícita | `IllegalStateException: nativo ORT indisponível no ao vivo: Dependências do SIG não instaladas.` 4/4 |
| Vermelho com outro modelo ativo | recusa explícita | `IllegalStateException: Prepare o pacote Onnx RT de <modelo> pela transcrição de arquivo: …` 3/3 |

Taxas T07: branco 4/4 · arquivo-download 4/4 · vermelho-antes 4/4 nativo-indisponível · `Pronto` 4/4 · troca IDENTIDADE 3/3 + default 1/1 · N1–N4 4/4 + recuperação 100 % · smoke 8/8 sem fallback.

## 2. Causa raiz dupla (provada na T07)

**Gatilho A — `ort-model/` separado dos `ggml-*.bin`.** Com os 4 `ggml-*.bin` presentes em disco e `files/ort-model` ausente, `WhisperOrtPackageFlow.estado(ctx, efetivo)` retorna `Ausente(motivo=pacote ORT nao instalado em …/files/ort-model)` (Tab. 1–2) e o branco recusa em `WhisperActivity.kt:4804-4808`. O pacote ORT não é o ggml: são diretórios e formatos distintos.

**Gatilho B — `active` único por modelo.** Com `active` = `whisper-tiny` e outro modelo já instalado e validado em `versions/` (`temVersaoInstalada=true`, `WhisperOrtRoute.temPacote=true`), `estado(ctx, outro)` retorna `Invalido(motivo=IDENTIDADE: versão ativa é ort/whisper-tiny/…, pedido ort/<outro>/…)` (Tab. 5, 3/3 + default). O branco **não oferece ativação** e repete o mesmo texto do relato; só a rota de arquivo oferece `oferecerAtivarModeloOrt`.

## 3. Reprodução por ADB (lab `br.gov.sp.pcsp.whisperlab`, PJA110 `100.114.88.45:5555`)

- Bloco 1 (pré-provisão): `am instrument …T07OrtBloco1Test` → `evidencias/T07/02-bloco1-diagnostico/logcat-bloco1.txt` (7 `T07SONDA` + 4 `branco` + 4 `contraste`).
- Bloco 3 (pós-provisão): `am instrument …T07OrtBloco3Test#pronto4de4|#trocaModeloInstalado|#negativosN1N4|#smoke8Celulas` → `evidencias/T07/04-bloco3-estados-e-smoke/logcat-t07b3-*.txt`, `estados.jsonl` (9), `negativos.jsonl` (6), `smoke.jsonl`/`smoke.csv` (8).
- Tabelas: `evidencias/T07/tabelas-t07.md` (Tabs. 1–7, geradas por `scripts/t07_analisar.py`); checks `t07-checks.txt` PASS 13/13.
- Inventário: `01-inventario-inicial/` (antes) e `03-inventario-pos-provisao/provisao.jsonl` (95 linhas, versionKeys `a76c7fc77498b3f2`, `f05b732a9354673f`, `c760dea0017aa666`, `773ded06d55ed782`).

## 4. Pontos de código exatos

- Branco: `app/src/main/java/br/gov/sp/pcsp/launcher/WhisperActivity.kt:4799` (`modeloParaPedido`), `:4804` (`estado(this, efetivo)`), `:4805-4806` (texto do bloqueio).
- Arquivo: `WhisperActivity.kt:2282-2296` (`estado` → `explicar` + `temVersaoInstalada` ? `oferecerAtivarModeloOrt` : `oferecerDownloadModeloOrt`).
- Vermelho: `WhisperActivity.kt:5319-5321` (`modeloParaPedido` → `LiveSelection`); `WhisperOrtRoute.kt:385-403` (`prepareLive`: `:392` nativo indisponível, `:399-403` `Prepare o pacote …`).
- Fluxo: `WhisperOrtPackageFlow.kt:59-75` (`estado`: `active` ausente → `Ausente`; `open` com identidade do pedido → `Invalido(IDENTIDADE)`); `:18-31` (`ModeloNaoSuportado` — não observado na T07); `:45-49` (`temVersaoInstalada` sem ser ativo).
- `temPacote`: `WhisperOrtRoute.kt:297-300` (checagem leve do ponteiro `active` — por isso `true` com `estado=Invalido`; não é divergência, ver relatório §5).

## 5. O que a T07 entregou e o que falta

Entregue: inventário real antes/depois, provisão oficial completa (ORT 4/4 + NPU 4/4 + nativas + QAIRT), prova de cada estado (`Pronto` 4/4, `IDENTIDADE` 3/3+default, N1–N4 + recuperação 100 %) e contraste nas 3 rotas. **Sem correção** (campanha só diagnostica; plano §1).

## 6. Revalidação na T09b — Bloco 1 (tela real, 2026-11-27, lab `1.519-lab`)

Com os 4 pacotes ORT instalados e o pacote do modelo ativo, **não há bloqueio**: branco e vermelho exibem `Pronto`/`Gravando` em `tiny`/`base`/`small` (3/3 reps por mic, `01-tela-def-ort/b1-branco-r{1,2,3}` + `b1-vermelho-r{4,5,6}`, cliques reais com screenshot+dump). O gatilho B **persiste**: branco com modelo inativo (`tiny`/`base` com outro `active`) repete o bloqueio `Instale ou ative whisper-{tiny,base} no Onnx RT pelo fluxo de arquivo antes de gravar.` (2/3 modelos; `small`, ativo, grava — `b1-hyb-branco-r1`, evidência preservada em `01-tela-def-ort/anexos-def001/`). Veredito: **reproduz no ORT (gatilho B; sem oferta de ativação no branco)** — escopo tela confirmado; sem correção nesta campanha.
