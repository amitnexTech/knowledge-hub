# Implementation Notes — v0.1 build record, decisions, verification

Decisions made while implementing the locked design, and how v0.1 was
verified. The design itself lives in [[DESIGN]]; this doc records only what
the build added on top.

**Status:** v0.1 COMPLETE

## Module map

- `know_hub/resolve.py` — root resolution (DESIGN §3).
- `know_hub/links.py` — wiki-link extraction/resolution, normalized reverse
  map, orphan detection (§7).
- `know_hub/scoring.py` — query split + the locked formula (§5).
- `know_hub/docformat.py` — Jarvis Doc Format parser and `corpus_health()`,
  the ONE shared scan feeding both `kh_list`'s health header and lint (the
  §4.3 consistency requirement).
- `know_hub/mcp_server.py` — the three FastMCP tools over stdio (§4).
- `know_hub/cli.py` + `know_hub/commands/` — init, new, lint, doctor,
  uninstall (§8).

## Decisions the design left open

- Root-level `*.md` files (README etc.) are **search riders**: searchable,
  readable, and listed in the catalog, but exempt from the format rules — no
  orphan flag, no missing-status count, lint skips them. Without this, every
  README is a permanent red flag it was never meant to satisfy.
- `docs/index.md` is exempt from the "`## Related` with a link" rule (its Docs
  section IS its link list) and from the orphan rule (it is the entry point).
- Link extraction strips code first — fenced blocks, inline backtick spans,
  and 4-space-indented code lines — so docs about the link format don't throw
  false broken-link errors. Found by running lint on [[DESIGN]] itself.
- ripgrep is resolved via `shutil.which` with an install-hint error when
  missing.

## Post-v0.1 CLI additions

- `kh-search doctor` — environment + registration health check: ripgrep, the
  `mcp` framework, docs-root resolution, registrations in the project
  `.mcp.json` and Kiro's user config (including that every registered launch
  command still EXISTS — a package upgrade can silently orphan a
  registration), plus the corpus health one-liner. Exit 1 only on hard
  failures.
- `kh-search uninstall [--yes]` — removes know-hub's MCP registrations from
  the project `.mcp.json` and Kiro's user config; dry run by default. It
  reports (but never edits) Claude Code's user-level `~/.claude.json` — that
  file is live agent state; `claude mcp remove know-hub` is the safe tool.
  Never touches `docs/`.

## Verification

- 42 behavioural tests (`tests/test_behaviour.py`) over one deliberately
  flawed corpus fixture: resolve, scoring, links, docformat, all three MCP
  tools called directly, and every CLI command.
- End-to-end over real stdio: MCP client handshake → three tools listed →
  `kh_search`/`kh_list` returned correct output with CWD-based root
  resolution from a scratch project.
- Dogfooding: this repo's own `docs/` lints clean; `kh-search doctor` passes.

## Related

- [[DESIGN]] — the locked design this build implements
- [[index]]
