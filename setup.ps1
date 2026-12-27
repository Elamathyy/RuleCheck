$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
. .\local.ps1
$python = if ($env:RULECHECK_PYTHON) { $env:RULECHECK_PYTHON } else { (Get-Command py -ErrorAction Stop).Source }
$pythonArgs = if ($env:RULECHECK_PYTHON) { @() } else { @('-3.11') }
$env:TEMP = $env:TMP = "$env:RULECHECK_HOME\temp"
New-Item -ItemType Directory -Force -Path $env:TEMP | Out-Null
if (!(Test-Path "$env:RULECHECK_HOME\.venv\Scripts\python.exe")) {
    & $python @pythonArgs -m venv "$env:RULECHECK_HOME\.venv"
    if ($LASTEXITCODE) { throw 'Could not create the environment.' }
}
& "$env:RULECHECK_HOME\.venv\Scripts\python.exe" -m pip install -r requirements-lock.txt
if ($LASTEXITCODE) { throw 'Check the first pip error above.' }
& "$env:RULECHECK_HOME\.venv\Scripts\python.exe" -m pip check
if ($LASTEXITCODE) { throw 'Dependency conflict.' }
