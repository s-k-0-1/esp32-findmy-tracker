# Interactive wizard: plug in a board -> it is detected -> name it -> key created + flashed.
# Start it with "Add New Tag.bat" (double-click) or: .\add-tag.ps1
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
Set-Location $root

function Get-ComPorts {
    Get-CimInstance Win32_PnPEntity -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -match '\((COM\d+)\)' -and $_.Name -notmatch 'Bluetooth' } |
        ForEach-Object { [pscustomobject]@{ Port = ([regex]'\((COM\d+)\)').Match($_.Name).Groups[1].Value; Name = $_.Name } } |
        Sort-Object Port
}

Write-Host ""
Write-Host "=== Add a new Find My tag ===" -ForegroundColor Cyan
Write-Host "Supported boards: ESP32, ESP32-S3 (incl. S3 Mini), ESP32-C3 (incl. C3 Mini/SuperMini)"
Write-Host ""

# 1. Pick the COM port
while ($true) {
    $ports = @(Get-ComPorts)
    if ($ports.Count -eq 0) {
        Read-Host "No board found. Plug the board in with a DATA USB cable, then press Enter" | Out-Null
        continue
    }
    for ($i = 0; $i -lt $ports.Count; $i++) { Write-Host ("  [{0}] {1}" -f ($i + 1), $ports[$i].Name) }
    $ans = Read-Host "Which one is the new board? (number, or Enter to rescan)"
    if ($ans -match '^\d+$' -and [int]$ans -ge 1 -and [int]$ans -le $ports.Count) { $port = $ports[[int]$ans - 1].Port; break }
}

# 2. Detect the chip
Write-Host "`nDetecting board on $port ..."
try {
    $chip = & (Join-Path $root "flash-tag.ps1") -Port $port -DetectOnly
} catch {
    Write-Host $_ -ForegroundColor Red
    Write-Host "Tip: hold the BOOT button while plugging in USB (needed on S3 Mini / C3 Mini once they run the tag firmware)."
    exit 1
}
if ($chip.Key -eq "unsupported") {
    Write-Host "This board is '$($chip.Type)' - not supported (needs ESP32, ESP32-S3 or ESP32-C3)." -ForegroundColor Red
    exit 1
}
Write-Host ("Found: {0}, {1} MB flash" -f $chip.Type, $chip.FlashMB) -ForegroundColor Green

# 3. Name the tag (new key) or re-flash an existing one
$existing = @(Get-ChildItem (Join-Path $root "keys\*.keys") -ErrorAction SilentlyContinue | ForEach-Object { $_.BaseName })
if ($existing.Count) { Write-Host "Existing tags: $($existing -join ', ')" }
while ($true) {
    $name = (Read-Host "Name for this tag (letters/numbers/-/_, e.g. bag, bike, keys2)").Trim()
    if ($name -notmatch '^[A-Za-z0-9_-]{1,32}$') { Write-Host "Use only letters, numbers, - or _." -ForegroundColor Yellow; continue }
    if ($existing -contains $name) {
        $r = Read-Host "'$name' already exists. Re-flash this board with that SAME key? (y/n)"
        if ($r -match '^[yY]') { $newKey = $false; break } else { continue }
    }
    $newKey = $true; break
}

Write-Host ""
Write-Host "About to: $(if ($newKey) {'create a new key and '})ERASE and flash the board on $port as '$name'." -ForegroundColor Yellow
if ((Read-Host "Continue? (y/n)") -notmatch '^[yY]') { Write-Host "Cancelled."; exit 0 }

# 4. Key + flash
if ($newKey) { & (Join-Path $root "new-tag.ps1") -Prefix $name }
try {
    & (Join-Path $root "flash-tag.ps1") -Port $port -Prefix $name -Erase
} catch {
    Write-Host $_ -ForegroundColor Red
    Write-Host "The key for '$name' is kept. Fix the connection and run this again, choosing '$name' + re-flash."
    exit 1
}

Write-Host ""
Write-Host "Done! '$name' is now a Find My tag." -ForegroundColor Green
Write-Host " - It appears in the map's tag list (PC and phone) right away; first location in ~30-60 min."
Write-Host " - History is saved automatically every 30 min."
Write-Host " - Check it is broadcasting (Bluetooth on):  .\.venv\Scripts\python ble-scan.py"
Write-Host " - BACK UP the keys folder now (keys\$name.keys is its private key)."
