# =====================================================================
# T04 — MANIFESTO SHA-256 dos entregáveis da rodada
#
# Gera `manifestos/MANIFESTO-T04.sha256` (formato `sha256sum`, caminhos
# RELATIVOS à raiz da campanha) e CONFERE com verificação própria.
#
# Uso:
#   pwsh -NoProfile -File .\scripts\t04_manifesto.ps1            # gera + confere
#   pwsh -NoProfile -File .\scripts\t04_manifesto.ps1 -Verificar # só confere
#
# Escopo: TUDO o que esta rodada produziu.
#   * evidencias/T04/** (+ superseded-b0-apk1, se existir)
#   * relatório T04 + saneamento T03 (RELATORIO-T03 + DEF-WCPP-002, ordem do prompt)
#   * benchmarks BENCH-WHISPER-T04-* + tabelas-resumo
#   * fichas DEF atualizadas/criadas na T04 + INDICE-DEFEITOS + MANIFESTO-FIXTURES + ref-F-LIVE-C5
#   * scripts t04_*, specs spec-t04-*, runner T04LiveTest.kt, INDEX.md da campanha
#
# NÃO entram: áudio (fora do git), APKs, logs de build, o próprio manifesto.
# =====================================================================
[CmdletBinding()]
param(
    [switch]$Verificar,
    [string]$Raiz = "D:\Projetos\SIG",
    [string]$SaidaNome = "MANIFESTO-T04.sha256"
)
$ErrorActionPreference = "Stop"
$campanha = Join-Path $Raiz "docs\especialista\whisper\testes"
$manifesto = Join-Path $campanha "manifestos\$SaidaNome"

# ---------------------------------------------------------------- escopo
$alvos = @()

# 1) evidências da T04 (inclui superseded, se existir)
$alvos += Get-ChildItem -Recurse -File (Join-Path $campanha "evidencias\T04") -ErrorAction SilentlyContinue
# 2) relatórios: T04 + saneamento T03 (ordem do prompt T04 §A.2)
$alvos += Get-Item (Join-Path $campanha "relatorios\RELATORIO-WHISPER-TESTES-T04.md") -ErrorAction SilentlyContinue
$alvos += Get-Item (Join-Path $campanha "relatorios\RELATORIO-WHISPER-TESTES-T03.md") -ErrorAction SilentlyContinue
# 3) benchmarks T04
$alvos += Get-ChildItem -File (Join-Path $campanha "benchmarks") -Filter "BENCH-WHISPER-T04-*" -ErrorAction SilentlyContinue
# 4) defeitos tocados na T04 (lista final ajustada ao fechar a rodada)
$alvos += Get-ChildItem -File (Join-Path $campanha "defeitos") -Filter "DEF-WCPP-*.md" -ErrorAction SilentlyContinue
$alvos += Get-Item (Join-Path $campanha "defeitos\INDICE-DEFEITOS.md") -ErrorAction SilentlyContinue
# 5) fixtures
$alvos += Get-Item (Join-Path $campanha "fixtures\ref-F-LIVE-C5.txt") -ErrorAction SilentlyContinue
$alvos += Get-Item (Join-Path $campanha "fixtures\MANIFESTO-FIXTURES.md") -ErrorAction SilentlyContinue
$alvos += Get-Item (Join-Path $campanha "INDEX.md") -ErrorAction SilentlyContinue

# 6) scripts, specs e runner da T04
$alvos += Get-ChildItem -File (Join-Path $campanha "scripts") -Filter "t04_*" -ErrorAction SilentlyContinue
$alvos += Get-ChildItem -File (Join-Path $campanha "scripts") -Filter "spec-t04-*" -ErrorAction SilentlyContinue
$alvos += Get-ChildItem -File (Join-Path $Raiz "app\src\androidTest\java\br\gov\sp\pcsp\launcher") -Filter "T04*Test.kt" -ErrorAction SilentlyContinue

# exclui o próprio manifesto, binários de áudio e caches
$alvos = $alvos |
    Where-Object { $_ -and $_.Name -ne $SaidaNome } |
    Where-Object { $_.Extension -notin @('.wav', '.pcm', '.apk', '.pyc') } |
    Where-Object { $_.FullName -notmatch '__pycache__' } |
    Sort-Object FullName -Unique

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
[void]$sb.AppendLine("# MANIFESTO-T04.sha256 — campanha whisper/testes, rodada T04")
[void]$sb.AppendLine("# gerado em $((Get-Date).ToString('s')) por scripts/t04_manifesto.ps1")
[void]$sb.AppendLine("# caminhos RELATIVOS a docs/especialista/whisper/testes/ (os de app/ aparecem como")
[void]$sb.AppendLine("# ../../../../app/...).")
[void]$sb.AppendLine("# conferir com: pwsh -NoProfile -File scripts/t04_manifesto.ps1 -Verificar")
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
