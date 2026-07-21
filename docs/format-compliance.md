# Format Compliance — what happens when a doc breaks the rules, degradation, enforcement

How know-hub behaves when a doc does not follow the Jarvis Doc Format: search,
read, and list keep working (graceful degradation), while `kh-search new` and
`kh-search lint` are the tools that actively keep docs compliant.

**Status:** REFERENCE

## The concern

The whole system leans on the six-rule doc format (see [[usage]] and [[DESIGN]]).
A fair worry: *if a doc doesn't follow those rules, does know-hub simply stop
working on it?*

**No.** The format is a **quality contract, not a survival requirement.** A
non-compliant doc is still found, still readable, still listed — it just ranks
lower and loses some connections. The tools **degrade gracefully; they never
crash on a malformed doc.** This is deliberate: real corpora always contain
messy, half-written, or legacy files, and the tools must stay useful across all
of them.

## Two layers: tolerance and enforcement

know-hub separates *running on imperfect docs* from *keeping docs healthy*.

- **Layer 1 — tolerance (runtime).** The three MCP tools tolerate any doc.
  Missing signals only cost ranking quality or connections, never a failure.
- **Layer 2 — enforcement (tooling).** [[usage]]'s housekeeping commands drive
  compliance: `kh-search new` starts every doc compliant, and `kh-search lint`
  reports every violation. Enforcement lives here, not in the runtime path.

## What each broken rule actually costs

Every row below degrades; none of them break the tools.

| Rule not followed | What is lost | Tool still works? |
|-------------------|--------------|-------------------|
| No H1 with aliases | `title_hit` (+5) never fires → the doc ranks lower | Yes — still searchable/readable |
| No purpose line | Catalog shows no description; search falls back to a best-match snippet | Yes |
| No `**Status:**` line (or a value outside the vocabulary) | Shown as `[no status]`; counts toward `missing-status` in the health header | Yes |
| Vague H2 headings | `heading_hit` (+2) and `kh_read(section=...)` become weak | Yes |
| No inline `[[links]]` | Empty connections; the doc may become an orphan | Yes |
| No `## Related` section | Orphan risk (nothing links in) | Yes |

The realistic failure mode is not a crash — it is **vocabulary drift**: a doc
that says "unpause" won't surface for a search of "resume". The mitigations are
the wiki-link connections shown in every result, substring matching, and the
format's synonym-friendly H1 aliases.

## How degradation looks in practice

A doc that violates *all six rules* — no H1, no purpose, no Status, no
headings, no links — behaves like this:

- `kh_list` — the catalog renders; the broken doc appears with a `[no status]`
  tag and contributes to the orphan / missing-status counts in the health
  header. No error.
- `kh_search` — the doc is still matched and ranked (just lower, since it earns
  no title/heading bonus). Its content is fully searchable.
- `kh_read` — the full content is returned; the header simply shows
  `Sections: none` and empty link lists.

The health header and `kh-search lint` come from **one shared scan** (see
[[implementation-notes]]), so what the catalog flags and what lint reports can
never disagree.

## Enforcement: keeping docs compliant

Because the runtime tolerates anything, compliance is kept by two commands:

- **`kh-search new <name> [--scope <folder>]`** scaffolds a doc that already
  satisfies every rule: a keyword H1, a purpose line, `**Status:** DRAFT`, an
  `## Overview`, and a `## Related` block. Always create docs this way so they
  start compliant.
- **`kh-search lint`** checks every rule and prints per-file `✓ / ⚠ / ✗` plus a
  summary, and exits non-zero when there are errors (useful in a pre-commit
  hook or CI). It catches: missing H1, missing/invalid Status, missing
  `## Related`, orphans, broken links, and placeholder links.

Recommended workflow: **author with `new`, check with `lint` periodically**,
and treat a nonzero orphan / missing-status / broken-link count in `kh_list` as
the cue to run lint.

## Known rough edge

A freshly created doc is an **orphan until something links to it** — `kh-search
new` cannot know which existing doc should reference it, so `lint` will warn
about the new file until you add an inline `[[link]]` (or a `## Related` entry)
from a doc that belongs upstream of it. This is expected, not a bug; it is the
no-orphans rule doing its job.

## Related

- [[usage]] — the six format rules and the housekeeping commands
- [[DESIGN]] — the locked design, including why the format is a contract
- [[implementation-notes]] — the shared-scan health/lint code path
- [[troubleshooting]] — what to do about lint errors
- [[index]]
