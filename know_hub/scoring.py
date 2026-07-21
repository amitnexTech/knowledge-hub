"""Ranking — turn ripgrep matches into a scored, ordered result list.

Locked scoring formula (see docs/DESIGN.md §5), max 23:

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

import re
import time

# Dropped at query-split time so "how to build the app" -> ["build", "app"].
STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "how",
    "in", "is", "of", "on", "or", "the", "to", "with",
})

_WORD_RE = re.compile(r"[a-z0-9][a-z0-9_-]*")

DAY = 86400.0


def split_query(query: str) -> list[str]:
    """Lowercase words minus stopwords, order kept, duplicates dropped."""
    words = []
    for w in _WORD_RE.findall(query.lower()):
        if w not in STOPWORDS and w not in words:
            words.append(w)
    return words


def mtime_bonus(mtime: float, now: float | None = None) -> float:
    age = (now if now is not None else time.time()) - mtime
    if age <= 7 * DAY:
        return 1.0
    if age <= 30 * DAY:
        return 0.5
    return 0.0


def score(
    total_words: int,
    words_covered: int,
    total_matches: int,
    title_hit: bool,
    heading_hit: bool,
    mtime: float,
    now: float | None = None,
) -> float:
    """The locked formula. ``total_words`` must be >= 1."""
    return (
        (words_covered / total_words) * 10
        + min(total_matches, 10) * 0.5
        + (5 if title_hit else 0)
        + (2 if heading_hit else 0)
        + mtime_bonus(mtime, now)
    )
