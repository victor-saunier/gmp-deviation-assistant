"""Hand-written retrieval test queries. Written without looking at search results, and never
taken from eval/cases/ (the held-out set must not be used to tune retrieval).

Each query maps to the citation IDs that count as a correct hit in the top 5.
"""

# Use the same words as the target passage: keyword search (BM25) should find these.
KEYWORD_QUERIES = {
    "time out of refrigeration budget 72 hours": {"SOP-007 §5.3"},
    "skip-lot reduced inspection supplier status": {"SOP-006 §5.3"},
    "culture media growth promotion": {"SOP-011 §5.5"},
    "thermal-paper printouts": {"SOP-005 §5.6"},
    "overdue equipment calibration": {"SOP-012 §5.5"},
    "shared login on a functional-testing PC": {"DEV-2024-016 §1"},
    "invalidating OOS results without proof": {"REG-FDA-WL §2.2"},
}

# Same meaning, different words: needs meaning search (embeddings).
PARAPHRASE_QUERIES = {
    "how long may pens stay outside the fridge": {"SOP-007 §5.3"},
    "workers need to be taught again after they made a mistake": {"SOP-013 §5.4"},
    "fixing a wrong entry written on a paper record": {"SOP-005 §5.3"},
    "telling the health authorities about a serious problem": {
        "SOP-002 §5.4", "REG-EUGMP-C8 §3.2"},
    "blaming a person without proof": {
        "REG-FDA-WL §2.3", "SOP-003 §5.5", "REG-EUGMP-C1 §3.2"},
}


def hit_rate(search, queries, k=5):
    """Share of queries whose top-k results contain at least one expected citation ID."""
    hits = [bool({c["id"] for c, _ in search(q, k=k)} & expected)
            for q, expected in queries.items()]
    return sum(hits) / len(hits)
