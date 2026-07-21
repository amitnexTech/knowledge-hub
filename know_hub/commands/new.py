"""``kh-search new <name> [--scope <folder>]`` — scaffold a format-standard doc.

The one write operation kept from the heavy docs server's group B: native Edit/Write
handle doc *editing*, but can't guarantee a new doc starts compliant with the
Jarvis Doc Format (docs/DESIGN.md §6). This template does.
"""
from __future__ import annotations

import re
from pathlib import Path

from know_hub.resolve import resolve_docs_root

TEMPLATE = """\
# {title} — add, comma-separated, search aliases here

One-line purpose of this doc. (Edit me — kh_list shows this line.)

**Status:** DRAFT

## Overview

Write here. Use searchable H2 titles and inline wiki-links where relevant.

## Related

- [[index]]
"""


def _title_from(name: str) -> str:
    return re.sub(r"[-_]+", " ", name).strip().title()


def run_new(name: str, scope: str | None = None, project: str | None = None) -> int:
    docs = resolve_docs_root(project)
    name = name.removesuffix(".md")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*(/[a-z0-9][a-z0-9-]*)*", name):
        print(f"error: '{name}' — use kebab-case (letters/digits/hyphens).")
        return 1
    target_dir = docs / scope if scope else docs
    target = target_dir / f"{name}.md"
    if target.exists():
        print(f"error: {target} already exists.")
        return 1
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(TEMPLATE.format(title=_title_from(Path(name).name)),
                      encoding="utf-8")
    print(f"created {target}")
    print("Next: fill in the H1 aliases, purpose line, Status, and Related links.")
    return 0
