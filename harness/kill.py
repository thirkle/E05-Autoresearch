"""Stops your own background processes safely.

    py -3.10 -I harness/kill.py --list               # show python processes you might stop
    py -3.10 -I harness/kill.py --match hc2.py       # stop processes whose command line contains hc2.py
    py -3.10 -I harness/kill.py 1234 5678            # stop these Windows PIDs

It only stops python.exe/py.exe processes started during your session, and
never the runner, your own Claude session or anything else on the machine.
(Git Bash's `$!` is not a Windows PID; use --list or --match.)
"""
import json
import os
import signal
import subprocess
import sys
import time

PROTECTED_NAMES = {"claude.exe", "forevertas.exe", "forevertas-mcp.exe", "explorer.exe",
                   "claude", "forevertas", "apprun", "systemd", "sshd", "tmux: server", "tmux"}  # (Linux)


def is_python(name):
    name = (name or "").lower()
    return name in ("python.exe", "py.exe", "py") or name.startswith("python")


def processes():
    if os.name != "nt":
        return _linux_processes()
    out = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId,Name,CommandLine,"
         "@{n='Started';e={([DateTimeOffset]$_.CreationDate).ToUnixTimeSeconds()}}"
         " | ConvertTo-Json -Compress"],
        capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    return {p["ProcessId"]: p for p in json.loads(out or "[]")}


def _linux_processes():
    """The same table from /proc: ProcessId, ParentProcessId, Name, CommandLine, Started (epoch s)."""
    with open("/proc/stat") as f:
        boot = next(float(line.split()[1]) for line in f if line.startswith("btime "))
    hz = os.sysconf("SC_CLK_TCK")
    table = {}
    for entry in os.listdir("/proc"):
        if not entry.isdigit():
            continue
        try:
            with open(f"/proc/{entry}/stat") as f:
                stat = f.read()
            with open(f"/proc/{entry}/cmdline", "rb") as f:
                cmd = f.read().replace(b"\0", b" ").decode("utf-8", "replace").strip()
        except OSError:
            continue
        name = stat[stat.index("(") + 1:stat.rindex(")")]
        fields = stat[stat.rindex(")") + 2:].split()
        table[int(entry)] = {"ProcessId": int(entry), "ParentProcessId": int(fields[1]), "Name": name,
                             "CommandLine": cmd, "Started": int(boot + int(fields[19]) / hz)}
    return table


def ancestors(table, pid):
    seen = set()
    while pid in table and pid not in seen:
        seen.add(pid)
        pid = table[pid]["ParentProcessId"]
    return seen


def session_start():
    """When this session began: the runner's start time, else 12 hours ago."""
    try:
        return float(os.environ["AUTORESEARCH_STARTED"])
    except (KeyError, ValueError):
        return time.time() - 12 * 3600


def stoppable(table, pid, keep, since):
    p = table[pid]
    return (pid not in keep
            and is_python(p["Name"])
            and (p.get("Started") or 0) >= since
            and "claude" not in (p["CommandLine"] or "").lower())


def protected(table):
    """PIDs that must not be stopped: this script and its ancestors (the
    agent's shell and Claude session), the runner, ForeverTAS, any Claude
    process, and anything started by a Claude process other than this
    session's own (the desktop app's plugins, other sessions)."""
    mine = ancestors(table, os.getpid())
    keep = set(mine)
    runner = os.environ.get("AUTORESEARCH_RUNNER_PID")
    if runner and runner.isdigit():
        keep |= ancestors(table, int(runner))
    named = {pid for pid, p in table.items() if (p["Name"] or "").lower() in PROTECTED_NAMES}
    keep |= named
    for pid in table:
        if (ancestors(table, pid) - {pid}) & (named - mine):
            keep.add(pid)
    return keep


def main():
    args = sys.argv[1:]
    if not args:
        raise SystemExit(__doc__)
    table = processes()
    keep = protected(table)
    since = session_start()
    if args[0] == "--list":
        for pid, p in sorted(table.items()):
            if stoppable(table, pid, keep, since):
                print(pid, (p["CommandLine"] or "")[:150])
        return
    if args[0] == "--match":
        if len(args) != 2 or len(args[1]) < 3:
            raise SystemExit("--match needs one string of 3+ characters")
        targets = [pid for pid, p in table.items()
                   if args[1] in (p["CommandLine"] or "") and stoppable(table, pid, keep, since)]
        if not targets:
            print(f"no stoppable process matches {args[1]!r}")
    else:
        targets = [int(a) for a in args]
    for pid in targets:
        if pid not in table:
            print(f"{pid}: no such process")
        elif not stoppable(table, pid, keep, since):
            print(f"{pid}: not one of your session's python processes, not stopped")
        else:
            try:
                os.kill(pid, signal.SIGTERM)
                print(f"{pid}: stopped ({(table[pid]['CommandLine'] or table[pid]['Name'])[:100]})")
            except OSError as error:
                print(f"{pid}: {error}")


if __name__ == "__main__":
    main()
