"""Pure utilities for the validation pass (KWIC, PMI, Jaccard, Gini, tokenize, rates).

These helpers carry no analytical choices — every lexicon, regex, threshold,
and filter stays inline in the calling notebook. That keeps the validation
ground rule honest: a fresh checkout could re-run validation without ever
touching the discovery-phase notebooks.

Imported by 01_lexical.ipynb (H1, H3, H5) and 03_substrate_comparison.ipynb (H4).
Notebooks insert this directory into sys.path then `from _helpers import ...`.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from typing import Iterable, Mapping, Sequence

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

DEFAULT_STOPWORDS = frozenset(ENGLISH_STOP_WORDS) | {
    "post", "edit", "tldr", "amp", "http", "https", "www", "com",
    "im", "ive", "id", "dont", "didnt", "doesnt", "wont", "cant",
    "ll", "ve", "re", "s", "t", "m", "d",
}

_TOKEN_RE = re.compile(r"[a-z]+(?:[\-'][a-z]+)*")


def tokenize(text: str) -> list[str]:
    """Lowercase + split on word boundaries; keeps internal hyphens/apostrophes."""
    return _TOKEN_RE.findall(text.lower())


def kwic_windows(
    texts: Iterable[str], term: str, window: int = 10
) -> list[list[str]]:
    """Return ±`window` token lists around every case-insensitive match of `term`.

    Multi-word terms are matched on the lowercased token sequence.
    Each returned window excludes the matched span itself.
    """
    target = term.lower().split()
    windows: list[list[str]] = []
    n_t = len(target)
    if n_t == 0:
        return windows
    for text in texts:
        toks = tokenize(text)
        for i in range(len(toks) - n_t + 1):
            if toks[i : i + n_t] == target:
                left = toks[max(0, i - window) : i]
                right = toks[i + n_t : i + n_t + window]
                windows.append(left + right)
    return windows


def top_neighbors(
    windows: Sequence[Sequence[str]],
    top_n: int | None = 20,
    stopwords: frozenset[str] = DEFAULT_STOPWORDS,
    exclude: frozenset[str] = frozenset(),
) -> Counter:
    """Counter of neighbor tokens, minus stopwords + `exclude` (e.g. the target itself).

    Pass top_n=None to get the full distribution (used by callers that rank
    by PMI on a wider candidate pool than the freq top-N — without that,
    PMI top-N is mathematically forced to equal freq top-N).
    """
    c: Counter = Counter()
    for w in windows:
        for tok in w:
            if tok in stopwords or tok in exclude or len(tok) < 2:
                continue
            c[tok] += 1
    if top_n is None:
        return c
    return Counter(dict(c.most_common(top_n)))


def pmi(
    neighbor_counts: Counter,
    unigram_counts: Counter,
    total_tokens: int,
    smoothing: float = 1.0,
) -> dict[str, float]:
    """Laplace-smoothed PMI of each neighbor against corpus unigram baseline.

    PMI(w | target) = log( P(w in window) / P(w in corpus) ).
    Smoothing prevents -inf on rare/zero unigrams.
    """
    window_total = sum(neighbor_counts.values()) + smoothing
    out: dict[str, float] = {}
    for tok, c in neighbor_counts.items():
        p_window = (c + smoothing) / window_total
        p_corpus = (unigram_counts.get(tok, 0) + smoothing) / (total_tokens + smoothing)
        out[tok] = math.log(p_window / p_corpus)
    return out


def jaccard(a: Iterable, b: Iterable) -> float:
    """|A ∩ B| / |A ∪ B|. Returns 0.0 when both sets are empty."""
    sa, sb = set(a), set(b)
    if not sa and not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def gini(values: Sequence[float]) -> float:
    """Population Gini of a non-negative distribution.

    Returns 0 when the distribution is uniform or all-zero, 1 in the limit
    where one observation holds all the mass. Sorted-cumulative formulation;
    O(n log n).
    """
    xs = sorted(float(v) for v in values)
    n = len(xs)
    if n == 0 or sum(xs) == 0:
        return 0.0
    cum = 0.0
    for i, x in enumerate(xs, start=1):
        cum += i * x
    return (2.0 * cum) / (n * sum(xs)) - (n + 1.0) / n


def gini_of_counts(per_key_counts: dict) -> float:
    """Convenience: Gini over the values() of a {key: count} dict."""
    return gini(list(per_key_counts.values()))


def count_tokens(texts: Iterable[str]) -> int:
    """Sum of `tokenize` lengths across `texts`.

    The denominator for per-100k-token rates. Uses the same tokenization
    as KWIC and PMI, so rate normalization counts tokens the same way the
    collocate analysis does — punctuation stripped, lowercased, internal
    hyphens/apostrophes preserved.
    """
    return sum(len(tokenize(t)) for t in texts)


def rate_per_100k(hits: float, total_tokens: int) -> float:
    """Hits per 100,000 tokens. Returns 0.0 when total_tokens == 0.

    The unit-of-measure note matters: `hits` can be term occurrences,
    sentence-level matches, or post-level matches — the rate is the
    rate of *whatever the caller counted*, normalized by corpus length.
    Be explicit in the table column name.
    """
    if total_tokens <= 0:
        return 0.0
    return 100_000.0 * hits / total_tokens


def support_flag(reference_count: int, low_threshold: int = 30) -> str:
    """Return 'low' if `reference_count < low_threshold`, else 'ok'.

    Used to mark per-term rows where the *reference* (Reddit / docs) corpus
    has so few hits that per-term Jaccard / PMI / ratio calculations are
    fragile. The default threshold of 30 follows Sophia's prior-review note
    that pulse=4, substrate=6, ache=1, embodied=10 are fragile while
    skin=50, hand=170, body=268 are well-supported. Adjust per analysis.
    """
    return 'low' if reference_count < low_threshold else 'ok'


def author_concentration(per_author_counts: Mapping[str, int]) -> dict[str, float]:
    """Concentration metrics for a {author: count} distribution.

    Returns a dict with:
      - n_authors: number of authors with count > 0
      - total: sum of counts
      - top_author_share: max(count) / total (or 0 if empty)
      - gini: population Gini over the non-zero counts (0..1)

    Used by H3c (per-author origin-term concentration → Tsing's polyphony)
    and by H3d (per-cosmology author concentration → flagging single-author
    artifacts like NEON-SOUL).
    """
    nz = {a: int(c) for a, c in per_author_counts.items() if c > 0}
    total = sum(nz.values())
    if not nz or total == 0:
        return {'n_authors': 0, 'total': 0, 'top_author_share': 0.0, 'gini': 0.0}
    return {
        'n_authors': len(nz),
        'total': total,
        'top_author_share': max(nz.values()) / total,
        'gini': gini(list(nz.values())),
    }
