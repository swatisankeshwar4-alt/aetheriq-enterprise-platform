# Fast clean submission ZIP packager — excludes node_modules, .tools, .venv, data cache, .git, .env, *.mp4, *.zip
$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $PSScriptRoot
$Py = "C:\Users\SwatiKonnuri\AppData\Local\Python\bin\python3.14.exe"
$TmpPy = Join-Path $env:TEMP "de075_make_zip.py"

@'
import os, sys, zipfile
from pathlib import Path

root = Path(sys.argv[1]).resolve()
out = root / "aetheriq_submission.zip"
if out.exists():
    out.unlink()

exclude_dirs = {".tools", "node_modules", "__pycache__", ".pytest_cache", "data", ".venv", "venv", ".git"}
exclude_exts = {".zip", ".mp4"}

count = 0
with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in exclude_dirs]
        for fn in filenames:
            if fn == ".env":
                continue
            p = Path(dirpath) / fn
            if p.suffix.lower() in exclude_exts:
                continue
            try:
                zf.write(p, p.relative_to(root).as_posix())
                count += 1
            except PermissionError:
                print(f"Skipping locked file: {p.name}")

print(f"Created clean ZIP package: {out} ({count} files, {out.stat().st_size / 1024:.1f} KB)")
'@ | Set-Content -Path $TmpPy -Encoding UTF8

& $Py $TmpPy $RootDir
Remove-Item $TmpPy -Force
