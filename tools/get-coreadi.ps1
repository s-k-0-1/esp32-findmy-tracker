# Get Apple's CoreADI library (needed by the Find My server) into C:\mh_data\CoreADI.x86_64.
# It cannot be shipped in this repo (Apple's file), so it is downloaded from Apple and extracted.
# Needs WSL with Ubuntu (wsl --install -d Ubuntu) and in Ubuntu: sudo apt-get install -y p7zip-full cpio curl
# Usage:  .\tools\get-coreadi.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$dest = "C:\mh_data\CoreADI.x86_64"
if (Test-Path $dest) { Write-Host "Already present: $dest"; return }
if (-not (Get-Command wsl -ErrorAction SilentlyContinue)) { throw "WSL not found. Install it: wsl --install -d Ubuntu (then restart)" }

# Windows path -> WSL path (C:\x\y -> /mnt/c/x/y)
function To-Wsl($p) { "/mnt/" + $p.Substring(0,1).ToLower() + ($p.Substring(2) -replace '\\','/') }

Write-Host "Downloading iTunes 12.8.3 from Apple (~290 MB) and extracting CoreADI in WSL..."
$script = To-Wsl (Join-Path $PSScriptRoot "extract_coreadi.sh")
$out = wsl bash $script 2>&1 | Out-String
Write-Host $out
if ($out -match 'MISSING') { throw "Install the missing tools in Ubuntu first (command shown above), then run this again." }
if ($LASTEXITCODE -ne 0) { throw "Extraction failed." }

New-Item -ItemType Directory -Force "C:\mh_data" | Out-Null
$fat = "C:\mh_data\CoreADI.fat"
wsl bash -c "cp ~/coreadi-work/CoreADI.fat '$(To-Wsl $fat)'"
& (Join-Path $root ".venv\Scripts\python.exe") -I (Join-Path $PSScriptRoot "thin_x86_64.py") $fat $dest
$ok = $LASTEXITCODE -eq 0
Remove-Item $fat -ErrorAction SilentlyContinue
if (-not $ok) { throw "CoreADI check failed." }
Write-Host "CoreADI ready: $dest" -ForegroundColor Green
