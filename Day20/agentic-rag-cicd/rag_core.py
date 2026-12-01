"""Retrieval and grounded extractive answer components."""
from __future__ import annotations
import json, os, re
from pathlib import Path
from collections import defaultdict
from functools import lru_cache

from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer, CrossEncoder
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parent
DOCS_PATH = ROOT / "data" / "documents.json"

def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())

def load_documents():
    return json.loads(DOCS_PATH.read_text(encoding="utf-8"))

@lru_cache(maxsize=1)
def get_models():
    embedder = SentenceTransformer(os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"))
    reranker = CrossEncoder(os.getenv("RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2"))
    return embedder, reranker

class RAGEngine:
    def __init__(self, documents=None):
        self.documents = documents or load_documents()
        self.texts = [d["text"] for d in self.documents]
        self.ids = [d["id"] for d in self.documents]
        self.tokenized = [tokenize(t) for t in self.texts]
        self.bm25 = BM25Okapi(self.tokenized)
        self._embeddings = None

    def dense_search(self, query: str, limit: int):
        embedder, _ = get_models()
        if self._embeddings is None:
            self._embeddings = embedder.encode(self.texts, normalize_embeddings=True)
        q = embedder.encode([query], normalize_embeddings=True)
        scores = cosine_similarity(q, self._embeddings)[0]
        indices = sorted(range(len(scores)), key=lambda i: float(scores[i]), reverse=True)[:limit]
        return [(i, float(scores[i])) for i in indices]

    def bm25_search(self, query: str, limit: int):
        scores = self.bm25.get_scores(tokenize(query))
        indices = sorted(range(len(scores)), key=lambda i: float(scores[i]), reverse=True)[:limit]
        return [(i, float(scores[i])) for i in indices]

    def retrieve(self, query: str, mode="hybrid_rerank", top_k=5, candidate_k=20):
        if mode == "dense":
            ranked = self.dense_search(query, top_k)
        else:
            dense = self.dense_search(query, candidate_k)
            sparse = self.bm25_search(query, candidate_k)
            fused = defaultdict(float)
            rrf_k = int(os.getenv("RRF_K", "60"))
            for results in (dense, sparse):
                for rank, (idx, _) in enumerate(results, start=1):
                    fused[idx] += 1.0 / (rrf_k + rank)
            ranked = sorted(fused.items(), key=lambda x: x[1], reverse=True)[:candidate_k]
            if mode == "hybrid_rerank":
                _, reranker = get_models()
                pairs = [(query, self.texts[idx]) for idx, _ in ranked]
                scores = reranker.predict(pairs)
                ranked = sorted(
                    [(idx, float(score)) for (idx, _), score in zip(ranked, scores)],
                    key=lambda x: x[1], reverse=True
                )[:top_k]
            else:
                ranked = ranked[:top_k]
        return [
            {"id": self.ids[idx], "text": self.texts[idx], "score": score}
            for idx, score in ranked[:top_k]
        ]

    @staticmethod
    def answer(question: str, contexts: list[dict]) -> str:
        """Simple extractive baseline; replace with your Day 19 LLM generator."""
        if not contexts:
            return "I don't have enough information in the retrieved documents to answer."
        # Select the most query-relevant sentence from retrieved evidence.
        q_terms = set(tokenize(question))
        candidates = []
        for doc in contexts:
            for sentence in re.split(r"(?<=[.!?])\s+", doc["text"]):
                terms = set(tokenize(sentence))
                score = len(q_terms & terms) / max(1, len(q_terms))
                candidates.append((score, sentence.strip()))
        candidates.sort(key=lambda x: x[0], reverse=True)
        chosen = [s for score, s in candidates[:2] if s]
        return " ".join(chosen) if chosen else contexts[0]["text"]

engine = RAGEngine()
