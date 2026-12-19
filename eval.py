"""Retrieval evaluation: hit@1, hit@3, MRR and p95 latency over questions.jsonl.

    python eval.py
    python eval.py --questions questions.jsonl --backend tfidf
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

import config
from retriever import build_index

ROOT = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--questions", default=str(ROOT / "questions.jsonl"))
    parser.add_argument("--backend", default=config.BACKEND, choices=["auto", "tfidf", "sentence-transformers"])
    parser.add_argument("--top-k", type=int, default=4)
    parser.add_argument("--corpus", default=str(config.CORPUS_DIR),
                        help="corpus folder; the repository root by default, who_corpus after fetching")
    args = parser.parse_args()

    index = build_index(corpus_dir=Path(args.corpus), backend_name=args.backend)
    rows = [json.loads(line) for line in Path(args.questions).read_text().splitlines() if line.strip()]

    hits_at_1 = hits_at_3 = 0
    reciprocal_ranks: list[float] = []
    latencies: list[float] = []
    for row in rows:
        started = time.perf_counter()
        hits = index.search(row["question"], top_k=args.top_k)
        latencies.append((time.perf_counter() - started) * 1000)
        doc_ids = [hit.chunk.doc_id for hit in hits]
        if row["gold_doc"] in doc_ids[:1]:
            hits_at_1 += 1
        if row["gold_doc"] in doc_ids[:3]:
            hits_at_3 += 1
        rank = doc_ids.index(row["gold_doc"]) + 1 if row["gold_doc"] in doc_ids else None
        reciprocal_ranks.append(1 / rank if rank else 0.0)

    total = len(rows)
    latencies.sort()
    p95 = latencies[max(0, int(round(0.95 * len(latencies))) - 1)]
    print(f"backend          {index.backend_name}")
    print(f"questions        {total}")
    print(f"hit@1            {hits_at_1 / total:.3f}")
    print(f"hit@3            {hits_at_3 / total:.3f}")
    print(f"MRR              {statistics.mean(reciprocal_ranks):.3f}")
    print(f"median latency   {statistics.median(latencies):.1f} ms")
    print(f"p95 latency      {p95:.1f} ms")
    return 0


if __name__ == "__main__":
    sys.exit(main())
