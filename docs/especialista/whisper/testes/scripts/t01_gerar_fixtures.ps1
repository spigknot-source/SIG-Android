# =====================================================================
# T01 / Frente C — FIXTURES SINTETICAS PT-BR do Whisper
#
# Gerador: o MESMO da campanha `microfones` (R02) —
#   voz pt-BR "Microsoft Maria Desktop" via System.Speech (SAPI),
#   montagem por ffmpeg -> WAV PCM 16 kHz mono s16le.
#
# Saidas (fora do git):
#   C:\Temp\sig-whisper-testes\fixtures\<ID>.wav
#   C:\Temp\sig-whisper-testes\fixtures\ref-<ID>.txt
#
# Regras do plano §5: PT-BR, 16 kHz mono PCM16, com PALAVRAS-MARCADORAS
# unicas por fixture para provar de qual audio veio o texto exibido.
#
# ATENCAO (armadilha do PowerShell): variaveis sao case-insensitive, entao
# `$texto` e `$TEXTO` sao a MESMA variavel. A versao anterior deste script
# zerava o dicionario no primeiro `$texto = ...` e gerava concat vazio.
#
# Uso: pwsh -NoProfile -File .\scripts\t01_gerar_fixtures.ps1
# =====================================================================
[CmdletBinding()]
param(
    [string]$SaidaDir = "C:\Temp\sig-whisper-testes\fixtures",
    [string]$TmpDir = "C:\Temp\sig-whisper-testes\fixtures\_tts"
)
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Speech
New-Item -ItemType Directory -Force -Path $SaidaDir, $TmpDir | Out-Null

$VOZ = "Microsoft Maria Desktop"
$SR = 16000

# ---------------------------------------------------------------- TTS -> WAV
function New-FalaWav([string]$Fala, [string]$ArquivoWav) {
    $sint = New-Object System.Speech.Synthesis.SpeechSynthesizer
    try {
        $sint.SelectVoice($VOZ)
        $sint.Rate = 0
        $sint.Volume = 100
        $fmt = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(
            22050,
            [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,
            [System.Speech.AudioFormat.AudioChannel]::Mono)
        $sint.SetOutputToWaveFile($ArquivoWav, $fmt)
        $sint.Speak($Fala)
        $sint.SetOutputToNull()
    } finally { $sint.Dispose() }
    if (-not (Test-Path -LiteralPath $ArquivoWav)) { throw "SAPI nao escreveu $ArquivoWav" }
    if ((Get-Item -LiteralPath $ArquivoWav).Length -le 1024) { throw "SAPI escreveu vazio: $ArquivoWav" }
}

function New-SilencioWav([double]$Segundos, [string]$ArquivoWav, [int]$Taxa = 22050) {
    & ffmpeg -hide_banner -loglevel error -y -f lavfi -i "anullsrc=r=$Taxa`:cl=mono" -t $Segundos -c:a pcm_s16le $ArquivoWav
    if ($LASTEXITCODE -ne 0) { throw "ffmpeg anullsrc falhou ($ArquivoWav)" }
}

function Write-Concat([string[]]$Arquivos, [string]$Lista) {
    $linhas = $Arquivos | ForEach-Object { "file '" + ($_ -replace '\\', '/') + "'" }
    Set-Content -LiteralPath $Lista -Value $linhas -Encoding ASCII
}

function Get-Duracao([string]$Arquivo) {
    return [double](& ffprobe -v error -show_entries format=duration -of csv=p=0 $Arquivo)
}

# ------------------------------------------------------- texto por fixture
$FALAS = [ordered]@{
    # 10-15 s — velocidade em audio curto, smoke, oraculo de texto.
    # MARCADOR: "codigo ALFA-SETE"
    'F-CURTO' = @(
        'Registro do plantao de hoje.',
        'Ocorrencia na rua das Acacias, duzentos e quarenta.',
        'Codigo ALFA-SETE confirmado no despacho.'
    )
    # 8-12 s — par A do oraculo em sequencia (A -> B).
    # MARCADOR: "protocolo BRAVO-TRES"
    'F-PAR-A' = @(
        'Protocolo BRAVO-TRES em andamento.',
        'Vistoria concluida no galpao norte.',
        'Nenhuma irregularidade encontrada pelos fiscais.'
    )
    # 8-12 s — par B, conteudo TOTALMENTE diferente do A.
    # MARCADOR: "protocolo DELTA-CINCO"
    'F-PAR-B' = @(
        'Protocolo DELTA-CINCO encerrado.',
        'Afericao do medidor oitocentos e doze registrada.',
        'Laudo assinado pelo responsavel tecnico.'
    )
}

# F-LONGO (~300 s) — 25 trechos com pausas naturais de 700 ms.
# MARCADOR: "codigo CHARLIE-NOVE" no inicio e no fim (integridade das pontas).
$PARAGRAFOS_LONGOS = @(
    'Codigo CHARLIE-NOVE. Registro de ocorrencias do turno.',
    'As dezenove horas e quarenta minutos a equipe foi acionada para uma vistoria de rotina na avenida central.',
    'O chamado informava um vazamento de agua na calcada proxima ao numero trezentos e vinte.',
    'No local foi confirmado que o registro do cavalete estava aberto e a agua corria para a via publica.',
    'A equipe fechou o registro e sinalizou a area com cones para evitar acidentes com pedestres.',
    'O morador relatou que o problema comeca desde a semana passada e ja havia sido comunicado ao setor responsavel.',
    'As vinte horas e dez minutos o atendimento foi encerrado sem necessidade de apoio externo.',
    'O registro fotografico foi anexado ao relatorio e encaminhado ao coordenador de plantao.',
    'Logo depois um novo chamado chegou pela central informando um semaforo apagado em um cruzamento movimentado.',
    'A equipe chegou ao cruzamento em oito minutos e confirmou a falta de energia no equipamento.',
    'O local foi sinalizado manualmente ate que o tecnico da concessionaria assumisse o reparo.',
    'Durante a espera o fluxo de veiculos foi organizado pelos agentes presentes.',
    'As vinte e uma horas o semaforo voltou a operar e a sinalizacao manual foi retirada.',
    'As vinte e uma horas e trinta minutos a equipe retornou a base para reabastecimento do veiculo.',
    'O abastecimento foi concluido e o relatorio parcial do turno foi preenchido no sistema.',
    'As vinte e duas horas uma solicitacao de apoio chegou de outra equipe que atendia a zona sul.',
    'A solicitacao pedia apenas confirmacao de um protocolo antigo, ja arquivado em sistema.',
    'A confirmacao foi enviada e o chamado foi encerrado sem deslocamento de viatura.',
    'As vinte e duas horas e quarenta minutos foi registrada uma ocorrencia de ruido excessivo em via publica.',
    'A equipe compareceu ao endereco e constatou uma reuniao em area comercial fora do horario permitido.',
    'O responsavel foi orientado a encerrar a atividade e nao houve resistencia ao pedido.',
    'O atendimento foi concluido as vinte e tres horas e dez minutos sem autuacao.',
    'As vinte e tres horas e cinquenta minutos a central informou uma baliza queimada na rotatoria norte.',
    'A equipe vistoriou o local e incluiu a troca da lampada na programacao do dia seguinte.',
    'A meia noite e cinco minutos o plantao foi transferido para a equipe seguinte sem ocorrencias em aberto.',
    'A passagem de turno foi registrada no livro proprio com a assinatura dos dois coordenadores.',
    'As seis horas da manha a equipe voltou a campo para conferir a troca da lampada na rotatoria norte.',
    'O servico foi executado em vinte minutos e a rotatoria voltou a operar normalmente.',
    'As sete horas e trinta minutos foi registrada uma solicitacao de vistoria em um imovel abandonado.',
    'A vistoria constatou acumulo de entulho e risco de criadouro de insetos no quintal dos fundos.',
    'O proprietario foi notificado e recebeu prazo de dez dias para a limpeza completa do terreno.',
    'As nove horas a equipe acompanhou a equipe de limpeza urbana na remocao dos entulhos da calcada.',
    'As dez horas e vinte minutos o servico foi concluido e o auto de conclusao foi lavrado no local.',
    'O turno foi encerrado as onze horas com trinta e quatro atendimentos registrados no sistema.',
    'Codigo CHARLIE-NOVE encerrado. O turno foi concluido sem pendencias abertas no sistema.'
)

$feitos = [ordered]@{}
$sil350 = Join-Path $TmpDir 'sil350.wav'
New-SilencioWav 0.35 $sil350

# ==================================== F-CURTO / F-PAR-A / F-PAR-B
foreach ($chave in @('F-CURTO', 'F-PAR-A', 'F-PAR-B')) {
    $frases = $FALAS[$chave]
    Write-Output ("[{0}] {1} frases" -f $chave, $frases.Count)
    $pedacos = New-Object System.Collections.Generic.List[string]
    for ($i = 0; $i -lt $frases.Count; $i++) {
        $wav = Join-Path $TmpDir ('{0}-p{1:D2}.wav' -f $chave, $i)
        New-FalaWav $frases[$i] $wav
        $pedacos.Add($wav)
        if ($i -lt $frases.Count - 1) { $pedacos.Add($sil350) }
    }
    $lista = Join-Path $TmpDir ('{0}-concat.txt' -f $chave)
    Write-Concat $pedacos.ToArray() $lista
    $bruto = Join-Path $TmpDir ('{0}-bruto.wav' -f $chave)
    & ffmpeg -hide_banner -loglevel error -y -f concat -safe 0 -i $lista -ar $SR -ac 1 -c:a pcm_s16le $bruto
    if ($LASTEXITCODE -ne 0) { throw "ffmpeg concat falhou em $chave" }
    # corta silencio SO nas pontas (areverse evita apagar as pausas internas)
    $destino = Join-Path $SaidaDir ('{0}.wav' -f $chave)
    & ffmpeg -hide_banner -loglevel error -y -i $bruto `
        -af "silenceremove=start_periods=1:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse" `
        -ar $SR -ac 1 -c:a pcm_s16le $destino
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $destino)) { throw "ffmpeg trim falhou em $chave" }
    $refTxt = ($frases -join ' ')
    Set-Content -LiteralPath (Join-Path $SaidaDir ('ref-{0}.txt' -f $chave)) -Value ($refTxt + "`n") -Encoding UTF8
    $feitos[$chave] = $destino
}

# ==================================== F-LONGO
$sil700 = Join-Path $TmpDir 'sil700.wav'
New-SilencioWav 0.70 $sil700
$pedacos = New-Object System.Collections.Generic.List[string]
for ($i = 0; $i -lt $PARAGRAFOS_LONGOS.Count; $i++) {
    $wav = Join-Path $TmpDir ('F-LONGO-p{0:D2}.wav' -f $i)
    New-FalaWav $PARAGRAFOS_LONGOS[$i] $wav
    $pedacos.Add($wav)
    if ($i -lt $PARAGRAFOS_LONGOS.Count - 1) { $pedacos.Add($sil700) }
}
Write-Output ("[F-LONGO] {0} trechos" -f $PARAGRAFOS_LONGOS.Count)
$lista = Join-Path $TmpDir 'F-LONGO-concat.txt'
Write-Concat $pedacos.ToArray() $lista
$brutoL = Join-Path $TmpDir 'F-LONGO-bruto.wav'
& ffmpeg -hide_banner -loglevel error -y -f concat -safe 0 -i $lista -ar $SR -ac 1 -c:a pcm_s16le $brutoL
if ($LASTEXITCODE -ne 0) { throw 'ffmpeg concat falhou no F-LONGO' }
$durBruto = Get-Duracao $brutoL
Write-Output ("[F-LONGO] bruto = {0:N2} s (alvo 300 s +/- 10)" -f $durBruto)
$destinoL = Join-Path $SaidaDir 'F-LONGO.wav'
if ($durBruto -gt 300.0) {
    & ffmpeg -hide_banner -loglevel error -y -i $brutoL -t 300.0 -ar $SR -ac 1 -c:a pcm_s16le $destinoL
} elseif ($durBruto -lt 290.0) {
    $apad = 'apad=pad_dur=' + [string]::Format([System.Globalization.CultureInfo]::InvariantCulture, '{0:N3}', (300.0 - $durBruto))
    & ffmpeg -hide_banner -loglevel error -y -i $brutoL -af $apad -ar $SR -ac 1 -c:a pcm_s16le $destinoL
} else {
    & ffmpeg -hide_banner -loglevel error -y -i $brutoL -ar $SR -ac 1 -c:a pcm_s16le $destinoL
}
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $destinoL)) { throw 'ffmpeg falhou no F-LONGO final' }
Set-Content -LiteralPath (Join-Path $SaidaDir 'ref-F-LONGO.txt') -Value (($PARAGRAFOS_LONGOS -join ' ') + "`n") -Encoding UTF8
$feitos['F-LONGO'] = $destinoL

# ==================================== F-SILENCIO
# 10 s de silencio digital + 10 s de ruido branco fraco (~ -46 dBFS RMS).
$sil10 = Join-Path $TmpDir 'sil10.wav'
New-SilencioWav 10.0 $sil10 $SR
$ruido10 = Join-Path $TmpDir 'ruido10.wav'
& ffmpeg -hide_banner -loglevel error -y -f lavfi -i "anoisesrc=r=$SR`:a=0.005`:c=white`:d=10" -ac 1 -c:a pcm_s16le $ruido10
if ($LASTEXITCODE -ne 0) { throw 'ffmpeg anoisesrc falhou' }
$listaS = Join-Path $TmpDir 'F-SILENCIO-concat.txt'
Write-Concat @($sil10, $ruido10) $listaS
$destinoS = Join-Path $SaidaDir 'F-SILENCIO.wav'
& ffmpeg -hide_banner -loglevel error -y -f concat -safe 0 -i $listaS -ar $SR -ac 1 -c:a pcm_s16le $destinoS
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $destinoS)) { throw 'ffmpeg falhou no F-SILENCIO' }
# referencia VAZIA de proposito: qualquer palavra produzida e alucinacao.
Set-Content -LiteralPath (Join-Path $SaidaDir 'ref-F-SILENCIO.txt') -Value "`n" -Encoding UTF8
$feitos['F-SILENCIO'] = $destinoS

# ==================================== relatorio
Write-Output ''
Write-Output '===== FIXTURES T01 ====='
$rel = @()
$brutoMan = @()
$brutoMan += '# Manifesto bruto das fixtures T01 (scripts/t01_gerar_fixtures.ps1)'
$brutoMan += "# voz=$VOZ (SAPI pt-BR) rate=0 volume=100 -> ffmpeg $SR Hz mono PCM16"
$brutoMan += "# gerado em $((Get-Date).ToString('s'))"
$brutoMan += ''
foreach ($chave in @('F-CURTO', 'F-PAR-A', 'F-PAR-B', 'F-LONGO', 'F-SILENCIO')) {
    $arq = $feitos[$chave]
    $dur = Get-Duracao $arq
    $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $arq).Hash.ToLower()
    $bytes = (Get-Item -LiteralPath $arq).Length
    $info = & ffprobe -v error -select_streams a:0 -show_entries stream=sample_rate,channels,codec_name,bits_per_raw_sample -of 'csv=p=0' $arq
    $linha = '{0,-12} {1,9:N3} s  {2,10} B  sr/ch/codec={3}  {4}' -f $chave, $dur, $bytes, $info, $hash
    Write-Output $linha
    $rel += $linha
    $brutoMan += ('{0}  bytes={1}  dur_s={2}  sr={3}  ch=1  fmt=pcm_s16le/wav  file={4}.wav' -f $hash, $bytes, $dur.ToString('N3'), $SR, $chave)
}
$rel -join "`r`n" | Set-Content -LiteralPath (Join-Path $SaidaDir '00-fixtures-geradas.txt') -Encoding UTF8
$brutoMan -join "`r`n" | Set-Content -LiteralPath (Join-Path $SaidaDir '00-manifesto-bruto.txt') -Encoding UTF8
Write-Output ''
Write-Output ('manifesto bruto: ' + (Join-Path $SaidaDir '00-manifesto-bruto.txt'))
