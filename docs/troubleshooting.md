# Troubleshooting — when setup or a search misbehaves

Symptoms, causes, and fixes for the problems you actually hit setting up and
using know-hub. Start with `kh-search doctor` — it checks most of this at once.

**Status:** REFERENCE

## First step, always: doctor

```sh
kh-search doctor
```

It checks the package, ripgrep, the `mcp` framework, `docs/` resolution, both
registration locations (**including whether each registered launch command
still exists**), and corpus health. A `✗` line names the failure; the sections
below explain each.

## ripgrep not found

**Symptom:** search returns `Error: ripgrep (rg) not found on PATH`, or doctor
shows `✗ ripgrep`.

**Cause / fix:** install ripgrep and make sure `rg` is on the `PATH` the
server runs under (`apt install ripgrep`, `brew install ripgrep`, or a static
binary on `PATH`). Note a subtlety: some shells alias `rg`; the server needs
the real binary, which it finds with `shutil.which("rg")` — confirm with
`command -v rg` in a plain shell, not just an interactive one.

## The server won't connect / the tools don't appear

This is the most common class. The server can be perfect while the
*registration* is wrong. Work through these in order.

### ENOENT / "failed to start" / "could not spawn"

The `command` in the registration points at something that no longer exists —
typically a venv Python that was deleted or moved, or a relative `python` that
isn't on the agent's `PATH`.

**Fix:** use the **venv's Python by absolute path** and `-m know_hub.mcp_server`:

```json
"know-hub": {
  "command": "/abs/path/to/.venv/bin/python",
  "args": ["-u", "-m", "know_hub.mcp_server"]
}
```

`kh-search doctor` catches exactly this — it verifies the registered command
file exists, instead of assuming it does.

### A stale registration after a move or reinstall

If you moved the repo, recreated the venv, or upgraded, an old registration
can still point at the previous path. A green-looking config is not proof the
target exists.

**Fix:** re-run `kh-search init` to reprint the current snippet, update every
registration to the new absolute path, and re-run `kh-search doctor`.

### A project config silently overriding the user config

**Claude Code merges a project-level `.mcp.json` over your user-level
`~/.claude.json`.** If a project `.mcp.json` registers `know-hub` with a wrong
or dead command, it wins over a correct user-level entry — and the server
fails even though the user config looks fine.

**Fix:** when a server won't connect, check **both** files. Make the project
`.mcp.json` correct, or remove its `know-hub` block so the user-level entry
takes over. `kh-search uninstall` removes the project + Kiro entries; the
user-level `~/.claude.json` it only *reports* — remove that one with
`claude mcp remove know-hub`.

### Did you restart the agent?

Agents read MCP config at launch. After editing a registration, fully restart
Claude Code / Kiro; a running session won't pick up the change.

## "No docs/ folder found"

**Symptom:** a tool or `doctor` reports no docs root.

**Cause:** the server resolves `docs/` by walking up from its **launch
directory** (`os.getcwd()`; `$PWD` is not set in the server process). Launched
somewhere with no `docs/` above it, it finds nothing.

**Fixes:**
- Run `kh-search init` in the project to create `docs/`.
- Launch the agent from inside the project (so its CWD is at or below the
  project root).
- As an escape hatch, pass an explicit `project` path to the tool call.

## doctor shows a warning (⚠), not an error

Warnings are not failures. `⚠ no know-hub entry in …` just means that location
isn't registered — expected if you only use one agent. `⚠ orphan` in the
health line means a doc nothing links to; fix it by adding a `[[link]]` from a
related doc or from `index.md`.

## Search returns nothing useful

**Symptom:** `kh_search` finds no docs, or misses the doc you know exists.

**Causes and fixes:**
- **Only stopwords in the query** ("how to the") → add a content word.
- **Vocabulary drift** — you searched `resume` but the doc says `unpause`.
  know-hub uses substring matching and always shows linked docs to soften
  this, but it can't read minds. Try a synonym, or open a nearby doc via its
  links. Better long-term fix: add the alias to the doc's **H1** (rule 1 in
  [[usage]]) so the term becomes searchable.
- **Wrong scope** — `scope="apps"` only searches `docs/apps/`. Drop it to
  search everything.
- **The file isn't `.md`** — know-hub only indexes markdown. `.txt`/`.pdf` are
  out of scope by design.

## lint reports errors on a doc

Each `✗`/`⚠` line names the exact rule (missing Status, no `## Related`,
broken link, orphan, …). The rules and how to satisfy them are in [[usage]]
("Writing docs that search well"); the rationale is in [[DESIGN]]. Root-level
`*.md` files like `README.md` are intentionally exempt — they're searchable
but not held to the format.

## Related

- [[getting-started]]
- [[usage]]
- [[index]]
