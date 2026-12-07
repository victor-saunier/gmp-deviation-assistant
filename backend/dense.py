"""Meaning search: embed chunks with a local model, store the vectors in Chroma, query by cosine."""

import hashlib
from functools import cache

import chromadb

from backend.bm25 import chunk_text
from backend.chunks import build_chunks
from backend.corpus import ROOT

MODEL = "BAAI/bge-small-en-v1.5"
REVISION = "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a"  # pinned: same weights, same results
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "  # from the model card
MAX_TOKENS = 450  # model limit is 512; leaves room for the query-side prefix and specials
DB_PATH = ROOT / ".chroma"


@cache
def get_model():
    from sentence_transformers import SentenceTransformer  # slow import: only when needed
    try:  # use the cached copy without contacting Hugging Face; download only the first time
        return SentenceTransformer(MODEL, revision=REVISION, device="cpu", local_files_only=True)
    except OSError:
        return SentenceTransformer(MODEL, revision=REVISION, device="cpu")


def windows(chunk, count_tokens):
    """Split a chunk's text into line-aligned pieces that fit the model, each with its context.

    Text past 512 tokens would be silently ignored by the model, so long sections
    (SOP-002 §5.1, SOP-003 §5.3, DEV-2024-013 §3) get several vectors with the same citation ID.
    """
    head = f"{chunk['title']}. {chunk['heading']}. "
    pieces, current = [], []
    for line in chunk["text"].splitlines():
        if current and count_tokens(head + "\n".join([*current, line])) > MAX_TOKENS:
            pieces.append(current)
            current = []
        current.append(line)
    pieces.append(current)
    return [head + "\n".join(p) for p in pieces]


def _fingerprint(chunks):
    """Changes when the model or any chunk changes, so a stale index gets rebuilt."""
    h = hashlib.sha256(f"{REVISION}|{MAX_TOKENS}".encode())
    for c in chunks:
        h.update(f"{c['id']}|{chunk_text(c)}".encode())
    return h.hexdigest()[:16]


@cache
def get_collection():
    """Open the Chroma collection, (re)building it if the corpus or model changed."""
    chunks = build_chunks()
    fingerprint = _fingerprint(chunks)
    client = chromadb.PersistentClient(path=str(DB_PATH))
    name = "chunks"
    try:
        col = client.get_collection(name)
        if col.metadata.get("fingerprint") == fingerprint:
            return col
        client.delete_collection(name)
    except chromadb.errors.NotFoundError:
        pass
    col = client.create_collection(
        name, metadata={"hnsw:space": "cosine", "fingerprint": fingerprint})

    model = get_model()
    count = lambda t: len(model.tokenizer(t)["input_ids"])
    ids, docs, metas = [], [], []
    for c in chunks:
        for n, text in enumerate(windows(c, count)):
            ids.append(f"{c['id']}#{n}")
            docs.append(text)
            metas.append({"chunk_id": c["id"], "kind": c["kind"]})
    vectors = model.encode(docs, normalize_embeddings=True, batch_size=32)
    col.add(ids=ids, documents=docs, metadatas=metas, embeddings=vectors.tolist())
    return col


def search_dense(query, k=5, kinds=None):
    """Return the top-k (chunk, cosine similarity) pairs; kinds limits the corpus."""
    col = get_collection()
    vector = get_model().encode(QUERY_PREFIX + query, normalize_embeddings=True)
    where = {"kind": {"$in": sorted(kinds)}} if kinds else None
    # Ask for extra results: a long chunk can come back once per window.
    res = col.query(query_embeddings=[vector.tolist()], n_results=k * 3, where=where)
    by_id = {c["id"]: c for c in build_chunks()}
    hits, seen = [], set()
    for meta, dist in zip(res["metadatas"][0], res["distances"][0], strict=True):
        if meta["chunk_id"] not in seen:
            seen.add(meta["chunk_id"])
            hits.append((by_id[meta["chunk_id"]], 1 - dist))
    return hits[:k]
