# =====================================================================
# T04 — Fixture F-LIVE-C5 (120 s fala continua PT-BR, sem pausa > 700 ms)
# Marcador inicial: ECHO-DOIS | Marcador final: ZULU-OITO
# Voz: Microsoft Maria Desktop (SAPI pt-BR), Rate=0, Volume=100
# Montagem: ffmpeg -> WAV PCM 16 kHz mono s16le + PCM cru (headerless)
# Saidas (fora do git): C:\Temp\sig-whisper-testes\fixtures\F-LIVE-C5.wav/.pcm
#   + ref-F-LIVE-C5.txt (texto falado integral)
# Uso: pwsh -NoProfile -File .\scripts\t04_gerar_flivec5.ps1
# =====================================================================
[CmdletBinding()]
param(
    [string]$SaidaDir = "C:\Temp\sig-whisper-testes\fixtures",
    [string]$TmpDir = "C:\Temp\sig-whisper-testes\fixtures\_tts_c5"
)
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Speech
New-Item -ItemType Directory -Force -Path $SaidaDir, $TmpDir | Out-Null

$VOZ = "Microsoft Maria Desktop"
$SR = 16000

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

# 15 frases administrativas (~7.5 s cada no Rate=0) + pausas de 400 ms.
# Total alvo: 120 s (+-3 s). Pausa maxima 400 ms < 700 ms (requisito §5).
$FRASES = @(
    'Codigo ECHO-DOIS, inicio do registro continuo do turno da manha.',
    'As sete horas a equipe saiu da base para a primeira vistoria do dia na avenida central.',
    'O chamado informava um poste com a lampada queimada proximo ao numero quatrocentos e vinte.',
    'No local foi confirmado o defeito e a troca foi incluida na programacao da tarde.',
    'Apos o registro a equipe seguiu para atender um vazamento na calcada da rua das Palmeiras.',
    'O morador relatou que a agua corria desde a madrugada e ja havia molhado toda a calcada.',
    'A equipe fechou o registro do cavalete e sinalizou a area com cones de seguranca.',
    'Em seguida a central informou um semaforo intermitente em um cruzamento movimentado do centro.',
    'O tecnico resetou o controlador e o semaforo voltou a operar normalmente em meia hora.',
    'De volta a base a equipe preencheu o relatorio parcial e anexou as fotos da vistoria.',
    'Os fiscais verificaram alvaras e orientaram dois comerciantes sobre o horario de funcionamento.',
    'Ao meio dia a equipe almocou na base e revisou a escala de atendimentos da tarde.',
    'Depois a equipe acompanhou a limpeza urbana na remocao de galhos apos o vento forte de ontem.',
    'As quinze horas foi registrada uma solicitacao de vistoria em um galpao na zona industrial.',
    'A escala da noite foi confirmada e as viaturas foram abastecidas para o proximo turno.',
    'O encarregado acompanhou a visita e apresentou os documentos solicitados pelos agentes.',
    'A vistoria terminou sem autuacao e o relatorio foi assinado ainda no local.',
    'Codigo ZULU-OITO encerrado, fim do registro continuo sem nenhuma pausa longa no caminho.'
)

$sil400 = Join-Path $TmpDir 'sil400.wav'
New-SilencioWav 0.40 $sil400

$pedacos = New-Object System.Collections.Generic.List[string]
for ($i = 0; $i -lt $FRASES.Count; $i++) {
    $wav = Join-Path $TmpDir ('F-LIVE-C5-p{0:D2}.wav' -f $i)
    New-FalaWav $FRASES[$i] $wav
    # Remove silencio residual do TTS nas pontas de cada frase para que o
    # intervalo entre frases seja ~= a pausa inserida (400 ms < 700 ms).
    $trim = Join-Path $TmpDir ('F-LIVE-C5-p{0:D2}-trim.wav' -f $i)
    & ffmpeg -hide_banner -loglevel error -y -i $wav `
        -af "silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.05,areverse,silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.05,areverse" `
        -ar 22050 -ac 1 -c:a pcm_s16le $trim
    if ($LASTEXITCODE -ne 0) { throw "ffmpeg trim falhou na frase $i" }
    $pedacos.Add($trim)
    if ($i -lt $FRASES.Count - 1) { $pedacos.Add($sil400) }
}
Write-Output ("[F-LIVE-C5] {0} frases + pausas 400 ms" -f $FRASES.Count)
$lista = Join-Path $TmpDir 'F-LIVE-C5-concat.txt'
Write-Concat $pedacos.ToArray() $lista
$bruto = Join-Path $TmpDir 'F-LIVE-C5-bruto.wav'
& ffmpeg -hide_banner -loglevel error -y -f concat -safe 0 -i $lista -ar $SR -ac 1 -c:a pcm_s16le $bruto
if ($LASTEXITCODE -ne 0) { throw 'ffmpeg concat falhou no F-LIVE-C5' }
$durBruto = Get-Duracao $bruto
Write-Output ("[F-LIVE-C5] bruto = {0:N3} s (alvo 120 s)" -f $durBruto)

# Corte de silencio SO nas pontas (preserva pausas internas de 400 ms).
$destino = Join-Path $SaidaDir 'F-LIVE-C5.wav'
& ffmpeg -hide_banner -loglevel error -y -i $bruto `
    -af "silenceremove=start_periods=1:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse" `
    -ar $SR -ac 1 -c:a pcm_s16le $destino
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $destino)) { throw 'ffmpeg trim falhou no F-LIVE-C5' }
$dur = Get-Duracao $destino
$bytes = (Get-Item -LiteralPath $destino).Length
$hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $destino).Hash.ToLower()
$info = & ffprobe -v error -select_streams a:0 -show_entries stream=sample_rate,channels,codec_name -of 'csv=p=0' $destino
Write-Output ("[F-LIVE-C5] final = {0:N3} s  {1} B  {2}  {3}" -f $dur, $bytes, $info, $hash)

# PCM cru headerless para injecao no microfone vermelho (FilePcmSource).
$pcm = Join-Path $SaidaDir 'F-LIVE-C5.pcm'
& ffmpeg -hide_banner -loglevel error -y -i $destino -f s16le -ac 1 -ar $SR -c:a pcm_s16le $pcm
if ($LASTEXITCODE -ne 0) { throw 'ffmpeg pcm falhou no F-LIVE-C5' }
$pcmBytes = (Get-Item -LiteralPath $pcm).Length
$pcmHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $pcm).Hash.ToLower()
Write-Output ("[F-LIVE-C5] pcm = {0} B  {1}" -f $pcmBytes, $pcmHash)

Set-Content -LiteralPath (Join-Path $SaidaDir 'ref-F-LIVE-C5.txt') -Value (($FRASES -join ' ') + "`n") -Encoding UTF8
Write-Output 'ref-F-LIVE-C5.txt escrito'
Write-Output ''
Write-Output ("WAV : {0}  dur={1:N3}s bytes={2} sha256={3}" -f $destino, $dur, $bytes, $hash)
Write-Output ("PCM : {0}  bytes={1} sha256={2}" -f $pcm, $pcmBytes, $pcmHash)
