# Register (or remove) the two Windows scheduled tasks:
#   "AirTag tracker start" - starts the server + map page 30 s after you sign in
#   "AirTag history"       - saves new locations to history.db every 30 minutes
# Usage:  .\install-autostart.ps1          install / update
#         .\install-autostart.ps1 -Remove  remove both
param([switch]$Remove)
$root = $PSScriptRoot
if ($Remove) {
    foreach ($t in "AirTag tracker start", "AirTag history") {
        Unregister-ScheduledTask -TaskName $t -Confirm:$false -ErrorAction SilentlyContinue; Write-Host "Removed $t"
    }
    return
}
$set = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable `
        -ExecutionTimeLimit (New-TimeSpan -Minutes 10) -MultipleInstances IgnoreNew

$a1 = New-ScheduledTaskAction -Execute "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" `
        -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$root\start-tracker.ps1`" -NoBrowser" -WorkingDirectory $root
$t1 = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"; $t1.Delay = "PT30S"
Register-ScheduledTask -TaskName "AirTag tracker start" -Description "Starts the Find My server and map page at sign-in" `
    -Action $a1 -Trigger $t1 -Settings $set -Force | Out-Null
Write-Host "Installed: AirTag tracker start (at sign-in)"

$a2 = New-ScheduledTaskAction -Execute "$root\.venv\Scripts\pythonw.exe" -Argument "collect.py" -WorkingDirectory $root
$t2 = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(2) -RepetitionInterval (New-TimeSpan -Minutes 30)
Register-ScheduledTask -TaskName "AirTag history" -Description "Saves Find My tag locations to history.db every 30 minutes" `
    -Action $a2 -Trigger $t2 -Settings $set -Force | Out-Null
Write-Host "Installed: AirTag history (every 30 min)"
