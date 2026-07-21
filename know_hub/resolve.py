"""Root resolution — find the ``docs/`` folder to operate on.

Locked resolution order (see docs/DESIGN.md §3):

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

import os
from pathlib import Path


class DocsRootNotFound(Exception):
    """No docs/ folder could be resolved for this invocation."""


def resolve_docs_root(project: str | None = None) -> Path:
    """Return the ``docs/`` directory for the current invocation.

    Raises DocsRootNotFound with an actionable message if none can be found.
    """
    if project:
        root = Path(project).expanduser()
        docs = root / "docs"
        if docs.is_dir():
            return docs
        raise DocsRootNotFound(
            f"No docs/ folder under the given project path: {root}. "
            "Check the path, or run 'kh-search init' there to create one."
        )

    cur = Path(os.getcwd())
    for candidate in (cur, *cur.parents):
        docs = candidate / "docs"
        if docs.is_dir():
            return docs

    raise DocsRootNotFound(
        f"No docs/ folder found walking up from {cur}. "
        "Launch from inside a project that has a docs/ folder, pass "
        "project=<path>, or run 'kh-search init' to create docs/."
    )


def project_root(docs: Path) -> Path:
    """The project directory that owns a resolved docs/ folder."""
    return docs.parent
