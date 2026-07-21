---
name: know-hub
description: Look up project documentation via the know-hub MCP tools (kh_search, kh_read, kh_list), and author docs/ files that rank well. Use when you need to find project docs, are writing or updating a doc in docs/, or kh-search lint reports errors.
---

# know-hub — searching and writing this project's docs

know-hub serves the project's `docs/` folder (plus root-level `*.md`) over
three MCP tools. It is **stateless** — every result comes from a live ripgrep
scan, so a doc you just saved is immediately searchable. Nothing to index,
nothing to refresh.

## Reading docs

Prefer this order; never read a whole large file when a section will do.

1. **`kh_list()`** — start here in an unfamiliar project. Returns every doc as
   `name [STATUS] purpose`, grouped by folder, plus a one-line health header
   (files / orphans / missing-status / broken-links).
2. **`kh_search(query)`** — 2–4 plain content words (e.g. `"resume bug
   monitor"`). Ranking rewards **distinct-word coverage** first, then title and
   heading hits, then recency. Results are ranked snippets with each doc's
   `links-to` / `linked-by` — follow those links; they are the doc graph.
3. **`kh_read(path, section=...)`** — `path` is `docs/`-relative, `.md`
   optional (`"usage"`, `"apps/monitor"`). `section` matches an H2 title by
   case-insensitive substring. Docs over 15 KB return a preview plus a section
   list instead of content — pick a section and call again.

All three accept `project=<abs path>` if the server was launched outside the
target project; normally omit it.

## Writing docs — the format contract

Do not hand-create doc files. Scaffold, fill, then lint:

```sh
kh-search new <kebab-name> [--scope <subfolder>]   # compliant skeleton
kh-search lint                                     # check the whole corpus
```

The template is self-documenting — each section carries an HTML comment
stating what to write and why it affects ranking. The six rules it encodes:

1. H1 = `Official Name — keywords/aliases` (em-dash, search-rich).
2. 1–2 line purpose immediately after the H1.
3. One `**Status:**` line; value from: `v0.X COMPLETE` · `CODE WRITTEN — NOT
   BUILT` · `IN PROGRESS` · `LOCKED — TO BE BUILT` · `DRAFT` · `REFERENCE`.
4. Searchable H2 headings (words someone would grep for).
5. Inline wiki-links where related docs are mentioned.
6. Closing `## Related` section with at least one link.

Wiki-links: `[[target]]` where target is the `docs/`-relative path **without
`.md`** — bare `[[usage]]` or path-qualified `[[apps/monitor]]`; optional
`[[target|display]]` and `[[target#section]]`. Never put `.md` inside a link.
Links inside code blocks, inline code, and HTML comments are ignored.

A non-compliant doc still works (tools degrade, never crash — it just ranks
lower and shows lint flags); fix findings with `kh-search lint` output.

## CLI housekeeping (terminal, zero schema cost)

| Command | When |
|---------|------|
| `kh-search init` | First-time setup of a project's `docs/` + registration snippet. |
| `kh-search doctor` | Tools missing / server not connecting — checks ripgrep, docs root, registrations. |
| `kh-search uninstall [--yes]` | Remove MCP registrations (dry run without `--yes`). |

If the `kh_*` tools are absent from the session, run `kh-search doctor` and
see `docs/troubleshooting.md` in the know-hub repo.
