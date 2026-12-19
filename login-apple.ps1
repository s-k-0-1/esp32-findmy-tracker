# Sign the Find My server in to an Apple ID (first time, or to switch accounts).
# Usage:  .\login-apple.ps1          first login
#         .\login-apple.ps1 -Reset   forget the current Apple ID and sign in with another
param([switch]$Reset)
$root = $PSScriptRoot
$data = "C:\mh_data"

& (Join-Path $root "stop-tracker.ps1") | Out-Null
if ($Reset) {
    Remove-Item (Join-Path $data "auth_adi.json"), (Join-Path $data "macos-adi-session.json") -ErrorAction SilentlyContinue
    Remove-Item -Recurse (Join-Path $data "macos-adi-auth") -ErrorAction SilentlyContinue
    Write-Host "Old Apple login removed."
}
if (Test-Path (Join-Path $data "auth_adi.json")) {
    Write-Host "Already signed in. Use -Reset to switch Apple ID. Starting tracker..."
    & (Join-Path $root "start-tracker.ps1"); return
}
Write-Host @"

Signing in. You will be asked for:
  - second factor: press Enter (code on your Apple device) or type sms
  - Apple ID and password (password is not shown while typing)
  - the 6-digit code - type it quickly
When you see 'serving at 127.0.0.1:6176', press Ctrl+C. The tracker then starts normally.
Tips: 'Account limit reached' -> sign in to this Apple ID once on an iPhone/Mac or icloud.com.
      'HTTP 503' -> Apple is rate-limiting; wait a few hours, then try once.

"@
Push-Location (Join-Path $root "macless-haystack")
& (Join-Path $root "server-venv\Scripts\python.exe") -u endpoint\mh_endpoint.py
Pop-Location
if (Test-Path (Join-Path $data "auth_adi.json")) { & (Join-Path $root "start-tracker.ps1") }
else { Write-Host "Sign-in did not finish - nothing saved." -ForegroundColor Yellow }
