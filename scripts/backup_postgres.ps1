# PostgreSQL backup script for NEXUS (Windows PowerShell)
param(
    [string]$DbName = $env:POSTGRES_DB,
    [string]$DbUser = $env:POSTGRES_USER,
    [string]$DbHost = $(if ($env:POSTGRES_HOST) { $env:POSTGRES_HOST } else { "127.0.0.1" }),
    [string]$DbPort = $(if ($env:POSTGRES_PORT) { $env:POSTGRES_PORT } else { "5432" }),
    [string]$OutDir = "backups"
)
if (-not $DbName -or -not $DbUser) {
    Write-Error "Set POSTGRES_DB and POSTGRES_USER (or pass -DbName / -DbUser)."
    exit 1
}
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$outFile = Join-Path $OutDir "nexus-$DbName-$stamp.dump"
pg_dump -h $DbHost -p $DbPort -U $DbUser -F c -f $outFile $DbName
if ($LASTEXITCODE -eq 0) { Write-Host "Backup created: $outFile" } else { exit $LASTEXITCODE }
