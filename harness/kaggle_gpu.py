"""Starts a Kaggle GPU that searches beside this PC (ForeverTAS@home, a room).

    py -3.10 -I harness/kaggle_gpu.py status     # the room, its machines, the Kaggle run
    py -3.10 -I harness/kaggle_gpu.py start      # open a room if needed and start Kaggle on it
    py -3.10 -I harness/kaggle_gpu.py stop       # close the room (the Kaggle run then ends)

Pair mode (runner.json "kaggle_pair": true): a second ForeverTAS window (pipe
ForeverTAS-Claude-2) with its own room; Kaggle's two T4s join one room each,
so tools/ftas_search.py pair can run two searches at once, one per GPU.

The runner calls ensure() before each worker session and stop() at the end of
a run. The Kaggle run is a script kernel (runner.json "kaggle_kernel") with GPU
and internet on, the game's Packs as a private dataset ("kaggle_packs"); it
runs ForeverTAS --worker on the room's code and ends when the room closes
(once one worker has ended, the others are stopped after "kaggle_grace_seconds":
a worker that misses its room closing otherwise stays on for ~2 h).
Kaggle's own CLI needs Python 3.11+, so it runs from its own venv
("kaggle_cli"), with the token in ~/.kaggle/access_token.
"""
import json
import os
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ftas_client as ftas  # noqa: E402
import settings  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULTS = {
    "kaggle_cli": (os.path.expandvars(r"%LOCALAPPDATA%\Programs\kaggle-venv\Scripts\kaggle.exe")  # (per Windows user)
                   if os.name == "nt" else os.path.expanduser("~/kaggle-venv/bin/kaggle")),  # (Linux: deploy/setup.sh)
    "kaggle_kernel": "deleteclub/forevertas-worker",
    "kaggle_packs": "deleteclub/forevertas-packs",
    "kaggle_version": "0.3.1",   # the ForeverTAS the PC runs; a worker of another version is refused
    "kaggle_join_minutes": 8,    # how long to wait for the GPU to join
    "kaggle_pair": False,        # two windows, one T4 each (tools/ftas_search.py pair)
    "kaggle_weekly_hours": 30,   # Kaggle's free GPU quota per week (a T4 x2 run counts once)
    "kaggle_reset_weekday": 5,   # the quota week starts on this weekday at 00:00 UTC (5 = Saturday)
    "kaggle_grace_seconds": 90,  # once one worker of a run ends, how long the others get before they are stopped
}
WINDOWS = ("ForeverTAS-Claude", "ForeverTAS-Claude-2")

SCRIPT = r'''# ForeverTAS worker on a Kaggle GPU (pushed by the Autoresearch harness)
import pathlib, subprocess, sys, urllib.request
CODES = {codes!r}   # a worker per GPU; GPU i joins room CODES[i % len(CODES)]
VERSION = {version!r}
packs = sorted({{p.parent for p in pathlib.Path("/kaggle/input").rglob("Stadium.pak")}})
assert packs, "the Packs dataset is not attached"
subprocess.run("apt-get -qq install -y zstd libopengl0 libegl1 libxkbcommon0 > /dev/null", shell=True)
urllib.request.urlretrieve(
    f"https://github.com/Skycrafter-dev/ForeverTAS/releases/download/v{{VERSION}}/forevertas_worker.py",
    "/tmp/forevertas_worker.py")
# ForeverTAS drives one GPU per machine (CUDA's default device), so Kaggle's
# T4 x2 runs one worker per GPU. GPUs only: a remote CPU worker sometimes
# ended the whole search ("sandbox state time is not aligned to the tick
# duration", 2026-11-17), and its 2 threads add little.
import os, signal, time
count = subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True).stdout.count("GPU ") or 1
print("GPUs:", count, flush=True)
workers = []
for i in range(count):
    env = dict(os.environ, CUDA_VISIBLE_DEVICES=str(i))
    workers.append(subprocess.Popen(
        [sys.executable, "/tmp/forevertas_worker.py", "--code", CODES[i % len(CODES)], "--packs", str(packs[0]),
         "--name", f"Kaggle-{{i}}", "--version", VERSION, "--dir", f"/tmp/forevertas-worker{{i}}"]
        + ["--lend", "gpu"], env=env, start_new_session=True))
# The harness closes every room at once, so the first worker to end means the
# run is over. Give the others a short grace, then stop them: a worker whose
# room closing never reached it stays connected for ~2 h, and Kaggle counts
# all of it (v49, 2026-11-19: one worker left at 2045 s, the other at 7279 s).
while all(w.poll() is None for w in workers):
    time.sleep(5)
first = next(w for w in workers if w.poll() is not None)   # its exit code is the run's
deadline = time.time() + {grace}
while time.time() < deadline and any(w.poll() is None for w in workers):
    time.sleep(5)
for w in workers:
    if w.poll() is None:
        print("stopping a worker whose room is gone", flush=True)
        os.killpg(w.pid, signal.SIGTERM)
for w in workers:
    try:
        w.wait(timeout=30)
    except subprocess.TimeoutExpired:
        os.killpg(w.pid, signal.SIGKILL)
        w.wait()
sys.exit(first.returncode)
'''


def config():
    cfg = dict(DEFAULTS)
    cfg.update({k: v for k, v in settings.load().items() if k.startswith("kaggle")})
    return cfg


def windows(cfg=None):
    cfg = cfg or config()
    return WINDOWS if cfg.get("kaggle_pair") else WINDOWS[:1]


def room(socket=None):
    return ftas.call("remote", {}, timeout=30, socket=socket)


def gpus(state):
    return [m for m in state.get("machines") or [] if m.get("backend") != "cpu"]


def kaggle(cfg, *args, timeout=600):
    out = subprocess.run([cfg["kaggle_cli"], *args], capture_output=True, text=True,
                         encoding="utf-8", errors="replace", timeout=timeout)
    return out.returncode, (out.stdout + out.stderr).strip()


def kernel_status(cfg):
    code, text = kaggle(cfg, "kernels", "status", cfg["kaggle_kernel"], timeout=60)
    return text.splitlines()[-1] if text else f"exit {code}"


def run_state(cfg):
    """The latest Kaggle run's state: "running", "queued", or None (ended, or no answer)."""
    try:
        status = kernel_status(cfg).lower()
    except Exception:
        return None
    return next((s for s in ("running", "queued") if s in status), None)


def wait_run_ended(cfg, seconds=180):
    """Waits for the latest Kaggle run to end. Returns None once it has (or
    Kaggle gives no answer), else its state when the wait ran out: "running",
    or "queued" at once (a queued run has not started, so there is nothing to
    wait for: when it starts its rooms are gone and its workers exit in about
    30 s, as v54-v56 did on 2026-11-21)."""
    deadline = time.time() + seconds
    while True:
        state = run_state(cfg)
        if state in (None, "queued") or time.time() >= deadline:
            return state
        time.sleep(15)


QUEUED_NOTE = ("the latest Kaggle run is still queued at Kaggle (not started, so no GPU time yet); "
               "when it starts it finds no room and exits in about 30 s")


def push(cfg, codes):
    with tempfile.TemporaryDirectory() as folder:
        with open(os.path.join(folder, "worker.py"), "w", encoding="utf-8") as f:
            f.write(SCRIPT.format(codes=list(codes), version=cfg["kaggle_version"], grace=cfg["kaggle_grace_seconds"]))
        meta = {"id": cfg["kaggle_kernel"], "title": cfg["kaggle_kernel"].split("/")[1],
                "code_file": "worker.py", "language": "python", "kernel_type": "script",
                "is_private": True, "enable_gpu": True, "enable_internet": True,
                "dataset_sources": [cfg["kaggle_packs"]], "competition_sources": [],
                "kernel_sources": [], "machine_shape": "NvidiaTeslaT4"}
        with open(os.path.join(folder, "kernel-metadata.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f)
        return kaggle(cfg, "kernels", "push", "-p", folder)


def open_room(fresh, socket=None):
    old = room(socket).get("code") if fresh else None
    if fresh:
        ftas.call("remote", {"open": False}, timeout=30, socket=socket)
        time.sleep(2)
    state = ftas.call("remote", {"open": True, "wait_ms": 20000}, timeout=60, socket=socket)
    # Just after a reopen the window still shows the old code ("Opening a
    # room..."): wait for the new one, or Kaggle joins a room that is gone.
    def ready(st):
        code = st.get("code")
        return code and code != old and code in str(st.get("status"))
    deadline = time.time() + 45
    while not ready(state) and time.time() < deadline:
        time.sleep(2)
        state = room(socket)
    return state if ready(state) else dict(state, code=None)


def _summary(states):
    return "; ".join(f"room {st.get('code')} has {', '.join(m['name'] for m in gpus(st)) or 'no GPU'}"
                     for st in states)


def ensure(log=print, force=False):
    """Makes sure every window's room has a GPU (one window, or two in pair
    mode); returns a one-line summary. Call it only while no search runs: a
    refresh closes every room."""
    cfg = config()
    socks = windows(cfg)
    try:
        states = [room(w) for w in socks]
    except Exception as e:
        return f"kaggle: ForeverTAS unavailable ({str(e)[:60]})"
    if not force and all(st.get("open") and gpus(st) for st in states):
        return "kaggle: " + _summary(states)
    # A run that Kaggle still has queued will join the rooms it was pushed
    # for when it starts. Opening fresh rooms and pushing again strands it in
    # rooms that are gone, and it keeps one of Kaggle's two GPU slots, so the
    # next push is refused ("Maximum batch GPU session count of 2", the CPU-
    # only afternoon of 2026-11-21). So keep its rooms open and wait.
    codes_now = [st.get("code") for st in states]
    if not force and all(st.get("open") for st in states) and codes_now == last_push().get("codes")             and run_state(cfg) == "queued":
        return (f"kaggle: the Kaggle run pushed for room(s) {', '.join(codes_now)} is still queued at Kaggle; "
                "keeping the rooms open for it (searches use the CPU until its GPUs join)")
    used = gpu_hours(week_start(cfg))
    if used >= cfg["kaggle_weekly_hours"] - 0.25:
        return (f"kaggle: about {used:.1f} of the week's {cfg['kaggle_weekly_hours']} GPU hours used "
                f"(state/kaggle-usage.jsonl); not starting a run (searches use the CPU)")
    # Fresh rooms: a worker cannot rejoin a room it left, and an old room can
    # go quiet (seen 2026-11-16: a worker 'connected' but never listed).
    # Closing them all also ends the previous Kaggle run.
    usage_event("close")
    states = [open_room(True, w) for w in socks]
    codes = [st.get("code") for st in states]
    if not all(codes):
        return f"kaggle: no room ({'; '.join(str(st.get('status')) for st in states)})"
    # Closing the rooms ends the previous Kaggle run, but it takes a minute or
    # two to finish, and Kaggle allows only two GPU runs at once: a push
    # while older runs are still ending is refused ("Maximum batch GPU
    # session count of 2 reached", 9 times in W1118-173909, leaving the rooms
    # without GPUs). So wait for the last run to end, and retry a refused push.
    state = wait_run_ended(cfg)
    if state == "running":
        log("  kaggle: WARNING: the previous Kaggle run is still running 3 min after its rooms closed; "
            "it uses GPU quota until it ends (check the kernel's versions on kaggle.com)")
    elif state == "queued":
        log(f"  kaggle: note: {QUEUED_NOTE}")
    for attempt in range(6):
        rc, text = push(cfg, codes)
        if "session count" not in text.lower() or attempt == 5:
            break
        log("  kaggle: Kaggle is still ending an earlier GPU run (2-run limit); retrying in 60 s")
        time.sleep(60)
    log(f"  kaggle: pushed a worker for room(s) {', '.join(codes)}: {text.splitlines()[-1] if text else rc}")
    if rc != 0 or "session count" in text.lower():
        return f"kaggle: push failed ({text[-150:]})"
    usage_event("push")
    with open(LAST_PUSH, "w", encoding="utf-8") as f:
        json.dump({"time": time.time(), "codes": codes}, f)
    deadline = time.time() + cfg["kaggle_join_minutes"] * 60
    while time.time() < deadline:
        time.sleep(15)
        states = [room(w) for w in socks]
        if all(gpus(st) for st in states):
            return "kaggle: " + _summary(states)
    return f"kaggle: not every room got a GPU within {cfg['kaggle_join_minutes']} min: "            f"{_summary(states)} ({kernel_status(cfg)})"


USAGE_LOG = os.path.join(ROOT, "state", "kaggle-usage.jsonl")
LAST_PUSH = os.path.join(ROOT, "state", "kaggle-last-push.json")


def last_push():
    """{"time", "codes"} of the last successful push (the rooms that run will join)."""
    try:
        with open(LAST_PUSH, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def usage_event(kind):
    """Logs a Kaggle run starting ("push") or the rooms closing ("close",
    which ends the run), for gpu_hours(). A run is counted from its push
    (queued time included) to the next close plus the time it takes to end,
    or to now if still open."""
    os.makedirs(os.path.dirname(USAGE_LOG), exist_ok=True)
    with open(USAGE_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps({"t": time.time(), "event": kind}) + "\n")


def gpu_hours(since=0.0, until=None):
    """Estimated Kaggle GPU hours used between two epochs, from the usage log."""
    until = until or time.time()
    events = []
    if os.path.exists(USAGE_LOG):
        with open(USAGE_LOG, encoding="utf-8") as f:
            for line in f:
                try:
                    e = json.loads(line)
                    events.append((float(e["t"]), e["event"]))
                except (ValueError, KeyError):
                    pass
    # A run goes on for a while after its rooms close (the grace for its other
    # worker, then Kaggle saving the notebook): count that too.
    ending = config()["kaggle_grace_seconds"] + 90
    total, start = 0.0, None
    for t, kind in sorted(events) + [(until, "close")]:
        if start is not None and kind in ("close", "push"):
            total += max(0.0, min(t + ending, until) - max(start, since))
            start = None
        if kind == "push" and t < until:
            start = t
    return total / 3600


def week_start(cfg=None):
    """Epoch of the start of Kaggle's current quota week (UTC)."""
    import datetime as dt
    cfg = cfg or config()
    now = dt.datetime.now(dt.timezone.utc)
    day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    day -= dt.timedelta(days=(now.weekday() - cfg["kaggle_reset_weekday"]) % 7)
    return day.timestamp()


REVIVE_STATE = os.path.join(ROOT, "state", "kaggle-revive.json")
# Set by a stuck stop: the room's workers are suspect even if still listed
# (W1118-145342: after 8 stuck stops the GPUs stayed in the room but searches
# ran at CPU speed, ~1k attempts/s, and revive saw nothing wrong).
REFRESH_FLAG = os.path.join(ROOT, "state", "kaggle-refresh-needed")


def revive(log=print):
    """Before a search (no search running): if Kaggle is on and a room has
    lost its GPU, start Kaggle again now rather than at the next session.
    Overnight 2026-11-17/18 the workers dropped off the relay five times mid-
    session (Kaggle's log: "ForeverTAS worker: disconnected"); a worker cannot
    rejoin, so ~80 GPU-minutes were lost waiting for the next session. After
    a failed try (no GPU joined, e.g. Kaggle's weekly quota is used up) it
    waits 30 minutes before trying again, so searches are not held up."""
    cfg = config()
    if not cfg.get("kaggle"):
        return None
    forced = os.path.exists(REFRESH_FLAG)
    try:
        if not forced and all(gpus(room(w)) for w in windows(cfg)):
            return None
    except Exception as e:
        log(f"note: could not check the cloud GPUs ({str(e)[:60]})")
        return None
    try:
        with open(REVIVE_STATE, encoding="utf-8") as f:
            last = json.load(f)
    except (OSError, ValueError):
        last = {}
    if not forced and not last.get("ok", True) and time.time() - last.get("time", 0) < 30 * 60:
        return None
    log("note: a stop hung on the cloud GPUs; starting them again in fresh rooms (1-3 min)" if forced
        else "note: the cloud GPUs left the room; starting them again (1-2 min)")
    try:
        os.remove(REFRESH_FLAG)
    except OSError:
        pass
    summary = ensure(log=log, force=forced)
    ok = "no GPU" not in summary and "not every" not in summary and "failed" not in summary \
        and "unavailable" not in summary and "no room" not in summary
    os.makedirs(os.path.dirname(REVIVE_STATE), exist_ok=True)
    with open(REVIVE_STATE, "w", encoding="utf-8") as f:
        json.dump({"time": time.time(), "ok": ok, "summary": summary}, f)
    log("note: " + summary)
    return summary


def stop_search(abort=False, log=print, call=None, socket=None):
    """Stops the running search. A stop can hang waiting on the room's
    machines (2026-11-17: a stop asked at 14:57 finished only when the Kaggle
    workers left at 16:57, blocking every search in between). If it has not
    stopped after 45 s, the room is closed, which ends the search, and the
    GPUs are started again in a fresh room. Returns stop_search's reply."""
    call = call or (lambda tool, args: ftas.call(tool, args, timeout=120, socket=socket))
    args = {"wait_seconds": 45}
    if abort:
        args["abort"] = True
    r = call("stop_search", args)
    search = r.get("search", {}) if isinstance(r, dict) else {}
    if not search.get("running") and not search.get("stopping"):
        return r
    log("note: the search did not stop within 45 s (waiting on the room's machines); "
        "closing the room to end it, then starting the cloud GPUs again")
    call("remote", {"open": False})
    r = call("stop_search", {"wait_seconds": 60, "abort": True})
    os.makedirs(os.path.dirname(REFRESH_FLAG), exist_ok=True)
    with open(REFRESH_FLAG, "w") as f:
        f.write(str(time.time()))
    # (In a pair the other window may still be searching: the GPUs come back
    # when the next pair starts, see tools/ftas_search.py pair.)
    if config().get("kaggle") and not os.environ.get("AUTORESEARCH_PAIR"):  # runner.json "kaggle": true
        os.remove(REFRESH_FLAG)
        log("  " + ensure(log=log, force=True))
    return r


def running_windows():
    """The windows whose pipe answers now (without starting any)."""
    up = []
    for w in WINDOWS:
        try:
            ftas._open_pipe(1.0, ftas.endpoint(w)).close()
            up.append(w)
        except OSError:
            pass
    return up


def stop():
    usage_event("close")
    try:
        for w in running_windows():
            ftas.call("remote", {"open": False}, timeout=30, socket=w)
    except Exception as e:
        return f"kaggle: could not close the room ({str(e)[:60]})"
    cfg = config()
    state = wait_run_ended(cfg, cfg["kaggle_grace_seconds"] + 150)
    if state == "running":
        return ("kaggle: room(s) closed, but WARNING: the Kaggle run is still running and uses GPU quota "
                "until it ends (check the kernel's versions on kaggle.com)")
    if state == "queued":
        return f"kaggle: room(s) closed; {QUEUED_NOTE}"
    return "kaggle: room(s) closed and the Kaggle run has ended"


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "status"
    if what == "start":
        print(ensure())
    elif what == "stop":
        print(stop())
    else:
        for w in windows():
            print(w, json.dumps(room(w), indent=1))
        print("kernel:", kernel_status(config()))
