"""``kh-search doctor`` — one-shot health check for the whole setup.

Checks, in order: package, ripgrep, docs/ resolution from CWD, MCP framework,
registrations (project .mcp.json + Kiro user config) — including that every
registered launch command actually EXISTS (a package upgrade can silently
orphan a registration; trailmem's doctor famously missed this), and a corpus
health one-liner.

Exit code: 1 if any hard failure (✗), else 0. Missing docs/ or missing
registration are warnings (⚠) — valid setups exist without either.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from know_hub import __version__, docformat
from know_hub.resolve import DocsRootNotFound, resolve_docs_root

OK, WARN, FAIL = "✓", "⚠", "✗"


def _registered_entry(config: Path) -> dict | None:
    """The know-hub server entry in an MCP config file, if any."""
    if not config.is_file():
        return None
    try:
        servers = json.loads(config.read_text(encoding="utf-8")).get("mcpServers", {})
    except (json.JSONDecodeError, OSError):
        return {"__parse_error__": str(config)}
    return servers.get("know-hub")


def _command_exists(entry: dict) -> bool:
    cmd = entry.get("command", "")
    return bool(Path(cmd).is_file() if "/" in cmd else shutil.which(cmd))


def _check_registration(label: str, config: Path, rows: list[tuple[str, str]]) -> None:
    entry = _registered_entry(config)
    if entry is None:
        rows.append((WARN, f"{label}: no know-hub entry in {config}"))
    elif "__parse_error__" in entry:
        rows.append((FAIL, f"{label}: {config} is not valid JSON"))
    elif not _command_exists(entry):
        rows.append((FAIL, f"{label}: registered command '{entry.get('command')}' "
                           f"does not exist ({config})"))
    else:
        rows.append((OK, f"{label}: registered in {config}"))


def run_doctor(project: str | None = None) -> int:
    rows: list[tuple[str, str]] = [(OK, f"know-hub {__version__}")]

    rg = shutil.which("rg")
    rows.append((OK, f"ripgrep: {rg}") if rg else
                (FAIL, "ripgrep (rg) not found on PATH — install it "
                       "(apt install ripgrep / brew install ripgrep)"))

    try:
        import mcp  # noqa: F401
        rows.append((OK, "mcp framework importable"))
    except ImportError as e:
        rows.append((FAIL, f"mcp framework missing: {e}"))

    docs = None
    try:
        docs = resolve_docs_root(project)
        rows.append((OK, f"docs root: {docs}"))
    except DocsRootNotFound as e:
        rows.append((WARN, f"docs root: {e}"))

    root = docs.parent if docs else Path.cwd()
    _check_registration("Claude Code (project)", root / ".mcp.json", rows)
    _check_registration("Kiro (user)", Path.home() / ".kiro/settings/mcp.json", rows)

    if docs:
        rows.append((OK, docformat.corpus_health(docs).header()))

    for mark, msg in rows:
        print(f"{mark} {msg}")
    failed = sum(1 for mark, _ in rows if mark == FAIL)
    print(f"\n{'all good' if not failed else f'{failed} problem(s) found'}")
    return 1 if failed else 0
