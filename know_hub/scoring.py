"""Ranking — turn ripgrep matches into a scored, ordered result list.

Locked scoring formula (see docs/DESIGN.md §Scoring), max 23:

    score = (words_covered / total_words) * 10      # primary: word coverage
          + min(total_matches, 10) * 0.5            # frequency, capped (+5 max)
          + title_hit * 5                           # query word in H1/filename
          + heading_hit * 2                         # query word in an H2
          + mtime_bonus                             # +1 <=7d, +0.5 <=30d, else 0

Decisions:
  * Multi-word queries are split; the PRIMARY signal is distinct-word coverage
    (a doc matching 3/3 words beats one matching 1/3 with many hits).
  * Substring matching (no ``-w``) — recall over precision; the score sorts
    noise down.
  * ~20 hardcoded stopwords are dropped at split time.
  * mtime is a small always-on tie-breaker, never a penalty — old docs are
    never buried.
"""
from __future__ import annotations

# Dropped at query-split time so "how to build the app" -> ["build", "app"].
STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "how",
    "in", "is", "of", "on", "or", "the", "to", "with",
})
