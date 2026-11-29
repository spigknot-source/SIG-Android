# =====================================================================
# T01 / Frente A — PRE-VOO E LINHA DE BASE (somente leitura no aparelho)
#
# Coleta o estado do PJA110 e do repositorio ANTES de qualquer alteracao e
# grava tudo em evidencias/T01/00-prevoo/. Nao instala, nao apaga, nao
# altera nada. Uso:
#
#   pwsh -NoProfile -File .\scripts\t01_prevoo.ps1               # execucao
#   pwsh -NoProfile -File .\scripts\t01_prevoo.ps1 -Sufixo fim   # estado final
#
# Regra do prompt: o transporte oficial e o Wi-Fi (100.114.88.45:5555);
# o USB (1164a04) so para transferencia grande. Aqui registramos os dois.
# =====================================================================
[CmdletBinding()]
param(
    [string]$Serial = "100.114.88.45:5555",
    [string]$Sufixo = "",
    [string]$RaizEvidencias = "D:\Projetos\SIG\docs\especialista\whisper\testes\evidencias\T01"
)

$ErrorActionPreference = "Continue"
$ProgressPreference = "SilentlyContinue"

# O harness exporta GIT_CONFIG_VALUE_n sem as chaves correspondentes, o que
# quebra qualquer comando git ("missing config key GIT_CONFIG_KEY_0").
foreach ($n in @('GIT_CONFIG_COUNT','GIT_CONFIG_KEY_0','GIT_CONFIG_KEY_1','GIT_CONFIG_KEY_2',
                 'GIT_CONFIG_KEY_3','GIT_CONFIG_KEY_4','GIT_CONFIG_KEY_5','GIT_CONFIG_KEY_6',
                 'GIT_CONFIG_KEY_7','GIT_CONFIG_KEY_8','GIT_CONFIG_KEY_9')) {
    Remove-Item -Path "env:$n" -ErrorAction SilentlyContinue
}

$Repo = "D:\Projetos\SIG"
$tag = if ($Sufixo) { "00-prevoo-$Sufixo" } else { "00-prevoo" }
$Dir = Join-Path $RaizEvidencias $tag
New-Item -ItemType Directory -Force -Path $Dir | Out-Null

function Salvar([string]$Nome, [string]$Conteudo) {
    $p = Join-Path $Dir $Nome
    [System.IO.File]::WriteAllText($p, $Conteudo, (New-Object System.Text.UTF8Encoding($false)))
    return $p
}

function Sh([string]$Cmd) {
    # executa no aparelho e devolve stdout+stderr crus
    return (& adb -s $Serial shell $Cmd 2>&1 | Out-String)
}

$resumo = [ordered]@{}

# ---------------------------------------------------------------- 1. transporte
$adbVersion = (& adb version 2>&1 | Out-String)
$devices    = (& adb devices -l 2>&1 | Out-String)
Salvar "01-adb.txt" ("## adb version`n" + $adbVersion + "`n## adb devices -l`n" + $devices)
$resumo["adb_version"] = ($adbVersion -split "`n")[1]
$resumo["devices"] = (($devices -split "`n") | Where-Object { $_ -match '\s+device\s' }) -join " | "

# ---------------------------------------------------------------- 2. propriedades
$props = Sh "getprop ro.product.model; getprop ro.product.device; getprop ro.build.version.release; getprop ro.build.version.sdk; getprop ro.soc.model; getprop ro.soc.manufacturer; getprop ro.build.display.id; getprop ro.boot.hardware; getprop ro.adb.secure; getprop ro.debuggable; getprop ro.product.cpu.abi; getprop ro.build.version.security_patch"
Salvar "02-propriedades.txt" $props

$ident = Sh "id; echo ---; uptime; echo ---; cat /proc/loadavg; echo ---; nproc"
Salvar "03-identidade-uptime.txt" $ident

# tela / energia
$tela = Sh "dumpsys power | grep -E 'mWakefulness=|Display Power' ; echo ---; settings get system screen_off_timeout; echo ---; dumpsys deviceidle enabled; echo ---; svc power stayon"
Salvar "04-tela-energia.txt" $tela

# bateria e termica
$bat = Sh "dumpsys battery; echo ---THERMALSERVICE---; dumpsys thermalservice"
Salvar "05-bateria-termica.txt" $bat
$nivel = ([regex]::Match($bat, "level:\s*(\d+)")).Groups[1].Value
$tempBat = ([regex]::Match($bat, "temperature:\s*(\d+)")).Groups[1].Value
$resumo["bateria_pct"] = $nivel
$resumo["temperatura_decic"] = $tempBat

# armazenamento
$df = Sh "df -h /data /sdcard /storage/emulated/0"
Salvar "06-armazenamento.txt" $df

# root
$root = Sh "su -c id"
Salvar "07-root.txt" $root
$resumo["root"] = ($root -split "`n" | Where-Object { $_ -match 'uid=' } | Select-Object -First 1)

# SELinux e kernel
$sel = Sh "getenforce; echo ---; uname -a; echo ---; cat /proc/version"
Salvar "08-selinux-kernel.txt" $sel

# ---------------------------------------------------------------- 3. pacotes
$pkgL = Sh "dumpsys package br.gov.sp.pcsp.launcher | head -n 120"
Salvar "10-pacote-launcher.txt" $pkgL
$pkgLab = Sh "dumpsys package br.gov.sp.pcsp.whisperlab | head -n 60"
Salvar "11-pacote-whisperlab.txt" $pkgLab
$pkgTest = Sh "dumpsys package br.gov.sp.pcsp.whisperlab.test | head -n 60"
Salvar "12-pacote-whisperlab-test.txt" $pkgTest
$pkgs = Sh "pm list packages | grep -i -E 'pcsp|whisper|onnx|qairt|qnn'"
Salvar "13-pacotes-filtrados.txt" $pkgs

# caminho e hash do base.apk instalado
$pathLauncher = (Sh "pm path br.gov.sp.pcsp.launcher").Trim()
$resumo["launcher_pm_path"] = $pathLauncher
$installLog = Sh "pm path br.gov.sp.pcsp.launcher; echo ---; pm path br.gov.sp.pcsp.whisperlab; echo ---; pm path br.gov.sp.pcsp.whisperlab.test"
Salvar "14-pm-path.txt" $installLog

# SHA-256 do APK instalado (via su, evita o limite de tamanho do exec-out)
$apkInstalado = Join-Path $Dir "launcher-base-instalado.apk"
$apkPath = ($pathLauncher -split "package:")[1]
if ($apkPath) {
    $apkPath = $apkPath.Trim()
    # copia para /data/local/tmp e calcula sha no proprio aparelho (sem trafegar 11 MB)
    Sh ("su -c 'cp $apkPath /data/local/tmp/t01-base.apk && chmod 644 /data/local/tmp/t01-base.apk'") | Out-Null
    $shaApk = Sh "sha256sum /data/local/tmp/t01-base.apk"
    Salvar "15-sha-apk-instalado.txt" ("path=$apkPath`n" + $shaApk)
    $resumo["apk_instalado_sha256"] = (($shaApk -split "\s+")[0])
    Sh "su -c 'rm -f /data/local/tmp/t01-base.apk'" | Out-Null
}

# APK local (se existir no build)
$apkLocal = Join-Path $Repo "app\build\outputs\apk\debug\app-debug.apk"
if (Test-Path $apkLocal) {
    $h = (Get-FileHash -Algorithm SHA256 -Path $apkLocal).Hash
    $sz = (Get-Item $apkLocal).Length
    $mtime = (Get-Item $apkLocal).LastWriteTime.ToString("s")
    Salvar "16-apk-local.txt" ("$apkLocal`nsha256=$h`nbytes=$sz`nmtime=$mtime")
    $resumo["apk_local_sha256"] = $h
    $resumo["apk_local_bytes"] = $sz
    $resumo["apk_local_mtime"] = $mtime
} else {
    Salvar "16-apk-local.txt" "ausente: $apkLocal"
    $resumo["apk_local_sha256"] = "AUSENTE"
}

# ---------------------------------------------------------------- 4. pacote nativo v15
$natDir = "/data/user/0/br.gov.sp.pcsp.launcher/no_backup/native_dependencies"
$natLs = Sh "su -c 'ls -la $natDir; echo ---; cat $natDir/*/.installed 2>/dev/null; echo ---; find $natDir -maxdepth 2 -type d'"
Salvar "20-nativo-dirs.txt" $natLs
$natSha = Sh "su -c 'find $natDir -name ""*.so"" -exec sha256sum {} \; | sort'"
Salvar "21-nativo-so-sha256.txt" $natSha
$natSizes = Sh "su -c 'du -sb $natDir 2>/dev/null; find $natDir -name ""*.so"" -exec ls -la {} \;'"
Salvar "22-nativo-tamanhos.txt" $natSizes

# pacote v15 no PC (manifesto do ZIP) para comparacao
$zipV15 = Join-Path $Repo "native-dependencies\build\sig-android-dependencies-v15-arm64-v8a.zip"
if (Test-Path $zipV15) {
    $hz = (Get-FileHash -Algorithm SHA256 -Path $zipV15).Hash
    Salvar "23-zip-v15-local.txt" ("$zipV15`nsha256=$hz`nbytes=$((Get-Item $zipV15).Length)")
    $resumo["zip_v15_sha256"] = $hz
} else {
    Salvar "23-zip-v15-local.txt" "ausente: $zipV15"
    # procura qualquer zip de dependencias nativas v15
    $alt = Get-ChildItem -Recurse (Join-Path $Repo "native-dependencies") -Filter "*v15*" -ErrorAction SilentlyContinue | Select-Object -First 5
    Salvar "23b-zip-v15-alternativas.txt" (($alt | ForEach-Object { $_.FullName + "  " + $_.Length }) -join "`n")
}

# manifest.json dentro do ZIP v15
if (Test-Path $zipV15) {
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $tmp = Join-Path $env:TEMP ("t01-v15-" + [guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Force -Path $tmp | Out-Null
    try {
        [System.IO.Compression.ZipFile]::ExtractToDirectory($zipV15, $tmp)
        $man = Get-ChildItem -Recurse $tmp -Filter "manifest.json" | Select-Object -First 1
        if ($man) { Copy-Item $man.FullName (Join-Path $Dir "24-v15-manifest.json") -Force }
        $ls = Get-ChildItem -Recurse $tmp -File | ForEach-Object {
            $rel = $_.FullName.Substring($tmp.Length + 1)
            $h = (Get-FileHash -Algorithm SHA256 -Path $_.FullName).Hash.ToLower()
            "$h  $($_.Length)  $rel"
        }
        Salvar "25-v15-conteudo-sha256.txt" ($ls -join "`n")
    } finally {
        Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
    }
}

# ---------------------------------------------------------------- 5. modelos ggml (launcher)
$modDir = "/sdcard/Android/data/br.gov.sp.pcsp.launcher/files/whisper_models"
$modLs = Sh "su -c 'ls -la $modDir'"
Salvar "30-modelos-launcher.txt" $modLs
$modSha = Sh "su -c 'for f in $modDir/*.bin; do sha256sum ""`$f""; done'"
if ($modSha -notmatch "\S") { $modSha = Sh "su -c 'find $modDir -name ""*.bin"" -exec sha256sum {} \;'" }
Salvar "31-modelos-launcher-sha256.txt" $modSha
$modStat = Sh "su -c 'stat -c ""%n %s %U %G %a"" $modDir $modDir/*.bin 2>/dev/null'"
Salvar "32-modelos-launcher-dono-perm.txt" $modStat

# modelos do lab (se o pacote existir)
$labModDir = "/sdcard/Android/data/br.gov.sp.pcsp.whisperlab/files/whisper_models"
Salvar "33-modelos-lab.txt" (Sh "su -c 'ls -la $labModDir 2>/dev/null; echo ---; ls -la /data/data/br.gov.sp.pcsp.whisperlab/files/ 2>/dev/null'")

# sandboxes do lab
$labSandbox = Sh "su -c 'ls -la /data/data/br.gov.sp.pcsp.whisperlab/ 2>/dev/null; echo ---FILES---; ls -la /data/data/br.gov.sp.pcsp.whisperlab/files/ 2>/dev/null; echo ---LIBS---; ls -la /data/data/br.gov.sp.pcsp.whisperlab/files/whisperlab-libs/ 2>/dev/null; echo ---ARTLAB---; ls -la /data/data/br.gov.sp.pcsp.whisperlab/files/art-lab/ 2>/dev/null'"
Salvar "34-sandbox-lab.txt" $labSandbox
$labSoSha = Sh "su -c 'sha256sum /data/data/br.gov.sp.pcsp.whisperlab/files/whisperlab-libs/libsig_whisper.so 2>/dev/null'"
Salvar "35-lab-lib-sha256.txt" $labSoSha
$resumo["lab_so_sha256"] = (($labSoSha -split "\s+")[0])

# UIDs
$uids = Sh "dumpsys package br.gov.sp.pcsp.launcher | grep -E 'userId=|firstInstallTime|lastUpdateTime|versionName|versionCode'; echo ---; dumpsys package br.gov.sp.pcsp.whisperlab | grep -E 'userId=|firstInstallTime|lastUpdateTime|versionName|versionCode'"
Salvar "36-uids-tempos.txt" $uids

# ---------------------------------------------------------------- 6. git / WIP alheio
$gitStatus = (& git -C $Repo status --porcelain 2>&1 | Out-String)
Salvar "40-git-status.txt" $gitStatus
$gitHead = (& git -C $Repo rev-parse HEAD 2>&1 | Out-String)
$gitBranch = (& git -C $Repo rev-parse --abbrev-ref HEAD 2>&1 | Out-String)
Salvar "41-git-head.txt" ("branch=$($gitBranch.Trim())`nhead=$($gitHead.Trim())")

# hash dos arquivos ja modificados/novos (WIP alheio) — prova de preservacao
$linhas = ($gitStatus -split "`n") | Where-Object { $_.Trim().Length -gt 3 }
$hashes = New-Object System.Text.StringBuilder
$n = 0
foreach ($l in $linhas) {
    $st = $l.Substring(0,2)
    $rel = $l.Substring(3).Trim()
    if ($rel -like "* -> *") { $rel = ($rel -split " -> ")[1] }
    $abs = Join-Path $Repo $rel
    if (Test-Path -LiteralPath $abs -PathType Leaf) {
        $h = (Get-FileHash -Algorithm SHA256 -LiteralPath $abs).Hash.ToLower()
        $sz = (Get-Item -LiteralPath $abs).Length
        [void]$hashes.AppendLine("$h  $sz  $st  $rel")
        $n++
    } elseif (Test-Path -LiteralPath $abs -PathType Container) {
        [void]$hashes.AppendLine("DIR                                       $st  $rel")
    } else {
        [void]$hashes.AppendLine("(ausente)                                 $st  $rel")
    }
}
Salvar "42-wip-sha256.txt" ($hashes.ToString())
$resumo["wip_arquivos"] = $n

# ---------------------------------------------------------------- 7. ferramentas do host
$tool = @()
foreach ($t in @("ffmpeg","python","py","sha256sum","curl")) {
    $c = Get-Command $t -ErrorAction SilentlyContinue
    $tool += ("{0,-10} {1}" -f $t, $(if ($c) { $c.Source } else { "(ausente)" }))
}
$tool += ""
$tool += "ffmpeg -version:"
$tool += (& ffmpeg -version 2>&1 | Select-Object -First 2 | Out-String)
$tool += "python --version:"
$tool += (& python --version 2>&1 | Out-String)
Salvar "50-ferramentas-host.txt" ($tool -join "`n")

# ---------------------------------------------------------------- 8. resumo
$linhas = $resumo.GetEnumerator() | ForEach-Object { "{0,-26} {1}" -f $_.Key, $_.Value }
$txt = ($linhas -join "`r`n")
Salvar "99-resumo.txt" $txt

Write-Output "=== PRE-VOO T01 ($Serial) ==="
Write-Output $txt
Write-Output ""
Write-Output "evidencias em: $Dir"
Write-Output ("arquivos gravados: " + ((Get-ChildItem $Dir -File).Count))
