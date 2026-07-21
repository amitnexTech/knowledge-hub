"""Wiki-link extraction, resolution, and the reverse (linked-by) map.

This is shared machinery: kh_search connections, kh_read's header, kh_list's
health counts, and ``kh-search lint`` all go through here — one code path so
the numbers never disagree (see docs/DESIGN.md §7).

Locked format:
  * Link target = ``docs/``-relative path, NO ``.md`` extension.
      ``[[jarvis-ui]]``            -> docs/jarvis-ui.md        (bare)
      ``[[apps/jarvis-monitor]]``  -> docs/apps/jarvis-monitor.md  (path-qualified)
  * Optional (allowed, not required): ``[[target|display]]``, ``[[target#section]]``.
  * Extraction regex: ``\\[\\[([^\\]|#]+)`` — captures target before | or #.
  * Resolution: has "/" -> check docs/{target}.md directly; bare -> find
    {target}.md anywhere (1 = ok, 2+ = ambiguous warning, 0 = broken).
  * BANNED (lint error): ``.md`` in a link; placeholder links like ``[[wikilink]]``.

Every resolved link is normalized to its canonical project-relative path
(``docs/apps/jarvis-monitor.md``) before entering the reverse map, so one doc
= one node — otherwise linked-by counts split across bare/qualified forms.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

WIKILINK_RE = re.compile(r"\[\[([^\]|#]+)")

# Placeholder targets that are display text, not real links (lint error).
PLACEHOLDER_TARGETS = frozenset({"wikilink", "link", "target", "doc-name"})


def iter_docs(docs: Path) -> list[Path]:
    """All markdown files in scope: docs/** recursive + project-root *.md."""
    files = sorted(docs.rglob("*.md")) + sorted(docs.parent.glob("*.md"))
    return files


def canonical(path: Path, docs: Path) -> str:
    """Project-relative posix path — the single node identity for a doc."""
    return path.relative_to(docs.parent).as_posix()


@dataclass
class LinkGraph:
    """Forward + reverse link maps over one corpus scan, keyed by canonical path."""

    docs: Path
    outgoing: dict[str, list[str]] = field(default_factory=dict)   # src -> resolved targets
    incoming: dict[str, list[str]] = field(default_factory=dict)   # target -> srcs
    broken: dict[str, list[str]] = field(default_factory=dict)     # src -> unresolvable raw targets
    ambiguous: dict[str, list[str]] = field(default_factory=dict)  # src -> bare targets with 2+ matches
    banned: dict[str, list[str]] = field(default_factory=dict)     # src -> .md-suffixed / placeholder targets


_FENCE_RE = re.compile(r"^```.*?^```", re.M | re.S)
_HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
_INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
_INDENT_CODE_RE = re.compile(r"^(?:    |\t).*$", re.M)


def extract_targets(text: str) -> list[str]:
    """Raw link targets in one doc's text (before |display or #section).

    Code and comments are not linkage: fenced blocks, HTML comments, inline
    `spans`, and 4-space-indented code lines are stripped first, so docs ABOUT
    the link format (example links in code) and the `kh-search new` template
    (which explains the rules in HTML comments) don't produce false links.
    # ponytail: 4-space strip also hits deeply nested list items — acceptable;
    # switch to a real markdown parser if that ever bites.
    """
    text = _FENCE_RE.sub("", text)
    text = _HTML_COMMENT_RE.sub("", text)
    text = _INLINE_CODE_RE.sub("", text)
    text = _INDENT_CODE_RE.sub("", text)
    return [t.strip() for t in WIKILINK_RE.findall(text) if t.strip()]


def build_link_graph(docs: Path) -> LinkGraph:
    """One corpus pass: read every doc, resolve every link, build both maps."""
    files = iter_docs(docs)
    by_stem: dict[str, list[Path]] = {}
    for f in files:
        by_stem.setdefault(f.stem, []).append(f)

    graph = LinkGraph(docs=docs)
    for f in files:
        src = canonical(f, docs)
        text = f.read_text(encoding="utf-8", errors="replace")
        resolved: list[str] = []
        for target in extract_targets(text):
            if target.endswith(".md") or target.lower() in PLACEHOLDER_TARGETS:
                graph.banned.setdefault(src, []).append(target)
                continue
            if "/" in target:
                cand = docs / f"{target}.md"
                if cand.is_file():
                    resolved.append(canonical(cand, docs))
                else:
                    graph.broken.setdefault(src, []).append(target)
            else:
                matches = by_stem.get(target, [])
                if len(matches) == 1:
                    resolved.append(canonical(matches[0], docs))
                elif len(matches) > 1:
                    graph.ambiguous.setdefault(src, []).append(target)
                    resolved.append(canonical(matches[0], docs))  # still counts as linked
                else:
                    graph.broken.setdefault(src, []).append(target)
        graph.outgoing[src] = sorted(set(resolved))
        for tgt in graph.outgoing[src]:
            if tgt != src:
                graph.incoming.setdefault(tgt, []).append(src)

    return graph


def orphans(graph: LinkGraph) -> list[str]:
    """docs/ files with no inbound link from anywhere.

    index.md is exempt (it's the entry point); project-root *.md are exempt
    too — they are search riders, not part of the docs format standard.
    """
    return sorted(
        src for src in graph.outgoing
        if src.startswith("docs/")
        and not graph.incoming.get(src)
        and Path(src).name != "index.md"
    )
