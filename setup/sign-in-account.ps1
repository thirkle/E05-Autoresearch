# Signs one of the runner's Claude accounts in (runner.json "claude_accounts").
#
#   powershell -ExecutionPolicy Bypass -File setup\sign-in-account.ps1 <name>
#
# Each account has its own Claude Code config folder, so its own sign-in and
# its own usage limit. A browser opens: sign in as the account you mean for
# <name> (e.g. alt = account-2, main = account-1). The runner picks one with
# `py -3.10 -I runner.py --account <name>` (default: runner.json claude_account).
param([Parameter(Mandatory = $true)][string]$Name)
$ErrorActionPreference = "Stop"
$Project = Split-Path -Parent $PSScriptRoot
$cfg = Get-Content (Join-Path $Project "runner.json") -Raw | ConvertFrom-Json
$entry = $cfg.claude_accounts.$Name
if (-not $entry) { throw "no account '$Name' in runner.json claude_accounts" }
$folder = [Environment]::ExpandEnvironmentVariables(($entry.config_dir -replace '^~', $env:USERPROFILE))
New-Item -ItemType Directory -Force $folder | Out-Null
$claude = @((Join-Path $env:USERPROFILE ".local\bin\claude.exe"), (Get-Command claude -ErrorAction SilentlyContinue).Source) |
    Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if (-not $claude) { throw "claude.exe not found (setup\2-user-setup.ps1 installs it)" }
$old = $env:CLAUDE_CONFIG_DIR
try {
    $env:CLAUDE_CONFIG_DIR = $folder
    Write-Host "Account '$Name' ($folder): a browser opens; sign in as the account for '$Name'."
    & $claude auth login
    & $claude auth status | Select-String '"email"|"subscriptionType"'
} finally { $env:CLAUDE_CONFIG_DIR = $old }
