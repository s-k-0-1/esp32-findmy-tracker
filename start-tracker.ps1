# One command to start everything and open the map (no Docker needed).
# Usage:  .\start-tracker.ps1             start + open the map
#         .\start-tracker.ps1 -NoBrowser  start only (used at Windows sign-in)
param([switch]$NoBrowser)
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$logs = Join-Path $root "logs"
New-Item -ItemType Directory -Force $logs | Out-Null

function Test-Url($url) {
    try { return (Invoke-WebRequest $url -UseBasicParsing -TimeoutSec 3).StatusCode -eq 200 } catch { return $false }
}
function Test-Port($port) {
    return [bool](Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue)
}

# 1. Find My server (macless-haystack endpoint, runs hidden; log in logs\server.log)
if (-not (Test-Url "http://127.0.0.1:6176/health")) {
    if (Test-Port 6176) { throw "Port 6176 is used by something else (old Docker container?). Run .\stop-tracker.ps1 first." }
    Start-Process -FilePath (Join-Path $root "server-venv\Scripts\python.exe") `
        -ArgumentList "-u", "endpoint\mh_endpoint.py" `
        -WorkingDirectory (Join-Path $root "macless-haystack") -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $logs "server.log") -RedirectStandardError (Join-Path $logs "server.err.log")
    $deadline = (Get-Date).AddSeconds(45)
    while (-not (Test-Url "http://127.0.0.1:6176/health")) {
        if ((Get-Date) -gt $deadline) { throw "Find My server did not start. See logs\server.err.log" }
        Start-Sleep 1
    }
}
Write-Host "Find My server: running (port 6176)"

# 2. Map page (runs hidden; log in logs\page.log)
if (-not (Test-Port 8780)) {
    Start-Process -FilePath (Join-Path $root ".venv\Scripts\python.exe") -ArgumentList "-u", "tracker_web.py" `
        -WorkingDirectory $root -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $logs "page.log") -RedirectStandardError (Join-Path $logs "page.err.log")
    $deadline = (Get-Date).AddSeconds(20)
    while (-not (Test-Port 8780)) {
        if ((Get-Date) -gt $deadline) { throw "Map page did not start. See logs\page.err.log" }
        Start-Sleep 1
    }
}
Write-Host "Map page: http://localhost:8780"
$ts = "C:\Program Files\Tailscale\tailscale.exe"
if (Test-Path $ts) {
    try {
        $dns = ((& $ts status --json 2>$null | Out-String | ConvertFrom-Json).Self.DNSName).TrimEnd('.')
        if ($dns) { Write-Host "Phone (Tailscale): https://$dns" }
    } catch {}
}
$login = Join-Path $root "web-login.ini"
if (Test-Path $login) {
    $u = (Select-String -Path $login -Pattern '^user\s*=\s*(.+)$').Matches[0].Groups[1].Value
    Write-Host "Page login: user '$u', password in web-login.ini"
}

if (-not $NoBrowser) { Start-Process "http://localhost:8780" }
