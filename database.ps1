$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
. .\local.ps1
if (!(Test-Path .env)) {
    $password = & "$env:RULECHECK_HOME\.venv\Scripts\python.exe" -c "import secrets;print(secrets.token_hex(24))"
    if (!$password) { throw 'Create the Python environment first.' }
    "POSTGRES_PASSWORD=$password" | Set-Content .env -Encoding ascii
}
docker compose up -d --wait db
if ($LASTEXITCODE) { throw 'Check Docker Desktop and port 5433.' }
docker compose exec -T db psql -U postgres -d rulecheck -v ON_ERROR_STOP=1 -c "CREATE EXTENSION IF NOT EXISTS vector;" -c "SELECT extversion FROM pg_extension WHERE extname='vector';"
if ($LASTEXITCODE) { throw 'pgvector verification failed.' }
