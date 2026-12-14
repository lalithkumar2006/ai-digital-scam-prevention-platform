<#
.SYNOPSIS
  Backup or restore PostgreSQL database digital_scam_prevention_db.
.EXAMPLE
  .\backup_restore.ps1 -Mode backup -OutputFile .\backup_2026.dump
  .\backup_restore.ps1 -Mode restore -InputFile .\backup_2026.dump
#>
param(
    [Parameter(Mandatory=$true)][ValidateSet("backup", "restore")][string]$Mode,
    [string]$HostName = "127.0.0.1",
    [int]$Port = 5432,
    [string]$Database = "digital_scam_prevention_db",
    [string]$User = "postgres",
    [string]$OutputFile = "digital_scam_prevention_db.dump",
    [string]$InputFile = "digital_scam_prevention_db.dump"
)

if ($Mode -eq "backup") {
    pg_dump -h $HostName -p $Port -U $User -F c -b -v -f $OutputFile $Database
    Write-Host "Backup completed: $OutputFile"
} else {
    pg_restore -h $HostName -p $Port -U $User -d $Database --clean --if-exists -v $InputFile
    Write-Host "Restore completed from: $InputFile"
}
