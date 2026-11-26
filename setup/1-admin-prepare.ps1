# Step 1 of setup/README.md: run ONCE, from your own Windows account, in an
# elevated PowerShell (right-click > Run as administrator):
#
#   powershell -ExecutionPolicy Bypass -File setup\1-admin-prepare.ps1
#
# It creates a standard (non-admin) Windows user for the runner, copies the
# project, the private data, the reference replays, the E05 export and
# ForeverTAS to C:\TAS, rewrites the paths written into the project, gives
# the runner user the copy, installs Python 3.10 (project) and 3.12 (Kaggle
# CLI) for all users if they are missing, and stops the PC sleeping on mains
# power. Your own files are only read, never changed or moved.
# Re-running it is safe: existing copies are updated (robocopy), an existing
# user is kept.
param(
    [string]$User = "tasrunner",
    [string]$Dest = "C:\TAS",
    [string]$E05Export = "$env:USERPROFILE\Downloads\E05 export"
)
#Requires -RunAsAdministrator
$ErrorActionPreference = "Stop"

$Project = Split-Path -Parent $PSScriptRoot           # ...\TMN_TAS\Autoresearch
$TmnTas = Split-Path -Parent $Project                  # ...\TMN_TAS
$Config = Get-Content (Join-Path $Project "runner.json") -Raw | ConvertFrom-Json
$Ftas = [Environment]::ExpandEnvironmentVariables($Config.forevertas_dir)

function Step($text) { Write-Host ""; Write-Host "== $text" -ForegroundColor Cyan }

Step "Checking nothing is running"
$busy = Get-CimInstance Win32_Process | Where-Object {
    ($_.CommandLine -match 'runner\.py') -or ($_.Name -eq 'ForeverTAS.exe') }
if ($busy) {
    $busy | ForEach-Object { Write-Host ("  {0} {1}" -f $_.ProcessId, $_.Name) }
    throw "Stop the runner and close ForeverTAS first (no search may run while it is copied)."
}

Step "Windows user '$User'"
if (Get-LocalUser -Name $User -ErrorAction SilentlyContinue) {
    Write-Host "  exists, kept"
} else {
    $pw = Read-Host -AsSecureString "  Choose a password for $User (you need it for automatic sign-in)"
    New-LocalUser -Name $User -Password $pw -PasswordNeverExpires -AccountNeverExpires `
        -Description "Autoresearch runner (setup/README.md)" | Out-Null
    Add-LocalGroupMember -SID "S-1-5-32-545" -Member $User   # the Users group (not Administrators)
    Write-Host "  created as a standard user"
}

Step "Copying to $Dest (this takes a few minutes the first time)"
New-Item -ItemType Directory -Force $Dest | Out-Null
$rc = @("/E", "/COPY:DAT", "/R:1", "/W:1", "/NFL", "/NDL", "/NP", "/XD", "__pycache__")
robocopy $TmnTas (Join-Path $Dest "TMN_TAS") @rc | Out-Null
if ($LASTEXITCODE -ge 8) { throw "copying $TmnTas failed (robocopy $LASTEXITCODE)" }
# ForeverTAS: the app, its shell client and the source the agents may read
# (no build folders, old app versions, toolchain or git history).
$FtasDest = Join-Path $Dest "ForeverTAS_Custom"
robocopy $Ftas $FtasDest @rc ".git" "build*" "toolchain" "app-*" "ForeverTAS-prfix" "node_modules" "tests" | Out-Null
if ($LASTEXITCODE -ge 8) { throw "copying $Ftas failed (robocopy $LASTEXITCODE)" }
if (Test-Path $E05Export) {
    robocopy $E05Export (Join-Path $Dest "E05 export") @rc | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "copying $E05Export failed (robocopy $LASTEXITCODE)" }
} else { Write-Host "  (no $E05Export; skipped)" }

Step "Rewriting the paths written into the project"
$NewProject = Join-Path $Dest "TMN_TAS\Autoresearch"
& py -3.10 -I (Join-Path $NewProject "harness\relocate.py") `
    "$TmnTas=$(Join-Path $Dest 'TMN_TAS')" "$Ftas=$FtasDest" "$E05Export=$(Join-Path $Dest 'E05 export')"
if ($LASTEXITCODE -ne 0) { throw "relocate.py failed" }
Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path $NewProject "state\forevertas-sessions\starting-*.txt")

Step "Git identity for the runner's commits (copied from your repo config, not shown)"
foreach ($key in "user.name", "user.email") {
    $value = & git -C $Project config $key
    if ($value) { & git -C $NewProject config $key $value }
}
& git config --global --add safe.directory ($NewProject -replace '\\', '/')   # so you can still use it

Step "Handing $Dest to $User"
& icacls $Dest /setowner $User /T /C /Q | Out-Null
& icacls $Dest /grant "${User}:(OI)(CI)M" "${env:USERNAME}:(OI)(CI)F" /T /C /Q | Out-Null

Step "Kaggle token for $User (staged; step 2 moves it into $User's profile)"
$token = Join-Path $env:USERPROFILE ".kaggle\access_token"
if (Test-Path $token) {
    $stage = Join-Path $Dest "setup-secrets"
    New-Item -ItemType Directory -Force $stage | Out-Null
    Copy-Item $token (Join-Path $stage "kaggle_access_token") -Force
    & icacls $stage /inheritance:r /grant "${User}:(OI)(CI)F" "*S-1-5-32-544:(OI)(CI)F" /T /C /Q | Out-Null
} else { Write-Host "  (no Kaggle token found; Kaggle stays off until you add one)" }

Step "Python for all users"
$need = @()
if (-not (Test-Path "C:\Program Files\Python310\python.exe")) { $need += "Python.Python.3.10" }
if (-not (Test-Path "C:\Program Files\Python312\python.exe")) { $need += "Python.Python.3.12" }
foreach ($id in $need) {
    Write-Host "  installing $id (winget asks you to accept its terms)"
    & winget install -e --id $id --scope machine
}
if (-not $need) { Write-Host "  3.10 and 3.12 already installed for all users" }

Step "Power: no sleep or hibernation on mains power"
& powercfg /change standby-timeout-ac 0
& powercfg /change hibernate-timeout-ac 0

Step "Done"
Write-Host "Next: sign in to Windows as $User and run setup\2-user-setup.ps1 from"
Write-Host "  $NewProject"
Write-Host "(see setup\README.md). Your original folders are unchanged."
