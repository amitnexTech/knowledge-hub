# know-hub — Design Specification, architecture, locked decisions

The single source of truth for know-hub's design.

**Status:** REFERENCE

Every decision below was discussed and locked one at a time across a multi-session
design conversation (Claude + Kiro + Amit), following the same deliberate
"understand → lock → next" method used to build trailmem.

Naming: repo `knowledge-hub` · Python package `know_hub` · binary `kh-search` ·
MCP tools `kh_search` / `kh_read` / `kh_list` · CLI `kh-search init/new/lint`.

---

## 1. Why this exists

Heavy documentation MCP servers eagerly load *all* their
tool schemas into every session's cold prefix — ~30k tokens for a 20-tool
server — even when an agent only ever uses ~2 of them (search + read). The
unused ~27k of schema is paid every single session.

know-hub's goal: expose **only the few tools actually used**, so the unused
schema never loads. But — critically — the replacement must *also* avoid
full-file loads. A docs corpus is large (the origin project's `docs/` was 48
files / ~10,700 lines / 836 KB); a naive `Read` pulls a whole file every time.
So know-hub returns **ranked snippets** (search) and **sections** (read), never
a whole file unless it's small.

Result: **3 MCP tools (~850 schema tokens) + CLI commands (0 tokens)** versus
20 tools / ~30k — roughly a 35× reduction.

---

## 2. Data model & implementation style

- **Data model = per-project-on-disk** (the "OK/graphify" family), NOT a global
  database (the "trailmem" family). The docs live in the project's own `docs/`
  folder. This is why path-resolution is CWD-based, not a global `project`
  parameter as its primary key.
- **Implementation style = trailmem-like:** FastMCP, Python, stdio, a small
  focused tool surface. "trailmem-like" means the *implementation style*, not
  copying trailmem's global-DB path resolution.
- **Stateless.** No index, no database, no cache. Search is `ripgrep` at query
  time — a sub-MB corpus scans in single-digit milliseconds, so an index buys
  imperceptible speed while costing startup delay, staleness bugs, and
  maintenance code. `ripgrep` is the matcher; a ~30-line Python layer is the
  ranker.

---

## 3. Setup (LOCKED)

1. **Root resolution** (verified empirically with a probe server under both
   Claude Code and Kiro):
   - `project` argument (optional escape hatch, rarely used) →
   - walk up from `os.getcwd()` to the nearest directory containing `docs/`
     (the default) →
   - nothing found → a clear error telling the user to launch from the project
     or pass `project`.
   - `--root` arg and a `DOCS_SEARCH_ROOT` env var were considered and
     **dropped as redundant** — both agents spawn the server with the agent's
     launch directory as CWD, so the walk-up works for both.
   - **`$PWD` is NOT set** in the server process — always use `os.getcwd()`.
2. **Marker = `docs/` itself.** No extra dotfile. (Reversible: an explicit
   marker for per-project config could be added later with a one-line change.)
3. **Registration:** both agents register zero-args, in their native location —
   Claude Code in project `.mcp.json`, Kiro in user-level
   `~/.kiro/settings/mcp.json`.
4. **Static tool signatures** (same schema every session), not dynamic.
5. **Scope = `docs/**` (recursive) + project-root top-level `*.md`**
   (non-recursive, so README.md etc. are searchable without sweeping `apps/`
   or build trees).
6. **File filter = `*.md` only.** No `.txt`/`.pdf` (a PDF would force a
   pdftotext extraction step, breaking the stateless-ripgrep design; trivial
   to extend later if ever needed).

---

## 4. The three MCP tools (LOCKED)

### 4.1 `kh_search(query, scope=None, limit=5, project=None)`

Pipeline:
1. resolve root (§3) — plus `scope` narrows to a subfolder of `docs/`.
2. split `query` into words; drop ~20 stopwords.
3. **one** ripgrep pass, multiple `-e word` patterns, case-insensitive, `*.md`
   (the JSON output attributes each hit to a pattern — no N-scans).
4. group hits by file → per-doc word-coverage + match counts.
5. score (§5) → sort → top-`limit`.
6. per result: best snippet + outgoing `[[links]]` + incoming linked-by.
7. return the ranked list.

Multi-word queries were the critical gap: a literal-phrase ripgrep of
`"download resume bug"` returns zero. The fix is per-word matching with
**distinct-word coverage** as the primary ranking signal.

### 4.2 `kh_read(path, section=None, project=None)`

Every response opens with a compact metadata header:

    -- apps/jarvis-monitor.md (8 KB, modified 2026-07-18) --
    Sections: Overview | Features | Build | Resume/unpause bug | Roadmap
    Links-to: [[jarvis-ui]], [[cookbook/qt6-qml-build-recipe]]
    Linked-by: [[index]], [[apps-summary]]

Behaviour:

| Case | Response |
|------|----------|
| small doc, no `section` | full content + header |
| any doc, `section` given | that section only (case-insensitive **substring** match on the H2 text; content until the next same/higher heading) |
| **large doc (>15 KB), no `section`** | header + sections list + each section's first line + a "use section=" hint — **not** the full content (a 45 KB doc is ~11k tokens; this is the burn we're avoiding) |
| `section` not found | error + the list of available sections (one-round-trip retry) |

One section per call — multi-section was rejected (parallel calls cover it;
comma-parsing invites heading-with-comma edge cases). No ripgrep needed inside:
pathlib read + a heading regex; linked-by reuses the shared reverse-map.

### 4.3 `kh_list(scope=None, project=None)`

An enriched **catalog**, not a plain tree — grouped by folder, each file shown
as `name [STATUS] purpose-line`. STATUS and purpose come free from the format
standard (§6), grepped directly (see the implementation note below).

Every catalog opens with a one-line **health header** — a "thermometer" in the
spirit of trailmem's welcome stats:

    docs/: 48 files · 3 orphans · 2 missing-status · 1 broken-link
    apps/ (20 files)
      jarvis-monitor.md  [v0.2 COMPLETE]  System monitor: process table, graphs
      ...

`kh_list()` = full catalog; `scope="apps"` = one folder; `docs/` missing →
error + "run kh-search init".

**Implementation note (important):** do NOT read "the first N lines" to find
the Status/purpose. Because the format standard guarantees a `**Status:**`
line, **grep the patterns directly** — one ripgrep pass with `-e "^# "` (H1) and
`-e "^\*\*Status:\*\*"`, plus the line right after each H1 (purpose). Line
position becomes irrelevant. A doc with no Status match shows `[no status]` (a
visible red flag) and lint catches it — the same grep serves both tools.

**Consistency requirement:** `kh_list`'s health counts and `kh-search lint`
MUST come from **one shared** grep + reverse-map function, never two code paths
— otherwise the header and the lint report can disagree and trust breaks.

---

## 5. Scoring formula (LOCKED)

    score = (words_covered / total_words) * 10      # primary — word coverage, max 10
          + min(total_matches, 10) * 0.5            # frequency, capped at +5
          + title_hit * 5                           # a query word in H1 / filename
          + heading_hit * 2                         # a query word in an H2
          + mtime_bonus                             # +1 (<=7d), +0.5 (<=30d), else 0
    # maximum possible = 23

Rationale:
- **Coverage dominates (max 10)** — the primary signal; nothing else alone
  outranks a better-covered doc.
- **Frequency is capped (max +5)** — so a changelog with 50 hits doesn't bury a
  focused 3/3-coverage doc.
- **Title 5 > heading 2** — strong disambiguation without overriding relevance.
- **mtime max +1** — a pure tie-breaker, never a penalty. Old docs are never
  buried by age; every search scans the whole corpus.
- **Matching is substring** (no `-w`): "monitor" should also hit "monitoring".
  The noise ("bug" also hitting "debug") is pushed down by scoring, not
  filtered out — recall over precision.

The real burial risk is **vocabulary drift** (searching "resume" when the doc
says "unpause"), not age. Mitigations: the connections shown in every result
(a linked doc surfaces even with zero word-overlap), substring matching, agent
retry, and the co-design principle (§6).

---

## 6. The doc-format standard — "Jarvis Doc Format" (LOCKED)

The backbone that makes every tool's signals reliable. Kiro's framing: this is
a **"doc API contract"** — structure guarantees every search signal extracts
reliably. Search and doc-format are co-designed: the formula reads exactly what
the format guarantees.

1. **H1 = `# Official Name — keywords/aliases`** (em-dash separator). The
   alias part means a search for "task manager" fires `title_hit` even if the
   official name is "System Monitor" — the frontmatter alias benefit, for free.
2. **A 1–2 line purpose** immediately after the H1 — the source for snippets
   and `kh_list` previews.
3. **One `**Status:**` line**, from a FIXED 6-value vocabulary:
   `v0.X COMPLETE` | `CODE WRITTEN — NOT BUILT` | `IN PROGRESS` |
   `LOCKED — TO BE BUILT` | `DRAFT` | `REFERENCE`.
   (`REFERENCE` covers evergreen cookbook/architecture docs, keeping
   "every doc has a Status" lintable.) This is a greppable, single-source
   status — the frontmatter status benefit without YAML or staleness.
4. **H2 headings in searchable words** (`## Resume/unpause bug`, not
   `## Issue #3`) — makes `heading_hit` and `kh_read(section=...)` meaningful.
5. **Inline `[[links]]`** where there is context — the graph builds organically.
6. **A closing `## Related` section** with **≥1 link** (optional one-liner of
   context per link). The no-orphans guarantee: even if inline links are
   forgotten, this section keeps the doc reachable, and it's trivially
   lintable.

Plus: descriptive **kebab-case filenames**; **split** docs that grow past
~15 KB.

**Frontmatter:** skipped now, but **frontmatter-ready** — if a `---` block
exists at the top of a file, parse simple `key: value` and show it in the
header; otherwise zero cost. Everything actually needed (title, size, mtime,
sections, links) already comes from the filesystem + content. Frontmatter's
real extras (status filtering, aliases, created-date) don't justify a mass
retrofit + dual-source staleness today; revisit at 100+ docs or if alias-misses
become frequent.

**Enforcement:** the `kh-search init` starter template teaches the format;
`kh-search lint` checks it; a one-time seed-phase audit brings existing docs
into line.

---

## 7. Wiki-link format (LOCKED)

Shared machinery for `kh_search` connections, `kh_read`'s header, `kh_list`'s
health counts, and `kh-search lint` — one code path so the numbers agree.

- **Target = `docs/`-relative path, NO `.md` extension.**
  - bare: `[[jarvis-ui]]` → `docs/jarvis-ui.md`
  - path-qualified: `[[apps/jarvis-monitor]]` → `docs/apps/jarvis-monitor.md`
  - (Both forms occur naturally in real docs — bare for convenience,
    path-qualified for precision.)
- **Optional, allowed not required** (Obsidian-compatible): `[[target|display]]`,
  `[[target#section]]`.
- **Extraction regex: `\[\[([^\]|#]+)`** — captures the target before `|` or `#`.
- **Resolution:**
  - contains `/` → treat as `docs/`-relative; check `docs/{target}.md` directly.
  - bare (no `/`) → find `{target}.md` anywhere in the tree:
    1 match → resolved; 2+ → lint "ambiguous, path-qualify" warning; 0 → broken.
- **Banned (lint error):** an `.md` extension in a link (`[[jarvis-ui.md]]`);
  bare display text with no real target (placeholder links like `[[wikilink]]`).
- **Code is not linkage:** fenced ``` blocks, inline backtick spans, and
  4-space-indented code lines are stripped **before** extraction — docs about
  the link format (like this one) carry example links in code, and they must
  never count as real links.
- **Build note:** the reverse-map must **normalize** every link to its
  canonical full-path form (bare name → resolved path), so one doc = one node.
  Otherwise linked-by counts split across forms — the likely cause of a
  `backlinkCount=0` anomaly we observed in one heavy docs server we evaluated.

---

## 8. CLI subcommands — Groups B–H (LOCKED)

The 20 tools of the heavy documentation server we evaluated fall into groups
A–H. Group A (search/read/list) became the three MCP tools. The rest:

- **B — write/mutate:** **DROP.** Native Edit/Write handle doc editing
  (single-user, no CRDT needed). **One exception, as a CLI command:**
  `kh-search new <name> [--scope <folder>]` scaffolds a new doc from the
  format-standard template (native Write can't guarantee the format). NOT an
  MCP tool.
- **C — link-graph / lint:** **KEEP, as the CLI `kh-search lint`.** Checks the 6
  format rules + link rules: H1 exists; purpose line after H1; Status line
  present; Status value in the 6-vocabulary; searchable H2s (soft warning);
  `## Related` exists; ≥1 link in Related; no orphans (no inbound link
  anywhere); no broken links (a link whose target `.md` doesn't exist). Per-file
  ✓/⚠/✗ + a summary line. Same ripgrep + reverse-map path as `kh_list`.
- **D — version history:** **DROP** (the repo is git-tracked; history / restore /
  checkpoint all overlap git).
- **E — GitHub sync / conflicts:** **DROP** (single-user, no team, no push).
- **F — skills management:** **DROP** (skills live in `.claude/skills`).
- **G — preview / meta:** **DROP** (no use-case).
- **H — workflow:** **DROP** (no trigger).

Everything occasional is a CLI subcommand precisely because a once-in-a-while
action must not cost schema tokens every session — the same reasoning that made
`init` a CLI command rather than an MCP tool.

**Post-v0.1 additions (same principle — occasional, so CLI, never MCP):**
`kh-search doctor` (environment + registration health check, including that
every registered launch command still exists) and `kh-search uninstall --yes`
(remove know-hub's MCP registrations; dry run by default). Details in
[[implementation-notes]].

---

## 9. Final system shape

**One binary, `kh-search`:**

- **MCP tools** (FastMCP, stdio, ~850 schema tokens):
  `kh_search(query, scope, limit, project)` ·
  `kh_read(path, section, project)` ·
  `kh_list(scope, project)` (with the health header).
- **CLI subcommands** (0 schema tokens):
  `kh-search init` · `kh-search new <name> [--scope]` · `kh-search lint` ·
  `kh-search doctor` · `kh-search uninstall`.

versus the evaluated server's 20 tools / ~30k tokens. All stateless: ripgrep +
pathlib
+ FastMCP, no index.

---

## 10. Build plan

The reference implementation to mirror structurally is **trailmem**
(`/home/amit/trailmem`, a ~281-line MCP server): `pyproject.toml` (hatchling),
a package directory, `tests/`, `docs/`, and the standard OSS files
(README, LICENSE, SECURITY, CONTRIBUTING). Local agent config (CLAUDE.md,
AGENTS.md, `.claude/`, `.mcp.json`) stays machine-local, out of the repo.

Module map (implemented in v0.1):
- `know_hub/resolve.py` — root resolution (§3)
- `know_hub/links.py` — wiki-link extraction/resolution + reverse-map (§7)
- `know_hub/scoring.py` — the ranking formula (§5)
- `know_hub/docformat.py` — format parser + the ONE shared health scan (§4.3/§6)
- `know_hub/mcp_server.py` — the three MCP tools (§4)
- `know_hub/cli.py` + `know_hub/commands/` — init / new / lint (§8)

Build-session decisions and verification results are recorded in
[[implementation-notes]].

After the build: a **seed-phase** audit of any existing docs to the format
standard, then run `kh-search lint` and fix orphans / missing-status /
placeholder-links.

## Related

- [[index]] — docs home for this repo
