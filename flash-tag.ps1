# Flash a tag with macless-haystack firmware + its key. Detects the chip automatically.
# Supported: ESP32 (original), ESP32-S3, ESP32-C3.
# Usage:  .\flash-tag.ps1 -Port COM5 -Prefix s3pro [-Erase]
#         .\flash-tag.ps1 -Port COM5 -DetectOnly        -> prints chip info only
param(
    [Parameter(Mandatory = $true)][string]$Port,
    [string]$Prefix,
    [switch]$Erase,
    [switch]$DetectOnly
)
$ErrorActionPreference = "Stop"
$root   = $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"

# chip key -> esptool --chip name, bootloader offset
$Chips = @{
    "esp32"   = @{ Esptool = "esp32";   Boot = "0x1000"; Name = "ESP32 (original)" }
    "esp32s3" = @{ Esptool = "esp32s3"; Boot = "0x0";    Name = "ESP32-S3" }
    "esp32c3" = @{ Esptool = "esp32c3"; Boot = "0x0";    Name = "ESP32-C3" }
}

function Invoke-Esptool {
    # Run esptool; judge success by exit code (PowerShell 5.1 would otherwise abort on any stderr text)
    $ErrorActionPreference = "Continue"
    & $python -m esptool @args 2>&1 | ForEach-Object { "$_" }
}

function Get-ChipInfo([string]$port) {
    $out = Invoke-Esptool --port $port flash-id | Out-String
    if ($LASTEXITCODE -ne 0) {
        throw "Could not talk to a board on $port. Check the cable/port, or hold BOOT while plugging in USB and try again.`n$out"
    }
    $type = if ($out -match 'Chip type:\s*(.+)') { $Matches[1].Trim() } elseif ($out -match 'Detected chip type:\s*(.+)') { $Matches[1].Trim() } else { "unknown" }
    $flashMB = if ($out -match 'Detected flash size:\s*(\d+)MB') { [int]$Matches[1] } else { 0 }
    $key = switch -Regex ($type) {
        '^ESP32-S3' { "esp32s3"; break }
        '^ESP32-C3' { "esp32c3"; break }
        '^ESP32-(S2|C2|C5|C6|C61|H2|P4)' { "unsupported"; break }
        '^ESP32' { "esp32"; break }
        default { "unsupported" }
    }
    [pscustomobject]@{ Key = $key; Type = $type; FlashMB = $flashMB }
}

$chip = Get-ChipInfo $Port
if ($DetectOnly) { $chip; return }

if ($chip.Key -eq "unsupported") {
    throw "This board is '$($chip.Type)'. Supported: ESP32, ESP32-S3, ESP32-C3. (ESP32-S2 has no Bluetooth; C6/H2 are not built yet.)"
}
if ($chip.FlashMB -gt 0 -and $chip.FlashMB -lt 2) { throw "Board has only $($chip.FlashMB) MB flash; at least 2 MB is needed." }
if (-not $Prefix) { throw "Give -Prefix <tag name>." }

$fw      = Join-Path $root "firmware\$($chip.Key)"
$keyfile = Join-Path $root "keys\${Prefix}_keyfile"
foreach ($f in "$fw\bootloader.bin", "$fw\partitions.bin", "$fw\firmware.bin", $keyfile) {
    if (-not (Test-Path $f)) { throw "Missing $f" }
}
$c = $Chips[$chip.Key]
Write-Host "Board: $($chip.Type), $($chip.FlashMB) MB flash -> using $($c.Name) firmware"

if ($Erase) {
    Invoke-Esptool --chip $c.Esptool --port $Port erase-flash | Write-Host
    if ($LASTEXITCODE -ne 0) { throw "Erase failed." }
}
Invoke-Esptool --chip $c.Esptool --port $Port --baud 460800 write-flash `
    $c.Boot  "$fw\bootloader.bin" `
    0x8000   "$fw\partitions.bin" `
    0x10000  "$fw\firmware.bin" `
    0x110000 $keyfile | Write-Host
if ($LASTEXITCODE -ne 0) { throw "Flashing failed." }
Write-Host "Flashed '$Prefix'. Press the board's RESET (RST/EN) button if it does not start by itself."
