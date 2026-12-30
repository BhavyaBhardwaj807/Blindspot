$script:Root = Split-Path $PSScriptRoot -Parent
$script:Run = Join-Path $Root '.blindspot-run'
$script:Cluster = Join-Path $Root '.research-pg'
$script:Python = Join-Path $Root '.venv\Scripts\python.exe'
$script:PgBin = Join-Path $Root '.venv\Lib\site-packages\pgserver\pginstall\bin'
$script:StateFile = Join-Path $Run 'state.json'
$script:Libpq = 'D:\Program Files\PostgreSQL\18\bin'

function Set-LocalEnvironment {
    param([int]$ApiPort = 8000, [int]$WebPort = 3000)
    if (!(Test-Path (Join-Path $Libpq 'libpq.dll'))) {
        throw 'PostgreSQL 18 libpq.dll was not found. Install the approved libpq runtime or update Libpq in scripts/windows-local.psm1.'
    }
    $env:PATH = "$Libpq;$env:PATH"
    $env:PSYCOPG_IMPL = 'python'
    $env:ARENA_ALLOW_LIVE = 'false'
    $env:EVALUATOR_ALLOW_LIVE = 'false'
    $env:EVALUATOR_EXTRACTION_ENABLED = 'false'
    $env:ARENA_ENABLE_MOCK = 'true'
    $env:CORS_ORIGINS = "[`"http://localhost:$WebPort`",`"http://127.0.0.1:$WebPort`"]"
}

function Enter-LocalLock {
    New-Item -ItemType Directory -Path $Run -Force | Out-Null
    try {
        return [System.IO.File]::Open((Join-Path $Run 'control.lock'), 'OpenOrCreate', 'ReadWrite', 'None')
    } catch { throw 'Another Blindspot start or stop operation is in progress.' }
}

function Read-LocalState {
    if (Test-Path $StateFile) { return Get-Content $StateFile -Raw | ConvertFrom-Json }
    return $null
}

function Save-LocalState($State) {
    $temp = "$StateFile.tmp"
    $State | ConvertTo-Json -Depth 8 | Set-Content $temp -Encoding UTF8
    Move-Item -LiteralPath $temp -Destination $StateFile -Force
}

function Get-ProcessRecord([int]$ProcessId, [string]$Name) {
    $p = Get-Process -Id $ProcessId -ErrorAction SilentlyContinue
    if (!$p) { return $null }
    return [pscustomobject]@{ name = $Name; pid = $ProcessId; ticks = $p.StartTime.ToUniversalTime().Ticks.ToString() }
}

function Test-ManagedProcess($Record) {
    if (!$Record) { return $false }
    $p = Get-Process -Id $Record.pid -ErrorAction SilentlyContinue
    if (!$p) { return $false }
    try { return $p.StartTime.ToUniversalTime().Ticks.ToString() -eq $Record.ticks }
    catch { return $false }
}

function Test-WorkerHeartbeat($State, [string]$Name) {
    if (!$State -or !$State.stopFile) { return $false }
    $file = Get-Item -LiteralPath "$($State.stopFile).$Name.heartbeat" -ErrorAction SilentlyContinue
    return ($null -ne $file -and ((Get-Date).ToUniversalTime() - $file.LastWriteTimeUtc).TotalSeconds -lt 10)
}

function Test-LocalPort([int]$Port) {
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $task = $client.ConnectAsync('127.0.0.1', $Port)
        return ($task.Wait(500) -and $client.Connected)
    } catch { return $false }
    finally { $client.Dispose() }
}

function Get-ExistingWorker {
    Get-CimInstance Win32_Process -Filter "Name = 'python.exe' OR Name = 'pythonw.exe'" |
        Where-Object { $_.CommandLine -match 'scripts[./\\\\](arena_worker|evaluation_worker)(\s|\.py|$)|scripts\.local_service\s+(arena|evaluation)(\s|$)' } |
        Select-Object ProcessId, Name
}

function Invoke-LocalProbe([switch]$ConfigOnly) {
    Push-Location (Join-Path $Root 'backend')
    try {
        if ($ConfigOnly) { $result = & $Python -m scripts.local_probe $Cluster --config-only }
        else { $result = & $Python -m scripts.local_probe $Cluster }
        if ($LASTEXITCODE -ne 0) { throw 'Database/configuration verification failed. Check backend/.env and the PostgreSQL logs.' }
        return ($result -join "`n")
    } finally { Pop-Location }
}

function Stop-LocalState($State) {
    if (!$State) { return }
    if ($State.stopFile) { New-Item -ItemType File -Path $State.stopFile -Force | Out-Null }
    foreach ($record in @($State.services)) {
        if (!(Test-ManagedProcess $record)) { continue }
        $deadline = (Get-Date).AddSeconds(75)
        while ((Test-ManagedProcess $record) -and (Get-Date) -lt $deadline) { Start-Sleep -Milliseconds 300 }
        if (Test-ManagedProcess $record) {
            throw "Managed $($record.name) did not stop gracefully. State retained. Inspect .blindspot-run logs."
        }
    }
    if ($State.postgres -and (Test-ManagedProcess $State.postgres)) {
        try {
            Set-LocalEnvironment
            $after = Invoke-LocalProbe | ConvertFrom-Json
            $baselineFile = Join-Path $Run 'startup-database.json'
            if (Test-Path $baselineFile) {
                $before = Get-Content $baselineFile -Raw | ConvertFrom-Json
                foreach ($property in $before.counts.PSObject.Properties) {
                    if ($null -ne $property.Value -and $after.counts.($property.Name) -lt $property.Value) {
                        Write-Warning "Stored count decreased for $($property.Name). Investigate before further use."
                    }
                }
            }
        } catch { Write-Warning 'Could not verify database counts before shutdown.' }
    }
    if ($State.postgres -and (Test-ManagedProcess $State.postgres)) {
        $pidFile = Join-Path $Cluster 'postmaster.pid'
        $actual = if (Test-Path $pidFile) { (Get-Content $pidFile -TotalCount 1).Trim() } else { '' }
        if ($actual -ne "$($State.postgres.pid)") { throw 'PostgreSQL identity changed. Refusing to stop it.' }
        & (Join-Path $PgBin 'pg_ctl.exe') -D $Cluster -m fast -w -t 60 stop | Out-Null
        if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL did not stop cleanly. State retained.' }
    }
    Remove-Item -LiteralPath $StateFile -ErrorAction SilentlyContinue
    if ($State.stopFile) { Remove-Item -LiteralPath $State.stopFile -ErrorAction SilentlyContinue }
}

Export-ModuleMember -Variable Root,Run,Cluster,Python,PgBin,StateFile -Function Set-LocalEnvironment,Enter-LocalLock,Read-LocalState,Save-LocalState,Get-ProcessRecord,Test-ManagedProcess,Test-WorkerHeartbeat,Test-LocalPort,Get-ExistingWorker,Invoke-LocalProbe,Stop-LocalState
