$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

python -m PyInstaller `
    --noconfirm `
    --clean `
    --onefile `
    --windowed `
    --name SKOptimizer `
    --distpath (Join-Path $root "dist") `
    (Join-Path $root "main.py")

Write-Host "Executável criado em: $(Join-Path $root 'dist\SKOptimizer.exe')"
