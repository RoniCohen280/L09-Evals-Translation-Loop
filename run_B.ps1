# Run B only. Verify saved A evidence and account access before new turns.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$py = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$env:CODEX_HOME = Join-Path $HOME '.codex'
$env:PYTHONUTF8 = '1'
$env:HF_HUB_OFFLINE = '1'

& $py -u validate_b.py
if ($LASTEXITCODE) { throw 'Baseline verification failed. No new model calls made.' }
& $py -u run_loop.py --version B --provider codex --translator gpt-6-luna --judge gpt-6.1-terra --execute
if ($LASTEXITCODE) { throw 'Version B paused. Keep the journal and resume with this same command.' }
& $py -u validate_b.py --finish
if ($LASTEXITCODE) { throw 'Verification or reporting stopped. Completed calls are saved.' }
