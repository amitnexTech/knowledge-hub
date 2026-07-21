"""``kh-search init`` — first-time setup for a project.

Creates ``docs/`` + a starter ``index.md`` in the format standard, then PRINTS
the MCP registration snippets. It never edits agent config files itself
(docs/DESIGN.md §8) — the user pastes the snippet into their native location.
"""
from __future__ import annotations

import os
from pathlib import Path

INDEX_TEMPLATE = """\
# Index — docs home, start here, table of contents

Entry point for this project's docs. Every doc should be reachable from here
(directly or via other docs' wiki-links).

**Status:** REFERENCE

## How these docs work

- One doc per topic, kebab-case filename, split past ~15 KB.
- Every doc: H1 with aliases, purpose line, one **Status:** line, a closing
  `## Related` with at least one wiki-link.
- Create new docs with `kh-search new <name>`; check health with
  `kh-search lint`.

## Docs

Add wiki-links to your docs here as you create them.
"""

REGISTRATION = """\
MCP registration (zero args — the server finds docs/ from its launch CWD):

Claude Code — add to the project's .mcp.json:
  {
    "mcpServers": {
      "know-hub": { "command": "python", "args": ["-m", "know_hub.mcp_server"] }
    }
  }

Kiro — add to ~/.kiro/settings/mcp.json:
  "know-hub": { "command": "python", "args": ["-m", "know_hub.mcp_server"] }
"""


def run_init(project: str | None = None) -> int:
    root = Path(project).expanduser() if project else Path(os.getcwd())
    docs = root / "docs"
    index = docs / "index.md"
    docs.mkdir(parents=True, exist_ok=True)
    if index.exists():
        print(f"{index} already exists — left untouched.")
    else:
        index.write_text(INDEX_TEMPLATE, encoding="utf-8")
        print(f"created {index}")
    print()
    print(REGISTRATION)
    return 0
