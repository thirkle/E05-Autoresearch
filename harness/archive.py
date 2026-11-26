"""Attempts, leaderboard and lead archive.

    py -3.10 -I harness/archive.py submit <slug> <script.txt> [--parent LEAD] [--note "..."]
    py -3.10 -I harness/archive.py leads <slug> [--all]        ranked leads
    py -3.10 -I harness/archive.py show <lead-id>               score, notes, judge view
    py -3.10 -I harness/archive.py board                        leaderboard
    py -3.10 -I harness/archive.py judge <lead-id> <est_final_delta_ms> <verdict> "<reason>"
                                                                (judge sessions only)
    py -3.10 -I harness/archive.py rescore <slug>               after sections.json changes
    py -3.10 -I harness/archive.py focus                        each track's focus boundary
    py -3.10 -I harness/archive.py frontier <slug> [<boundary>] [--all]
                                                                leads ranked at the focus boundary
    py -3.10 -I harness/archive.py setfocus <slug> <boundary|finish> <anchor-lead|none> "<reason>"
                                                                (judge sessions only)
    py -3.10 -I harness/archive.py converged <slug> <boundary> on|off "<reason>"
                                                                (judge sessions only)

setfocus takes up to three anchors separated by commas (the first is the main one).
For lap tracks (tracks/<slug>/lap.json) the frontier ranks leads at a checkpoint
by the best time any lead with the same arrival there reaches the next one.

Every submission is simulated and scored by harness/score.py; nothing an
agent claims is stored as a score. A submission becomes a lead when it
crosses at least one section boundary or finishes.

Lead value (lower is better), in ms relative to the reference finish:
  1. finished runs: their finish delta;
  2. otherwise the judge's estimate of the final delta this lead leads to;
  3. a lead's value is replaced by its best descendant's value when that is
     better (a continuation proves what the lead was worth).
Unjudged, unfinished leads have no value yet and are listed last.
"""
import csv
import datetime as dt
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import score as scoring  # noqa: E402
import digital_gas  # noqa: E402

ROOT = scoring.ROOT
STATE = os.path.join(ROOT, "state")
LEADS = os.path.join(STATE, "leads")
JUDGE = os.path.join(STATE, "judge")
ATTEMPTS = os.path.join(ROOT, "attempts.tsv")
BOARD = os.path.join(ROOT, "leaderboard.tsv")
FOCUS = os.path.join(ROOT, "focus.json")
ATTEMPT_FIELDS = ["utc", "session", "role", "track", "lead_id", "parent", "finished",
                  "race_time_ms", "precise_ms", "delta_ms", "furthest_boundary",
                  "sections_version", "note"]
BOARD_FIELDS = ["track", "reference_ms", "best_ms", "precise_ms", "delta_ms",
                "lead_id", "session", "utc"]


def session():
    return os.environ.get("AUTORESEARCH_SESSION", "manual")


def role():
    return os.environ.get("AUTORESEARCH_ROLE", "manual")


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def append_tsv(path, fields, row):
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, delimiter="\t")
        if new:
            w.writeheader()
        w.writerow({k: row.get(k, "") for k in fields})


def read_tsv(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def lead_dir(lead_id):
    slug = lead_id.split(":", 1)[0]
    return os.path.join(LEADS, slug, lead_id.split(":", 1)[1])


def load_lead(lead_id):
    d = lead_dir(lead_id)
    if not os.path.isdir(d):
        raise SystemExit(f"unknown lead '{lead_id}'")
    with open(os.path.join(d, "lead.json"), encoding="utf-8") as f:
        return json.load(f)


def all_leads(slug):
    base = os.path.join(LEADS, slug)
    if not os.path.isdir(base):
        return []
    out = []
    for name in sorted(os.listdir(base)):
        path = os.path.join(base, name, "lead.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                out.append(json.load(f))
    return out


def disqualified(lead):
    """Why a stored lead is disqualified, or None. Leads scored before a rule
    existed are checked against it from their script and stored score."""
    s = lead["score"]
    if "disqualified" in s:
        return s["disqualified"]
    if s.get("kind") != "lap":
        return None
    cfg = scoring.laptrack.load(lead["track"])
    with open(os.path.join(lead_dir(lead["lead_id"]), "script.txt"), encoding="utf-8") as f:
        return scoring.laptrack.disqualification(cfg, f.read(), s)


def eligible_leads(slug):
    """all_leads() without the disqualified ones; also returns how many were left out."""
    leads = all_leads(slug)
    ok = [l for l in leads if not disqualified(l)]
    return ok, len(leads) - len(ok)


def judge_view(slug):
    path = os.path.join(JUDGE, f"{slug}.json")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def update_board(slug, lead_id, result):
    rows = read_tsv(BOARD)
    current = next((r for r in rows if r["track"] == slug), None)
    key = (result["race_time_ms"], result["precise_time_ms"])
    if current and (int(current["best_ms"]), float(current["precise_ms"])) <= key:
        return False
    rows = [r for r in rows if r["track"] != slug]
    rows.append({"track": slug, "reference_ms": result["reference_time_ms"],
                 "best_ms": result["race_time_ms"],
                 "precise_ms": f"{result['precise_time_ms']:.3f}",
                 "delta_ms": result["delta_vs_reference_ms"], "lead_id": lead_id,
                 "session": session(), "utc": now()})
    with open(BOARD, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=BOARD_FIELDS, delimiter="\t")
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: r["track"]))
    return True


def submit(slug, script_path, parent=None, note=""):
    with open(script_path, encoding="utf-8-sig") as f:
        script = f.read()
    # Leads use keys only: analog `gas` lines (some GPU search results have
    # them) are dropped by some in-game tools, so they become up/down presses
    # with the same gas/brake at every tick (harness/digital_gas.py).
    script, n_gas = digital_gas.keys_only(script)
    if n_gas:
        print(f"note: {n_gas} analog gas line(s) rewritten as up/down presses (same inputs)")
    accelerate_changed = None
    result = scoring.score(slug, script)
    if parent:
        load_lead(parent)  # must exist
        # Accelerate may be added but not taken away (human, 2026-11-18): a lead
        # that coasts where its parent accelerates, after the frozen prefix, is
        # flagged. Searches change only steering and brake (tools/ftas_search.py);
        # holding accelerate longer is a hand edit.
        with open(os.path.join(lead_dir(parent), "script.txt"), encoding="utf-8") as f:
            parent_script = f.read()
        import lap  # noqa: E402
        freeze = lap.load(slug).get("freeze_ms", 0) if lap.is_lap(slug) else 0
        # (allowed accelerate blips are not a removal: lap.json "accelerate_blips")
        allowed = ()
        if lap.is_lap(slug) and result.get("accelerate_blips"):
            parsed = digital_gas.parse(None, script)
            applied = digital_gas.controls(parsed, max(t for t, _, _ in parsed) + 1)
            allowed = lap.allowed_blip_ticks(applied, result["accelerate_blips"])
        accelerate_changed = digital_gas.accelerate_removed(parent_script, script, freeze, allowed)
        if accelerate_changed is not None:
            print(f"WARNING: no accelerate at {accelerate_changed:.2f} s where the parent accelerates. "
                  f"Accelerate may be added, not removed; this lead is flagged (accelerate_changed).")
    off_focus = None
    if parent:
        try:
            off_focus = past_focus(slug, script, parent)
        except Exception as e:  # (a flag must never stop a submit)
            print(f"note: past-focus check failed ({str(e)[:80]})")
        if off_focus:
            print(f"WARNING: every change against the parent is at or after "
                  f"{off_focus['changes_from_ms'] / 1000:.2f} s, after the parent reached the focus "
                  f"`{off_focus['focus']}` at {off_focus['parent_ms'] / 1000:.2f}. This lead works past the "
                  f"focus (judge.md step 6: only a rough drivability check there); it is flagged past_focus.")
    digest = hashlib.sha1(script.encode()).hexdigest()[:10]
    lead_id = f"{slug}:{dt.datetime.now(dt.timezone.utc).strftime('%m%d%H%M%S')}-{digest}"
    waypoints = [w["id"] for w in result.get("waypoints", []) if w.get("run")]
    is_lead = result["finished"] or result["furthest_boundary"] is not None or bool(waypoints)
    if result.get("disqualified"):
        is_lead = False   # recorded as an attempt only (tracks/<slug>/lap.json "hold_accelerate_after")
        note = f"DISQUALIFIED ({result['disqualified']}) {note}".strip()
    if is_lead:
        d = lead_dir(lead_id)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "script.txt"), "w", encoding="utf-8") as f:
            f.write(script)
        with open(os.path.join(d, "lead.json"), "w", encoding="utf-8") as f:
            json.dump({"lead_id": lead_id, "track": slug, "session": session(),
                       "role": role(), "utc": now(), "parent": parent, "note": note,
                       "accelerate_changed": accelerate_changed, "past_focus": off_focus,
                       "score": result}, f, indent=1)
    append_tsv(ATTEMPTS, ATTEMPT_FIELDS, {
        "utc": now(), "session": session(), "role": role(), "track": slug,
        "lead_id": lead_id if is_lead else "", "parent": parent or "",
        "finished": result["finished"], "race_time_ms": result["race_time_ms"] or "",
        "precise_ms": result["precise_time_ms"] or "",
        "delta_ms": result.get("delta_vs_reference_ms", ""),
        "furthest_boundary": result["furthest_boundary"] or (
            "waypoint " + waypoints[-1] if waypoints else ""),
        "sections_version": result["sections_version"], "note": note})
    record = result["finished"] and not result.get("disqualified") and update_board(slug, lead_id, result)
    print(scoring.summary(result))
    print(f"lead: {lead_id}" if is_lead else
          "not stored as a lead (disqualified)" if result.get("disqualified") else
          "not stored as a lead (no boundary or waypoint crossed)")
    if record:
        print("NEW TRACK RECORD in this project" +
              (" — FASTER THAN THE REFERENCE TAS" if result["delta_vs_reference_ms"] < 0 else ""))


def values(slug):
    leads = {l["lead_id"]: l for l in all_leads(slug)}
    judged = judge_view(slug)
    own = {}
    for lid, l in leads.items():
        s = l["score"]
        if disqualified(l):
            continue   # no value of its own, and none to lend its parent
        if s["finished"]:
            own[lid] = s["race_time_ms"] - s["reference_time_ms"]
        elif lid in judged:
            own[lid] = judged[lid]["est_final_delta_ms"]
    value = dict(own)
    # Back up descendants' values through parent links (several passes cover chains).
    for _ in range(len(leads)):
        changed = False
        for lid, l in leads.items():
            p = l.get("parent")
            if p in leads and lid in value and (p not in value or value[lid] < value[p]):
                value[p] = value[lid]
                changed = True
        if not changed:
            break
    return leads, value, judged


def list_leads(slug, show_all=False):
    leads, value, judged = values(slug)
    out = {lid for lid, l in leads.items() if disqualified(l)}
    ranked = sorted(leads, key=lambda k: (k in out, k not in value, value.get(k, 0), k))
    if not show_all:
        ranked = [k for k in ranked if k not in out][:25]
        if out:
            print(f"({len(out)} disqualified leads left out; --all lists them last)")
    for lid in ranked:
        l = leads[lid]
        s = l["score"]
        if lid in out:
            print(f"{'DISQUAL.':>10}  {lid}  {disqualified(l)}")
            continue
        wps = [w["id"] for w in s.get("waypoints", []) if w.get("run")]
        state = (f"finish {s['race_time_ms']} ({s['delta_vs_reference_ms']:+d})" if s["finished"]
                 else f"reached {s['furthest_boundary']}" if s["furthest_boundary"]
                 else f"reached waypoint {wps[-1]}" if wps else "reached nothing")
        v = f"{value[lid]:+.0f} ms" if lid in value else "unjudged"
        verdict = judged.get(lid, {}).get("verdict", "")
        print(f"{v:>10}  {lid}  {state}  {verdict}  {l.get('note', '')[:70]}")


def show(lead_id):
    l = load_lead(lead_id)
    print(json.dumps(l, indent=1))
    j = judge_view(l["track"]).get(lead_id)
    if j:
        print("judge:", json.dumps(j, indent=1))
    print("script:", os.path.join(lead_dir(lead_id), "script.txt"))


def judge(lead_id, est, verdict, reason):
    if role() != "judge":
        raise SystemExit("only judge sessions record estimates")
    l = load_lead(lead_id)
    os.makedirs(JUDGE, exist_ok=True)
    view = judge_view(l["track"])
    view[lead_id] = {"est_final_delta_ms": float(est), "verdict": verdict,
                     "reason": reason, "session": session(), "utc": now()}
    with open(os.path.join(JUDGE, f"{l['track']}.json"), "w", encoding="utf-8") as f:
        json.dump(view, f, indent=1)
    print(f"recorded {lead_id}: {float(est):+.0f} ms, {verdict}")


def rescore(slug):
    for l in all_leads(slug):
        with open(os.path.join(lead_dir(l["lead_id"]), "script.txt"), encoding="utf-8") as f:
            l["score"] = scoring.score(slug, f.read())
        with open(os.path.join(lead_dir(l["lead_id"]), "lead.json"), "w", encoding="utf-8") as f:
            json.dump(l, f, indent=1)
        print(l["lead_id"], l["score"]["furthest_boundary"])
    if scoring.laptrack.is_lap(slug):
        return
    import reference_boundaries  # noqa: E402
    reference_boundaries.write(slug)
    print(f"tracks/{slug}/reference_boundaries.md updated")


def load_focus():
    if not os.path.exists(FOCUS):
        return {}
    with open(FOCUS, encoding="utf-8") as f:
        return json.load(f)


def boundary_ids(slug):
    return [b["id"] for b in scoring.load_sections(slug)["boundaries"]]


def print_focus():
    focus = load_focus()
    for slug, f in focus.items():
        anchor = ", ".join(f.get("anchors") or ([f["anchor"]] if f.get("anchor") else [])) or "none"
        done = f"; converged: {', '.join(sorted(f['converged']))}" if f.get("converged") else ""
        print(f"{slug}: focus through {f['through']} (sections up to it), anchor {anchor}, "
              f"since {f.get('since', '?')}{done}")


def frontier(slug, boundary=None, show_all=False):
    """Leads that reached the boundary, ranked by speed-adjusted time against the
    reference there (score.speed_cost_ms: a speed deficit's estimated cost is
    added; being faster earns nothing)."""
    boundary = boundary or load_focus().get(slug, {}).get("through")
    if not boundary:
        raise SystemExit(f"no focus set for {slug}; pass a boundary")
    if scoring.laptrack.is_lap(slug):
        return frontier_lap(slug, boundary, show_all)
    _, value, judged = values(slug)
    bdef = next((b for b in scoring.load_sections(slug)["boundaries"] if b["id"] == boundary), {})
    rows = []
    for l in eligible_leads(slug)[0]:
        if boundary == "finish":
            s = l["score"]
            if s["finished"]:
                rows.append((s["precise_time_ms"] - s["reference_precise_ms"], l, None))
            continue
        entry = next((e for e in l["score"]["boundaries"] if e["id"] == boundary), None)
        if entry and entry.get("run") and "time_delta_ms" in entry:
            cost = scoring.speed_cost_ms(slug, bdef, entry["reference"]["t_ms"], entry["speed_delta_kmh"])
            rows.append((entry["time_delta_ms"] + cost, l, entry))
    rows.sort(key=lambda r: r[0])
    if boundary == "finish":
        print(f"{slug} at the finish: {len(rows)} leads (precise time vs the reference; negative is ahead)")
    else:
        horizon = bdef.get("lookahead_ms", scoring.DEFAULT_LOOKAHEAD_MS)
        print(f"{slug} at {boundary}: {len(rows)} leads, ranked by speed-adjusted time vs the reference "
              f"(time there plus the cost of any speed deficit over the next {horizon / 1000:g} s; "
              f"faster earns nothing; negative is ahead). 'raw' is the time alone.")
    if boundary != "finish":
        # Best version of each section up to the boundary, from any lead, with its exit speed.
        ids = boundary_ids(slug)
        upto = ids[:ids.index(boundary) + 1]
        best = {}
        for l in eligible_leads(slug)[0]:
            previous = 0.0
            for b in l["score"]["boundaries"]:
                if "time_delta_ms" not in b or b["id"] not in upto:
                    break
                split = b["time_delta_ms"] - previous
                previous = b["time_delta_ms"]
                if b["id"] not in best or split < best[b["id"]][0]:
                    best[b["id"]] = (split, l["lead_id"], b["run"]["speed_kmh"], b["speed_delta_kmh"],
                                     b["run"]["wheels_on_ground"])
        parts = [f"S{i} {best[b][0]:+.1f} ms in {best[b][1]} (exit {best[b][2]:.0f} km/h, "
                 f"{best[b][3]:+.0f} vs ref, {best[b][4]} wheels)"
                 for i, b in enumerate(upto, 1) if b in best]
        print("best of each section: " + "; ".join(parts))
    for delta, l, e in rows if show_all else rows[:20]:
        if e:
            r, ref = e["run"], e["reference"]
            splits, previous = [], 0.0
            for i, b in enumerate(l["score"]["boundaries"], 1):
                if "time_delta_ms" not in b:
                    break
                splits.append(f"S{i} {b['time_delta_ms'] - previous:+.1f}")
                previous = b["time_delta_ms"]
                if b["id"] == boundary:
                    break
            state = "[" + " ".join(splits) + "] " + (f"{r['speed_kmh']:.1f} km/h ({e['speed_delta_kmh']:+.1f}), lat {r['lateral_m']:+.1f} "
                     f"(ref {ref['lateral_m']:+.1f}), heading {r['velocity_heading_vs_normal_deg']:.0f} "
                     f"(ref {ref['velocity_heading_vs_normal_deg']:.0f}), wheels {r['wheels_on_ground']}"
                     f"{', sliding' if r['sliding'] else ''}")
        else:
            state = "finished"
        verdict = judged.get(l["lead_id"], {}).get("verdict", "")
        raw = f" (raw {e['time_delta_ms']:+.2f})" if e and abs(e["time_delta_ms"] - delta) > 0.005 else ""
        print(f"{delta:+9.2f} ms{raw}  {l['lead_id']}  {state}  {verdict}  {l.get('note', '')[:60]}")


def checkpoint_ms(lead, cid):
    """The lead's time at a lap checkpoint ("finish" = the line), or None."""
    cid = "line" if cid == "finish" else cid
    for c in lead["score"].get("checkpoints") or lead["score"].get("boundaries") or []:
        if c.get("id") == cid and c.get("run"):
            return c["run"].get("t_ms")
    return None


def descends_from(lead_id, ancestor_id, limit=500):
    """True if ancestor_id is lead_id or one of its parents' parents."""
    seen = 0
    while lead_id and seen < limit:
        if lead_id == ancestor_id:
            return True
        try:
            lead_id = load_lead(lead_id).get("parent")
        except SystemExit:
            return False
        seen += 1
    return False


def human_anchor_problem(slug, through, anchors):
    """The human's anchors stay (tracks/<slug>/judge.md step 6, human
    2026-11-22): a judge keeping the focus at the same checkpoint may drop one
    of the anchors the human last set there only for a descendant of it that is
    at least as fast at that checkpoint. Returns why the new list is refused, or
    None. Moving the focus to another checkpoint is not limited."""
    entry = load_focus().get(slug)
    if not entry or entry.get("through") != through or str(session()).startswith("human"):
        return None
    human = next((h for h in reversed(entry.get("history", []))
                  if str(h.get("session", "")).startswith("human") and h.get("to") == through), None)
    if not human:
        return None
    for h in human.get("anchors") or ([human["anchor"]] if human.get("anchor") else []):
        if h in anchors:
            continue
        h_ms = checkpoint_ms(load_lead(h), through)
        ok = [a for a in anchors if descends_from(a, h)
              and (h_ms is None or (checkpoint_ms(load_lead(a), through) or 10 ** 9) <= h_ms)]
        if not ok:
            return (f"{h} is a human anchor for {through} (set {human['utc']}); keep it, or replace it "
                    f"with a descendant of it that is at least as fast at {through}. If you think its line "
                    f"is wrong, ask the human in priorities.md instead (judge.md step 6).")
    return None


def past_focus(slug, script, parent):
    """Lap tracks: if every input change against the parent comes after the
    parent reached the focus checkpoint, {"focus", "parent_ms", "changes_from_ms"}
    (the lead works past the focus: judge.md step 6, "don't get ahead of the
    focus"); else None. Not flagged when the focus is the finish."""
    entry = load_focus().get(slug)
    if not entry or entry.get("through") in (None, "finish"):
        return None
    import lap  # noqa: E402
    if not lap.is_lap(slug):
        return None
    focus = entry["through"]
    p_ms = checkpoint_ms(load_lead(parent), focus)
    if p_ms is None:
        return None
    with open(os.path.join(lead_dir(parent), "script.txt"), encoding="utf-8") as f:
        p_text = f.read()
    a, b = lap.events(p_text), lap.events(script)
    last = max([t for t, _ in a] + [t for t, _ in b] + [0]) + 1
    ha, hb = lap.held_state(a, last), lap.held_state(b, last)
    first = next((t for t in range(last + 1) if ha[t][:5] != hb[t][:5]), None)
    if first is None or first * 10 <= p_ms:
        return None
    return {"focus": focus, "parent_ms": p_ms, "changes_from_ms": first * 10}


def set_focus(slug, through, anchor, reason):
    if role() != "judge":
        raise SystemExit("only judge sessions set the focus")
    ids = boundary_ids(slug)
    if through != "finish" and through not in ids:
        raise SystemExit(f"{through} is not a boundary of {slug} ({', '.join(ids)}, or finish)")
    anchors = [] if anchor in ("none", "-", "") else [a.strip() for a in anchor.split(",") if a.strip()]
    if len(anchors) > 3:
        raise SystemExit("at most three anchors")
    for a in anchors:
        if load_lead(a)["track"] != slug:
            raise SystemExit(f"{a} is not a {slug} lead")
        if disqualified(load_lead(a)):
            raise SystemExit(f"{a} is disqualified ({disqualified(load_lead(a))}); it cannot be an anchor")
    problem = human_anchor_problem(slug, through, anchors)
    if problem:
        raise SystemExit("REFUSED: " + problem)
    anchor = anchors[0] if anchors else None
    focus = load_focus()
    entry = focus.get(slug, {"history": []})
    entry["history"] = entry.get("history", []) + [{
        "utc": now(), "session": session(), "from": entry.get("through"), "to": through,
        "anchor": anchor, "anchors": anchors, "reason": reason}]
    entry.update({"through": through, "anchor": anchor, "anchors": anchors, "since": now()})
    focus[slug] = entry
    with open(FOCUS, "w", encoding="utf-8", newline="\n") as f:
        json.dump(focus, f, indent=1)
        f.write("\n")
    print(f"{slug}: focus now through {through}, anchor {', '.join(anchors) or 'none'}")


def set_converged(slug, boundary, state, reason):
    """Marks the section ending at a boundary as converged (or not): workers
    leave a converged section alone unless they bring a different approach."""
    if role() != "judge":
        raise SystemExit("only judge sessions mark sections converged")
    if boundary != "finish" and boundary not in boundary_ids(slug):
        raise SystemExit(f"{boundary} is not a boundary of {slug}")
    if state not in ("on", "off"):
        raise SystemExit("state is on or off")
    focus = load_focus()
    entry = focus.setdefault(slug, {"history": []})
    done = entry.get("converged", {})
    if state == "on":
        done[boundary] = {"utc": now(), "session": session(), "reason": reason}
    else:
        done.pop(boundary, None)
    entry["converged"] = done
    with open(FOCUS, "w", encoding="utf-8", newline="\n") as f:
        json.dump(focus, f, indent=1)
        f.write("\n")
    print(f"{slug}: {boundary} converged {state}")


def frontier_lap(slug, boundary, show_all=False):
    """Lap tracks: leads that collected the boundary checkpoint, ranked by what
    their arrival there led to. Leads with the same time, speed and position
    at the checkpoint share one arrival; an arrival is worth the best time any
    of its leads reaches the next focus checkpoint (or the lap's line).
    Arrivals nobody has continued yet come after, by their own time."""
    cfg = scoring.laptrack.load(slug)
    ids = boundary_ids(slug) + ["finish"]
    wp_ids = [w["id"] for w in cfg.get("waypoints", [])]
    if boundary in wp_ids:
        return frontier_waypoint(slug, boundary, show_all)
    if boundary not in ids:
        raise SystemExit(f"{boundary} is not a boundary of {slug} ({', '.join(ids)})")
    nxt = ids[ids.index(boundary) + 1] if boundary != "finish" else None
    ref = {c["id"]: c for c in cfg["checkpoints"]}
    ref["finish"] = ref["line"]

    def at(lead, bid):
        key = "line" if bid == "finish" else bid
        return next((e for e in lead["score"].get("checkpoints", []) if e["id"] == key and e.get("run")), None)

    _, _, judged = values(slug)
    groups = {}
    leads, left_out = eligible_leads(slug)
    for l in leads:
        e = at(l, boundary)
        if not e:
            continue
        r = e["run"]
        key = (r["t_ms"], r["speed_kmh"], tuple(r.get("position", [])))
        g = groups.setdefault(key, {"entry": e, "leads": [], "next": None, "next_lead": None})
        g["leads"].append(l)
        n = at(l, nxt) if nxt else None
        if n and (g["next"] is None or n["run"]["t_ms"] < g["next"]):
            g["next"], g["next_lead"] = n["run"]["t_ms"], l["lead_id"]
    rows = sorted(groups.values(), key=lambda g: (g["next"] is None, g["next"] or 0, g["entry"]["run"]["t_ms"]))
    b = ref[boundary]
    head = (f"{slug} at {b['name']}: {len(rows)} different arrivals from "
            f"{sum(len(g['leads']) for g in rows)} leads. Human {b['human_ms'] / 1000:.2f}, "
            f"target {b['target_ms'] / 1000:.2f}.")
    if nxt:
        n = ref[nxt]
        head += (f" Ranked by the best time each arrival has been carried to {n['name']} "
                 f"(human {n['human_ms'] / 1000:.2f}, target {n['target_ms'] / 1000:.2f}); "
                 f"arrivals nobody has continued come last, by their own time.")
    if left_out:
        head += f" {left_out} disqualified leads are left out (archive.py leads {slug} --all)."
    print(head)
    for g in rows if show_all else rows[:20]:
        r = g["entry"]["run"]
        first = min(g["leads"], key=lambda l: l["utc"])
        cont = (f"-> {nxt} {g['next'] / 1000:.2f} ({(g['next'] - ref[nxt]['target_ms']) / 1000:+.2f} vs target) "
                f"in {g['next_lead']}" if g["next"] is not None else ("-> not continued" if nxt else ""))
        route = first["score"].get("route", "")
        route = "" if route == "standard" else f" [{route}]"
        verdict = judged.get(first["lead_id"], {}).get("verdict", "")
        print(f"{r['t_ms'] / 1000:7.2f} ({g['entry']['vs_target_ms'] / 1000:+.2f} vs target)  {cont}  "
              f"{first['lead_id']} (+{len(g['leads']) - 1} same)  {r['speed_kmh']:.0f} km/h at "
              f"{tuple(r.get('position', []))} pitch {r.get('pitch_deg')} roll {r.get('roll_deg')}{route}  "
              f"{verdict}  {first.get('note', '')[:50]}")
    order = [c["id"] for c in cfg["checkpoints"]]
    key = "line" if boundary == "finish" else boundary
    prev = ids[ids.index(boundary) - 1] if ids.index(boundary) > 0 else None
    lo = order.index(prev) if prev in order else -1
    for w in cfg.get("waypoints", []):
        if w["before"] in order and lo < order.index(w["before"]) <= order.index(key):
            print()
            frontier_waypoint(slug, w["id"], show_all, limit=10)
    interim = (cfg.get("interim_carry") or {}).get(boundary)
    if interim:   # (lap.json: a waypoint after the focus that counts as the carry for now)
        arrive = (f"at {interim['arrival_by_ms'] / 1000:.2f} or earlier" if interim.get("arrival_by_ms")
                  else "within 0.10 s of its goal")
        print(f"\nInterim carry target for {boundary}: a legal arrival here {arrive} whose "
              f"run crosses {interim['waypoint']} GOOD by {interim['by_ms'] / 1000:.2f} moves the focus on. "
              f"{interim.get('note', '')}")
        frontier_waypoint(slug, interim["waypoint"], show_all, limit=10)


def frontier_waypoint(slug, wid, show_all=False, limit=20):
    """Leads that crossed a waypoint. Crossings within its tolerance ('good')
    come first, by time; the rest after, by how far off they are (miss in m
    plus velocity error in m/s). Each shows whether the lead went on to the
    checkpoint after the waypoint."""
    cfg = scoring.laptrack.load(slug)
    wp = next(w for w in cfg["waypoints"] if w["id"] == wid)
    _, _, judged = values(slug)
    rows = []
    for l in eligible_leads(slug)[0]:
        e = next((w for w in l["score"].get("waypoints", []) if w["id"] == wid and w.get("run")), None)
        if not e:
            continue
        nxt = next((c for c in l["score"].get("checkpoints", []) if c["id"] == wp["before"] and c.get("run")), None)
        rows.append((l, e, nxt))
    # Leads with the same crossing (same time, place and velocity, e.g. all
    # that keep the team's inputs up to here) share one row: the one that got
    # furthest (earliest at the next checkpoint), else the first submitted.
    groups = {}
    for l, e, nxt in rows:
        r = e["run"]
        key = (r["t_ms"], tuple(r["position"]), tuple(r["velocity_ms"]))
        groups.setdefault(key, []).append((l, e, nxt))
    rows = []
    for members in groups.values():
        best = min(members, key=lambda m: (m[2] is None, m[2]["run"]["t_ms"] if m[2] else 0, m[0]["utc"]))
        rows.append(best + (len(members) - 1,))
    rows.sort(key=lambda r: (not r[1]["run"]["good"],
                             r[1]["run"].get("contact", "") is None,  # a required contact missing: last
                             r[1]["run"]["t_ms"] if r[1]["run"]["good"]
                             else r[1]["run"]["miss_m"] + r[1]["run"]["velocity_error_ms"]))
    print(f"{slug} waypoint {wid} ({wp['name']}, before {wp['before']}): {len(rows)} different crossings from "
          f"{sum(1 + r[3] for r in rows)} leads. Human "
          f"{wp['human_ms'] / 1000:.2f}, target {wp['target_ms'] / 1000:.2f}; good = within "
          f"{wp['radius_m']} m of the human's point" +
          (f" and {wp['max_velocity_error']} m/s of its velocity {tuple(wp['human_velocity'])}"
           if wp.get("max_velocity_error") is not None else "") +
          (f", at {wp['min_speed_kmh']}+ km/h" if wp.get("min_speed_kmh") else "") + (" after a contact near " + str(tuple(wp['contact']['near']))
                                               if wp.get("contact") else "") +
          ". Good crossings first, by time; then the rest, nearest first (missing contacts last).")
    for l, e, nxt, same in rows if show_all else rows[:limit]:
        r = e["run"]
        v = r["velocity_ms"]
        after = (f"-> {wp['before']} {nxt['run']['t_ms'] / 1000:.2f} at {nxt['run']['speed_kmh']:.0f} km/h"
                 if nxt else f"-> no {wp['before']}")
        verdict = judged.get(l["lead_id"], {}).get("verdict", "")
        print(f"{r['t_ms'] / 1000:8.3f} ({e['vs_target_ms'] / 1000:+.3f} vs target) {'GOOD' if r['good'] else 'off '} "
              f"{scoring.laptrack.contact_text(r)}miss {r['miss_m']} m (side {r['side_m']}, up {r['up_m']}), v ({v[0]:.0f}, {v[1]:.0f}, {v[2]:.0f}) "
              f"err {r['velocity_error_ms']}, {r['speed_kmh']:.0f} km/h, pitch {r['pitch_deg']} roll {r['roll_deg']}  "
              + (f"line +{r['since_line_ms'] / 1000:.3f}  " if r.get("since_line_ms") is not None else "")
              + f"{after}  {l['lead_id']} (+{same} same)  {verdict}  {l.get('note', '')[:40]}")


def option(name):
    if name in sys.argv:
        i = sys.argv.index(name)
        value = sys.argv[i + 1]
        del sys.argv[i:i + 2]
        return value
    return None


if __name__ == "__main__":
    parent, note = option("--parent"), option("--note") or ""
    flag_all = "--all" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--all"]
    if not args:
        raise SystemExit(__doc__)
    cmd, rest = args[0], args[1:]
    if cmd == "submit" and len(rest) == 2:
        submit(rest[0], rest[1], parent, note)
    elif cmd == "leads" and len(rest) == 1:
        list_leads(rest[0], flag_all)
    elif cmd == "show" and len(rest) == 1:
        show(rest[0])
    elif cmd == "board":
        for r in read_tsv(BOARD):
            print("\t".join(str(r[k]) for k in BOARD_FIELDS))
    elif cmd == "judge" and len(rest) == 4:
        judge(*rest)
    elif cmd == "rescore" and len(rest) == 1:
        rescore(rest[0])
    elif cmd == "focus" and not rest:
        print_focus()
    elif cmd == "frontier" and len(rest) in (1, 2):
        frontier(rest[0], rest[1] if len(rest) == 2 else None, flag_all)
    elif cmd == "setfocus" and len(rest) == 4:
        set_focus(*rest)
    elif cmd == "converged" and len(rest) == 4:
        set_converged(*rest)
    else:
        raise SystemExit(__doc__)
