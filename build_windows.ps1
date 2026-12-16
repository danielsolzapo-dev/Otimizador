$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

python -m PyInstaller `
    --noconfirm `
    --clean `
    --onefile `
    --windowed `
    --add-data "optimizer/dashboard.html;optimizer" `
    --add-data "optimizer/dashboard.js;optimizer" `
    --add-data "optimizer/suite.js;optimizer" `
    --add-data "optimizer/gtdata;optimizer/gtdata" `
    --collect-all webview `
    --collect-all pythonnet `
    --collect-all clr_loader `
    --hidden-import clr `
    --name SKOptimizer `
    --distpath (Join-Path $root "dist") `
    (Join-Path $root "main.py")

if ($LASTEXITCODE -ne 0) { throw "PyInstaller falhou." }
Write-Host "Executável criado em: $(Join-Path $root 'dist\SKOptimizer.exe')"

$versionSource = Get-Content (Join-Path $root "optimizer\version.py") -Raw
if ($versionSource -notmatch 'VERSION\s*=\s*"(\d+\.\d+\.\d+)"') {
    throw "Não foi possível identificar a versão em optimizer\version.py"
}
$versionedName = "SKOptimizer-v$($Matches[1])-windows-x64.exe"
Copy-Item -LiteralPath (Join-Path $root "dist\SKOptimizer.exe") `
    -Destination (Join-Path $root "dist\$versionedName") -Force
Write-Host "Asset de release criado em: $(Join-Path $root "dist\$versionedName")"
