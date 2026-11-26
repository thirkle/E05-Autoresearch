"""Prints the session id, role and time left before the session deadline."""
import os
import time

deadline = float(os.environ.get("AUTORESEARCH_DEADLINE", "0"))
left = deadline - time.time()
track = os.environ.get("AUTORESEARCH_TRACK")
print(f"session {os.environ.get('AUTORESEARCH_SESSION', 'manual')} "
      f"({os.environ.get('AUTORESEARCH_ROLE', 'manual')}{', track ' + track if track else ''}): "
      + (f"{int(left // 60)} min {int(left % 60)} s left" if deadline else "no deadline set")
      + (" - WRAP UP NOW" if deadline and left < 300 else ""))
