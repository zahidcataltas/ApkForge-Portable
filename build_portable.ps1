$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$DistExe = Join-Path $Root "dist\ApkForgePortable.exe"

Write-Host "==> Building single-file portable Windows EXE (Python + PySide6 + JRE 17 + Apktool + Signer)..." -ForegroundColor Cyan
Push-Location $Root
try {
    & python -m PyInstaller `
        --noconfirm `
        --clean `
        --onefile `
        --windowed `
        --name "ApkForgePortable" `
        --paths "src" `
        --add-data "runtime\jre;runtime\jre" `
        --add-data "tools\apktool.jar;tools" `
        --add-data "tools\uber-apk-signer.jar;tools" `
        "src\main.py"
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed with exit code $LASTEXITCODE" }
}
finally {
    Pop-Location
}

$SizeMB = [math]::Round(((Get-Item $DistExe).Length / 1MB), 2)
Write-Host "==> Single-file portable EXE ready: $DistExe ($SizeMB MB)" -ForegroundColor Green
