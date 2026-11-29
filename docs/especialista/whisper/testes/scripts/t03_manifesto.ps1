# =====================================================================
# T03 — MANIFESTO SHA-256 dos entregáveis da rodada
#
# Gera `manifestos/MANIFESTO-T03.sha256` (formato `sha256sum`, caminhos
# RELATIVOS à raiz da campanha) e CONFERE com uma verificação própria —
# `sha256sum` não existe neste host.
#
# Uso:
#   pwsh -NoProfile -File .\scripts\T03_manifesto.ps1            # gera + confere
#   pwsh -NoProfile -File .\scripts\T03_manifesto.ps1 -Verificar # só confere
#
# Escopo: TUDO o que esta rodada produziu.
#   * documentos da campanha (docs/especialista/whisper/testes/**)
#   * o runner criado em app/src/androidTest/**
#   * os scripts de host e specs desta rodada
#
# NÃO entram: áudio (fora do git), APKs, logs de build, o próprio manifesto.
#
# DIFERENÇA DELIBERADA em relação ao T01: o T01 incluía a árvore INTEIRA da
# campanha, o que fazia o manifesto da T01 divergir a cada arquivo novo da T03.
# Aqui o escopo é o que a T03 produziu, para que os dois manifestos sejam
# independentes e verificáveis em separado.
# =====================================================================
[CmdletBinding()]
param(
    [switch]$Verificar,
    [string]$Raiz = "D:\Projetos\SIG",
    [string]$SaidaNome = "MANIFESTO-T03.sha256"
)
$ErrorActionPreference = "Stop"
$campanha = Join-Path $Raiz "docs\especialista\whisper\testes"
$manifesto = Join-Path $campanha "manifestos\$SaidaNome"

# ---------------------------------------------------------------- escopo
$alvos = @()

# 1) documentos e evidências da T03 (nunca a T01)
$alvos += Get-ChildItem -Recurse -File (Join-Path $campanha "evidencias\T03") -ErrorAction SilentlyContinue
$alvos += Get-Item (Join-Path $campanha "relatorios\RELATORIO-WHISPER-TESTES-T03.md") -ErrorAction SilentlyContinue
# Saneamento T02 feito pela T03 (ordem do prompt; divergência do MANIFESTO-T02
# declarada no relatório T03 §7).
$alvos += Get-Item (Join-Path $campanha "relatorios\RELATORIO-WHISPER-TESTES-T02.md") -ErrorAction SilentlyContinue
$alvos += Get-Item (Join-Path $campanha "defeitos\DEF-WCPP-006.md") -ErrorAction SilentlyContinue
$alvos += Get-ChildItem -File (Join-Path $campanha "benchmarks") -Filter "BENCH-WHISPER-T03-*" -ErrorAction SilentlyContinue
$alvos += Get-Item (Join-Path $campanha "defeitos\DEF-WCPP-002.md") -ErrorAction SilentlyContinue
$alvos += Get-Item (Join-Path $campanha "defeitos\DEF-WCPP-007.md") -ErrorAction SilentlyContinue
$alvos += Get-Item (Join-Path $campanha "defeitos\DEF-WCPP-008.md") -ErrorAction SilentlyContinue
$alvos += Get-Item (Join-Path $campanha "defeitos\DEF-WCPP-009.md") -ErrorAction SilentlyContinue
$alvos += Get-Item (Join-Path $campanha "defeitos\DEF-WCPP-010.md") -ErrorAction SilentlyContinue
$alvos += Get-Item (Join-Path $campanha "defeitos\INDICE-DEFEITOS.md") -ErrorAction SilentlyContinue
$alvos += Get-Item (Join-Path $campanha "INDEX.md") -ErrorAction SilentlyContinue

# 2) scripts e specs da T03
$alvos += Get-ChildItem -File (Join-Path $campanha "scripts") -Filter "t03_*" -ErrorAction SilentlyContinue
$alvos += Get-ChildItem -File (Join-Path $campanha "scripts") -Filter "spec-t03-*" -ErrorAction SilentlyContinue

# 3) o runner criado nesta rodada
$alvos += Get-ChildItem -File (Join-Path $Raiz "app\src\androidTest\java\br\gov\sp\pcsp\launcher") -Filter "T03*Test.kt" -ErrorAction SilentlyContinue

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
[void]$sb.AppendLine("# MANIFESTO-T03.sha256 — campanha whisper/testes, rodada T03")
[void]$sb.AppendLine("# gerado em $((Get-Date).ToString('s')) por scripts/T03_manifesto.ps1")
[void]$sb.AppendLine("# caminhos RELATIVOS a docs/especialista/whisper/testes/ (os de app/ aparecem como")
[void]$sb.AppendLine("# ../../../../app/...).")
[void]$sb.AppendLine("# conferir com: pwsh -NoProfile -File scripts/T03_manifesto.ps1 -Verificar")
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
