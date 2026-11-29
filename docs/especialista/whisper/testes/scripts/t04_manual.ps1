# =====================================================================
# T04 — CÉLULA MANUAL (contingência ao watchdog do driver)
#
# Fluxo idêntico ao do driver, mas SEM adb concorrente durante o teste:
# o `am instrument` escreve num arquivo do host e o fechamento é detectado
# pelo próprio arquivo (zero adb até o fim). Evidência depois com pulls.
#
# Uso:
#   pwsh -NoProfile -File .\scripts\t04_manual.ps1 -RunId v-cauda -Cena LIVE `
#     -Model tiny -Backend 0 -Strategy "" -Pcm F-LIVE-C4.pcm -StopMs 26000 `
#     -Reps 1 -TimeoutMs 300000 -ChurnMs 1000 -CaudaFim somalto -Spec spec-t04-vermelho.json
#
# Saída: evidencias/T04/celulas/<runId>/ (celula.json, instrument.txt,
# logcat.txt, <tag>.json/__parcial/__amostras.jsonl, <tag>.jsonl) + ledger.
# =====================================================================
[CmdletBinding()]
param(
    [string]$Serial = "100.114.88.45:5555",
    [string]$RunId = $(throw "informe -RunId"),
    [string]$Cena = "LIVE",
    [string]$Model = "tiny",
    [int]$Backend = 0,
    [string]$Strategy = "",
    [string]$Pcm = "c1_75s.pcm",
    [long]$StopMs = -1,
    [int]$Reps = 1,
    [long]$TimeoutMs = 300000,
    [int]$ChurnMs = 1000,
    [string]$CaudaFim = "",
    [int]$ScrollUpdates = 12,
    [string]$Spec = "spec-t04-vermelho.json",
    [int]$TetoMin = 25
)
$ErrorActionPreference = "Stop"
$Raiz = "D:\Projetos\SIG"
$Camp = Join-Path $Raiz "docs\especialista\whisper\testes"
$Evid = Join-Path $Camp "evidencias\T04\celulas\$RunId"
New-Item -ItemType Directory -Force -Path $Evid | Out-Null
function iadb([string]$a) { & adb -s $Serial $a.Split(' ') 2>&1 }
function tempBateria([string]$Serial) {
    $out = & adb -s $Serial shell dumpsys battery 2>&1
    $m = [regex]::Match(($out -join "`n"), 'temperature:\s*(\d+)')
    if ($m.Success) { return [double]$m.Groups[1].Value / 10.0 }
    return -1.0
}

$info = [ordered]@{
    run_id = $RunId; cena = $Cena; reps_pedidas = $Reps
    inicio = (Get-Date).ToString('s'); modo = "manual-sem-adb-concorrente"; spec = $Spec
}
"== pre ==" | Out-Null
iadb "shell am force-stop br.gov.sp.pcsp.whisperlab.test" | Out-Null
iadb "shell am force-stop br.gov.sp.pcsp.whisperlab" | Out-Null
Start-Sleep -Seconds 2
iadb "shell run-as br.gov.sp.pcsp.whisperlab rm -f files/art-lab/t04/${RunId}__* files/art-lab/${RunId}__*.jsonl" | Out-Null
$info.temp_pre_c = tempBateria $Serial

$extra = " -e model $Model -e backend $Backend -e pcm $Pcm -e stopMs $StopMs -e churnMs $ChurnMs -e timeoutMs $TimeoutMs"
if ($Strategy -ne "") { $extra += " -e strategy $Strategy" }
if ($CaudaFim -ne "") { $extra += " -e caudaFim $CaudaFim" }
if ($Cena -eq "SCROLL") { $extra += " -e scrollUpdates $ScrollUpdates" }
$cmd = "am instrument -w -r -e class br.gov.sp.pcsp.launcher.T04LiveTest -e runId $RunId -e cena $Cena -e reps $Reps -e outdir art-lab/t04$extra br.gov.sp.pcsp.whisperlab.test/androidx.test.runner.AndroidJUnitRunner"
$info.comandos = @("adb -s $Serial shell $cmd")
$instrumentTxt = Join-Path $Evid "instrument.txt"

$amArgs = @($cmd -split ' ')
$job = Start-Job -ScriptBlock {
    param($s, $amArr, $f)
    & adb -s $s shell @amArr > $f 2>&1
} -ArgumentList $Serial, $amArgs, $instrumentTxt

# Espera pelo marcador de conclusão NO ARQUIVO (zero adb concorrente).
$limite = (Get-Date).AddMinutes($TetoMin)
$fim = $false
while ((Get-Date) -lt $limite -and -not $fim) {
    Start-Sleep -Seconds 30
    if (Test-Path -LiteralPath $instrumentTxt) {
        $fim = (Select-String -Path $instrumentTxt -Pattern 'INSTRUMENTATION_CODE|OK \(1 test\)|FAILED|Process crashed' -ErrorAction SilentlyContinue) -ne $null
    }
    if ((Get-Job -Id $job.Id).State -ne 'Running') { break }
}
$durou = [math]::Round(((Get-Date) - [datetime]$info.inicio).TotalSeconds, 1)
$info.duracao_s = $durou
Stop-Job -Job $job -ErrorAction SilentlyContinue | Out-Null
$info.rc = if ($fim) { 0 } else { 124 }

"== coleta =="
iadb "shell logcat -d -v threadtime WhisperActivity:I WhisperLabSeams:I T04LIVE:I *:S" | Set-Content -LiteralPath (Join-Path $Evid "logcat.txt") -Encoding utf8
iadb "shell logcat -c" | Out-Null
$info.temp_pos_c = tempBateria $Serial
$coletados = 0
for ($r = 1; $r -le $Reps; $r++) {
    $tag = "${RunId}__${Cena}__r${r}"
    foreach ($suf in @(".json", "__parcial.json", "__amostras.jsonl")) {
        $txt = iadb "exec-out run-as br.gov.sp.pcsp.whisperlab cat files/art-lab/t04/${tag}${suf}"
        if ($txt -and ($txt -notmatch 'No such file')) {
            $txt | Set-Content -LiteralPath (Join-Path $Evid "${tag}${suf}") -Encoding utf8
            if ($suf -eq ".json") { $coletados++ }
        }
    }
    $jl = iadb "exec-out run-as br.gov.sp.pcsp.whisperlab cat files/art-lab/${tag}.jsonl"
    if ($jl -and ($jl -notmatch 'No such file')) { $jl | Set-Content -LiteralPath (Join-Path $Evid "${tag}.jsonl") -Encoding utf8 }
}
$info.reps_coletadas = $coletados
$info.estado = if ($coletados -ge $Reps) { "COMPLETA" } elseif ($coletados -gt 0) { "PARCIAL" } else { "FALHOU" }
$info.fim = (Get-Date).ToString('s')
$info | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $Evid "celula.json") -Encoding utf8
$linha = (@{evento = "celula_fim"; run_id = $RunId; estado = $info.estado; duracao_s = $durou; rc = $info.rc; spec = $Spec; ts = (Get-Date).ToString("yyyy-MM-ddTHH:mm:ss-0300") } | ConvertTo-Json -Compress)
Add-Content -LiteralPath (Join-Path $Camp "evidencias\T04\t04_ledger.jsonl") -Value $linha -Encoding utf8
Write-Output ("-> {0} em {1}s" -f $info.estado, $durou)
