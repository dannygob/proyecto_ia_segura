$ErrorActionPreference = "Stop"

Push-Location $PSScriptRoot\..
try {
    $backupDir = Join-Path (Get-Location) "backups/session14"
    New-Item -ItemType Directory -Force -Path $backupDir | Out-Null

    & docker compose exec -T db pg_dump -U ia_app -d ia_secure --format=custom > (Join-Path $backupDir "app.dump")

    & docker compose exec -T identity-db pg_dump -U keycloak -d keycloak --format=custom > (Join-Path $backupDir "identity.dump")

    & docker compose exec -T worker tar -C /app -cf - storage > (Join-Path $backupDir "storage.tar")

    Write-Output "PASS: app, identity and storage backups created in $backupDir"
}
finally {
    Pop-Location
}
