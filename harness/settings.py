"""The runner's settings: runner.json, with runner.local.json on top.

runner.json is in git and shared by every machine the project runs on.
runner.local.json (not in git) holds what differs on one machine, such as
"forevertas_dir" or "claude_accounts" on the Linux server (deploy/README.md).
Its top-level keys replace runner.json's.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load():
    with open(os.path.join(ROOT, "runner.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    local = os.path.join(ROOT, "runner.local.json")
    if os.path.exists(local):
        with open(local, encoding="utf-8") as f:
            cfg.update(json.load(f))
    return cfg


def expand(path):
    """~ and environment variables expanded; on Linux a Windows-style "~\\x" becomes "~/x"."""
    if os.name != "nt":
        path = path.replace("\\", "/")
    return os.path.expandvars(os.path.expanduser(path))
