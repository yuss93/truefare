"""Retrieval over public-source chunks. v1 uses TF-IDF (fast, offline, no extra keys).
Upgrade path: swap in watsonx embeddings (e.g. a Granite embedding model) behind the same interface."""
import json
import os
from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


@dataclass
class Chunk:
    id: str
    title: str
    url: str
    text: str


class Retriever:
    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        self.vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
        self.matrix = self.vectorizer.fit_transform([f"{c.title} {c.text}" for c in chunks]) if chunks else None

    @classmethod
    def from_jsonl(cls, path: str) -> "Retriever":
        chunks = []
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        chunks.append(Chunk(**json.loads(line)))
        return cls(chunks)

    def search(self, query: str, k: int = 4, min_score: float = 0.05) -> list[tuple[Chunk, float]]:
        if self.matrix is None:
            return []
        scores = cosine_similarity(self.vectorizer.transform([query]), self.matrix)[0]
        ranked = scores.argsort()[::-1][:k]
        return [(self.chunks[i], float(scores[i])) for i in ranked if scores[i] >= min_score]
