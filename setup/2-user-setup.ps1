# Step 2 of setup/README.md: run ONCE as the runner user (tasrunner), in a
# normal (not elevated) PowerShell, from C:\TAS\TMN_TAS\Autoresearch:
#
#   powershell -ExecutionPolicy Bypass -File setup\2-user-setup.ps1
#
# It installs what the runner needs into this user's profile (numpy, the
# Kaggle CLI, the Claude Code CLI), signs the Claude accounts in (a browser
# opens for each; choose the account named), points ForeverTAS at the game's
# Packs, and registers start-tas.ps1 to run at every sign-in. Re-running it
# is safe; finished steps are skipped.
param(
    [string]$Packs = "C:\Program Files (x86)\TmUnitedForever\Packs",
    [switch]$SkipSignIn
)
$ErrorActionPreference = "Stop"
$Project = Split-Path -Parent $PSScriptRoot
$Dest = Split-Path -Parent (Split-Path -Parent $Project)   # C:\TAS
function Step($text) { Write-Host ""; Write-Host "== $text" -ForegroundColor Cyan }

Step "Python packages (numpy, for the agents' own scripts)"
& py -3.10 -m pip install --user --quiet numpy
if ($LASTEXITCODE -ne 0) { throw "py -3.10 is missing: run setup\1-admin-prepare.ps1 first" }

Step "Kaggle CLI (its own venv, Python 3.12)"
$venv = Join-Path $env:LOCALAPPDATA "Programs\kaggle-venv"
if (-not (Test-Path (Join-Path $venv "Scripts\kaggle.exe"))) {
    & py -3.12 -m venv $venv
    & (Join-Path $venv "Scripts\python.exe") -m pip install --quiet kaggle
}
$stage = Join-Path $Dest "setup-secrets\kaggle_access_token"
if (Test-Path $stage) {
    New-Item -ItemType Directory -Force (Join-Path $env:USERPROFILE ".kaggle") | Out-Null
    Move-Item -Force $stage (Join-Path $env:USERPROFILE ".kaggle\access_token")
    Remove-Item -Recurse -Force (Join-Path $Dest "setup-secrets")
    Write-Host "  Kaggle token moved into this profile"
}

Step "Claude Code CLI (standalone)"
$claude = Join-Path $env:USERPROFILE ".local\bin\claude.exe"
if (-not (Test-Path $claude)) {
    Write-Host "  installing with Anthropic's installer (https://claude.ai/install.ps1)"
    Invoke-RestMethod https://claude.ai/install.ps1 | Invoke-Expression
}
if (-not (Test-Path $claude)) { throw "claude.exe not found at $claude after the install" }

Step "ForeverTAS: game Packs folder"
New-Item -Force "HKCU:\Software\ForeverTAS\paths" | Out-Null
Set-ItemProperty "HKCU:\Software\ForeverTAS\paths" -Name packsDirectory -Value ($Packs -replace '\\', '/')

if (-not $SkipSignIn) {
    Step "Claude sign-ins (a browser opens for each)"
    Write-Host "  1) The runner's accounts, one config folder each (runner.json claude_accounts)."
    & (Join-Path $PSScriptRoot "sign-in-account.ps1") alt
    & (Join-Path $PSScriptRoot "sign-in-account.ps1") main
    Write-Host "  2) The phone-control session (start-tas.ps1). Choose the account you want to"
    Write-Host "     talk to from the Claude app."
    $status = (& $claude auth status 2>$null) | Out-String
    if ($status -notmatch '"loggedIn": true') { & $claude auth login }
}

Step "Start at sign-in"
$action = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Normal -File `"$(Join-Path $PSScriptRoot 'start-tas.ps1')`"" `
    -WorkingDirectory $Project
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries
Register-ScheduledTask -TaskName "TAS autoresearch" -Action $action -Trigger $trigger -Settings $settings `
    -Description "Phone control for the TAS runner (setup/start-tas.ps1)" -Force | Out-Null
Write-Host "  registered 'TAS autoresearch' (runs setup\start-tas.ps1 at sign-in)"

Step "Checks"
Write-Host "  ForeverTAS (starts it if needed):"
& py -3.10 -I (Join-Path $Project "tools\ftas_search.py") call get_status "{}" | Select-Object -First 3
& py -3.10 -I (Join-Path $Project "runner.py") --dry-run --hours 0.1
Write-Host ""
Write-Host "Done. Sign out and back in (or run setup\start-tas.ps1) to start phone control."
