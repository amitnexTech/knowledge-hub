# Getting Started — install, setup, register, first run

Go from a clone to a working know-hub — the MCP server registered and
answering — in a few minutes.

**Status:** REFERENCE

## Prerequisites

- **Python 3.10+**.
- **ripgrep** (`rg`) on your `PATH`. know-hub shells out to it for every
  search; without it, search fails with a clear install hint.
  - Debian/Ubuntu: `apt install ripgrep`
  - macOS: `brew install ripgrep`
  - or a static binary from the [ripgrep releases](https://github.com/BurntSushi/ripgrep/releases).
- **[uv](https://github.com/astral-sh/uv)** recommended for the venv (plain
  `python -m venv` + `pip` works too).

## Install

```sh
# From PyPI:
pip install know-hub

# For development — from a clone of the repo:
uv venv
uv pip install -e .
```

Either puts the `kh-search` binary on your venv's `PATH` and makes
`python -m know_hub.mcp_server` (the MCP server) importable.

**Windows note:** pip generates a small `kh-search.exe` launcher, and Windows
Smart App Control silently blocks unsigned per-install `.exe`s on some
machines. If `kh-search` does nothing, run the CLI as
`python -m know_hub <subcommand>` instead — same commands, no `.exe`. The MCP
server is unaffected: its registration already launches via `python -m`.

## Set up a project's docs

In any project that should have searchable docs, run:

```sh
kh-search init
```

This creates `docs/` with a starter `index.md` in the format standard, then
**prints** the MCP registration snippet. It never edits your agent config for
you — you paste the snippet into the right place (below).

## Register the MCP server

The server takes **zero arguments** — it finds `docs/` by walking up from the
directory the agent launches it in. Register it in your agent's native
location.

**Claude Code** — project-level `.mcp.json` at the project root:

```json
{
  "mcpServers": {
    "know-hub": {
      "command": "/path/to/.venv/bin/python",
      "args": ["-u", "-m", "know_hub.mcp_server"]
    }
  }
}
```

**Kiro** — user-level `~/.kiro/settings/mcp.json`, same entry under
`mcpServers`.

Use the **venv's** Python (the one where you ran `uv pip install -e .`), by
full path — that guarantees the `know_hub` package is importable regardless of
which directory the agent starts in.

## Verify

```sh
kh-search doctor
```

A healthy setup prints all `✓`:

```
✓ know-hub 0.1.0
✓ ripgrep: /home/you/.local/bin/rg
✓ mcp framework importable
✓ docs root: /path/to/project/docs
✓ Claude Code (project): registered in /path/to/project/.mcp.json
✓ Kiro (user): registered in /home/you/.kiro/settings/mcp.json
✓ docs/: 1 file · 0 orphans · 0 missing-status · 0 broken-links

all good
```

Then restart your agent so it picks up the new server, and confirm the three
tools (`kh_search`, `kh_read`, `kh_list`) appear. If anything is off, see
[[troubleshooting]].

## Give your agent the skill (optional, recommended)

The MCP schemas tell an agent *what* the tools accept; the bundled skill tells
it *when* to use which tool and how to author docs in the format standard.
Copy it from the know-hub repo into the project (or user-level for all
projects):

```sh
cp -r <know-hub-clone>/skills/know-hub .claude/skills/     # this project
cp -r <know-hub-clone>/skills/know-hub ~/.claude/skills/   # every project
```

## Next

- [[usage]] — how to search, read, and list day-to-day, and how to write docs
  that search well.
- [[troubleshooting]] — when setup or a search doesn't behave.

## Related

- [[usage]]
- [[troubleshooting]]
- [[index]]
