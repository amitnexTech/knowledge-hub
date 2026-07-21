"""``kh-search uninstall`` — remove know-hub's MCP registrations, cleanly.

Symmetric counterpart to the registration snippets ``init`` prints. Scans the
known config locations, shows what it found, and only edits with ``--yes``
(default is a dry run). It never touches docs/ — that's the user's content —
and never edits Claude Code's user-level ~/.claude.json (that file is live
agent state; ``claude mcp remove know-hub`` is the safe tool for it).
"""
from __future__ import annotations

import json
from pathlib import Path


def _remove_entry(config: Path, yes: bool) -> bool:
    """True if an entry was found (and removed, when yes=True)."""
    if not config.is_file():
        return False
    try:
        cfg = json.loads(config.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        print(f"⚠ {config}: unreadable/invalid JSON — skipped")
        return False
    if "know-hub" not in cfg.get("mcpServers", {}):
        return False
    if yes:
        del cfg["mcpServers"]["know-hub"]
        config.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
        print(f"✓ removed know-hub from {config}")
    else:
        print(f"would remove know-hub from {config}")
    return True


def run_uninstall(yes: bool = False, project: str | None = None) -> int:
    root = Path(project).expanduser() if project else Path.cwd()
    # nearest project .mcp.json that actually registers know-hub
    project_cfg = next(
        (d / ".mcp.json" for d in (root, *root.parents) if (d / ".mcp.json").is_file()),
        root / ".mcp.json",
    )
    found = _remove_entry(project_cfg, yes)
    found |= _remove_entry(Path.home() / ".kiro/settings/mcp.json", yes)

    claude_user = Path.home() / ".claude.json"
    if claude_user.is_file() and '"know-hub"' in claude_user.read_text(encoding="utf-8"):
        print(f"⚠ {claude_user} also mentions know-hub — remove it with: "
              "claude mcp remove know-hub")

    if not found:
        print("no know-hub MCP registrations found.")
    elif not yes:
        print("\ndry run — re-run with --yes to apply.")
    print("package removal (when wanted): uv pip uninstall know-hub")
    return 0
