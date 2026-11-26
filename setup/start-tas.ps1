# Runs at every sign-in of the runner user (registered by 2-user-setup.ps1 as
# the scheduled task "TAS autoresearch"). It keeps a Claude Code Remote Control
# session open in the project, so you can talk to it from the Claude app on
# your phone ("start a run", "how did the run go", "move the focus") and it
# runs the runner for you. If the session ends (an update, a lost connection),
# it is started again after 30 s.
#
# The runner itself is started from that session (or by hand):
#   py -3.10 -I runner.py --hours 8 [--account alt|main]
param([string]$Name = "TAS runner")
$Project = Split-Path -Parent $PSScriptRoot
$claude = Join-Path $env:USERPROFILE ".local\bin\claude.exe"
Set-Location $Project
$log = Join-Path $Project "state\remote-control.log"
while ($true) {
    Add-Content $log ("{0:yyyy-MM-dd HH:mm:ss} starting Remote Control session '{1}'" -f (Get-Date), $Name)
    # Rejoin the session last recorded for this folder; --continue exits with an
    # error when there is none, and then a new session starts.
    & $claude remote-control --name $Name --continue
    if ($LASTEXITCODE -ne 0) { & $claude remote-control --name $Name }
    Add-Content $log ("{0:yyyy-MM-dd HH:mm:ss} session ended (exit {1}); restarting in 30 s" -f (Get-Date), $LASTEXITCODE)
    Start-Sleep 30
}
