"""The MCP server — exposes the three always-on tools over stdio (FastMCP).

Locked tool surface (see docs/DESIGN.md §4). ~850 schema tokens total,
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
        broken-link). Status + purpose come from the format standard.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from know_hub import docformat, links, scoring
from know_hub.resolve import DocsRootNotFound, resolve_docs_root

LARGE_DOC_BYTES = 15 * 1024

mcp = FastMCP("know-hub")


def _scoped_dir(docs: Path, scope: str | None) -> Path:
    if not scope:
        return docs
    sub = (docs / scope).resolve()
    if not sub.is_dir() or not sub.is_relative_to(docs.resolve()):
        raise DocsRootNotFound(f"scope '{scope}' is not a folder under {docs}")
    return sub


@dataclass
class _Hit:
    path: Path
    words: set[str] = field(default_factory=set)
    matches: int = 0
    title_hit: bool = False
    heading_hit: bool = False
    snippet: str = ""
    snippet_words: int = 0


def _ripgrep(words: list[str], paths: list[Path]) -> list[dict]:
    """One rg pass, JSON events, case-insensitive, one -e per word."""
    rg = shutil.which("rg")
    if not rg:
        raise RuntimeError(
            "ripgrep (rg) not found on PATH — install it "
            "(apt install ripgrep / brew install ripgrep)."
        )
    cmd = [rg, "--json", "-i", "--glob", "*.md", "-F"]
    for w in words:
        cmd += ["-e", w]
    cmd += [str(p) for p in paths]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode not in (0, 1):  # 1 = no matches, fine
        raise RuntimeError(f"ripgrep failed: {proc.stderr.strip()}")
    return [json.loads(line) for line in proc.stdout.splitlines() if line]


def _collect_hits(words: list[str], docs: Path, scope: str | None) -> dict[Path, _Hit]:
    search_paths: list[Path] = [_scoped_dir(docs, scope)]
    if not scope:  # project-root top-level *.md ride along only in full scope
        search_paths += sorted(docs.parent.glob("*.md"))
    hits: dict[Path, _Hit] = {}
    for ev in _ripgrep(words, search_paths):
        if ev.get("type") != "match":
            continue
        data = ev["data"]
        path = Path(data["path"]["text"])
        line = data["lines"]["text"].rstrip("\n")
        hit = hits.setdefault(path, _Hit(path=path))
        line_words = {m["match"]["text"].lower() for m in data["submatches"]}
        hit.words |= line_words
        hit.matches += len(data["submatches"])
        if line.startswith("# "):
            hit.title_hit = True
        elif line.startswith("##"):
            hit.heading_hit = True
        elif len(line_words) > hit.snippet_words:
            hit.snippet, hit.snippet_words = line.strip(), len(line_words)
    for hit in hits.values():  # filename hits count as title hits + coverage
        stem = hit.path.stem.lower()
        for w in words:
            if w in stem:
                hit.title_hit = True
                hit.words.add(w)
    return hits


def _fmt_links(names: list[str]) -> str:
    """Canonical paths -> display form: docs-relative, no .md ([[apps/monitor]])."""
    shown = []
    for n in names:
        rel = n.removeprefix("docs/").removesuffix(".md")
        shown.append(f"[[{rel}]]")
    return ", ".join(shown) or "none"


@mcp.tool()
def kh_search(query: str, scope: str | None = None, limit: int = 5,
              project: str | None = None) -> str:
    """Search the project's docs/ (ranked snippets, not whole files).

    query: plain words, e.g. "resume bug monitor". scope: optional docs/
    subfolder. limit: max results (default 5).
    """
    try:
        docs = resolve_docs_root(project)
        words = scoring.split_query(query)
        if not words:
            return "Query contained only stopwords — add a content word."
        hits = _collect_hits(words, docs, scope)
    except (DocsRootNotFound, RuntimeError) as e:
        return f"Error: {e}"
    if not hits:
        return f"No matches for {words} under {docs}. Try fewer/other words."

    graph = links.build_link_graph(docs)
    now = time.time()

    def _score(h: _Hit) -> float:
        return scoring.score(len(words), len(h.words), h.matches, h.title_hit,
                             h.heading_hit, h.path.stat().st_mtime, now)

    ranked = sorted(hits.values(), key=_score, reverse=True)[:max(1, limit)]

    out = [f"{len(hits)} doc(s) matched {words}; top {len(ranked)}:"]
    for i, h in enumerate(ranked, 1):
        canon = links.canonical(h.path, docs)
        out.append(f"\n{i}. {canon}  (score {_score(h):.1f}, "
                   f"{len(h.words)}/{len(words)} words, {h.matches} matches)")
        if h.snippet:
            out.append(f"   > {h.snippet[:200]}")
        out.append(f"   links-to: {_fmt_links(graph.outgoing.get(canon, []))}"
                   f" · linked-by: {_fmt_links(graph.incoming.get(canon, []))}")
    return "\n".join(out)


def _resolve_doc_path(docs: Path, path: str) -> Path:
    """Accept docs-relative or project-relative, with or without .md."""
    rel = path.strip().lstrip("/")
    root = docs.parent
    for base in (docs, root):
        for cand in (base / rel, base / f"{rel}.md"):
            resolved = cand.resolve()
            if resolved.is_file() and resolved.is_relative_to(root.resolve()):
                return resolved
    raise FileNotFoundError(
        f"'{path}' not found under {docs} or the project root. "
        "Use kh_list to see available docs."
    )


def _header(path: Path, docs: Path, meta: docformat.DocMeta,
            graph: links.LinkGraph) -> str:
    canon = links.canonical(path, docs)
    kb = path.stat().st_size / 1024
    day = time.strftime("%Y-%m-%d", time.localtime(path.stat().st_mtime))
    return "\n".join([
        f"-- {canon} ({kb:.0f} KB, modified {day}) --",
        f"Sections: {' | '.join(meta.sections) or 'none'}",
        f"Links-to: {_fmt_links(graph.outgoing.get(canon, []))}",
        f"Linked-by: {_fmt_links(graph.incoming.get(canon, []))}",
    ])


def _section_slice(text: str, meta: docformat.DocMeta, section: str) -> str | None:
    """The matching H2's content, up to the next H1/H2. None if no H2 matches."""
    want = section.lower()
    target = next((s for s in meta.sections if want in s.lower()), None)
    if target is None:
        return None
    lines = text.splitlines()
    start = next(i for i, l in enumerate(lines) if l.strip() == f"## {target}")
    end = len(lines)
    for j in range(start + 1, len(lines)):
        if lines[j].startswith("# ") or lines[j].startswith("## "):
            end = j
            break
    return "\n".join(lines[start:end]).rstrip()


def _section_previews(text: str, meta: docformat.DocMeta) -> str:
    lines = text.splitlines()
    out = []
    for sec in meta.sections:
        idx = next((i for i, l in enumerate(lines) if l.strip() == f"## {sec}"), None)
        first = ""
        if idx is not None:
            first = next((l.strip() for l in lines[idx + 1:] if l.strip()), "")
        out.append(f"## {sec}\n   {first}")
    return "\n".join(out)


@mcp.tool()
def kh_read(path: str, section: str | None = None, project: str | None = None) -> str:
    """Read one doc, or one section of it (pass a substring of the H2 title).

    Large docs (>15 KB) without a section return a preview + section list —
    pass section= to get content.
    """
    try:
        docs = resolve_docs_root(project)
        f = _resolve_doc_path(docs, path)
    except (DocsRootNotFound, FileNotFoundError) as e:
        return f"Error: {e}"
    text = f.read_text(encoding="utf-8", errors="replace")
    meta = docformat.parse_doc(text)
    header = _header(f, docs, meta, links.build_link_graph(docs))

    if section:
        body = _section_slice(text, meta, section)
        if body is None:
            return (f"{header}\n\nError: no section matching '{section}'. "
                    f"Available: {' | '.join(meta.sections) or 'none'}")
        return f"{header}\n\n{body}"

    if f.stat().st_size > LARGE_DOC_BYTES:
        return (f"{header}\n\nLarge doc — full content withheld. Sections:\n\n"
                f"{_section_previews(text, meta)}\n\n"
                f'Call kh_read(path, section="<name>") for one section.')
    return f"{header}\n\n{text.rstrip()}"


@mcp.tool()
def kh_list(scope: str | None = None, project: str | None = None) -> str:
    """Catalog of all docs: name [STATUS] purpose, grouped by folder, with a
    one-line health header (files / orphans / missing-status / broken-links)."""
    try:
        docs = resolve_docs_root(project)
        _scoped_dir(docs, scope)  # validate early
    except DocsRootNotFound as e:
        return f"Error: {e} — run 'kh-search init' to create docs/."
    health = docformat.corpus_health(docs)

    by_folder: dict[str, list[str]] = {}
    for canon, meta in sorted(health.metas.items()):
        rel = Path(canon)
        folder = rel.parent.as_posix()
        if scope and not (folder == f"docs/{scope}" or folder.startswith(f"docs/{scope}/")):
            continue
        if docformat.status_valid(meta.status):
            status = f"[{meta.status}]"
        else:  # root *.md are format-exempt: no red flag for them
            status = "[no status]" if canon.startswith("docs/") else ""
        purpose = (meta.purpose or "").strip()
        by_folder.setdefault(folder, []).append(
            "  " + "  ".join(x for x in (rel.name, status, purpose[:80]) if x)
        )

    out = [health.header()]
    for folder, rows in sorted(by_folder.items()):
        label = "(project root)" if folder == "." else f"{folder}/"
        out.append(f"\n{label} ({len(rows)} file{'s' if len(rows) != 1 else ''})")
        out.extend(rows)
    if len(out) == 1:
        out.append(f"\nNo docs found{f' in scope {scope!r}' if scope else ''}.")
    return "\n".join(out)


def main() -> None:
    """Entry point for the MCP server (``python -m know_hub.mcp_server``)."""
    mcp.run()


if __name__ == "__main__":
    main()
