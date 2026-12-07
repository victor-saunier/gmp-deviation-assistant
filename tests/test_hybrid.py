import pytest

from backend.hybrid import rrf
from backend.search import main
from tests.retrieval_queries import KEYWORD_QUERIES, PARAPHRASE_QUERIES, hit_rate


def c(i):
    return {"id": i}


def test_rrf_rewards_agreement_and_uses_ranks_only():
    fused = rrf([[c("A"), c("B"), c("C")], [c("B"), c("D")]], k=60)
    ids = [ch["id"] for ch, _ in fused]
    assert ids[0] == "B"  # 2nd + 1st beats 1st in one list only
    assert set(ids) == {"A", "B", "C", "D"}
    assert fused[0][1] == pytest.approx(1 / 62 + 1 / 61)


@pytest.mark.model
def test_hybrid_finds_keyword_and_paraphrase_queries():
    from backend.hybrid import search_hybrid
    assert hit_rate(search_hybrid, KEYWORD_QUERIES) == 1.0
    assert hit_rate(search_hybrid, PARAPHRASE_QUERIES) >= 0.8


@pytest.mark.model
def test_cli_default_mode_is_hybrid(capsys):
    main(["passages about culture media growth promotion", "--k", "1", "--kind", "sop"])
    assert "1. [SOP-011 §5.5]" in capsys.readouterr().out
