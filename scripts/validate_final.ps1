$ErrorActionPreference = "Stop"

Push-Location $PSScriptRoot\..
try {
    docker compose config --quiet
    Write-Output "PASS: compose config"

    python -m pytest -q
    Write-Output "PASS: pytest"

    curl.exe -k --fail --silent --show-error https://127.0.0.1:18443/health/ready
    Write-Output "PASS: HTTPS ready"
}
finally {
    Pop-Location
}
