# Medical RAG service
**Live demo:** https://rag-medical-mq2n.onrender.com

Answers questions about a corpus of documents using only those documents, and
returns the sources it used. Runs without an API key in extractive mode, and with a
chat model when `OPENAI_API_KEY` is set.

The project was built for health-topic fact sheets, so the fetch script and the
default settings are aimed at that shape of document. The text itself is not
included: the repository ships a small synthetic demo corpus instead, so the code
runs out of the box without redistributing anyone's content.

## What it does

- Loads a folder of markdown documents and cuts them into overlapping passages.
- Retrieves the passages closest to the question: sentence embeddings when the model
  is available, TF-IDF when it is not.
- Returns an answer built only from those passages, plus citations with the source
  of each one.
- Says "No passage in the corpus answers that question" instead of guessing when
  nothing matches.
- Includes an evaluation harness that reports hit@1, hit@3, MRR and retrieval
  latency for a set of questions with known correct documents.

## Corpus, and what is not in this repo

The benchmark numbers below were measured on **38 WHO fact sheets** that I downloaded
locally with `fetch_corpus.py`. That text is not redistributed in this
repository: WHO fact sheets are third-party material with their own attribution and
reproduction terms, so the script fetches them on your machine and keeps each source
URL in the file it writes.

What ships here instead are six short markdown documents at the repository root,
documents I wrote for this repository describing how the system works (chunking,
retrieval, answering, citations, evaluation, configuration). They are clearly marked
as synthetic, contain no third-party text, and exist so the service can be started
and the harness can be run immediately.

```bash
# runs immediately on the synthetic demo corpus
python build_index.py
python eval.py

# or fetch the real corpus and use it instead
python fetch_corpus.py
python build_index.py --corpus who_corpus
python eval.py --corpus who_corpus
```

## Results

On the 38 WHO fact sheets, 45 questions written by hand with one known correct
document each:

| Metric | Value |
| --- | --- |
| hit@1 (right document first) | 0.844 |
| MRR | 0.911 |
| p95 end-to-end latency | 568 ms |

Those numbers were measured on that corpus on the machine I built it on. The
45 questions are not in the repo, so the run cannot be reproduced exactly; the
shipped harness takes a question file of your own.

On the six-document synthetic demo corpus, with the 10 demo questions in
`questions.jsonl`:

| Backend | hit@1 | hit@3 | MRR | median retrieval |
| --- | --- | --- | --- | --- |
| sentence-transformers (all-MiniLM-L6-v2) | 1.00 | 1.00 | 1.00 | 9.5 ms |
| TF-IDF (fallback, no model download) | 1.00 | 1.00 | 1.00 | 0.5 ms |

**Those demo numbers are illustrative only.** Six documents with distinctive
vocabulary is a trivial retrieval problem, and a perfect score says nothing about
performance on a real corpus. The WHO-corpus numbers above are the ones worth
quoting.

What even those numbers do not say: retrieval is scored at document level, so a hit
means the right document was found first, not that the returned sentence is a good
answer. Latency was measured on CPU on one machine.

## How it works

1. **Corpus** (`fetch_corpus.py`) downloads each fact sheet and writes the
   source URL into an HTML comment at the top of the file. The text keeps the fact
   sheet body only: navigation, footers and buttons are stripped, and list items are
   turned into sentences so the bullet lists are searchable.
2. **Chunking** (`corpus.py`) splits each document into sentences, packs them
   into chunks of at most 600 characters, and keeps one sentence of overlap so a
   fact split across a boundary is still readable. A short trailing chunk is merged
   into its neighbour.
3. **Retrieval** (`retriever.py`) has two interchangeable backends behind one
   interface: sentence embeddings with cosine similarity, and TF-IDF over word
   unigrams and bigrams. `auto` tries embeddings and falls back to TF-IDF, so the
   service always starts. The index is a pickled file in `index/`, never committed.
4. **Answering** (`answer.py`):
   - Extractive mode scores every sentence in the top chunks by how many question
     words it contains, skips duplicates caused by chunk overlap, and returns the
     best few in reading order.
   - LLM mode sends the same chunks to a chat model with instructions to answer only
     from them and cite source numbers. If the call fails, it falls back to
     extractive mode and the response says `"mode": "extractive"`.
5. **Serving** (`main.py`) exposes `/ask` and `/health` with FastAPI. Citations
   are deduplicated by document, so three chunks from one document produce one
   source entry.

Why extractive mode exists at all: an answer that cannot be traced to a source is
worse than no answer, and a small retrieval system is useful without paying for a
model call on every request.

## Quickstart

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python build_index.py      # builds index/index.pkl from the demo documents at the root
uvicorn main:app --reload
```

```bash
curl -s localhost:8000/ask -H 'Content-Type: application/json' \
  -d '{"question": "Why is one sentence of overlap kept between chunks?"}'
```

```json
{
  "question": "Why is one sentence of overlap kept between chunks?",
  "answer": "One sentence of overlap is kept between neighbouring chunks. Overlap exists because a fact can be split across a boundary, and a chunk that starts in the middle of a sentence is hard for a retriever to match.",
  "mode": "extractive",
  "citations": [
    {"doc_id": "chunking", "title": "Chunking", "source_url": "chunking.md", "score": 0.2763}
  ],
  "latency_ms": 24.0
}
```

To use a chat model instead of extractive mode:

```bash
export OPENAI_API_KEY=sk-...        # optional, OPENAI_MODEL defaults to gpt-4o-mini
```

## Project layout

Every file sits at the repository root; there are no subfolders.

```
main.py             FastAPI app and the /ask endpoint
corpus.py           loading, sentence splitting, chunking
retriever.py        embedding and TF-IDF backends, index save/load
answer.py           extractive answering, optional LLM answering, citations
config.py           paths and knobs, all overridable by environment variable
answering.md        \
chunking.md          |
citations.md         |  six synthetic documents so the repo runs with no download
configuration.md     |
evaluation.md        |
retrieval.md        /
fetch_corpus.py     downloads the 38 WHO fact sheets to who_corpus/ (not shipped)
build_index.py      builds and saves the index
eval.py             hit@1, hit@3, MRR, latency percentiles
questions.jsonl     10 questions over the demo corpus
conftest.py         puts the repository root on the import path for pytest
test_api.py         /ask and /health tests
test_corpus.py      loading, chunking and title tests
test_retriever.py   retrieval and index round-trip tests
test_answer.py      extractive answers and citations
requirements.txt    dependencies
```

`who_corpus/` (the fetched WHO text) and `index/` are both gitignored: the first is
third-party text, the second is a build artifact that would go stale the moment the
corpus changed.

## Tests

```bash
python -m pytest -q
```

Eleven tests, about a second. They build a three-document corpus in a temporary
folder, so they run offline and need no model download.

## Limits

- Answers are only as good as retrieval. With a few dozen documents a wrong first hit
  is rare; a corpus of thousands would need a real vector database and reranking.
- Extractive answers can be clunky: they are source sentences stitched together, not
  prose. LLM mode fixes the phrasing but adds a dependency and a cost.
- Evaluation is document level. A retriever can score perfectly while the returned
  sentence is poor.
- The demo corpus describes this repository. It is there to prove the pipeline runs,
  not to demonstrate domain performance.

## What I would improve next

- Add a reranking step (cross-encoder over the top 20 chunks) and measure whether
  hit@1 and answer quality improve on the WHO corpus.
- Expand the question set to 200 questions with answer-level grading, not just
  document-level hits.
- Store embeddings in a real vector store (Qdrant or pgvector) instead of a pickle,
  and index incrementally when a document changes.
- Add an evaluation for the LLM mode: citation correctness, and whether the answer
  stays inside the retrieved context.
