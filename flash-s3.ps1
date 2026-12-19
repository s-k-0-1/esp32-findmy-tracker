# Kept for old commands - now just calls flash-tag.ps1, which detects the chip itself.
# Usage:  .\flash-s3.ps1 -Port COM5 [-Prefix s3pro] [-Erase]
param(
    [Parameter(Mandatory = $true)][string]$Port,
    [string]$Prefix = "s3pro",
    [switch]$Erase
)
& (Join-Path $PSScriptRoot "flash-tag.ps1") -Port $Port -Prefix $Prefix -Erase:$Erase
