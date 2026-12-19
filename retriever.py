"""Vector index over the corpus chunks, with two interchangeable backends.

- sentence-transformers: real sentence embeddings, best quality, needs torch.
- tfidf: classic lexical retrieval, no model download, used as the fallback.
"""

from __future__ import annotations

import pickle
from dataclasses import asdict, dataclass
from pathlib import Path

import config
from corpus import Chunk, build_chunks, load_documents


@dataclass
class Hit:
    chunk: Chunk
    score: float


class TfidfBackend:
    name = "tfidf"

    def __init__(self) -> None:
        from sklearn.feature_extraction.text import TfidfVectorizer

        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")
        self.matrix = None

    def fit(self, texts: list[str]) -> None:
        self.matrix = self.vectorizer.fit_transform(texts)

    def search(self, query: str, top_k: int) -> list[tuple[int, float]]:
        from sklearn.metrics.pairwise import cosine_similarity

        scores = cosine_similarity(self.vectorizer.transform([query]), self.matrix).ravel()
        order = scores.argsort()[::-1][:top_k]
        return [(int(i), float(scores[i])) for i in order]

    def state(self) -> dict:
        return {"vectorizer": self.vectorizer, "matrix": self.matrix}

    def load_state(self, state: dict) -> None:
        self.vectorizer = state["vectorizer"]
        self.matrix = state["matrix"]


class EmbeddingBackend:
    name = "sentence-transformers"

    def __init__(self, model_name: str = config.EMBED_MODEL) -> None:
        from sentence_transformers import SentenceTransformer

        self.model_name = model_name
        self.model = SentenceTransformer(model_name)
        self.matrix = None

    def fit(self, texts: list[str]) -> None:
        self.matrix = self.model.encode(
            texts, batch_size=32, normalize_embeddings=True, show_progress_bar=False
        )

    def search(self, query: str, top_k: int) -> list[tuple[int, float]]:
        vector = self.model.encode([query], normalize_embeddings=True)[0]
        scores = self.matrix @ vector
        order = scores.argsort()[::-1][:top_k]
        return [(int(i), float(scores[i])) for i in order]

    def state(self) -> dict:
        return {"matrix": self.matrix, "model_name": self.model_name}

    def load_state(self, state: dict) -> None:
        self.matrix = state["matrix"]
        self.model_name = state["model_name"]


def make_backend(name: str = "auto"):
    """Return a backend instance. 'auto' prefers embeddings, then falls back to TF-IDF."""
    if name in ("auto", "sentence-transformers"):
        try:
            return EmbeddingBackend()
        except Exception as exc:  # missing package, no model cache, no network
            if name == "sentence-transformers":
                raise
            print(f"[retriever] embeddings unavailable ({exc.__class__.__name__}), using TF-IDF")
    return TfidfBackend()


class Index:
    def __init__(self, chunks: list[Chunk], backend) -> None:
        self.chunks = chunks
        self.backend = backend

    @property
    def backend_name(self) -> str:
        return self.backend.name

    def search(self, query: str, top_k: int = 4) -> list[Hit]:
        results = []
        for row, score in self.backend.search(query, top_k):
            results.append(Hit(chunk=self.chunks[row], score=score))
        return results

    def save(self, index_dir: Path) -> Path:
        index_dir = Path(index_dir)
        index_dir.mkdir(parents=True, exist_ok=True)
        path = index_dir / "index.pkl"
        payload = {
            "chunks": [asdict(chunk) for chunk in self.chunks],
            "backend": self.backend.name,
            "state": self.backend.state(),
        }
        with path.open("wb") as handle:
            pickle.dump(payload, handle)
        return path

    @classmethod
    def load(cls, index_dir: Path) -> "Index":
        path = Path(index_dir) / "index.pkl"
        if not path.exists():
            raise FileNotFoundError(
                f"No index at {path}. Build it first: python build_index.py"
            )
        with path.open("rb") as handle:
            payload = pickle.load(handle)
        backend = make_backend(payload["backend"])
        backend.load_state(payload["state"])
        chunks = [Chunk(**row) for row in payload["chunks"]]
        return cls(chunks, backend)


def build_index(
    corpus_dir: Path = config.CORPUS_DIR,
    backend_name: str = config.BACKEND,
    max_chars: int = config.CHUNK_MAX_CHARS,
    min_chars: int = config.CHUNK_MIN_CHARS,
) -> Index:
    docs = load_documents(corpus_dir)
    if not docs:
        raise RuntimeError(f"No .md files in {corpus_dir}. Run fetch_corpus.py first.")
    chunks = build_chunks(docs, max_chars=max_chars, min_chars=min_chars)
    backend = make_backend(backend_name)
    backend.fit([chunk.text for chunk in chunks])
    return Index(chunks, backend)


def get_index(index_dir: Path = config.INDEX_DIR) -> Index:
    """Load the saved index, building it on the fly if it is missing."""
    try:
        return Index.load(index_dir)
    except FileNotFoundError:
        index = build_index()
        index.save(index_dir)
        return index
