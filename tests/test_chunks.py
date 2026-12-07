from collections import Counter

from backend.chunks import build_chunks, get_section, split_sections
from backend.corpus import REF_RE


def test_citation_ids_are_unique():
    dupes = [i for i, n in Counter(c["id"] for c in build_chunks()).items() if n > 1]
    assert not dupes


def test_citation_ids_match_the_reference_format():
    # Each ID must parse back to (doc, section), so M3 can compare cited vs required docs.
    for c in build_chunks():
        assert REF_RE.fullmatch(c["id"]).groups() == (c["doc_id"], c["section"])


def test_only_indexed_corpora_are_chunked():
    chunks = build_chunks()
    assert {c["kind"] for c in chunks} == {"sop", "reg", "dev"}
    assert not [c["id"] for c in chunks if "EVAL-" in c["id"] + c["text"]]
    assert {c["doc_id"] for c in chunks if c["kind"] == "sop"} == {
        f"SOP-{i:03d}" for i in range(1, 14)}


def test_known_passage():
    c = get_section("SOP-007 §5.3")
    assert c["title"] == "Autoinjector Assembly"
    assert c["heading"] == "Time out of refrigeration (TOR)"
    assert "72 hours" in c["text"]
    assert get_section("SOP-007 §99") is None


def test_empty_parent_section_is_skipped_but_intro_text_is_kept():
    body = "# X-1 T\n## 5 Procedure\n### 5.1 A\none\n## 6 Records\nintro\n### 6.1 B\ntwo\n"
    ids = [c["id"] for c in split_sections("X-1", {"version": 1}, "sop", body)]
    assert ids == ["X-1 §5.1", "X-1 §6", "X-1 §6.1"]
