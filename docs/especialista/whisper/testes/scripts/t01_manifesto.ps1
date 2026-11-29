# =====================================================================
# T01 / Frente H — MANIFESTO SHA-256 dos entregáveis da rodada
#
# Gera `manifestos/MANIFESTO-T01.sha256` (formato `sha256sum`, caminhos
# RELATIVOS à raiz da campanha) e CONFERE com uma verificação própria —
# `sha256sum` não existe neste host (ver 50-ferramentas-host.txt).
#
# Uso:
#   pwsh -NoProfile -File .\scripts\t01_manifesto.ps1            # gera + confere
#   pwsh -NoProfile -File .\scripts\t01_manifesto.ps1 -Verificar # só confere
#
# Escopo: TUDO o que esta rodada produziu.
#   * documentos da campanha (docs/especialista/whisper/testes/**)
#   * testes criados/alterados em app/src/androidTest/**
#   * o único arquivo de `app/src/whisperlab/**` tocado (justificado no relatório)
#   * os scripts de host desta rodada
#
# NÃO entram: áudio (fora do git), APKs, logs de build.
# =====================================================================
[CmdletBinding()]
param(
    [switch]$Verificar,
    [string]$Raiz = "D:\Projetos\SIG",
    [string]$SaidaNome = "MANIFESTO-T01.sha256"
)
$ErrorActionPreference = "Stop"
$campanha = Join-Path $Raiz "docs\especialista\whisper\testes"
$manifesto = Join-Path $campanha "manifestos\$SaidaNome"

# ---------------------------------------------------------------- escopo
$alvos = @()
# 1) árvore de documentos da campanha (menos os manuscritos e a própria campanha de áudio)
$alvos += Get-ChildItem -Recurse -File $campanha |
    Where-Object { $_.Name -ne $SaidaNome -and $_.Extension -notin @('.wav', '.pcm', '.png', '.apk') }
# 2) testes androidTest criados nesta rodada
$alvos += Get-ChildItem -File (Join-Path $Raiz "app\src\androidTest\java\br\gov\sp\pcsp\launcher") -Filter "T01*Test.kt"
# 3) o único arquivo de whisperlab tocado
$mfl = Join-Path $Raiz "app\src\whisperlab\AndroidManifest.xml"
if (Test-Path $mfl) { $alvos += Get-Item $mfl }

$alvos = $alvos | Sort-Object FullName -Unique

# ---------------------------------------------------------------- verificação
if ($Verificar) {
    if (-not (Test-Path $manifesto)) { throw "manifesto ausente: $manifesto" }
    $linhas = Get-Content -LiteralPath $manifesto | Where-Object { $_.Trim() -and -not $_.StartsWith('#') }
    $ok = 0; $falhas = @()
    foreach ($l in $linhas) {
        $m = [regex]::Match($l, '^([0-9a-f]{64})\s+\*?(.+)$')
        if (-not $m.Success) { $falhas += "linha ilegível: $l"; continue }
        $esperado = $m.Groups[1].Value
        $rel = $m.Groups[2].Value.Trim()
        # todos os caminhos do manifesto são relativos à raiz da CAMPANHA
        # (os de `app/` aparecem como `../../../../app/...`), então a resolução
        # é sempre a mesma — sem prefixo mágico.
        $abs = [System.IO.Path]::GetFullPath((Join-Path $campanha ($rel -replace '/', '\')))
        if (-not (Test-Path -LiteralPath $abs)) { $falhas += "AUSENTE  $rel"; continue }
        $obtido = (Get-FileHash -Algorithm SHA256 -LiteralPath $abs).Hash.ToLower()
        if ($obtido -eq $esperado) { $ok++ } else { $falhas += "DIVERGENTE $rel`n    esperado=$esperado`n    obtido  =$obtido" }
    }
    Write-Output ("verificacao: {0} OK, {1} problemas (de {2} entradas)" -f $ok, $falhas.Count, $linhas.Count)
    if ($falhas) { $falhas | ForEach-Object { Write-Output $_ }; exit 1 }
    Write-Output "MANIFESTO_OK"
    exit 0
}

# ---------------------------------------------------------------- geração
$sb = New-Object System.Text.StringBuilder
[void]$sb.AppendLine("# MANIFESTO-T01.sha256 — campanha whisper/testes, rodada T01")
[void]$sb.AppendLine("# gerado em $((Get-Date).ToString('s')) por scripts/t01_manifesto.ps1")
[void]$sb.AppendLine("# caminhos RELATIVOS a docs/especialista/whisper/testes/ (os de app/ aparecem como")
[void]$sb.AppendLine("# ../../../../app/...).")
[void]$sb.AppendLine("# conferir com: pwsh -NoProfile -File scripts/t01_manifesto.ps1 -Verificar")
[void]$sb.AppendLine("")
foreach ($f in $alvos) {
    $h = (Get-FileHash -Algorithm SHA256 -LiteralPath $f.FullName).Hash.ToLower()
    $rel = [System.IO.Path]::GetRelativePath($campanha, $f.FullName) -replace '\\', '/'
    [void]$sb.AppendLine("$h  $rel")
}
New-Item -ItemType Directory -Force -Path (Split-Path $manifesto) | Out-Null
[System.IO.File]::WriteAllText($manifesto, $sb.ToString(), (New-Object System.Text.UTF8Encoding($false)))
Write-Output ("manifesto: {0}" -f $manifesto)
Write-Output ("entradas : {0}" -f $alvos.Count)
