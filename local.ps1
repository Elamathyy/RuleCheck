if (!$env:RULECHECK_HOME) { $env:RULECHECK_HOME = Join-Path $HOME '.rulecheck' }
if (Test-Path "$PSScriptRoot\local.override.ps1") { . "$PSScriptRoot\local.override.ps1" }
$env:HF_HOME = "$env:RULECHECK_HOME\hf"
$env:OLLAMA_MODELS = "$env:RULECHECK_HOME\models"
if (!$env:RULECHECK_OLLAMA_URL) { $env:RULECHECK_OLLAMA_URL = 'http://127.0.0.1:11434' }
$env:OLLAMA_HOST = $env:RULECHECK_OLLAMA_URL -replace '^https?://',''
$env:OLLAMA_NO_CLOUD = '1'
$env:HF_HUB_DISABLE_TELEMETRY = '1'
$env:STREAMLIT_BROWSER_GATHER_USAGE_STATS = 'false'
$env:PIP_CACHE_DIR = "$env:RULECHECK_HOME\pip"
$env:HF_HUB_OFFLINE = '1'
$env:OMP_NUM_THREADS = '2'
$env:MKL_NUM_THREADS = '2'
$env:TOKENIZERS_PARALLELISM = 'false'
$env:Path = "$env:RULECHECK_HOME\ollama;$env:RULECHECK_HOME\.venv\Scripts;$env:Path"
