# Stop the map page and the Find My server.
# Usage:  .\stop-tracker.ps1
foreach ($item in @(@{Port = 8780; Name = "Map page"}, @{Port = 6176; Name = "Find My server"})) {
    $stopped = $false
    foreach ($c in Get-NetTCPConnection -LocalPort $item.Port -State Listen -ErrorAction SilentlyContinue) {
        $p = Get-Process -Id $c.OwningProcess -ErrorAction SilentlyContinue
        if ($p -and $p.ProcessName -like "python*") { Stop-Process -Id $p.Id -Confirm:$false; $stopped = $true }
    }
    Write-Host ("{0}: {1}" -f $item.Name, $(if ($stopped) { "stopped" } else { "was not running" }))
}
Write-Host "Tags keep broadcasting while powered - unplug them to stop them."
