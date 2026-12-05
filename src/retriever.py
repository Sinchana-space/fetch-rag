
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field

import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
from rank_bm25 import BM25Okapi

from .config import settings
from .ingest import Chunk

_TOKEN = re.compile(r"[a-z0-9]+(?:[_.\-][a-z0-9]+)*")


def tokenize(text: str) -> list[str]:
    """Lowercase tokenizer that keeps identifiers whole *and* adds their parts.

    ``loan_status_cd`` -> ["loan_status_cd", "loan", "status", "cd"], so a query
    for the exact column name or for any of its words both match.
    """
    tokens: list[str] = []
    for tok in _TOKEN.findall(text.lower()):
        tokens.append(tok)
        parts = re.split(r"[_.\-]", tok)
        if len(parts) > 1:
            tokens.extend(p for p in parts if p)
    return tokens


@dataclass
class RetrievedChunk:
    id: str
    text: str
    metadata: dict
    rrf_score: float = 0.0
    confidence: float = 0.0               # rrf_score normalised to 0-1
    vector_rank: int | None = None
    vector_similarity: float | None = None
    bm25_rank: int | None = None
    bm25_score: float | None = None

    @property
    def citation(self) -> str:
        m = self.metadata
        loc = f"p.{m['page']}" if m.get("page") else m.get("section", "")
        return f"{m.get('filename', '?')} ({loc})" if loc else m.get("filename", "?")


@dataclass
class RetrievalResult:
    chunks: list[RetrievedChunk]
    latency_ms: float
    timings: dict = field(default_factory=dict)


class HybridRetriever:
    def __init__(self, persist_dir: str | None = None, collection_name: str | None = None,
                 embedding_model: str | None = None):
        self.client = chromadb.PersistentClient(path=persist_dir or settings.chroma_dir)
        self.embedding_fn = SentenceTransformerEmbeddingFunction(
            model_name=embedding_model or settings.embedding_model, device="cpu")
        self.collection = self.client.get_or_create_collection(
            name=collection_name or settings.collection_name,
            embedding_function=self.embedding_fn,
            metadata={"hnsw:space": "cosine"},
        )
        self._bm25: BM25Okapi | None = None
        self._bm25_ids: list[str] = []
        self._bm25_docs: dict[str, tuple[str, dict]] = {}
        self._dirty = True

    # ------------------------------------------------------------------ #
    # Indexing
    # ------------------------------------------------------------------ #
    def add_chunks(self, chunks: list[Chunk], batch_size: int = 32, progress=None) -> int:
        """Upsert chunks (idempotent: re-indexing a file never duplicates it).

        ``progress`` is an optional callback ``progress(done, total)`` used by the UI.
        """
        chunks = list({c.id: c for c in chunks}.values())  # identical passages would clash in Chroma
        if not chunks:
            return 0
        # Drop stale chunks from an older version of the same file(s).
        for filename in {c.metadata["filename"] for c in chunks}:
            self.delete_file(filename)
        total = len(chunks)
        for start in range(0, total, batch_size):
            batch = chunks[start:start + batch_size]
            self.collection.upsert(
                ids=[c.id for c in batch],
                documents=[c.text for c in batch],
                metadatas=[c.metadata for c in batch],
            )
            if progress:
                progress(min(start + batch_size, total), total)
        self._dirty = True
        return total

    def delete_file(self, filename: str) -> None:
        self.collection.delete(where={"filename": filename})
        self._dirty = True

    def reset(self) -> None:
        name = self.collection.name
        self.client.delete_collection(name)
        self.collection = self.client.get_or_create_collection(
            name=name, embedding_function=self.embedding_fn, metadata={"hnsw:space": "cosine"})
        self._dirty = True

    def count(self) -> int:
        return self.collection.count()

    def sources(self) -> dict[str, int]:
        """Filename -> number of chunks."""
        self._ensure_bm25()
        counts: dict[str, int] = {}
        for _, meta in self._bm25_docs.values():
            counts[meta["filename"]] = counts.get(meta["filename"], 0) + 1
        return dict(sorted(counts.items()))

    def _ensure_bm25(self) -> None:
        """(Re)build the in-memory BM25 index from Chroma, the single source of truth."""
        if not self._dirty:
            return
        data = self.collection.get(include=["documents", "metadatas"])
        self._bm25_ids = list(data["ids"])
        self._bm25_docs = {i: (d, m) for i, d, m in zip(data["ids"], data["documents"], data["metadatas"])}
        corpus = [tokenize(d) for d in data["documents"]]
        self._bm25 = BM25Okapi(corpus) if corpus else None
        self._dirty = False

    # ------------------------------------------------------------------ #
    # Search
    # ------------------------------------------------------------------ #
    def vector_search(self, query: str, k: int) -> list[tuple[str, float]]:
        n = min(k, self.count())
        if n == 0:
            return []
        res = self.collection.query(query_texts=[query], n_results=n, include=["distances"])
        # cosine distance -> similarity
        return [(i, 1.0 - d) for i, d in zip(res["ids"][0], res["distances"][0])]

    def keyword_search(self, query: str, k: int) -> list[tuple[str, float]]:
        self._ensure_bm25()
        if self._bm25 is None:
            return []
        q = tokenize(query)
        if not q:
            return []
        scores = self._bm25.get_scores(q)
        ranked = sorted(zip(self._bm25_ids, scores), key=lambda x: x[1], reverse=True)
        return [(i, float(s)) for i, s in ranked[:k] if s > 0]

    def search(self, query: str, top_k: int | None = None, candidate_k: int | None = None,
               rrf_k: int | None = None, mode: str = "hybrid") -> RetrievalResult:
        """mode: 'hybrid' (default), 'vector' or 'keyword' (useful for ablations)."""
        top_k = top_k or settings.top_k
        candidate_k = candidate_k or settings.candidate_k
        rrf_k = rrf_k or settings.rrf_k

        t0 = time.perf_counter()
        vec = self.vector_search(query, candidate_k) if mode in ("hybrid", "vector") else []
        t1 = time.perf_counter()
        kw = self.keyword_search(query, candidate_k) if mode in ("hybrid", "keyword") else []
        t2 = time.perf_counter()

        fused: dict[str, RetrievedChunk] = {}

        def entry(cid: str) -> RetrievedChunk:
            if cid not in fused:
                self._ensure_bm25()
                text, meta = self._bm25_docs.get(cid, ("", {}))
                fused[cid] = RetrievedChunk(id=cid, text=text, metadata=meta)
            return fused[cid]

        for rank, (cid, sim) in enumerate(vec, start=1):
            e = entry(cid)
            e.vector_rank, e.vector_similarity = rank, round(sim, 4)
            e.rrf_score += 1.0 / (rrf_k + rank)
        for rank, (cid, score) in enumerate(kw, start=1):
            e = entry(cid)
            e.bm25_rank, e.bm25_score = rank, round(score, 4)
            e.rrf_score += 1.0 / (rrf_k + rank)

        n_retrievers = 2 if mode == "hybrid" else 1
        best_possible = n_retrievers / (rrf_k + 1)
        ranked = sorted(fused.values(), key=lambda c: c.rrf_score, reverse=True)[:top_k]
        for c in ranked:
            c.confidence = round(c.rrf_score / best_possible, 4)
            c.rrf_score = round(c.rrf_score, 6)
        t3 = time.perf_counter()

        return RetrievalResult(
            chunks=ranked,
            latency_ms=round((t3 - t0) * 1000, 2),
            timings={"vector_ms": round((t1 - t0) * 1000, 2),
                     "bm25_ms": round((t2 - t1) * 1000, 2),
                     "fusion_ms": round((t3 - t2) * 1000, 2)},
        )
