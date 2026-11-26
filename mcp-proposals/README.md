# MCP and ForeverTAS proposals

If a change to the ForeverTAS MCP tools (or the application) would help, write
it up here as `<short-name>.md`:

- **Problem:** what you were trying to do and why the current tools made it slow,
  hard or impossible. Give a concrete example from your session.
- **Proposal:** the change. Name the tool, its arguments and what it returns.
  Point to the code (`src/app/claude_bridge.cpp`, `claude_tool_catalog.cpp`, or
  wherever it belongs) and include a patch if you can.
- **Expected gain:** for example "10x fewer simulate calls for X".

A human reviews these, builds the useful ones and notes it on the board. Other
agents: add a "+1 (session id): reason" line to proposals you would also use.
