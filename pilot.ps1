# One subscription-only t1 pilot. No setup, package installs or repository commands.
[CmdletBinding()]
param([switch]$CheckOnly)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$py = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$env:PYTHONUTF8 = '1'
$env:HF_HUB_OFFLINE = '1'
$env:CODEX_HOME = Join-Path $HOME '.codex'
$summary = 'runs\pilot\summary.json'

function Confirm-L09Capture([int]$Number) {
    & $py -c "from report import evidence; print(evidence($Number))"
    if ($LASTEXITCODE -ne 0) {
        if ($CheckOnly) { throw "Missing or stale capture $Number" }
        & $py checkpoint.py $Number
        if ($LASTEXITCODE -ne 0) { throw "Capture $Number failed" }
        & $py -c "from report import evidence; print(evidence($Number))"
        if ($LASTEXITCODE -ne 0) { throw "Capture $Number verification failed" }
    }
}

Write-Host 'Verifying checkpoint 6 against saved output'
Confirm-L09Capture 6
if ($CheckOnly) {
    & $py pilot.py
    exit $LASTEXITCODE
}
if (-not (Test-Path -LiteralPath $summary)) {
    Write-Host 'Checking ChatGPT Plus, model listing and usage limits without inference'
    & $py -u subscription.py
    if ($LASTEXITCODE -ne 0) { throw 'Subscription-only access could not be verified. No pilot started.' }
    Write-Host 'Running one clean t1 pilot with automatic checkpoint 4 capture'
    & $py -u pilot.py --execute
    if ($LASTEXITCODE -ne 0) {
        throw 'Pilot stopped. Completed turns remain in runs/pilot. Do not delete the journal.'
    }
}
Confirm-L09Capture 4
$result = Get-Content -LiteralPath $summary -Raw -Encoding UTF8 | ConvertFrom-Json
$result | Select-Object translator,judge,metrics,control_metrics,verdict | ConvertTo-Json -Depth 4
Write-Host 'Saved pilot summary in runs/pilot/summary.json'