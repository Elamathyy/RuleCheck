$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
. .\local.ps1
$exe = "$env:RULECHECK_HOME\ollama\ollama.exe"
$zip = "$env:RULECHECK_HOME\ollama.zip"
$hash = 'c43626a8ce01eb4c7b87cc2feca472871ce4acf040c8a3ddccde176e02af8358'
if (!(Test-Path $exe)) {
    if (!(Test-Path $zip) -or (Get-Item $zip).Length -lt 1819531063) {
        curl.exe -fsSL --retry 2 -C - https://github.com/ollama/ollama/releases/download/v0.40.23/ollama-windows-amd64.zip -o $zip
        if ($LASTEXITCODE) { throw 'Archive incomplete. Retry the script to resume.' }
    }
    if ((Get-FileHash $zip).Hash -ne $hash) { throw 'Checksum mismatch. Do not run this archive.' }
    Expand-Archive $zip "$env:RULECHECK_HOME\ollama" -Force
}
$listener = Get-NetTCPConnection -LocalPort 11434 -State Listen -ErrorAction SilentlyContinue
if (!$listener) {
    Start-Process -FilePath $exe -ArgumentList serve -WindowStyle Hidden -RedirectStandardError "$env:RULECHECK_HOME\ollama.log"
    Start-Sleep -Seconds 5
} elseif ((Get-Process -Id $listener[0].OwningProcess).Path -ne $exe) {
    throw 'Port 11434 is in use by another program.'
}
$models = & $exe list
if ($LASTEXITCODE) { throw 'Ollama did not start. Read the local ollama.log.' }
if (!($models -match '^llama3\.2:3b\s')) {
    & $exe pull llama3.2:3b
    if ($LASTEXITCODE) { throw 'Retry the model download.' }
}
& $exe list
