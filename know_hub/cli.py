"""CLI entry point — dispatches the occasional, zero-schema-cost subcommands.

Locked CLI surface (see docs/DESIGN.md §8). These are deliberately NOT MCP
tools: they run once in a while, so they must not cost schema tokens every
session.

    kh-search init                        first-time setup (docs/ + index.md)
    kh-search new <name> [--scope <dir>]  scaffold a format-standard doc
    kh-search lint                        format + link health report
    kh-search doctor                      environment + registration health check
    kh-search uninstall [--yes]           remove MCP registrations (dry-run default)
"""
from __future__ import annotations

import argparse
import sys

from know_hub import __version__
from know_hub.resolve import DocsRootNotFound


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="kh-search",
        description="know-hub — stateless docs search for AI agents "
                    "(MCP server: python -m know_hub.mcp_server)",
    )
    parser.add_argument("--version", action="version", version=f"know-hub {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="create docs/ + starter index.md, print MCP registration")
    p_init.add_argument("--project", help="project path (default: current directory)")

    p_new = sub.add_parser("new", help="scaffold a new doc from the format-standard template")
    p_new.add_argument("name", help="kebab-case doc name, without .md")
    p_new.add_argument("--scope", help="docs/ subfolder to create it in")
    p_new.add_argument("--project", help="project path (default: walk up from CWD)")

    p_lint = sub.add_parser("lint", help="check every doc against the format + link rules")
    p_lint.add_argument("--project", help="project path (default: walk up from CWD)")

    p_doc = sub.add_parser("doctor", help="check ripgrep, docs root, MCP registrations, corpus health")
    p_doc.add_argument("--project", help="project path (default: walk up from CWD)")

    p_un = sub.add_parser("uninstall", help="remove know-hub MCP registrations (dry run without --yes)")
    p_un.add_argument("--yes", action="store_true", help="actually edit the config files")
    p_un.add_argument("--project", help="project path (default: current directory)")

    args = parser.parse_args(argv)

    from know_hub import commands  # deferred: keep --help/--version instant

    try:
        if args.command == "init":
            code = commands.run_init(args.project)
        elif args.command == "new":
            code = commands.run_new(args.name, args.scope, args.project)
        elif args.command == "lint":
            code = commands.run_lint(args.project)
        elif args.command == "doctor":
            code = commands.run_doctor(args.project)
        else:
            code = commands.run_uninstall(args.yes, args.project)
    except DocsRootNotFound as e:
        print(f"error: {e}", file=sys.stderr)
        code = 1
    sys.exit(code)


if __name__ == "__main__":
    main()
