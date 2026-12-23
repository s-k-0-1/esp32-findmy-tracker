# Build the desktop app and its installer. Run setup.ps1 once before (it fetches macless-haystack).
# Usage:  .\app\build.ps1      ->  app\dist\FindMyTracker-Setup.exe
$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot
function Check($what) { if ($LASTEXITCODE -ne 0) { throw "$what failed" } }
$py = ".venv\Scripts\python.exe"

if (-not (Test-Path $py)) {
    py -3.12 -m venv .venv; Check "Creating .venv"
    & $py -m pip install -q -r requirements.txt; Check "Installing requirements"
    & $py -m pip install -q "..\macless-haystack\endpoint\external\FindMy"; Check "Installing FindMy"
}
& $py icon.py; Check "Drawing the icon"
& $py -m PyInstaller app.spec --noconfirm --log-level ERROR; Check "PyInstaller"

$iscc = "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 7\ISCC.exe", "$env:LOCALAPPDATA\Programs\Inno Setup 7\ISCC.exe" |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw "Inno Setup is missing. Install it with: winget install JRSoftware.InnoSetup" }
& $iscc /Q installer.iss; Check "Inno Setup"
Write-Host "Ready: $PSScriptRoot\dist\FindMyTracker-Setup.exe" -ForegroundColor Green
