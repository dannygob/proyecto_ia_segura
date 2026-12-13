param(
    [switch]$ConfirmRestore
)

$ErrorActionPreference = "Stop"
if (-not $ConfirmRestore) {
    throw "Use -ConfirmRestore para autorizar una restauracion; no se tocaran los volúmenes existentes."
}

Push-Location $PSScriptRoot\..
try {
    $backupDir = Join-Path (Get-Location) "backups/session14"
    foreach ($file in @("app.dump", "identity.dump", "storage.tar")) {
        if (-not (Test-Path (Join-Path $backupDir $file))) {
            throw "Falta la copia requerida: $file"
        }
    }

    $appContainer = "ia-session14-restore-app"
    $identityContainer = "ia-session14-restore-identity"
    $appVolume = "ia-session14-restore-app-data"
    $identityVolume = "ia-session14-restore-identity-data"

    docker volume create $appVolume | Out-Null
    docker volume create $identityVolume | Out-Null
    docker run -d --name $appContainer -e POSTGRES_PASSWORD=restore-only -e POSTGRES_DB=ia_secure -e POSTGRES_USER=ia_app -v "${appVolume}:/var/lib/postgresql/data" postgres:17.4-alpine | Out-Null
    docker run -d --name $identityContainer -e POSTGRES_PASSWORD=restore-only -e POSTGRES_DB=keycloak -e POSTGRES_USER=keycloak -v "${identityVolume}:/var/lib/postgresql/data" postgres:17.4-alpine | Out-Null

    Start-Sleep -Seconds 10
    Get-Content (Join-Path $backupDir "app.dump") -AsByteStream |
        docker exec -i $appContainer pg_restore -U ia_app -d ia_secure --clean --if-exists
    Get-Content (Join-Path $backupDir "identity.dump") -AsByteStream |
        docker exec -i $identityContainer pg_restore -U keycloak -d keycloak --clean --if-exists

    $datasetCount = docker exec $appContainer psql -U ia_app -d ia_secure -Atc "SELECT count(*) FROM datasets;"
    $identityCount = docker exec $identityContainer psql -U keycloak -d keycloak -Atc "SELECT count(*) FROM information_schema.tables;"
    if ([int]$datasetCount -lt 1) {
        throw "La restauración no contiene un dataset."
    }

    Write-Output "PASS: separate restore verified; datasets=$datasetCount identity_tables=$identityCount storage_archive=$((Get-Item (Join-Path $backupDir 'storage.tar')).Length) bytes"
}
finally {
    docker rm -f $appContainer 2>$null | Out-Null
    docker rm -f $identityContainer 2>$null | Out-Null
    docker volume rm -f $appVolume $identityVolume 2>$null | Out-Null
}
