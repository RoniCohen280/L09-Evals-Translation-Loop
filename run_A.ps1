# Run only the authorized Version A study. Safe to restart from the same command.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$py = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$env:CODEX_HOME = Join-Path $HOME '.codex'
$env:PYTHONUTF8 = '1'
$env:HF_HUB_OFFLINE = '1'

& $py -u seed_a.py --import-clean
if ($LASTEXITCODE) { throw 'Evidence or configuration validation failed. No new calls made.' }

& $py -u run_loop.py --version A --provider codex --translator gpt-6-luna --judge gpt-6.1-terra --execute
if ($LASTEXITCODE) { throw 'Version A paused. Keep runs and results intact. Resume with this same command.' }

& $py -u finish_a.py
if ($LASTEXITCODE) { throw 'Postprocessing failed. Rerunning this script skips completed loops.' }
Write-Host 'Version A complete. Blind worksheet saved in results\human.csv.'
