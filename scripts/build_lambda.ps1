$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $PSScriptRoot
$LambdaSrc = Join-Path $RootDir "lambda"
$BuildDir = Join-Path $env:TEMP "bewerbungs-sorter-lambda-build"
$OutDir = Join-Path $RootDir "build"
$ZipPath = Join-Path $OutDir "lambda.zip"

Write-Host "Bereinige Build-Verzeichnis..." -ForegroundColor Cyan
if (Test-Path $BuildDir) { Remove-Item -Recurse -Force $BuildDir }
if (Test-Path $ZipPath) { Remove-Item -Force $ZipPath }
New-Item -ItemType Directory -Force -Path $BuildDir | Out-Null
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

Write-Host "Installiere Linux-x86_64 (Python 3.12) Abhaengigkeiten..." -ForegroundColor Cyan
py -m pip install `
    --requirement (Join-Path $LambdaSrc "requirements.txt") `
    --target $BuildDir `
    --platform manylinux2014_x86_64 `
    --implementation cp `
    --python-version 3.12 `
    --only-binary=:all: `
    --no-compile `
    --upgrade

Write-Host "Kopiere Lambda-Quellcode..." -ForegroundColor Cyan
Copy-Item (Join-Path $LambdaSrc "handler.py") $BuildDir
Copy-Item (Join-Path $LambdaSrc "gemini_client.py") $BuildDir

Write-Host "Erstelle ZIP-Archiv: $ZipPath" -ForegroundColor Cyan
Compress-Archive -Path (Join-Path $BuildDir "*") -DestinationPath $ZipPath -Force
Remove-Item -Recurse -Force $BuildDir

$SizeMB = [math]::Round((Get-Item $ZipPath).Length / 1MB, 2)
Write-Host "Fertig! Lambda-Paket erstellt ($SizeMB MB): $ZipPath" -ForegroundColor Green