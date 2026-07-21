"""The MCP server — exposes the three always-on tools over stdio (FastMCP).

Locked tool surface (see docs/DESIGN.md §Group A). ~850 schema tokens total,
versus ~30k for a 20-tool server.

    kh_search(query, scope=None, limit=5, project=None)
        Ranked search across docs/. ripgrep (single pass, -e per word) ->
        group by file -> score -> top-N -> snippet + outgoing/incoming links.

    kh_read(path, section=None, project=None)
        Read one doc, or one ## section (case-insensitive substring on the
        heading). Every response opens with a metadata header
        (path/size/mtime + Sections + Links-to + Linked-by). Files >15 KB with
        no section are preview-guarded (header + section first-lines + hint).

    kh_list(scope=None, project=None)
        Enriched catalog: "name [STATUS] purpose" per file, grouped by folder,
        with a one-line health header (files / orphans / missing-status /
        broken-link). Status + purpose are grepped directly (the format
        standard guarantees them).
"""
from __future__ import annotations


def main() -> None:
    """Entry point for the MCP server (``python -m know_hub.mcp_server``)."""
    raise NotImplementedError("implemented in the seeded build session")


if __name__ == "__main__":
    main()
