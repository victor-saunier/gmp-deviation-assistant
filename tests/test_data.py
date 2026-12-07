from collections import Counter

from backend.corpus import REF_RE, load
from scripts.check_data import LEAK_NGRAM, ngrams, validate, words


def test_all_data_checks_pass():
    errors = validate()
    assert not errors, "\n".join(errors)


def test_citation_regex():
    text = "see SOP-008 §5.2, DEV-2025-014 §4 and REG-EUGMP-C1 §1.4; also SOP-002."
    assert REF_RE.findall(text) == [
        ("SOP-008", "5.2"), ("DEV-2025-014", "4"), ("REG-EUGMP-C1", "1.4"), ("SOP-002", ""),
    ]


def test_leak_guard_detects_copied_text():
    history = "the activation force of three units exceeded the upper limit during the routine test"
    copied = "Operator noted: the activation force of three units exceeded the upper limit during the routine test."
    reworded = "Three pens needed too much force to trigger at the hourly check."
    hist = ngrams(words(history), LEAK_NGRAM)
    assert ngrams(words(copied), LEAK_NGRAM) & hist
    assert not ngrams(words(reworded), LEAK_NGRAM) & hist


def test_corpus_sizes():
    docs, _ = load()
    counts = Counter(d["kind"] for d in docs.values())
    assert counts == {"sop": 13, "reg": 5, "dev": 50, "case": 30}
