"""Hybrid search: merge the BM25 and dense rankings with reciprocal rank fusion (RRF)."""

from backend.bm25 import search_bm25
from backend.dense import search_dense

RRF_K = 60  # standard constant from the RRF paper (Cormack et al., 2009); not tuned here
POOL = 20  # how deep each ranking is read before fusing


def rrf(rankings, k=RRF_K):
    """Fuse ranked lists of chunks: score = sum over lists of 1 / (k + rank). Uses ranks only,
    so BM25 scores (0 to ~30) and cosine similarities (0 to 1) never have to be compared."""
    scores, chunks = {}, {}
    for ranking in rankings:
        for rank, chunk in enumerate(ranking, 1):
            scores[chunk["id"]] = scores.get(chunk["id"], 0) + 1 / (k + rank)
            chunks[chunk["id"]] = chunk
    return [(chunks[i], s) for i, s in sorted(scores.items(), key=lambda x: -x[1])]


def search_hybrid(query, k=5, kinds=None):
    """Return the top-k (chunk, RRF score) pairs; kinds limits the corpus, e.g. {"sop"}."""
    rankings = [[c for c, _ in search(query, k=POOL, kinds=kinds)]
                for search in (search_bm25, search_dense)]
    return rrf(rankings)[:k]
