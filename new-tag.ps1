# Safely create keys for a new tag and store them in .\keys
# Usage:  .\new-tag.ps1 -Prefix s3pro
# (macless-haystack's generate_keys.py deletes its whole output folder on every run,
#  so we run it in a throwaway folder and copy the result into .\keys.)
param([Parameter(Mandatory = $true)][ValidatePattern('^[A-Za-z0-9_-]+$')][string]$Prefix)
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$keys = Join-Path $root "keys"
New-Item -ItemType Directory -Force $keys | Out-Null
if (Test-Path (Join-Path $keys "$Prefix.keys")) { throw "Tag '$Prefix' already exists in keys\ - pick another name." }

$tmp = Join-Path ([IO.Path]::GetTempPath()) ("newtag-" + [guid]::NewGuid())
New-Item -ItemType Directory $tmp | Out-Null
try {
    Push-Location $tmp
    & (Join-Path $root ".venv\Scripts\python.exe") (Join-Path $root "macless-haystack\generate_keys.py") -p $Prefix | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "generate_keys.py failed" }
    Pop-Location
    Copy-Item (Join-Path $tmp "output\*") $keys
} finally {
    if ((Get-Location).Path -eq $tmp) { Pop-Location }
    Remove-Item -Recurse -Force $tmp
}
Write-Host "Created keys\$Prefix.keys (private - keep it safe and back it up), keys\${Prefix}_keyfile, keys\${Prefix}_devices.json"
