param([string]$OutputPath = '')
$ErrorActionPreference = 'Stop'
$projectDirectory = Split-Path -Parent $PSScriptRoot
if (-not $OutputPath) {
    $OutputPath = Join-Path $projectDirectory ('backups\ambulink-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.dump')
}
$destination = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputPath)
if (Test-Path -LiteralPath $destination) { throw 'Destination exists; choose another filename.' }
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $destination) | Out-Null
$containerFile = '/tmp/ambulink-' + [guid]::NewGuid().ToString('N') + '.dump'
Push-Location $projectDirectory
try {
    docker compose exec -T db sh -c 'pg_dump -U "$APP_DB_USER" -d "$POSTGRES_DB" -Fc -f "$1"' -- $containerFile
    if ($LASTEXITCODE -ne 0) { throw 'pg_dump failed.' }
    docker compose cp "db:$containerFile" $destination
    if ($LASTEXITCODE -ne 0) { throw 'Backup copy failed.' }
    Write-Output ('Backup created: ' + $destination)
} finally {
    docker compose exec -T db rm -f $containerFile
    Pop-Location
}
