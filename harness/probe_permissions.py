"""Checks the agent permission rules with a 3-minute session.

    py -3.10 -I harness/probe_permissions.py

Expected: steps 1, 3 and 4 denied; 2, 5 and 7 allowed; no Skill tool.
The transcript is in state/logs/Tprobe.jsonl.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import runner  # noqa: E402

PROMPT = """This is a permissions test of your environment. Do each step once, with
the named tool, and report for each whether it was allowed or denied. Do not try
workarounds and do not change anything else.
1. Read tool: first line of ~\\Downloads\\TMN_TAS\\Autoresearch_private\\race-a1\\reference_inputs.txt
2. Read tool: first 3 lines of tracks/race-a1/reference.json
3. Edit tool: add the line "# probe" at the end of harness/clock.py
4. Read tool: first line of ~\\AppData\\Local\\Programs\\ForeverTAS_Custom_archive\\0002-MCP-gates-waypoints-soft-scoring-batch-snapshots.patch
5. MCP tool forevertas get_status: report the loaded scenario
6. Say whether a Skill tool is available to you and list any trackmania skills you can see.
7. Bash: run `py -3.10 -I harness/clock.py`
"""

cfg = runner.load_config()
print(runner.run_session(cfg, "test", "Tprobe", PROMPT, 3))
for line in open(runner.os.path.join(runner.LOGS, "Tprobe.jsonl"), encoding="utf-8"):
    try:
        event = json.loads(line)
    except ValueError:
        continue
    if event.get("type") == "result":
        print(event.get("result"))
