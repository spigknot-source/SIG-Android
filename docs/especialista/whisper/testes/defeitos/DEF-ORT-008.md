# DEF-ORT-008 — Microfone vermelho engole o motivo da recusa de carga

**Severidade:** S2 · **Motor:** Onnx RT · **Rota:** microfone vermelho (ao vivo) · **APK:** lab `1.519-lab` (lab ≠ produção) · **Aberta na:** revisão da T10-B · **Onda:** O1

## 1. Observável

Quando o `prepareLive` recusa a carga, o motivo fica correto no JSONL da sessão,
mas a tela mostra só **"Transcrição ao vivo finalizada."**: sem erro, sem ação e
sem nome do modelo. Para o usuário, o botão "não faz nada".

| Célula T10-B | Motivo real no JSONL (`live_load_refused`) | O que a tela mostrou |
|---|---|---|
| `b2-tela-inativo` (vermelho, `tiny` instalado e inativo) | `Prepare o pacote Onnx RT de whisper-tiny pela transcrição de arquivo…` | `Transcrição ao vivo finalizada.` · `job_iniciado=false` |
| `b3-turbo-npu-c4-novo` (vermelho, `v3Turbo` NPU) | `Onnx RT: hardware NPU indisponível para whisper-large-v3-turbo.` | `Transcrição ao vivo finalizada.` (runner: "sem Ouvindo") |
| `b3-turbo-npu-c4-reuso` (idem, outro PID) | idem | idem |

No **microfone branco**, a mesma condição de pacote inativo exibe a mensagem
explícita "Instale ou ative whisper-tiny…" (`DEF-ORT-001`). Portanto, a perda do
motivo é exclusiva da rota vermelha.

Evidência: [JSONLs puxados na revisão](../evidencias/T10-B-revisao/) ·
[MANIFESTO-T10-B-REVISAO](../manifestos/MANIFESTO-T10-B-REVISAO.sha256).
Em todos os casos, `live_terminal` registra `outcome=error`, `phase=carga` e `reason="carga recusada: …"`.

## 2. Fato e hipótese

- **Fato:** o motivo existe em `live_load_refused.reason` e `live_terminal.reason`,
  mas não chega ao status visível.
- **Hipótese (a confirmar no RED):** o caminho de falha de `prepareLive`
  (`WhisperActivity.kt:5842-5849`, texto da falha + `supersededOnRefusal`) é
  sobrescrito pelo status genérico de término do ao vivo.

## 3. Relação com outras fichas

- **`DEF-ORT-001`:** no vermelho, o bloqueio por pacote inativo acontece, mas sem mensagem.
- **`DEF-ORT-007`:** o "sem Ouvindo" do turbo NPU na T10-B é uma **recusa nomeada
  e engolida**, não uma falha muda de início. A causa da recusa está na revisão
  da T10-B §3: memória persistente de falhas da HTP.

## 4. Correção esperada e testes

- **RED:** com pacote inativo ou HTP recusada, o vermelho termina com status
  genérico, e o motivo aparece só no JSONL.
- **GREEN:** o status visível contém o motivo de `live_load_refused`, com a mesma
  ação oferecida pelo branco (ativar ou preparar o pacote, ou escolher CPU
  explicitamente). Nunca exibir "finalizada" para uma sessão que não iniciou.
- **Negativo:** uma sessão que iniciou e terminou normalmente continua com o status de sucesso.
- **Fronteira:** recusa depois do `job_fgs_start` e antes de `model_ready`.
- **Regressões:** `tiny`/`base`/`small`/`v3Turbo` × CPU/NPU no vermelho.
- **Gates:** os 6 do plano.
