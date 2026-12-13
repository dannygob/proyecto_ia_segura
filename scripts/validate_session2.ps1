$ErrorActionPreference = "Stop"

Push-Location $PSScriptRoot\..
try {
    docker compose config --quiet
    Write-Output "PASS: docker compose config"

    docker compose ps --status running

    $live = curl.exe -k --silent --fail --show-error https://127.0.0.1:18443/health/live
    if ($live -notmatch '"status":"alive"') {
        throw "La comprobacion live no devolvio el estado esperado"
    }
    Write-Output "PASS: health live"

    $ready = curl.exe -k --silent --fail --show-error https://127.0.0.1:18443/health/ready
    if ($ready -notmatch '"status":"ready"') {
        throw "La comprobacion ready no devolvio el estado esperado"
    }
    Write-Output "PASS: health ready"

    $tablesOutput = docker compose exec -T db psql -U ia_app -d ia_secure -Atc "SELECT table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY table_name;"
    $tables = [string]::Join("`n", @($tablesOutput))
    $required = @("datasets", "experiments", "models")
    foreach ($table in $required) {
        if ($tables -notmatch "(^|\r?\n)$table(\r?\n|$)") {
            throw "Falta la tabla migrada: $table"
        }
    }
    Write-Output "PASS: migrations create datasets, experiments, and models"
}
finally {
    Pop-Location
}
