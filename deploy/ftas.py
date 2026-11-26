"""Command-line client for the ForeverTAS MCP bridge (Windows named pipe or Linux Unix socket).

    python ftas.py list                       # tool names
    python ftas.py <tool> ['<json arguments>'] # call a tool, print JSON result
    python ftas.py <tool> @args.json           # arguments from a file

Talks directly to the running ForeverTAS (window "ForeverTAS-Claude", or
FOREVERTAS_MCP_SOCKET), so it also works from a shell when no MCP client is
configured. On Windows that is \\\\.\\pipe\\<name>; on Linux the Unix socket
$TMPDIR/<name> (default /tmp/<name>).

deploy/setup.sh installs this copy as <forevertas_dir>/ftas.py on the Linux
server; on Windows the same file can replace ForeverTAS_Custom\\ftas.py.
"""
import json
import os
import socket
import sys
import time

NAME = os.environ.get("FOREVERTAS_MCP_SOCKET") or "ForeverTAS-Claude"
WINDOWS = os.name == "nt"
PIPE = ("\\\\.\\pipe\\" + NAME) if WINDOWS else os.path.join(os.environ.get("TMPDIR") or "/tmp", NAME)


class UnixPipe:
    def __init__(self, path):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            self.sock.connect(path)
        except OSError:
            self.sock.close()
            raise

    def write(self, data):
        self.sock.sendall(data)

    def read(self, size):
        return self.sock.recv(size)


def open_pipe(timeout=30.0):
    deadline = time.time() + timeout
    while True:
        try:
            return open(PIPE, "r+b", buffering=0) if WINDOWS else UnixPipe(PIPE)
        except OSError:
            if time.time() > deadline:
                raise SystemExit("ForeverTAS (Claude build) is not running")
            time.sleep(0.5)


def request(pipe, method, params, ident):
    pipe.write((json.dumps({"jsonrpc": "2.0", "id": ident, "method": method,
                            "params": params}) + "\n").encode())
    data = b""
    while not data.endswith(b"\n"):
        chunk = pipe.read(1 << 20)
        if not chunk:
            raise SystemExit("connection closed")
        data += chunk
    return json.loads(data)


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    pipe = open_pipe()
    if argv[1] == "list":
        response = request(pipe, "tools/list", {}, 1)
        for tool in response["result"]["tools"]:
            print(tool["name"])
        return
    arguments = {}
    if len(argv) > 2:
        raw = argv[2]
        if raw.startswith("@"):
            with open(raw[1:], encoding="utf-8-sig") as f:
                raw = f.read()
        arguments = json.loads(raw)
    response = request(pipe, "tools/call", {"name": argv[1], "arguments": arguments}, 1)
    if "error" in response:
        print(json.dumps(response["error"], indent=1))
        sys.exit(2)
    result = response["result"]
    text = result["content"][0]["text"]
    try:
        print(json.dumps(json.loads(text), indent=1))
    except ValueError:
        print(text)
    sys.exit(1 if result.get("isError") else 0)


if __name__ == "__main__":
    main(sys.argv)
