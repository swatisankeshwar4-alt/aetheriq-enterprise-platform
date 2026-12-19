# Run backend unit/integration tests and frontend TypeScript + Vite build verification
$ErrorActionPreference = "Stop"
$PythonExe = "C:\Users\SwatiKonnuri\AppData\Local\Python\bin\python3.14.exe"
$RootDir = Split-Path -Parent $PSScriptRoot
Push-Location $RootDir

Write-Host "=== Running Backend Unit & API Tests ===" -ForegroundColor Cyan
& $PythonExe -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$NodeDir = Join-Path $RootDir ".tools\node"
if (Test-Path $NodeDir) {
    $env:PATH = "$NodeDir;$env:PATH"
}
Write-Host "=== Running Frontend Typecheck & Production Build ===" -ForegroundColor Cyan
Push-Location "frontend"
& "$NodeDir\npm.cmd" run build
$feCode = $LASTEXITCODE
Pop-Location
Pop-Location
exit $feCode
