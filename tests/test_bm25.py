from backend.bm25 import search_bm25, tokenize
from backend.search import main
from tests.retrieval_queries import KEYWORD_QUERIES, hit_rate


def test_tokenize_drops_stopwords_and_punctuation():
    assert tokenize("The OOS result, at 21.8 N!") == ["oos", "result", "21", "8", "n"]


def test_keyword_queries_find_their_passage():
    assert hit_rate(search_bm25, KEYWORD_QUERIES) == 1.0


def test_kind_filter_and_k():
    hits = search_bm25("activation force", k=3, kinds={"dev"})
    assert len(hits) == 3
    assert all(c["kind"] == "dev" for c, _ in hits)
    scores = [s for _, s in hits]
    assert scores == sorted(scores, reverse=True)


def test_no_match_returns_nothing():
    assert search_bm25("zzzz qqqq") == []


def test_cli_prints_citation_ids(capsys):
    main(["time out of refrigeration budget 72 hours", "--k", "2", "--mode", "bm25"])
    out = capsys.readouterr().out
    assert "1. [SOP-007 §5.3]" in out
