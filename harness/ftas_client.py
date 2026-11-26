"""Minimal client for the ForeverTAS MCP bridge, used by the harness.

Starts ForeverTAS if it is not running. The harness talks to the same
application the agents use, but only between agent sessions.

The bridge is a Qt local socket: a named pipe on Windows (\\\\.\\pipe\\<name>),
a Unix socket on Linux ($TMPDIR or /tmp, /<name>). On Linux ForeverTAS runs
headless (QT_QPA_PLATFORM=offscreen).
"""
import json
import os
import socket as _socket
import subprocess
import time

import settings

WINDOWS = os.name == "nt"
# FOREVERTAS_MCP_SOCKET picks another window (the second one of a pair is
# "ForeverTAS-Claude-2"); ForeverTAS reads the same variable for its socket.
SOCKET = os.environ.get("FOREVERTAS_MCP_SOCKET") or "ForeverTAS-Claude"
ROOT = settings.ROOT


def endpoint(name: str) -> str:
    """Where a ForeverTAS window named `name` listens."""
    if WINDOWS:
        return "\\\\.\\pipe\\" + name
    return os.path.join(os.environ.get("TMPDIR") or "/tmp", name)


PIPE = endpoint(SOCKET)


def forevertas_dir() -> str:
    """The ForeverTAS install: runner.json "forevertas_dir" (or
    runner.local.json's), with environment variables and ~ expanded."""
    return settings.expand(settings.load()["forevertas_dir"])


def app_path() -> str:
    """The ForeverTAS executable: runner.json "forevertas_app" if set, else
    app\\ForeverTAS.exe on Windows; on Linux the unpacked AppImage
    (app/AppRun) or ForeverTAS.AppImage in forevertas_dir."""
    configured = settings.load().get("forevertas_app")
    if configured:
        return settings.expand(configured)
    folder = forevertas_dir()
    if WINDOWS:
        return os.path.join(folder, "app", "ForeverTAS.exe")
    for candidate in (os.path.join(folder, "app", "AppRun"), os.path.join(folder, "ForeverTAS.AppImage")):
        if os.path.exists(candidate):
            return candidate
    return os.path.join(folder, "app", "AppRun")


APP = app_path()
FTAS_PY = os.path.join(forevertas_dir(), "ftas.py")   # the shell client agents use
SESSIONS = os.path.join(ROOT, "state", "forevertas-sessions")


class ToolError(RuntimeError):
    pass


class _UnixConnection:
    """A Unix-socket connection with the file-like calls the harness uses."""

    def __init__(self, path):
        self.sock = _socket.socket(_socket.AF_UNIX, _socket.SOCK_STREAM)
        try:
            self.sock.connect(path)
        except OSError:
            self.sock.close()
            raise

    def write(self, data):
        self.sock.sendall(data)
        return len(data)

    def read(self, size):
        return self.sock.recv(size)

    def close(self):
        self.sock.close()


def _connect(path):
    if WINDOWS:
        return open(path, "r+b", buffering=0)
    return _UnixConnection(path)


def _open_pipe(timeout: float, pipe: str = None):
    """A connection to ForeverTAS at `pipe` (an endpoint(); default this
    process's window), retried until `timeout`."""
    deadline = time.time() + timeout
    while True:
        try:
            return _connect(pipe or PIPE)
        except OSError:
            if time.time() > deadline:
                raise
            time.sleep(0.5)


def _app_process_running() -> bool:
    if WINDOWS:
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq ForeverTAS.exe", "/NH"],
                             capture_output=True, text=True).stdout
        return "ForeverTAS.exe" in out
    # (a window started without FOREVERTAS_MCP_SOCKET is the default one)
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                args = f.read().split(b"\0")
            with open(f"/proc/{pid}/environ", "rb") as f:
                env = f.read()
        except OSError:
            continue
        if b"--enable-mcp" in args and b"FOREVERTAS_MCP_SOCKET=ForeverTAS-Claude-" not in env:
            return True
    return False


def _starting_marker(socket: str) -> str:
    return os.path.join(SESSIONS, f"starting-{socket}.txt")


def ensure_running(socket: str = None):
    socket = socket or SOCKET
    pipe = endpoint(socket)
    try:
        _open_pipe(1.0, pipe).close()
        return
    except OSError:
        pass
    os.makedirs(SESSIONS, exist_ok=True)
    marker = _starting_marker(socket)
    # A window that is still starting (0.3.0 takes several seconds) gets time
    # to open its socket; starting a second one would give two servers on it.
    # The default window is recognised by its process (it may have been
    # started by hand); a pair's second window by the time we started it.
    started = os.path.getmtime(marker) if os.path.exists(marker) else 0
    if (socket == "ForeverTAS-Claude" and _app_process_running() and not os.path.exists(marker)) \
            or time.time() - started < 90:
        _open_pipe(60.0, pipe).close()
        return
    sessions = SESSIONS if socket == "ForeverTAS-Claude" else os.path.join(SESSIONS, socket)
    os.makedirs(sessions, exist_ok=True)
    env = dict(os.environ, FOREVERTAS_AUTORESTARTS_ROOT=sessions, FOREVERTAS_MCP_SOCKET=socket)
    with open(marker, "w") as f:
        f.write(str(time.time()))
    # --enable-mcp: MCP on for this session even if it is off in Preferences
    # (ForeverTAS 0.3.0 and later).
    if WINDOWS:
        subprocess.Popen([APP, "--enable-mcp"], env=env, close_fds=True)
    else:
        # Headless, in its own session so stopping a Claude session or the
        # runner does not take it down; its output goes to a log.
        env.setdefault("QT_QPA_PLATFORM", "offscreen")
        log = open(os.path.join(sessions, f"forevertas-{socket}.log"), "ab")
        subprocess.Popen([APP, "--enable-mcp"], env=env, close_fds=True, start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
    _open_pipe(60.0, pipe).close()


def call(tool: str, arguments: dict | None = None, timeout: float = 120.0, socket: str = None):
    socket = socket or SOCKET
    ensure_running(socket)
    pipe = _open_pipe(timeout, endpoint(socket))
    try:
        request = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                   "params": {"name": tool, "arguments": arguments or {}}}
        pipe.write((json.dumps(request) + "\n").encode())
        data = b""
        while not data.endswith(b"\n"):
            chunk = pipe.read(1 << 20)
            if not chunk:
                raise ToolError("connection closed")
            data += chunk
    finally:
        pipe.close()
    response = json.loads(data)
    if "error" in response:
        raise ToolError(json.dumps(response["error"]))
    result = response["result"]
    text = result["content"][0]["text"]
    try:
        payload = json.loads(text)
    except ValueError:
        payload = text
    if result.get("isError"):
        raise ToolError(text)
    return payload
