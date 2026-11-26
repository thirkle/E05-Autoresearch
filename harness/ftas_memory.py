"""ForeverTAS memory check: restart the search windows when the machine runs low.

    py -3.10 -I harness/ftas_memory.py            prints free commit memory and the windows' use
    py -3.10 -I harness/ftas_memory.py --restart  restarts the windows now

The runner calls check() before each worker, while no search runs. When the
free commit memory (Windows: what can still be committed, RAM + page file;
Linux: MemAvailable + SwapFree) is below runner.json
"forevertas_restart_below_gb" (default 8), the ForeverTAS windows started with
--enable-mcp are closed and opened again (harness/ftas_client.py). A window
started by hand without --enable-mcp is left alone. Closing the windows also
closes their Remote rooms, so a Kaggle run in them ends; kaggle_gpu.ensure()
runs right after and opens fresh rooms.
Why (human, 2026-11-23): overnight 2026-11-22/23 the two windows ran ~7 hours;
commit reached ~44 of 46.5 GB, searches failed with WinError 1455 ("sandbox
assets could not be prepared") and the last three workers got 1-3.5M attempts
instead of 18-110M.
"""
import ctypes
import os
import signal
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ftas_client as ftas  # noqa: E402
import kaggle_gpu  # noqa: E402
import kill as killtool  # noqa: E402
import settings  # noqa: E402

DEFAULT_GB = 8


def threshold_gb():
    try:
        return float(settings.load().get("forevertas_restart_below_gb", DEFAULT_GB))
    except (TypeError, ValueError):
        return DEFAULT_GB


def free_commit_gb():
    """Memory that can still be committed, in GB (None if unknown)."""
    if os.name == "nt":
        class Status(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
        s = Status()
        s.dwLength = ctypes.sizeof(Status)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)):
            return None
        return s.ullAvailPageFile / 2 ** 30
    try:
        info = {}
        with open("/proc/meminfo") as f:
            for line in f:
                k, v = line.split(":")
                info[k] = int(v.split()[0])
        return (info.get("MemAvailable", 0) + info.get("SwapFree", 0)) / 2 ** 20
    except OSError:
        return None


def windows_started_by_us():
    """{pid: name} of the ForeverTAS processes started with --enable-mcp."""
    out = {}
    for pid, p in killtool.processes().items():
        name = (p.get("Name") or "").lower()
        if name.startswith("forevertas") or name == "apprun":
            if "--enable-mcp" in (p.get("CommandLine") or ""):
                out[pid] = p.get("Name")
    return out


def restart(log=print):
    """Closes the --enable-mcp ForeverTAS windows and opens the run's windows again."""
    pids = windows_started_by_us()
    for pid in pids:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True)
        else:
            try:
                os.kill(pid, signal.SIGTERM)
            except OSError:
                pass
    deadline = time.time() + 30
    while time.time() < deadline and windows_started_by_us():
        time.sleep(1)
    if pids and kaggle_gpu.config().get("kaggle"):
        kaggle_gpu.usage_event("close")   # (their rooms close with them)
    for socket in kaggle_gpu.windows():
        try:
            os.remove(ftas._starting_marker(socket))
        except OSError:
            pass
        ftas.ensure_running(socket)
    log(f"  memory: restarted ForeverTAS ({len(pids)} window(s) closed); "
        f"{free_commit_gb() or 0:.1f} GB commit free now")


def check(log=print):
    """Restarts the windows if free commit memory is below the threshold; returns True if it did."""
    free = free_commit_gb()
    limit = threshold_gb()
    if free is None:
        return False
    if free >= limit:
        log(f"  memory: {free:.1f} GB commit free")
        return False
    log(f"  memory: only {free:.1f} GB commit free (limit {limit:g}); restarting the ForeverTAS windows")
    restart(log)
    return True


if __name__ == "__main__":
    print(f"free commit: {free_commit_gb():.1f} GB (restart below {threshold_gb():g})")
    for pid, name in windows_started_by_us().items():
        print(f"  {name} pid {pid}")
    if "--restart" in sys.argv:
        restart()
