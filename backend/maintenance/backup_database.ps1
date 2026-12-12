param(
    [string]$BackupDirectory = "..\backups"
)

$ErrorActionPreference = "Stop"
$BackendDirectory = Split-Path -Parent $PSScriptRoot
$EnvFile = Join-Path $BackendDirectory ".env"

if (-not (Test-Path $EnvFile)) {
    throw "Backend .env file was not found."
}

$envValues = @{}
Get-Content $EnvFile | ForEach-Object {
    if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)\s*$') {
        $envValues[$matches[1]] = $matches[2].Trim().Trim('"').Trim("'")
    }
}

$DatabaseName = if ($envValues.DB_NAME) { $envValues.DB_NAME } else { "smart_university_db" }
$DatabaseUser = if ($envValues.DB_USER) { $envValues.DB_USER } else { "postgres" }
$DatabaseHost = if ($envValues.DB_HOST) { $envValues.DB_HOST } else { "localhost" }
$DatabasePort = if ($envValues.DB_PORT) { $envValues.DB_PORT } else { "5432" }
$DatabasePassword = $envValues.DB_PASSWORD

$PgDump = Get-Command pg_dump -ErrorAction SilentlyContinue
if (-not $PgDump) {
    $PgDump = Get-ChildItem "C:\Program Files\PostgreSQL" -Filter pg_dump.exe -Recurse -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending |
        Select-Object -First 1
}
if (-not $PgDump) {
    throw "PostgreSQL pg_dump was not found."
}
$PgDumpPath = if ($PgDump.FullName) { $PgDump.FullName } else { $PgDump.Source }

if (-not $DatabasePassword) {
    throw "DB_PASSWORD is required."
}

$resolvedBackupDirectory = Resolve-Path -LiteralPath (Join-Path $BackendDirectory $BackupDirectory) -ErrorAction SilentlyContinue
if (-not $resolvedBackupDirectory) {
    New-Item -Path (Join-Path $BackendDirectory $BackupDirectory) -ItemType Directory -Force | Out-Null
    $resolvedBackupDirectory = Resolve-Path -LiteralPath (Join-Path $BackendDirectory $BackupDirectory)
}

$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$backupFile = Join-Path $resolvedBackupDirectory.Path "$DatabaseName-$timestamp.sql"
$env:PGPASSWORD = $DatabasePassword

& $PgDumpPath --host=$DatabaseHost --port=$DatabasePort --username=$DatabaseUser --format=plain --file=$backupFile $DatabaseName
if ($LASTEXITCODE -ne 0) {
    throw "Database backup failed."
}

Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue
Write-Output "Database backup created: $backupFile"
