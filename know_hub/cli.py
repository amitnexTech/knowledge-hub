"""CLI entry point — dispatches the occasional, zero-schema-cost subcommands.

Locked CLI surface (see docs/DESIGN.md §Groups B-H). These are deliberately
NOT MCP tools: they run once in a while, so they must not cost schema tokens
every session.

    kh-search init
        First-time setup. Create docs/ + a starter index.md (in the format
        standard). Print the MCP registration snippet. NEVER edits agent config.

    kh-search new <name> [--scope <folder>]
        Scaffold a new doc from the format-standard template. Default -> docs/
        root; --scope -> a subfolder. Guarantees new docs start compliant.

    kh-search lint
        Check every doc against the format standard (H1, purpose, Status +
        6-value vocabulary, searchable H2s, ## Related + >=1 link) and the link
        rules (no orphans, no broken links). Per-file OK/warn/error + summary.
        Shares one grep + reverse-map path with kh_list's health header.
"""
from __future__ import annotations


def main() -> None:
    """Parse argv and dispatch to init / new / lint."""
    raise NotImplementedError("implemented in the seeded build session")


if __name__ == "__main__":
    main()
