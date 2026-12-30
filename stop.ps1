$ErrorActionPreference = 'Stop'
Import-Module "$PSScriptRoot\scripts\windows-local.psm1" -Force
$lock = Enter-LocalLock
try {
    $state = Read-LocalState
    if (!$state) { Write-Host 'No Blindspot-managed processes recorded.'; return }
    Stop-LocalState $state
    Write-Host 'Blindspot-managed processes stopped. Unrelated PostgreSQL services were left alone.'
} finally { $lock.Dispose() }
