$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $PSScriptRoot
$InfraDir = Join-Path $RootDir "infra"
$env:TF_DATA_DIR = Join-Path $env:LOCALAPPDATA "tf-bewerbungs-sorter"

Push-Location $InfraDir
try {
    & terraform @args
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
}
finally {
    Pop-Location
}