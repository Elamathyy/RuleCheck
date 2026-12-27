param([ValidateSet("api","ui","streamlit","index","evaluate","verify","ingest","experiment")] [string]$Action = "api")
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
. .\local.ps1
$env:PYTHONDONTWRITEBYTECODE = "1"
$pw = (Get-Content .env | Where-Object { $_ -like "POSTGRES_PASSWORD=*" }) -replace '^POSTGRES_PASSWORD=', ''
if (!$pw) { throw 'Run database.ps1 first to create the local database password.' }
if (!$env:RULECHECK_DSN) { $env:RULECHECK_DSN = "postgresql://postgres:$pw@127.0.0.1:5433/rulecheck" }
switch ($Action) {
    api { python -m uvicorn src.api:app --host 127.0.0.1 --port 8000 }
    ui { python -m src.redirect }
    streamlit { python -m streamlit run ui/app.py --server.address 127.0.0.1 --server.port 8502 }
    index { python -m src.search }
    ingest { python -m src.corpus }
    evaluate { python -m src.evaluate --split dev --allow-draft }
    verify { python -m src.verify_answers --split dev }
    experiment { python -m src.experiment }
}
exit $LASTEXITCODE
