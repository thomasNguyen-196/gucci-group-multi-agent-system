import uuid
import re
import math
from collections import Counter

import requests
import chromadb
from chromadb import EmbeddingFunction
from chromadb.config import Settings

from gucci_sim.config import (
    CHROMA_HOST,
    CHROMA_PORT,
    CHROMA_COLLECTION,
    OLLAMA_BASE_URL,
    OLLAMA_EMBED_MODEL,
)


class OllamaEmbeddingFunction(EmbeddingFunction):
    def __init__(self, model_name: str = OLLAMA_EMBED_MODEL):
        self.model_name = model_name
        self.api_url = f"{OLLAMA_BASE_URL}/api/embeddings"

    def __call__(self, input: list[str]) -> list[list[float]]:
        embeddings = []
        for text in input:
            resp = requests.post(
                self.api_url,
                json={"model": self.model_name, "prompt": text},
                timeout=30,
            )
            resp.raise_for_status()
            embeddings.append(resp.json()["embedding"])
        return embeddings


class BM25Index:
    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.doc_freqs: list[Counter] = []
        self.idf: dict[str, float] = {}
        self.doc_lens: list[int] = []
        self.avgdl: float = 0
        self.doc_texts: list[str] = []
        self._term_doc_count: Counter = Counter()
        self._total_doc_len: int = 0

    def add_document(self, doc_id: str, text: str):
        tokens = self._tokenize(text)
        self.doc_freqs.append(Counter(tokens))
        self.doc_lens.append(len(tokens))
        self.doc_texts.append(text)
        N = len(self.doc_freqs)
        for term in set(tokens):
            self._term_doc_count[term] += 1
            self.idf[term] = math.log((N - self._term_doc_count[term] + 0.5) / (self._term_doc_count[term] + 0.5) + 1)
        self._total_doc_len += len(tokens)
        self.avgdl = self._total_doc_len / N

    def bulk_add(self, docs: list[tuple[str, str]]):
        for doc_id, text in docs:
            tokens = self._tokenize(text)
            self.doc_freqs.append(Counter(tokens))
            self.doc_lens.append(len(tokens))
            self.doc_texts.append(text)
            self._total_doc_len += len(tokens)
            for term in set(tokens):
                self._term_doc_count[term] += 1
        N = len(self.doc_freqs)
        for term, freq in self._term_doc_count.items():
            self.idf[term] = math.log((N - freq + 0.5) / (freq + 0.5) + 1)
        self.avgdl = self._total_doc_len / N if N > 0 else 0

    def _tokenize(self, text: str) -> list[str]:
        return re.findall(r"\w+", text.lower())

    def search(self, query: str, top_k: int = 5) -> list[dict]:
        query_tokens = self._tokenize(query)
        if not query_tokens or not self.doc_freqs:
            return []

        scores = []
        for idx, freq in enumerate(self.doc_freqs):
            score = 0
            for q in set(query_tokens):
                if q in self.idf and q in freq:
                    tf = freq[q]
                    idf = self.idf[q]
                    num = tf * (self.k1 + 1)
                    den = tf + self.k1 * (1 - self.b + self.b * self.doc_lens[idx] / self.avgdl)
                    score += idf * num / den
            scores.append((idx, score))

        scores.sort(key=lambda x: x[1], reverse=True)
        return [
            {
                "index": idx,
                "score": score,
                "text": self.doc_texts[idx],
            }
            for idx, score in scores[:top_k]
            if score > 0
        ]


class MemoryRetriever:
    def __init__(self):
        self.client = chromadb.HttpClient(
            host=CHROMA_HOST,
            port=CHROMA_PORT,
            settings=Settings(anonymized_telemetry=False),
        )
        self.embed_fn = OllamaEmbeddingFunction()
        self.collection = self.client.get_or_create_collection(
            name=CHROMA_COLLECTION,
            embedding_function=self.embed_fn,
        )
        self.bm25 = BM25Index()

    def store(self, text: str, metadata: dict | None = None) -> str:
        doc_id = str(uuid.uuid4())
        self.collection.add(
            documents=[text],
            metadatas=[metadata or {}],
            ids=[doc_id],
        )
        self.bm25.add_document(doc_id, text)
        return doc_id

    def query(self, query_text: str, n_results: int = 3, threshold: float = 0.55) -> list[dict]:
        return self._hybrid_query(query_text, n_results, threshold)

    def _hybrid_query(
        self, query_text: str, n_results: int = 3, threshold: float = 0.55
    ) -> list[dict]:
        dense_results = self._dense_query(query_text, n_results * 2)
        sparse_results = self.bm25.search(query_text, top_k=n_results * 2)

        return self._reciprocal_rank_fusion(dense_results, sparse_results, n_results, threshold)

    def _dense_query(self, query_text: str, n_results: int) -> list[dict]:
        try:
            results = self.collection.query(
                query_texts=[query_text],
                n_results=n_results,
                include=["documents", "metadatas", "distances"],
            )
            docs = []
            for i in range(len(results["ids"][0])):
                dist = results["distances"][0][i]
                docs.append({
                    "id": results["ids"][0][i],
                    "text": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i],
                    "distance": dist,
                    "source": "dense",
                })
            return docs
        except Exception:
            return []

    def _reciprocal_rank_fusion(
        self,
        dense: list[dict],
        sparse: list[dict],
        top_k: int,
        threshold: float,
    ) -> list[dict]:
        K = 60
        combined: dict[str, dict] = {}

        for rank, doc in enumerate(dense):
            cid = doc.get("id", doc.get("text", str(rank)))
            if doc.get("distance", 1) is None or doc.get("distance", 1) >= threshold:
                score = 1 / (rank + K)
                combined[cid] = {
                    "id": cid,
                    "text": doc["text"],
                    "metadata": doc.get("metadata", {}),
                    "score": score,
                    "distance": doc.get("distance", 0),
                }

        for rank, doc in enumerate(sparse):
            cid = doc.get("text", str(rank))
            if cid not in combined:
                combined[cid] = {
                    "id": cid,
                    "text": doc["text"],
                    "metadata": {},
                    "score": 0,
                    "distance": 0,
                }
            combined[cid]["score"] += 1 / (rank + K)

        ranked = sorted(combined.values(), key=lambda x: x["score"], reverse=True)
        return ranked[:top_k]

    def count(self) -> int:
        return self.collection.count()
