# Optional: open the map on your phone from anywhere, privately, using Tailscale.
# 1. Install Tailscale on this PC and on your phone (https://tailscale.com/download),
#    sign in to BOTH with the same account.
# 2. Run:  .\enable-phone-access.ps1          (turn on)
#          .\enable-phone-access.ps1 -Off     (turn off)
# Only devices in your own Tailscale account can open the page - it is NOT public.
param([switch]$Off)
$ts = "C:\Program Files\Tailscale\tailscale.exe"
if (-not (Test-Path $ts)) { throw "Tailscale is not installed. Get it from https://tailscale.com/download (or: winget install Tailscale.Tailscale)" }

$ErrorActionPreference = "Continue"
if ($Off) {
    & $ts serve --https=443 off
    Write-Host "Phone access turned off."
    return
}
$status = & $ts status --json 2>$null | Out-String | ConvertFrom-Json
if (-not $status -or $status.BackendState -ne "Running") { throw "Tailscale is not signed in/connected on this PC. Open Tailscale and sign in first." }
& $ts serve --bg 8780
if ($LASTEXITCODE -ne 0) { throw "tailscale serve failed. If it printed a link, open it to enable HTTPS for your tailnet, then run this again." }
$dns = $status.Self.DNSName.TrimEnd('.')
Write-Host ""
Write-Host "Phone URL:  https://$dns" -ForegroundColor Green
Write-Host "Open it on your phone with the Tailscale app connected (same account)."
Write-Host "Login: the same as the PC map page (user/password in web-login.ini)."
Write-Host "The PC must be on and the tracker running (start-tracker.ps1)."
