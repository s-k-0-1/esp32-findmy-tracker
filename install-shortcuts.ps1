# Create Desktop shortcuts: Start Tracker, Stop Tracker, Add New Tag.
# Usage:  .\install-shortcuts.ps1                    (to your Desktop)
#         .\install-shortcuts.ps1 -Folder C:\somewhere
param([string]$Folder = [Environment]::GetFolderPath('Desktop'))
$root = $PSScriptRoot
$ps   = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
$ws   = New-Object -ComObject WScript.Shell

function New-Link($name, $target, $arguments, $icon, $desc) {
    $l = $ws.CreateShortcut((Join-Path $Folder "$name.lnk"))
    $l.TargetPath = $target; $l.Arguments = $arguments; $l.WorkingDirectory = $root
    $l.IconLocation = "$env:SystemRoot\System32\shell32.dll,$icon"; $l.Description = $desc
    $l.Save(); Write-Host "Created $name"
}
function Wrap($script) {
    "-NoProfile -ExecutionPolicy Bypass -Command `"try { & '$root\$script'; Start-Sleep 4 } catch { Write-Host `$_ -ForegroundColor Red; Read-Host 'Press Enter to close' }`""
}
New-Link "Start Tracker" $ps (Wrap "start-tracker.ps1") 13  "Start the Find My server + map page and open the map"
New-Link "Stop Tracker"  $ps (Wrap "stop-tracker.ps1")  27  "Stop the map page and Find My server"
New-Link "Add New Tag" (Join-Path $root "Add New Tag.bat") "" 149 "Detect a plugged-in ESP32 board and make it a Find My tag"
