"""Rewrites folder paths written into the project's text files after a move.

    py -3.10 -I harness/relocate.py OLD=NEW [OLD=NEW ...] [--dry-run]

Example (the move to a separate Windows user, setup/README.md):
    py -3.10 -I harness/relocate.py "~\\Downloads\\TMN_TAS=C:\\TAS\\TMN_TAS"
        "~\\AppData\\Local\\Programs\\ForeverTAS_Custom=C:\\TAS\\ForeverTAS_Custom"
        "~\\Downloads\\E05 export=C:\\TAS\\E05 export"

The harness itself finds its folders from where it lives and from runner.json
"forevertas_dir", but briefs, wiki pages, saved search configurations and the
agents' own scripts have full paths written in. Every spelling is replaced,
whatever its case: C:\\a\\b, C:/a/b, C:\\\\a\\\\b (JSON / Python strings),
//c/a/b (permission rules) and /c/a/b (Git Bash). Folders searched:
everything in the project except .git and state/ (session logs and ForeverTAS
session files are history). runner.json "forevertas_dir" is updated when it
names one of the OLD folders. Binary files are left alone.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXT = (".py", ".json", ".md", ".txt", ".sh", ".ps1", ".tsv", ".csv", ".err", ".log", ".cfg", ".yml", ".yaml")
SKIP_TOP = {".git", "state"}


def spellings(old, new):
    """(old, new) pairs for each way a Windows path is written."""
    o, n = old.rstrip("\\/").replace("/", "\\"), new.rstrip("\\/").replace("/", "\\")

    def unix(p, lead):
        return lead + p[0].lower() + p[2:].replace("\\", "/")

    return [
        (o.replace("\\", "\\\\"), n.replace("\\", "\\\\")),   # escaped in JSON / Python strings
        (o, n),                                               # C:\a\b
        (o.replace("\\", "/"), n.replace("\\", "/")),         # C:/a/b
        (unix(o, "//"), unix(n, "//")),                       # //c/a/b (permission rules)
        (unix(o, "/"), unix(n, "/")),                         # /c/a/b (Git Bash)
    ]


def replace_all(text, pairs):
    for a, b in pairs:
        low, la = text.lower(), a.lower()
        out, start = [], 0
        while True:
            i = low.find(la, start)
            if i < 0:
                break
            out.append(text[start:i])
            out.append(b)
            start = i + len(a)
        out.append(text[start:])
        text = "".join(out)
    return text


def main():
    dry = "--dry-run" in sys.argv
    moves = [a.split("=", 1) for a in sys.argv[1:] if a != "--dry-run"]
    if not moves or any(len(m) != 2 for m in moves):
        raise SystemExit(__doc__)
    pairs = [p for old, new in moves for p in spellings(old, new)]
    pairs.sort(key=lambda p: -len(p[0]))   # longer (more specific) spellings first
    changed = 0
    for folder, dirs, files in os.walk(ROOT):
        top = os.path.relpath(folder, ROOT) == "."
        dirs[:] = [d for d in dirs if d != "__pycache__" and not (top and d in SKIP_TOP)]
        for name in files:
            if not name.lower().endswith(TEXT):
                continue
            path = os.path.join(folder, name)
            with open(path, "rb") as f:
                raw = f.read()
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                continue
            new = replace_all(text, pairs)
            if new != text:
                changed += 1
                if not dry:
                    with open(path, "wb") as f:
                        f.write(new.encode("utf-8"))
    cfg_path = os.path.join(ROOT, "runner.json")
    with open(cfg_path, "rb") as f:
        raw = f.read().decode("utf-8")
    current = os.path.normcase(os.path.normpath(json.loads(raw)["forevertas_dir"]))
    for old, new in moves:
        if current == os.path.normcase(os.path.normpath(old)):
            raw = raw.replace(json.dumps(json.loads(raw)["forevertas_dir"]), json.dumps(new.rstrip("\\/")))
            changed += 1
            if not dry:
                with open(cfg_path, "wb") as f:
                    f.write(raw.encode("utf-8"))
    print(f"{'would change' if dry else 'changed'} {changed} files")


if __name__ == "__main__":
    main()
