param(
    [Parameter(Mandatory = $true)]
    [string]$BackupFile,
    [string]$TargetDatabaseName
)

$ErrorActionPreference = "Stop"
$BackendDirectory = Split-Path -Parent $PSScriptRoot
$EnvFile = Join-Path $BackendDirectory ".env"

if (-not (Test-Path $BackupFile)) {
    throw "Backup file was not found: $BackupFile"
}
if (-not (Test-Path $EnvFile)) {
    throw "Backend .env file was not found."
}

$envValues = @{}
Get-Content $EnvFile | ForEach-Object {
    if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)\s*$') {
        $envValues[$matches[1]] = $matches[2].Trim().Trim('"').Trim("'")
    }
}

$DatabaseName = if ($TargetDatabaseName) { $TargetDatabaseName } elseif ($envValues.DB_NAME) { $envValues.DB_NAME } else { "smart_university_db" }
$DatabaseUser = if ($envValues.DB_USER) { $envValues.DB_USER } else { "postgres" }
$DatabaseHost = if ($envValues.DB_HOST) { $envValues.DB_HOST } else { "localhost" }
$DatabasePort = if ($envValues.DB_PORT) { $envValues.DB_PORT } else { "5432" }
$DatabasePassword = $envValues.DB_PASSWORD

$Psql = Get-Command psql -ErrorAction SilentlyContinue
if (-not $Psql) {
    $Psql = Get-ChildItem "C:\Program Files\PostgreSQL" -Filter psql.exe -Recurse -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending |
        Select-Object -First 1
}
if (-not $Psql) {
    throw "PostgreSQL psql was not found."
}
$PsqlPath = if ($Psql.FullName) { $Psql.FullName } else { $Psql.Source }

if (-not $DatabasePassword) {
    throw "DB_PASSWORD is required."
}

$env:PGPASSWORD = $DatabasePassword
& $PsqlPath --host=$DatabaseHost --port=$DatabasePort --username=$DatabaseUser --dbname=$DatabaseName --file=$BackupFile
$exitCode = $LASTEXITCODE
Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue

if ($exitCode -ne 0) {
    throw "Database restore failed."
}

Write-Output "Database restored from: $BackupFile"
