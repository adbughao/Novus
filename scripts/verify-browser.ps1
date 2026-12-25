param(
    [string]$ChromePath = "${env:ProgramFiles}\Google\Chrome\Application\chrome.exe",
    [int]$Port = 18080
)

# Requires built novus-api and novus-web images, Node and frontend npm dependencies.
# Uses an isolated database and removes only the containers it creates.
$root = Split-Path -Parent $PSScriptRoot
$network = "novus-browser-" + [guid]::NewGuid().ToString("N").Substring(0, 12)
$containers = @()
$networkCreated = $false
$oldUrl = $env:NOVUS_E2E_URL
$oldChrome = $env:NOVUS_CHROME_PATH
function Start-NovusTestContainer {
    param([string[]]$Arguments)
    $id = docker run --rm -d --network $network @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Could not start test container" }
    $script:containers += $id.Trim()
}
try {
    docker network create $network | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Could not create test network" }
    $networkCreated = $true
    Start-NovusTestContainer @("--network-alias", "db", "-e", "POSTGRES_USER=app",
        "-e", "POSTGRES_PASSWORD=browser-test", "-e", "POSTGRES_DB=novus", "pgvector/pgvector:pg16")
    Start-NovusTestContainer @("--network-alias", "redis", "valkey/valkey:8-alpine")
    $ready = $false
    for ($i = 0; $i -lt 60; $i++) {
        docker exec $containers[0] pg_isready -U app -d novus 2>$null | Out-Null
        if ($LASTEXITCODE -eq 0) { $ready = $true; break }
        Start-Sleep -Seconds 1
    }
    if (-not $ready) { throw "Test database did not start" }
    Start-NovusTestContainer @("--network-alias", "api",
        "-e", "DATABASE_URL=postgresql+asyncpg://app:browser-test@db:5432/novus",
        "-e", "VALKEY_URL=redis://redis:6379/0", "-e", "JWT_SECRET=browser-test-only-secret-at-least-32-characters",
        "novus-api", "sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000")
    Start-NovusTestContainer @("--network-alias", "web", "novus-web")
    $mount = "type=bind,source=$(Join-Path $root 'Caddyfile'),target=/etc/caddy/Caddyfile,readonly"
    Start-NovusTestContainer @("-p", "127.0.0.1:${Port}:80", "--mount", $mount, "caddy:2")
    $env:NOVUS_E2E_URL = "http://127.0.0.1:$Port"
    $env:NOVUS_CHROME_PATH = $ChromePath
    $ready = $false
    for ($i = 0; $i -lt 90; $i++) {
        try { Invoke-RestMethod "$env:NOVUS_E2E_URL/api/health" -TimeoutSec 2 | Out-Null; $ready = $true; break }
        catch { Start-Sleep -Seconds 1 }
    }
    if (-not $ready) { throw "Test API did not become ready" }
    Push-Location (Join-Path $root "frontend")
    try {
        node node_modules/@playwright/test/cli.js test
        if ($LASTEXITCODE -ne 0) { throw "Playwright tests failed" }
        node e2e/lighthouse.mjs
        if ($LASTEXITCODE -ne 0) { throw "Lighthouse failed" }
    } finally { Pop-Location }
} finally {
    foreach ($id in $containers) { docker stop $id 2>$null | Out-Null }
    if ($networkCreated) { docker network rm $network 2>$null | Out-Null }
    $env:NOVUS_E2E_URL = $oldUrl
    $env:NOVUS_CHROME_PATH = $oldChrome
}
