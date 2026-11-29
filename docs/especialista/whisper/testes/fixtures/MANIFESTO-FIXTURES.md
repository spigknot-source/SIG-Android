# MANIFESTO DE FIXTURES — campanha `whisper/testes` (T01)

> Áudio **fora do git**: `C:\Temp\sig-whisper-testes\fixtures\`.
> Versionado aqui apenas este manifesto e as referências textuais `ref-*.txt`.

## Origem e licença

| Item | Valor |
|---|---|
| Tipo | **Fala sintética** (TTS), nenhum áudio de ocorrência real, nenhuma voz humana gravada |
| Voz | `Microsoft Maria Desktop` — SAPI5, cultura **pt-BR** |
| Motor | `System.Speech.Synthesis.SpeechSynthesizer` (.NET / SAPI), `Rate=0`, `Volume=100`, saída `22050 Hz / 16 bit / mono` |
| Montagem | `ffmpeg 8.0.1-full_build` (gyan.dev): `concat` + reamostragem para **16 kHz mono PCM16** e recorte de silêncio apenas nas pontas (`silenceremove` + `areverse`) |
| Gerador | `scripts/t01_gerar_fixtures.ps1` (este repositório, auditável) |
| Licença | Voz TTS da plataforma Windows; texto integralmente autoral (relato administrativo fictício). **Sem restrição de uso**, sem dado pessoal, sem conteúdo de ocorrência real |
| Reprodutibilidade | Mesmo script + mesma voz + mesma versão de ffmpeg ⇒ mesmo texto; o WAV final não é byte-idêntico entre máquinas (SAPI depende do runtime), por isso cada rodada registra os SHA-256 abaixo |

## Tabela de fixtures

Formato de todas: **WAV, 16 000 Hz, mono, PCM 16 bit (`pcm_s16le`)**, 44 bytes de header RIFF.

| ID | Duração | Bytes | SHA-256 | Marcador único | Uso |
|---|---:|---:|---|---|---|
| `F-CURTO` | 12,090 s | 386 968 | `a2e0a081f7701c466e7eec60b7a283acac4cd9903b2be66f1310ec9e6866ecbc` | `codigo ALFA-SETE` | velocidade em áudio curto, smoke, oráculo de texto |
| `F-PAR-A` | 11,611 s | 371 622 | `925ff6abe366907ac672fe6400ac5bd120583739991010bb378f395e505fef79` | `protocolo BRAVO-TRES` | oráculo em sequência (A → B) |
| `F-PAR-B` | 11,999 s | 384 056 | `1fae0e3bdb8b17831b92977ac79ec3bffc76ec9dabb44fb673b72b0a39f02eb2` | `protocolo DELTA-CINCO` | oráculo em sequência (A → B) |
| `F-LONGO` | 294,410 s | 9 421 200 | `36293b12195cd9fa628e2a8f3cc71e24613629784bdf393e932b2ec49d53a17d` | `codigo CHARLIE-NOVE` (início **e** fim) | caminho longo, estabilidade |
| `F-SILENCIO` | 20,000 s | 640 078 | `6d7aff9c2f1307f5be24020e86f12ab417fd61dea547bc0a127f705670e13507` | — (referência **vazia**) | alucinação / *no-speech*: 10 s de silêncio digital + 10 s de ruído branco ≈ −46 dBFS RMS |
| `F-LIVE-C5` | 121,005 s | 3 872 246 | `979cf490c4d1065d553446bf9179df6d0ed6d6b4cb177f2f2b42ab747be409f9` | `codigo ECHO-DOIS` (início), `codigo ZULU-OITO` (fim) | **T04**: fala contínua 120 s nominais p/ deriva de fila 90–120 s, oráculo da cauda e overflow de scroll (sem pausa > 700 ms — verificado `silencedetect=-40dB:d=0.7`: 0 eventos) |

> **F-LIVE-C5 (detalhe T04):** WAV 16 000 Hz mono PCM16 (`pcm_s16le`, 44 B RIFF) +
> PCM cru `F-LIVE-C5.pcm` (3 872 168 B, SHA-256 `d8c33a2cb82592256512035510486e7f627307f43ca87063b38fff56f0fb8caf`)
> para injeção no microfone vermelho. 18 frases administrativas com pausas
> inseridas de 400 ms (frases pré-aparadas do silêncio residual do TTS);
> origem: mesma voz `Microsoft Maria Desktop` / SAPI + ffmpeg 8.0.1
> (`scripts/t04_gerar_flivec5.ps1`). Referência: `ref-F-LIVE-C5.txt` (1 562 c).

**Referências**: `ref-F-CURTO.txt`, `ref-F-PAR-A.txt`, `ref-F-PAR-B.txt`, `ref-F-LONGO.txt`
(texto falado, integral). `ref-F-SILENCIO.txt` é **vazio por desenho**: qualquer palavra
produzida nessa fixture é alucinação do modelo.

## Por que os marcadores são palavras isoladas

`ALFA-SETE`, `BRAVO-TRES`, `DELTA-CINCO`, `CHARLIE-NOVE` são sequências que **não existem**
na língua e que não aparecem em nenhuma outra fixture. Se o texto exibido na tela contiver o
marcador de uma fixture depois de outra ter sido transcrita, a origem do texto é provada — sem
depender de o modelo acertar o resto da frase.

> A grafia falada é sem hífen (`alfa sete`). O hífen existe só na referência escrita, para
> leitura humana; o normalizador de WER/CER remove pontuação dos dois lados.

## Diferenças deliberadas em relação à campanha `microfones` (R02)

| Aspecto | R02 (`microfones`) | T01 (esta campanha) |
|---|---|---|
| Cenários | c1–c4 (fala contínua, pausas, ruído, parada) — microfone vermelho | F-CURTO / F-PAR-A / F-PAR-B / F-LONGO / F-SILENCIO — rota **arquivo pronto** |
| Voz | `Microsoft Maria Desktop` | **idem** (mesmo gerador, para comparabilidade) |
| Marcadores | ausentes | **obrigatórios** (exigência do plano §5) |
| F-LONGO | não existia | 294,4 s, 35 trechos, pausas naturais de 700 ms |

## Envio ao aparelho (não versionado)

| Destino | Conteúdo | Dono/permissão |
|---|---|---|
| `br.gov.sp.pcsp.whisperlab` → `files/art-lab/fixtures/` | `F-*.wav` + `ref-*.txt` | sandbox do lab (`run-as`) — é o que o `WhisperLabFixtureProvider` serve por `content://` |
| `br.gov.sp.pcsp.whisperlab` → `files/art-lab/pcm/` | `F-PAR-A.pcm`, `F-PAR-B.pcm`, `F-LIVE-C2.pcm`, `F-LIVE-C3.pcm`, `F-LIVE-C4.pcm`, `F-LIVE-C5.pcm`, `c1_75s.pcm` (= `F-LIVE-C1`, 16 kHz mono s16le sem header) | idem — PCM injetado no microfone vermelho |
| `/sdcard/Download/sig-testes/` | `F-*.wav` | `u0_a532`/`ext_data_rw` / 644 — sonda de produção (seletor de arquivo) |

O envio é feito por `scripts/t01_provisionar.py`; os SHA-256 acima são conferidos **no
aparelho** depois da cópia (nenhuma célula roda com fixture não verificada).

## Fixtures ao vivo F-LIVE-C1..C4 (campanha `microfones` R02, reusadas na T04)

> Origem: `docs/especialista/microfones/evidencias/R02/fixtures_manifest.md`
> (voz `Microsoft Maria Desktop`, montagem ffmpeg 8.0.1 → PCM 16 kHz mono s16le).
> Refs textuais: `C:\Temp\sig-live-fixtures\refs_c{1,2,3,4}.txt` (fora do git).
> Sem marcadores únicos (fala contínua real); o oráculo da cauda usa o conteúdo
> da frase final, não marcador.

| ID (T04) | Arquivo PCM no sandbox | Duração | Bytes PCM | SHA-256 (PCM) | Cenário R02 |
|---|---|---:|---:|---|---|
| `F-LIVE-C1` | `c1_75s.pcm` | 75,0 s | 2 400 000 | `92f51b9149e29d821042a9cc56b5fe20870f86e93cf1d1199d27fb2e3c3d993d` | fala contínua |
| `F-LIVE-C2` | `F-LIVE-C2.pcm` (de `c2_60s.pcm`) | 60,0 s | 1 920 000 | `6a3e1ec84c80726da6a5b3949fd4060aa300dbe122d1754bfcf2ba191250d1bf` | pausas curtas |
| `F-LIVE-C3` | `F-LIVE-C3.pcm` (de `c3_60s.pcm`) | 60,0 s | 1 920 000 | `542b7013f31cb1fca3214261f4a2314ab619e17055620fc04601bf46ab2576a2` | ruído ambiente |
| `F-LIVE-C4` | `F-LIVE-C4.pcm` (de `c4_28s.pcm`) | 28,0 s | 896 720 | `a0540b1d2e8727086bf55ced059c14d291eccbf4bb13d5a61c5ec5fc1eb690e4` | parada no meio da frase |
