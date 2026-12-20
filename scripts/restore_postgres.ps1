# PostgreSQL restore script for NEXUS (Windows PowerShell)
param(
    [Parameter(Mandatory=$true)][string]$BackupFile,
    [string]$DbName = $env:POSTGRES_DB,
    [string]$DbUser = $env:POSTGRES_USER,
    [string]$DbHost = $(if ($env:POSTGRES_HOST) { $env:POSTGRES_HOST } else { "127.0.0.1" }),
    [string]$DbPort = $(if ($env:POSTGRES_PORT) { $env:POSTGRES_PORT } else { "5432" })
)
if (-not (Test-Path $BackupFile)) { Write-Error "Backup file not found: $BackupFile"; exit 1 }
pg_restore -h $DbHost -p $DbPort -U $DbUser -d $DbName --clean --if-exists $BackupFile
if ($LASTEXITCODE -eq 0) { Write-Host "Restore completed from $BackupFile" } else { exit $LASTEXITCODE }
