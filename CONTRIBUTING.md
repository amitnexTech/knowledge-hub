# Contributing to know-hub

Thanks for your interest. know-hub is deliberately small — the design goal is
*less*, not more. Please read [`docs/DESIGN.md`](docs/DESIGN.md) before
proposing changes; most "why not add X?" questions are answered there (usually:
because X adds weight the project exists to avoid).

## Principles

- **Stateless stays stateless.** No index, no database, no cache. Search is
  ripgrep at query time. A proposal that adds persistent state needs to clear a
  very high bar (see DESIGN.md §2).
- **Tiny dependency surface.** Runtime dependency: just `mcp`. Ripgrep is a
  system tool; everything else is Python stdlib.
- **Schema budget is sacred.** New always-on MCP tools cost tokens in every
  session. Occasional actions belong in the CLI, not as MCP tools (DESIGN.md §8).

## Development

```sh
uv venv
uv pip install -e ".[dev]"
pytest
```

- Keep the smoke tests green; add behavioural tests alongside new code.
- Every module carries a docstring pointing to its DESIGN.md section — keep
  code and spec in sync.
- Follow the existing style; match the surrounding code.

## Reporting issues

Open an issue describing the behaviour, the expected behaviour, and how to
reproduce. Security-sensitive reports: see [`SECURITY.md`](SECURITY.md).
