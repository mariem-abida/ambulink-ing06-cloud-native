$ErrorActionPreference = 'Stop'
$projectDirectory = Split-Path -Parent $PSScriptRoot
$envPath = Join-Path $projectDirectory '.env'
if (-not (Test-Path -LiteralPath $envPath)) {
    Copy-Item -LiteralPath (Join-Path $projectDirectory '.env.example') -Destination $envPath
}
$configuration = [IO.File]::ReadAllText($envPath)
# Upgrade an existing unstarted local configuration without changing its app password.
if ($configuration -notmatch '(?m)^DB_ADMIN_PASSWORD=') {
    $configuration += "`nDB_ADMIN_PASSWORD=replace-with-local-admin-password`n"
}
$changed = $false
foreach ($placeholder in @('replace-with-local-random-password', 'replace-with-local-admin-password')) {
    if (-not $configuration.Contains($placeholder)) { continue }
    $randomBytes = New-Object byte[] 32
    $generator = [Security.Cryptography.RandomNumberGenerator]::Create()
    try { $generator.GetBytes($randomBytes) } finally { $generator.Dispose() }
    $localPassword = [BitConverter]::ToString($randomBytes).Replace('-', '').ToLowerInvariant()
    $configuration = $configuration.Replace($placeholder, $localPassword)
    $changed = $true
}
if ($changed) {
    [IO.File]::WriteAllText($envPath, $configuration, (New-Object Text.UTF8Encoding($false)))
    Write-Output 'Local .env configured. Password is not displayed; file must remain private.'
} else {
    Write-Output 'Existing .env preserved; no value changed.'
}
