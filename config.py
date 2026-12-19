"""Paths and knobs, all overridable with environment variables."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CORPUS_DIR = Path(os.environ.get("CORPUS_DIR", ROOT))
INDEX_DIR = Path(os.environ.get("INDEX_DIR", ROOT / "index"))

# "auto" tries sentence-transformers and falls back to TF-IDF.
BACKEND = os.environ.get("RAG_BACKEND", "auto")
EMBED_MODEL = os.environ.get("RAG_EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

TOP_K = int(os.environ.get("RAG_TOP_K", "4"))
MAX_SENTENCES = int(os.environ.get("RAG_MAX_SENTENCES", "3"))

# Chunking: roughly one long paragraph per chunk.
CHUNK_MAX_CHARS = int(os.environ.get("RAG_CHUNK_MAX_CHARS", "600"))
CHUNK_MIN_CHARS = int(os.environ.get("RAG_CHUNK_MIN_CHARS", "120"))

# Optional LLM answer mode; extractive mode is used when this is empty.
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
