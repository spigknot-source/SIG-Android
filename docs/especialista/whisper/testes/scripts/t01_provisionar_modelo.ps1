# =====================================================================
# T01 / Frente B1 — provisiona o ggml-large-v3-turbo.bin no LAUNCHER
#
# Baixado do R2 em C:\Temp\sig-whisper-testes\models\. Este script:
#   1. calcula o SHA-256 local;
#   2. envia (USB quando disponivel) para a pasta de modelos do launcher;
#   3. ajusta dono/permissao iguais aos outros modelos (u0_a532 / ext_data_rw / 660);
#   4. confere TAMANHO e SHA-256 NO APARELHO.
#
# Regra do prompt: transporte oficial e o Wi-Fi; USB so para arquivo > 50 MB.
# Aqui o arquivo tem 1,62 GB -> USB. Fica registrado no log.
#
# ATENCAO: nao usar `\"` dentro de string de PowerShell (o `\` e literal e a
# aspa FECHA a string). Comandos de shell vao em here-string.
# =====================================================================
[CmdletBinding()]
param(
    [string]$Origem = 'C:\Temp\sig-whisper-testes\models\ggml-large-v3-turbo.bin',
    [string]$Pacote = 'br.gov.sp.pcsp.launcher',
    [string]$DestinoDir = '/sdcard/Android/data/br.gov.sp.pcsp.launcher/files/whisper_models',
    [string]$Nome = 'ggml-large-v3-turbo.bin',
    [long]$BytesEsperados = 1624555275,
    [string]$SerialGrande = '1164a04',
    [string]$DirEvidencias = 'D:\Projetos\SIG\docs\especialista\whisper\testes\evidencias\T01\00-prevoo'
)
$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Force -Path $DirEvidencias | Out-Null
$log = New-Object System.Collections.Generic.List[string]
function L([string]$s) { Write-Output $s; $log.Add($s) }

if (-not (Test-Path $Origem)) { throw "modelo local ausente: $Origem" }
$bytesLocal = (Get-Item $Origem).Length
L "local=$Origem bytes=$bytesLocal esperado=$BytesEsperados"
if ($bytesLocal -ne $BytesEsperados) { throw "TAMANHO local divergente: $bytesLocal != $BytesEsperados" }

$shaLocal = (Get-FileHash -Algorithm SHA256 -Path $Origem).Hash.ToLower()
L "sha256_local=$shaLocal"

$devices = (& adb devices 2>&1 | Out-String)
$usb = $devices -match ('(?m)^\s*' + [regex]::Escape($SerialGrande) + '\s+device')
$serial = if ($usb) { $SerialGrande } else { '100.114.88.45:5555' }
L "transporte=$serial (usb_disponivel=$usb)"

$destino = "$DestinoDir/$Nome"
$tmp = "/data/local/tmp/$Nome"

L "push -> $tmp"
$sw = [System.Diagnostics.Stopwatch]::StartNew()
& adb -s $serial push $Origem $tmp 2>&1 | ForEach-Object { L "  $_" }
$rc = $LASTEXITCODE
$sw.Stop()
L "push_rc=$rc push_ms=$($sw.ElapsedMilliseconds)"
if ($rc -ne 0) { throw "adb push falhou (rc=$rc)" }

$uid = (& adb -s $serial shell "dumpsys package $Pacote | grep -m1 userId=" 2>&1 | Out-String)
$uidNum = ([regex]::Match($uid, 'userId=(\d+)')).Groups[1].Value
L "launcher_uid=$uidNum"

$sh = @"
su -c 'mkdir -p $DestinoDir && cp -f $tmp $destino && chown ${uidNum}:ext_data_rw $destino && chmod 660 $destino && rm -f $tmp && ls -l $destino'
"@
L ('shell: ' + $sh.Trim())
$out = (& adb -s $serial shell $sh 2>&1 | Out-String)
L ('saida: ' + $out.Trim())

$lsLine = (& adb -s $serial shell "su -c 'ls -l $destino'" 2>&1 | Out-String).Trim()
L ('ls_aparelho: ' + $lsLine)
$tamAparelho = [long](($lsLine -split '\s+')[4])
$shaAparelho = ((& adb -s $serial shell "su -c 'sha256sum $destino'" 2>&1 | Out-String).Trim() -split '\s+')[0]
L "sha256_aparelho=$shaAparelho"

$okTam = ($tamAparelho -eq $BytesEsperados)
$okSha = ($shaAparelho -eq $shaLocal)
L "OK_TAMANHO=$okTam OK_SHA=$okSha"
$log -join "`r`n" | Set-Content -LiteralPath (Join-Path $DirEvidencias '60-modelo-turbo-provisionamento.txt') -Encoding UTF8
if (-not ($okTam -and $okSha)) { throw "provisionamento do turbo FALHOU (tam=$okTam sha=$okSha)" }
Write-Output 'PROVISIONAMENTO_OK'
