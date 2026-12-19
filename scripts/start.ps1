# Start AetherIQ locally (builds frontend if needed and serves unified app on port 8000)
$ErrorActionPreference = "Stop"
$PythonExe = "C:\Users\SwatiKonnuri\AppData\Local\Python\bin\python3.14.exe"
$RootDir = Split-Path -Parent $PSScriptRoot
Push-Location $RootDir

$NodeDir = Join-Path $RootDir ".tools\node"
if (Test-Path $NodeDir) {
    $env:PATH = "$NodeDir;$env:PATH"
}

if (-not (Test-Path "frontend\dist\index.html")) {
    Write-Host "Building frontend production bundle..." -ForegroundColor Cyan
    Push-Location "frontend"
    & "$NodeDir\npm.cmd" run build
    Pop-Location
}

Write-Host "Starting AetherIQ on http://127.0.0.1:8000 ..." -ForegroundColor Green
& $PythonExe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
Pop-Location
