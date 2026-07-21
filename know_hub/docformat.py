"""Jarvis Doc Format parsing — the "doc API contract" (docs/DESIGN.md §6).

One parser reads the format's guaranteed signals (H1, purpose line, Status,
H2 sections) from a doc's text. kh_list's health header and ``kh-search lint``
MUST both come through :func:`corpus_health` — one code path, so the catalog
counts and the lint report can never disagree.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from know_hub import links as _links

H1_RE = re.compile(r"^# (.+)$", re.M)
H2_RE = re.compile(r"^## (.+)$", re.M)
STATUS_RE = re.compile(r"^\*\*Status:\*\*\s*(.+?)\s*$", re.M)

# The fixed 6-value vocabulary. Em-dash or hyphen both accepted.
STATUS_VOCAB_RE = re.compile(
    r"^(v\d+(\.\d+)?\s+COMPLETE"
    r"|CODE WRITTEN\s+[—-]+\s+NOT BUILT"
    r"|IN PROGRESS"
    r"|LOCKED\s+[—-]+\s+TO BE BUILT"
    r"|DRAFT"
    r"|REFERENCE)$"
)


@dataclass
class DocMeta:
    """The format-guaranteed signals of one doc."""

    h1: str | None = None          # full H1 text ("Name — aliases")
    purpose: str | None = None     # first non-blank plain line after the H1
    status: str | None = None      # raw Status value (None = missing)
    sections: list[str] = field(default_factory=list)  # H2 texts, in order


def parse_doc(text: str) -> DocMeta:
    meta = DocMeta(sections=H2_RE.findall(text))
    m = H1_RE.search(text)
    if m:
        meta.h1 = m.group(1).strip()
        for line in text[m.end():].splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith(("#", "**Status:**")):
                break
            meta.purpose = line
            break
    s = STATUS_RE.search(text)
    if s:
        meta.status = s.group(1)
    return meta


def status_valid(status: str | None) -> bool:
    return bool(status and STATUS_VOCAB_RE.match(status))


@dataclass
class CorpusHealth:
    """Everything kh_list and lint need, from one scan."""

    graph: _links.LinkGraph
    metas: dict[str, DocMeta]      # canonical path -> parsed meta
    orphans: list[str]
    missing_status: list[str]      # no Status line OR value outside the vocab
    broken_links: int              # total broken-link occurrences

    def header(self) -> str:
        n = sum(1 for p in self.metas if p.startswith("docs/"))
        return (
            f"docs/: {n} file{'s' if n != 1 else ''}"
            f" · {len(self.orphans)} orphan{'s' if len(self.orphans) != 1 else ''}"
            f" · {len(self.missing_status)} missing-status"
            f" · {self.broken_links} broken-link{'s' if self.broken_links != 1 else ''}"
        )


def corpus_health(docs: Path) -> CorpusHealth:
    """THE shared scan: link graph + per-doc format signals + health counts."""
    graph = _links.build_link_graph(docs)
    metas: dict[str, DocMeta] = {}
    for f in _links.iter_docs(docs):
        metas[_links.canonical(f, docs)] = parse_doc(
            f.read_text(encoding="utf-8", errors="replace")
        )
    # Format rules bind docs/** only; project-root *.md are search riders.
    missing = sorted(
        p for p, m in metas.items()
        if p.startswith("docs/") and not status_valid(m.status)
    )
    broken = sum(len(v) for v in graph.broken.values())
    return CorpusHealth(
        graph=graph,
        metas=metas,
        orphans=_links.orphans(graph),
        missing_status=missing,
        broken_links=broken,
    )
