param([ValidateRange(1024,65535)][int]$ApiPort = 8000,
      [ValidateRange(1024,65535)][int]$WebPort = 3000)
$ErrorActionPreference = 'Stop'
Import-Module "$PSScriptRoot\scripts\windows-local.psm1" -Force
Set-LocalEnvironment -ApiPort $ApiPort -WebPort $WebPort
$lock = Enter-LocalLock
$created = $false
$state = $null
try {
    $state = Read-LocalState
    if ($state) {
        $active = @($state.services | Where-Object { Test-ManagedProcess $_ })
        if ($active.Count -gt 0) { throw 'Blindspot processes already exist. Run status.ps1 or stop.ps1 first.' }
        # A previous launch may have left a managed database running. Preserve ownership.
        $oldPostgres = $state.postgres
    } else { $oldPostgres = $null }
    foreach ($file in @($Python, (Join-Path $PgBin 'pg_ctl.exe'), (Join-Path $PgBin 'pg_isready.exe'),
            (Join-Path $Cluster 'PG_VERSION'), (Join-Path $Cluster 'global\pg_control'),
            (Join-Path $Root 'backend\.env'), (Join-Path $Root 'frontend\node_modules\next\package.json'))) {
        if (!(Test-Path -LiteralPath $file)) { throw "Required existing file missing: $file. No database will be initialized." }
    }
    if ((Get-Content (Join-Path $Cluster 'PG_VERSION') -Raw).Trim() -ne '16') {
        throw 'Expected the existing PostgreSQL 16 cluster.'
    }
    $node = (Get-Command node.exe -ErrorAction Stop).Source
    & $Python -c "import psycopg; print('Python PostgreSQL driver ready')"
    if ($LASTEXITCODE -ne 0) { throw 'Python libpq workaround failed. Check the PostgreSQL 18 bin directory.' }
    Invoke-LocalProbe -ConfigOnly | Out-Null
    $workers = @(Get-ExistingWorker)
    if ($workers.Count -gt 0) {
        throw "Existing Blindspot worker processes detected (PID $($workers.ProcessId -join ', ')). Stop their original terminals first."
    }
    if ($ApiPort -eq $WebPort -or $ApiPort -in @(5432,55447) -or $WebPort -in @(5432,55447)) {
        throw 'Choose distinct application ports other than PostgreSQL ports.'
    }
    foreach ($port in @($ApiPort,$WebPort)) {
        if (Test-LocalPort $port) { throw "Port $port is already in use. Stop the conflicting application first." }
    }
    $state = [pscustomobject]@{
        stopFile = Join-Path $Run ("stop-" + [guid]::NewGuid().ToString('N'))
        services = @()
        postgres = $null
        apiPort = $ApiPort
        webPort = $WebPort
    }
    if ($oldPostgres -and (Test-ManagedProcess $oldPostgres)) { $state.postgres = $oldPostgres }
    Save-LocalState $state
    $created = $true
    & (Join-Path $PgBin 'pg_ctl.exe') -D $Cluster status *> $null
    $running = $LASTEXITCODE -eq 0
    if (!$running) {
        if (Test-LocalPort 55447) { throw 'Port 55447 is occupied by an unverified process. Refusing to start PostgreSQL.' }
        # Redirect pg_ctl itself too. PostgreSQL must never inherit the terminal's pipes.
        $arguments = @('-D', "`"$Cluster`"", '-l', "`"$(Join-Path $Run 'postgres.log')`"",
            '-o', "`"-c config_file=$((Join-Path $Root '.research-config/research.conf').Replace('\','/'))`"", '-w', '-t', '60', 'start')
        $ctl = Start-Process -FilePath (Join-Path $PgBin 'pg_ctl.exe') -ArgumentList $arguments `
            -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $Run 'pgctl.out.log') `
            -RedirectStandardError (Join-Path $Run 'pgctl.err.log')
        $ctlDeadline = (Get-Date).AddSeconds(70)
        while (!$ctl.HasExited -and (Get-Date) -lt $ctlDeadline) { Start-Sleep -Milliseconds 200 }
        if (!$ctl.HasExited -or $ctl.ExitCode -ne 0) {
            throw 'PostgreSQL failed to start. Inspect .blindspot-run/postgres.log and pgctl logs.'
        }
        $postgresId = [int](Get-Content (Join-Path $Cluster 'postmaster.pid') -TotalCount 1)
        $state.postgres = Get-ProcessRecord $postgresId 'postgres'
        Save-LocalState $state
    }
    & (Join-Path $PgBin 'pg_isready.exe') -h 127.0.0.1 -p 55447 -t 5 *> $null
    if ($LASTEXITCODE -ne 0) { throw 'Existing cluster is not ready on 55447. Inspect PostgreSQL logs.' }
    $before = Invoke-LocalProbe
    $before | Set-Content (Join-Path $Run 'startup-database.json') -Encoding UTF8
    $inventory = $before | ConvertFrom-Json
    Write-Host "Verified PostgreSQL 16 database. Stored responses: $($inventory.counts.arena_responses)."
    if ($null -eq $inventory.counts.audit_reports) {
        Write-Warning 'audit_reports is absent. Report features may be unavailable. No migrations were run.'
    }
    if ($inventory.counts.arena_responses -eq 0) {
        Write-Warning 'This database contains zero Arena responses. Historical research may be in a different database.'
    }
    $env:BLINDSPOT_STOP_FILE = $state.stopFile
    $env:BLINDSPOT_LOCAL_SINCE = [DateTime]::UtcNow.ToString('o')
    $env:BLINDSPOT_API_PORT = "$ApiPort"
    $env:BLINDSPOT_WEB_PORT = "$WebPort"
    $env:BLINDSPOT_API_ORIGIN = "http://127.0.0.1:$ApiPort"
    $env:BLINDSPOT_NEXT_DIST_DIR = ".next-blindspot-$WebPort"
    # Dispatch-capable workers remain paused during historical recovery.
    foreach ($name in @('api','frontend')) {
        if ($name -eq 'frontend') {
            $exe = $node
            $arguments = @('scripts/local-server.cjs')
            $cwd = Join-Path $Root 'frontend'
        } else {
            $exe = $Python
            $arguments = @('-m','scripts.local_service',$name)
            $cwd = Join-Path $Root 'backend'
        }
        $p = Start-Process -FilePath $exe -ArgumentList $arguments -WorkingDirectory $cwd -WindowStyle Hidden -PassThru `
            -RedirectStandardOutput (Join-Path $Run "$name.out.log") -RedirectStandardError (Join-Path $Run "$name.err.log")
        $record = Get-ProcessRecord $p.Id $name
        if (!$record) { throw "$name exited immediately. Inspect .blindspot-run/$name.err.log." }
        $state.services = @($state.services) + $record
        Save-LocalState $state
    }
    $deadline = (Get-Date).AddSeconds(90)
    do {
        foreach ($record in $state.services) {
            if (!(Test-ManagedProcess $record)) { throw "$($record.name) exited. Inspect .blindspot-run/$($record.name).err.log." }
        }
        $ready = $false
        try {
            $response = Invoke-RestMethod "http://127.0.0.1:$ApiPort/ready" -TimeoutSec 2
            $ready = $response.status -eq 'ready' -and (Test-LocalPort $WebPort)
        } catch {}
        if (!$ready) { Start-Sleep -Milliseconds 500 }
    } while (!$ready -and (Get-Date) -lt $deadline)
    if (!$ready) { throw 'API or frontend did not become ready. Inspect .blindspot-run logs.' }
    try {
        $page = Invoke-WebRequest "http://127.0.0.1:$WebPort/login" -UseBasicParsing -TimeoutSec 90
        if ($page.StatusCode -ne 200) { throw 'Unexpected HTTP status' }
    } catch { throw 'Frontend login page failed. Inspect .blindspot-run/frontend.err.log.' }
    Write-Host "Blindspot is running at http://localhost:$WebPort. Workers are paused and paid inference is disabled."
} catch {
    if ($created) {
        try { Stop-LocalState $state } catch { Write-Warning $_.Exception.Message }
    }
    throw
} finally { $lock.Dispose() }
