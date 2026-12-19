"""Build the retrieval index and save it to index/.

    python build_index.py                # auto backend
    python build_index.py --backend tfidf
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import config
from retriever import build_index


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend", default=config.BACKEND, choices=["auto", "tfidf", "sentence-transformers"])
    parser.add_argument("--index-dir", default=str(config.INDEX_DIR))
    parser.add_argument("--corpus", default=str(config.CORPUS_DIR),
                        help="corpus folder; the repository root by default, who_corpus after fetching")
    args = parser.parse_args()

    started = time.perf_counter()
    index = build_index(corpus_dir=Path(args.corpus), backend_name=args.backend)
    path = index.save(Path(args.index_dir))
    docs = len({chunk.doc_id for chunk in index.chunks})
    print(f"indexed {len(index.chunks)} chunks from {docs} documents with {index.backend_name}")
    print(f"saved to {path} in {time.perf_counter() - started:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
