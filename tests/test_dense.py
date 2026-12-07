import pytest

from backend.bm25 import search_bm25
from backend.dense import windows
from tests.retrieval_queries import KEYWORD_QUERIES, PARAPHRASE_QUERIES, hit_rate


def test_long_chunk_is_split_into_windows_with_context():
    chunk = {"title": "T", "heading": "H", "text": "\n".join(["w"] * 1000)}
    words = lambda t: len(t.split())  # fake tokenizer: one token per word
    pieces = windows(chunk, words)
    assert len(pieces) > 1
    assert all(p.startswith("T. H. ") for p in pieces)
    assert sum(p.count("w") for p in pieces) == 1000  # nothing lost


@pytest.mark.model
def test_dense_beats_keywords_on_paraphrases():
    from backend.dense import search_dense
    assert hit_rate(search_dense, KEYWORD_QUERIES) >= 6 / 7
    dense = hit_rate(search_dense, PARAPHRASE_QUERIES)
    assert dense >= 0.8
    assert dense > hit_rate(search_bm25, PARAPHRASE_QUERIES)


@pytest.mark.model
def test_dense_kind_filter():
    from backend.dense import search_dense
    hits = search_dense("activation force too high", k=4, kinds={"sop", "reg"})
    assert len(hits) == 4
    assert {c["kind"] for c, _ in hits} <= {"sop", "reg"}
    assert len({c["id"] for c, _ in hits}) == 4  # windows of one chunk are merged
