"""Keyword search over the chunks with BM25 (exact word matching, weighted by rarity)."""

import re
from functools import cache

from rank_bm25 import BM25Okapi

from backend.chunks import build_chunks

# Common words that match everywhere and only add noise to keyword scores.
# "not" and "no" are kept: "not sampled" must not match "sampled".
STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "have", "in", "is",
    "it", "its", "of", "on", "or", "that", "the", "this", "to", "was", "were", "will", "with",
    "if", "than", "then", "so"
})


def tokenize(text):
    """Lowercase words and numbers, without stopwords. No stemming: 'printout' != 'printouts'."""
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOPWORDS]


def chunk_text(chunk):
    """What gets searched: title and heading give context that the section text often lacks."""
    return f"{chunk['title']}. {chunk['heading']}. {chunk['text']}"


@cache
def _index():
    chunks = build_chunks()
    return chunks, BM25Okapi([tokenize(chunk_text(c)) for c in chunks])


def search_bm25(query, k=5, kinds=None):
    """Return the top-k (chunk, score) pairs; kinds limits the corpus, e.g. {"sop"}."""
    chunks, bm25 = _index()
    scores = bm25.get_scores(tokenize(query))
    ranked = sorted(range(len(chunks)), key=lambda i: scores[i], reverse=True)
    hits = [(chunks[i], float(scores[i])) for i in ranked
            if scores[i] > 0 and (kinds is None or chunks[i]["kind"] in kinds)]
    return hits[:k]
