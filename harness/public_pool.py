"""Searches with a ForeverTAS group: a private one, or the public pool (docs/REMOTE.md).

runner.json "search_group": the group's id ("E24Y4BEW", the private group
"Autoresearch" this ForeverTAS created and owns, 2026-11-18; its invite is in
the window's settings, not in git) or "public" for the public pool. With a
private group, searching with the public pool is turned off, so jobs go only
to the group's machines.

    py -3.10 -I harness/public_pool.py status   # the pool as this window sees it
    py -3.10 -I harness/public_pool.py start    # join, search with it (never lend)
    py -3.10 -I harness/public_pool.py stop     # stop searching with it

With "search_group" set, the runner calls ensure() before each worker
session and stop() at the end of a run (2026-11-18: Skycrafter lends a GPU).
Joining a group does not lend this computer, and ensure() keeps lending off. Every search started in the window then uses the
pool's machines as one more device; a machine serves one search at a time,
and comes and goes as its owner lends it. Unlike a room, results are not
reproducible run to run, and a custom target is ranked per machine.
The search's job (replay, inputs, settings) goes to whichever machines in
the pool run it.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ftas_client as ftas  # noqa: E402
import kaggle_gpu  # noqa: E402  (the windows: one, or two in pair mode)

def config():
    import settings
    return settings.load()


def group_id():
    cfg = config()
    return cfg.get("search_group") or ("public" if cfg.get("public_pool") else None)


def group(state, gid=None):
    gid = gid or group_id()
    return next((g for g in state.get("groups") or [] if g.get("id") == gid), None)


def machines(g):
    """How many machines the pool has now (the group's status), or None."""
    if not g:
        return None
    m = g.get("machines")
    return len(m) if isinstance(m, list) else m


def describe(g):
    if not g:
        return "not joined"
    bits = [f"searching with it: {'yes' if g.get('search') else 'no'}",
            f"lending: {'yes' if g.get('lend') else 'no'}",
            f"connected: {'yes' if g.get('connected') else 'no'}"]
    if machines(g) is not None:
        bits.append(f"machines: {machines(g)}")
    if g.get("searches") is not None:
        bits.append(f"searches: {g.get('searches')}")
    return ", ".join(bits)


def ensure(log=print):
    """Joins the pool in every window and searches with it, lending off.
    Returns a one-line summary."""
    out, gid = [], group_id()
    for w in kaggle_gpu.windows():
        try:
            ftas.ensure_running(w)
            st = ftas.call("remote", {}, timeout=30, socket=w)
            g = group(st, gid)
            if not g:
                if gid != "public":
                    out.append(f"{w}: not a member of group {gid} (join it in the window's Remote tab "
                               f"with its invite)")
                    continue
                st = ftas.call("remote", {"join": gid, "wait_ms": 20000}, timeout=60, socket=w)
                g = group(st, gid)
            choices = {"search_with": {gid: True}, "lend": {gid: False}}
            pub = group(st, "public")
            if gid != "public" and pub and (pub.get("search") or pub.get("lend")):
                choices["search_with"]["public"] = False
                choices["lend"]["public"] = False
            if g and (not g.get("search") or g.get("lend") or len(choices["search_with"]) > 1):
                st = ftas.call("remote", choices, timeout=30, socket=w)
                g = group(st, gid)
            msg = f" ({st.get('group_message')})" if st.get("group_message") and not (g and g.get("search")) else ""
            out.append(f"{w}: {describe(g)}{msg}")
        except Exception as e:  # never stop a run over the pool
            out.append(f"{w}: unavailable ({str(e)[:80]})")
    return f"group {gid}: " + "; ".join(out)


def stop():
    out = []
    for w in kaggle_gpu.running_windows():
        try:
            st = ftas.call("remote", {"search_with": {group_id(): False}}, timeout=30, socket=w)
            out.append(f"{w}: {describe(group(st))}")
        except Exception as e:
            out.append(f"{w}: {str(e)[:60]}")
    return f"group {group_id()}: " + ("; ".join(out) or "no window open")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "status"
    if what == "start":
        print(ensure())
    elif what == "stop":
        print(stop())
    else:
        for w in kaggle_gpu.windows():
            try:
                st = ftas.call("remote", {}, timeout=30, socket=w)
                print(w, describe(group(st)))
                print(json.dumps(group(st), indent=1))
            except Exception as e:
                print(w, "unavailable:", e)
