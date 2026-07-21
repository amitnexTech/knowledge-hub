"""Root resolution — find the ``docs/`` folder to operate on.

Locked resolution order (see docs/DESIGN.md §Setup):

    1. explicit ``project`` argument (escape hatch, rarely used)
    2. walk up from ``os.getcwd()`` to the nearest directory containing ``docs/``
    3. no match -> raise a clear error telling the user to launch from the
       project or pass ``project``

Notes verified during design:
  * Both Claude Code and Kiro spawn the MCP server with the agent's launch
    directory as CWD, so the walk-up default works for both.
  * ``$PWD`` is NOT set in the server process — always use ``os.getcwd()``.
"""
from __future__ import annotations

from pathlib import Path


def resolve_docs_root(project: str | None = None) -> Path:
    """Return the ``docs/`` directory for the current invocation.

    Raises a clear error if none can be found.
    """
    raise NotImplementedError("implemented in the seeded build session")
