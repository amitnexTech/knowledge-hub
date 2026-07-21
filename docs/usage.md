# Usage — searching, reading, listing, and writing docs

Day-to-day use of know-hub: the three MCP tools an agent calls, and how to
author docs so those tools find the right thing.

**Status:** REFERENCE

## The three MCP tools

An agent uses these; you rarely call them by hand. All three take an optional
`project` path — omit it and the server resolves `docs/` from its launch
directory.

### kh_search — find the right doc

`kh_search(query, scope=None, limit=5, project=None)`

Pass plain words, not a phrase. The query is split into words (stopwords
dropped) and matched independently, so `"resume bug monitor"` works even
though no single line contains all three. Ranking favours **distinct-word
coverage** first, then frequency, then title/heading hits. Each result carries
a snippet plus its outgoing and incoming wiki-links, so a related doc surfaces
even with zero word overlap.

- `scope="apps"` narrows to `docs/apps/`.
- `limit` caps results (default 5).

### kh_read — read a doc or one section

`kh_read(path, section=None, project=None)`

Every response opens with a metadata header (path, size, mtime, section list,
links-to, linked-by).

- No `section` on a small doc → full content.
- `section="resume"` → only the matching `## ` section (case-insensitive
  substring on the heading), up to the next heading.
- A doc **larger than 15 KB** with no section returns a **preview** — the
  header, section list, and each section's first line — not the full text.
  Pass a `section` to read the part you want. This is the token burn know-hub
  exists to avoid.

### kh_list — the catalog

`kh_list(scope=None, project=None)`

An enriched, folder-grouped catalog — `name [STATUS] purpose` per doc — with a
one-line health header up top:

```
docs/: 6 files · 1 orphan · 0 missing-status · 0 broken-links
```

`scope="apps"` lists just that folder. A `[no status]` tag or a nonzero
orphan/broken-link count is a visible red flag; `kh-search lint` explains it.

## Writing docs that search well

know-hub's search quality depends on a light format — the **Jarvis Doc
Format**. `kh-search new <name>` scaffolds a compliant doc; `kh-search lint`
checks every rule. The six rules:

1. **H1 with aliases:** `# System Monitor — task manager, process viewer`.
   The alias part (after the em-dash) makes a search for "task manager" hit
   the title even though the official name differs.
2. **A one- or two-line purpose** right after the H1 — this is what snippets
   and `kh_list` show.
3. **One `**Status:**` line** from the fixed vocabulary: `v0.X COMPLETE` ·
   `CODE WRITTEN — NOT BUILT` · `IN PROGRESS` · `LOCKED — TO BE BUILT` ·
   `DRAFT` · `REFERENCE`.
4. **Searchable H2 headings** (`## Resume/unpause bug`, not `## Issue #3`) —
   they power both heading-match ranking and `kh_read(section=...)`.
5. **Inline `[[wiki-links]]`** where there's context — the graph builds itself.
6. **A closing `## Related`** with at least one link — the no-orphans
   guarantee.

Keep filenames kebab-case, and split a doc once it grows past ~15 KB.

A doc that does **not** follow these rules still works — it just ranks lower and
loses connections. See [[format-compliance]] for exactly what each broken rule
costs and how `new`/`lint` keep docs healthy.

## Wiki-links

- Target is the `docs/`-relative path **without** `.md`: `[[guide]]` →
  `docs/guide.md`; `[[apps/monitor]]` → `docs/apps/monitor.md`.
- A bare name is resolved anywhere in the tree; if two files share it, lint
  asks you to path-qualify.
- Optional Obsidian-style forms work: `[[target|shown text]]`,
  `[[target#section]]`.
- Never put `.md` in a link, and never leave a placeholder like `[[wikilink]]`
  — lint flags both.

## Housekeeping commands

- `kh-search new billing-flow --scope apps` — new compliant doc under a folder.
- `kh-search lint` — per-file ✓/⚠/✗ plus a summary; the same counts as
  `kh_list`'s health header.
- `kh-search doctor` — environment + registration health.
- `kh-search uninstall` — remove the MCP registrations (dry run without
  `--yes`).

## Related

- [[getting-started]]
- [[troubleshooting]]
- [[DESIGN]]
- [[index]]
