$ErrorActionPreference = 'Stop'
Import-Module "$PSScriptRoot\scripts\windows-local.psm1" -Force
Set-LocalEnvironment
$state = Read-LocalState
$apiPort = if ($state.apiPort) { $state.apiPort } else { 8000 }
$webPort = if ($state.webPort) { $state.webPort } else { 3000 }
Write-Host "PostgreSQL 55447 listening: $(Test-LocalPort 55447)"
if (Test-LocalPort 55447) {
    try { Write-Host "Verified database: $(Invoke-LocalProbe)" }
    catch { Write-Warning 'Database identity or connectivity could not be verified.' }
}
foreach ($name in @('api','arena','evaluation','frontend')) {
    $record = @($state.services | Where-Object { $_.name -eq $name }) | Select-Object -First 1
    Write-Host "$name managed process running: $(Test-ManagedProcess $record)"
    if ($name -in @('arena','evaluation') -and !$record) {
        Write-Host "$name worker: paused (recovery mode)"
    }
}
foreach ($port in @($apiPort,$webPort)) { Write-Host "Port ${port} listening: $(Test-LocalPort $port)" }
$workers = @(Get-ExistingWorker)
if ($workers.Count) { Write-Host "Worker process IDs, including Python launchers: $($workers.ProcessId -join ', ')" }
if ($state -and (Test-LocalPort $webPort)) {
    try {
        $page = Invoke-WebRequest "http://127.0.0.1:$webPort/login" -UseBasicParsing -TimeoutSec 15
        Write-Host "Frontend login HTTP: $($page.StatusCode)"
    } catch { Write-Warning 'Frontend login page unavailable.' }
}
try {
    $ready = Invoke-RestMethod "http://127.0.0.1:$apiPort/ready" -TimeoutSec 3
    Write-Host "Backend readiness: $($ready.status)"
} catch { Write-Host 'Backend readiness: unavailable' }
Write-Host "Logs: $Run"
