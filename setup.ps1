# One-time setup on a new Windows PC.
# Usage (PowerShell, in this folder):  powershell -ExecutionPolicy Bypass -File .\setup.ps1
# Safe to run again - it skips what is already done.
$ErrorActionPreference = "Stop"
$root    = $PSScriptRoot
$data    = "C:\mh_data"                       # Find My server data (login, CoreADI, config)
$mhRepo  = "https://github.com/dchristl/macless-haystack.git"
$mhPin   = "6f0a6672c7be5e15e8f4a5bc196bf11f2a3d8bc8"   # tested commit
$mh      = Join-Path $root "macless-haystack"
function Step($t) { Write-Host "`n== $t" -ForegroundColor Cyan }
# Run a program quietly; return $true if it exited 0 (PowerShell 5.1 would abort on stderr text otherwise)
function Test-Run { $ErrorActionPreference = "Continue"; & $args[0] @($args | Select-Object -Skip 1) *> $null; return ($LASTEXITCODE -eq 0) }
# Run a program showing only errors; throw if it fails
function Invoke-Checked([string]$what) {
    $ErrorActionPreference = "Continue"
    $out = & $args[0] @($args | Select-Object -Skip 1) 2>&1
    if ($LASTEXITCODE -ne 0) { $out | ForEach-Object { "$_" } | Select-Object -Last 15 | Write-Host; throw "$what failed" }
}

Step "Checking tools"
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw "Install Git first: winget install Git.Git" }
$py = $null
foreach ($v in "3.12", "3.13", "3.11") {
    if (Test-Run py "-$v" -c "import sys") { $py = $v; break }
}
if (-not $py) { throw "Install Python 3.12 first: winget install Python.Python.3.12" }
Write-Host "Git OK, Python $py OK"

Step "macless-haystack (Find My server + firmware source)"
if (-not (Test-Path "$mh\.git")) {
    Invoke-Checked "git clone" git clone -q $mhRepo $mh
    Invoke-Checked "git checkout" git -C $mh checkout -q $mhPin
}
$patch = Join-Path $root "patches\macless-haystack-windows.patch"
if (Test-Run git -C $mh apply --check $patch) { Invoke-Checked "patch" git -C $mh apply $patch; Write-Host "Applied Windows patch" }
elseif (Test-Run git -C $mh apply --reverse --check $patch) { Write-Host "Windows patch already applied" }
else { throw "Patch does not apply - is macless-haystack at commit $mhPin?" }

Step "Python environments (first time takes a few minutes)"
if (-not (Test-Path "$root\.venv")) { Invoke-Checked "create .venv" py "-$py" -m venv "$root\.venv" }
Invoke-Checked "pip (tools)" "$root\.venv\Scripts\python.exe" -m pip install --quiet --upgrade pip
Invoke-Checked "pip (tools)" "$root\.venv\Scripts\python.exe" -m pip install --quiet -r "$root\requirements.txt"
if (-not (Test-Path "$root\server-venv")) { Invoke-Checked "create server-venv" py "-$py" -m venv "$root\server-venv" }
Invoke-Checked "pip (server)" "$root\server-venv\Scripts\python.exe" -m pip install --quiet --upgrade pip
Push-Location $mh
Invoke-Checked "pip (server)" "$root\server-venv\Scripts\python.exe" -m pip install --quiet -r "endpoint\requirements.txt"
Pop-Location
Write-Host ".venv (tools) and server-venv (Find My server) ready"

Step "Server data folder $data"
New-Item -ItemType Directory -Force $data | Out-Null
$cfg = Join-Path $data "config.ini"
if (-not (Test-Path $cfg)) {
    $abc = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789"
    $pw = -join (1..24 | ForEach-Object { $abc[(Get-Random -Maximum $abc.Length)] })
    [IO.File]::WriteAllText($cfg, "[Settings]`nendpoint_user = airtag`nendpoint_pass = $pw`nbinding_address = 127.0.0.1`n")
    Write-Host "Created $cfg (random server password)"
}
$link = Join-Path $mh "endpoint\data"
$item = Get-Item $link -Force -ErrorAction SilentlyContinue
if (-not $item -or -not ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
    if ($item) { Rename-Item $link "data.sample" }
    cmd /c mklink /J "$link" "$data" | Out-Null
    Write-Host "Linked endpoint\data -> $data"
}

New-Item -ItemType Directory -Force "$root\keys", "$root\logs" | Out-Null

Step "Done"
if (Test-Path (Join-Path $data "CoreADI.x86_64")) { Write-Host "CoreADI: found" -ForegroundColor Green }
else { Write-Host "CoreADI: MISSING -> run .\tools\get-coreadi.ps1 (needs WSL Ubuntu)" -ForegroundColor Yellow }
Write-Host @"
Next steps:
  1. .\tools\get-coreadi.ps1          (once - Apple library, if missing above)
  2. .\login-apple.ps1                (once - sign in with an Apple ID, ideally a secondary one)
  3. Plug in a board -> "Add New Tag.bat"
  4. .\start-tracker.ps1              (map at http://localhost:8780)
  5. .\install-shortcuts.ps1 / .\install-autostart.ps1   (optional)
"@
