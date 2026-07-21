"""Wiki-link extraction, resolution, and the reverse (linked-by) map.

This is shared machinery: kh_search connections, kh_read's header, kh_list's
health counts, and ``kh-search lint`` all go through here — one code path so
the numbers never disagree (see docs/DESIGN.md §Wiki-link format).

Locked format:
  * Link target = ``docs/``-relative path, NO ``.md`` extension.
      ``[[jarvis-ui]]``            -> docs/jarvis-ui.md        (bare)
      ``[[apps/jarvis-monitor]]``  -> docs/apps/jarvis-monitor.md  (path-qualified)
  * Optional (allowed, not required): ``[[target|display]]``, ``[[target#section]]``.
  * Extraction regex: ``\\[\\[([^\\]|#]+)`` — captures target before | or #.
  * Resolution: has "/" -> check docs/{target}.md directly; bare -> find
    {target}.md anywhere (1 = ok, 2+ = ambiguous warning, 0 = broken).
  * BANNED (lint error): ``.md`` in a link; bare display text with no real
    target (placeholder links like ``[[wikilink]]``).

BUILD NOTE: normalize every link to its canonical full-path form before
building the reverse map, so one doc = one node (else linked-by counts split —
the likely cause of the heavy docs server's backlinkCount=0 bug).
"""
from __future__ import annotations

WIKILINK_RE = r"\[\[([^\]|#]+)"
