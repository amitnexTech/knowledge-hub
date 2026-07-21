"""``kh-search new <name> [--scope <folder>]`` — scaffold a format-standard doc.

The one write operation kept from the dropped write/mutate tool group
(docs/DESIGN.md §8): native Edit/Write
handle doc *editing*, but can't guarantee a new doc starts compliant with the
Jarvis Doc Format (docs/DESIGN.md §6). This template does.
"""
from __future__ import annotations

import re
from pathlib import Path

from know_hub.resolve import resolve_docs_root

TEMPLATE = """\
<!-- ─────────────────────────────────────────────────────────────────────
 Jarvis Doc Format — REQUIRED structure. `kh-search lint` enforces every
 rule below; if you remove or break one, the doc still works but ranks
 worse or errors in lint. Keep the skeleton; replace the placeholder text.
 Delete these comments if you like — they are invisible to search and lint.
 ───────────────────────────────────────────────────────────────────── -->

<!-- RULE 1 (REQUIRED): H1 = official name — em-dash — search aliases.
     The aliases (after the —) make searches for OTHER words for this thing
     hit the title (+5 rank). Do NOT ship the placeholder aliases. -->
# {title} — add, comma-separated, search aliases here

<!-- RULE 2 (REQUIRED): one purpose line right after the H1. This exact line
     is what kh_list shows and what search often quotes. One clear sentence. -->
One-line purpose of this doc. (Replace this line.)

<!-- RULE 3 (REQUIRED): exactly ONE Status line, value from this fixed list —
     v0.X COMPLETE | CODE WRITTEN — NOT BUILT | IN PROGRESS |
     LOCKED — TO BE BUILT | DRAFT | REFERENCE. Any other value = lint error. -->
**Status:** DRAFT

<!-- RULE 4 (REQUIRED, repeatable): ## H2 headings in real, searchable words
     (e.g. "## Resume/unpause bug", NOT "## Misc"). Headings power section
     reads and heading-match ranking. Add as many as the doc needs. -->
## Overview

Replace with real content. Put inline `[[wiki-links]]` wherever you mention
another doc — that is what builds the connection graph.

<!-- RULE 5 + 6 (REQUIRED): a closing ## Related with AT LEAST ONE [[link]].
     This is the no-orphans guarantee. Link the docs this one relates to;
     link at least the parent/index so nothing is stranded. -->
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
