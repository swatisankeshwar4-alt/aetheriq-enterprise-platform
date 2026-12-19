# Package clean submission ZIP excluding node_modules, .tools, .venv, data cache, and .env
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$RootDir = Split-Path -Parent $PSScriptRoot
$OutZip = Join-Path $RootDir "aetheriq_submission.zip"

if (Test-Path $OutZip) {
    Remove-Item $OutZip -Force
}

$StageDir = Join-Path $env:TEMP "aetheriq_zip_stage"
if (Test-Path $StageDir) {
    Remove-Item $StageDir -Recurse -Force
}
New-Item -ItemType Directory -Path $StageDir | Out-Null

$ExcludeDirs = @(".tools", "node_modules", "__pycache__", ".pytest_cache", "data", ".venv", "venv", ".git")
Get-ChildItem -Path $RootDir -Force | Where-Object {
    $ExcludeDirs -notcontains $_.Name -and $_.Name -ne ".env" -and $_.Extension -ne ".zip"
} | ForEach-Object {
    $dest = Join-Path $StageDir $_.Name
    if ($_.PSIsContainer) {
        Copy-Item $_.FullName -Destination $dest -Recurse -Force
        Get-ChildItem -Path $dest -Recurse -Directory -Force | Where-Object {
            $ExcludeDirs -contains $_.Name
        } | Remove-Item -Recurse -Force
    } else {
        Copy-Item $_.FullName -Destination $dest -Force
    }
}

Add-Type -AssemblyName System.IO.Compression.FileSystem
[System.IO.Compression.ZipFile]::CreateFromDirectory($StageDir, $OutZip)
Remove-Item $StageDir -Recurse -Force
Write-Host "Created clean ZIP package: $OutZip" -ForegroundColor Green
