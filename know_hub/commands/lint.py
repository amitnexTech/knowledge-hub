"""``kh-search lint`` — check every doc against the format + link rules.

Format rules (docs/DESIGN.md §6): H1, purpose line, one Status line from the
6-value vocabulary, searchable H2s (soft warning), a closing ## Related with
>=1 link. Link rules (§7): no broken links, no .md/placeholder links, bare
links must be unambiguous, no orphans.

Shares ONE scan (docformat.corpus_health) with kh_list's health header — the
lint report and the catalog counts can never disagree.
"""
from __future__ import annotations

import re
from pathlib import Path

from know_hub import docformat, links
from know_hub.resolve import resolve_docs_root

_SEARCHABLE_RE = re.compile(r"[a-zA-Z]{3,}")


def _related_link_count(text: str) -> int | None:
    """Links inside the ## Related section; None if the section is missing."""
    m = re.search(r"^## Related\s*$(.*?)(?=^#|\Z)", text, re.M | re.S)
    if not m:
        return None
    return len(links.extract_targets(m.group(1)))


def _check_file(canon: str, text: str, meta: docformat.DocMeta,
                health: docformat.CorpusHealth) -> tuple[list[str], list[str]]:
    """-> (errors, warnings) for one doc."""
    errors, warnings = [], []
    if not meta.h1:
        errors.append("no H1 (`# Name — aliases`)")
    elif not meta.purpose:
        errors.append("no purpose line after the H1")
    if meta.status is None:
        errors.append("no **Status:** line")
    elif not docformat.status_valid(meta.status):
        errors.append(f"Status '{meta.status}' not in the 6-value vocabulary")
    for h2 in meta.sections:
        if not _SEARCHABLE_RE.search(h2):
            warnings.append(f"H2 '{h2}' has no searchable words")
    if canon != "docs/index.md":  # the hub itself: its Docs section IS its links
        related = _related_link_count(text)
        if related is None:
            errors.append("no closing ## Related section")
        elif related == 0:
            errors.append("## Related has no [[link]]")
    for t in health.graph.banned.get(canon, []):
        errors.append(f"banned link [[{t}]] (.md extension or placeholder)")
    for t in health.graph.broken.get(canon, []):
        errors.append(f"broken link [[{t}]] — target not found")
    for t in health.graph.ambiguous.get(canon, []):
        warnings.append(f"ambiguous bare link [[{t}]] — path-qualify it")
    if canon in health.orphans:
        warnings.append("orphan — no other doc links here")
    return errors, warnings


def run_lint(project: str | None = None) -> int:
    docs = resolve_docs_root(project)
    health = docformat.corpus_health(docs)
    total_err = total_warn = 0
    for canon, meta in sorted(health.metas.items()):
        if not canon.startswith("docs/"):
            continue  # project-root *.md are search riders, not format-bound
        path = docs.parent / canon
        text = path.read_text(encoding="utf-8", errors="replace")
        errors, warnings = _check_file(canon, text, meta, health)
        total_err += len(errors)
        total_warn += len(warnings)
        mark = "✗" if errors else ("⚠" if warnings else "✓")
        print(f"{mark} {canon}")
        for e in errors:
            print(f"    error: {e}")
        for w in warnings:
            print(f"    warn:  {w}")
    print()
    print(f"{health.header()} — {total_err} error(s), {total_warn} warning(s)")
    return 1 if total_err else 0
