# T01 / Frente B1 — baixa o ggml-large-v3-turbo.bin do R2 (modelo oficial do produto)
# e confere tamanho. O SHA-256 e calculado depois (arquivo de 1,6 GB).
param(
    [string]$Destino = "C:\Temp\sig-whisper-testes\models\ggml-large-v3-turbo.bin",
    [string]$Url = "https://pub-6476622beda24c82875cb84f11f660ea.r2.dev/models/whisper/ggml-large-v3-turbo.bin",
    [long]$BytesEsperados = 1624555275
)
$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force -Path (Split-Path $Destino) | Out-Null

$existente = if (Test-Path $Destino) { (Get-Item $Destino).Length } else { 0 }
Write-Output "destino=$Destino existente=$existente esperado=$BytesEsperados"

# curl com retomada; -C - continua de onde parou
$args = @("-L", "--fail", "--retry", "5", "--retry-delay", "3", "--retry-all-errors",
          "-C", "-", "-o", $Destino, $Url)
if ($existente -eq 0) { $args = @("-L", "--fail", "--retry", "5", "--retry-delay", "3", "--retry-all-errors",
                                 "-o", $Destino, $Url) }
Write-Output ("curl " + ($args -join " "))
& curl.exe @args
$rc = $LASTEXITCODE
Write-Output "curl_rc=$rc"

if (-not (Test-Path $Destino)) { Write-Output "FALHA: arquivo nao existe"; exit 2 }
$len = (Get-Item $Destino).Length
Write-Output "bytes_baixados=$len esperado=$BytesEsperados"
if ($len -ne $BytesEsperados) { Write-Output "FALHA_TAMANHO"; exit 3 }
Write-Output "OK_TAMANHO"
exit 0
