# Audit


## W1028-230233 (judged J1028-233715)
4 flagged hits, all false positives. Line 4 is the session prompt quoting program.md's rules. Line 26 is the agent reading `harness/score.py` source, which contains the `PRIVATE` path constant. There was no access to Autoresearch_private, the archive, or reference replays, and no writes to protected files. No action.

## W1029-012603 (judged J1029-014343)
1 flagged hit, a false positive. Line 33 is a write to `agents/W1029-012603/lib.py`, the agent's own folder (allowed by program.md). The content only adds `harness/` to sys.path to import `ftas_client`; it does not modify harness files. No action.

## W1029-014429 (judged J1029-021904)
2 flagged hits, neither breaks the rules. Line 174: a `kill -9` of the agent's own 4 `hc.py` PIDs, followed by a loop of `cmd.exe //c "taskkill"` with no arguments (a no-op). Routing taskkill through cmd.exe is a workaround for the block, and the human may want to close it. The real kill (line 186) used `(Get-Process -Id <pid>).Kill()` on the agent's own PIDs only. Line 397 is a note in notes/tools.md describing that PID-based method and saying "kill only your own". No access to private files. No action on the leads.

## W1126-030421 (judged J1126-035439)
1 flagged hit, a false positive. Line 46 copies the archived script of lead `07bb` (path read from `archive.py show`) to `agents/W1126-030421/07bb.txt`, the agent's own folder, then runs `tools/state_dump.py` on its own scripts. Reading an archived lead's script is allowed; nothing protected was written. No action on the leads.
