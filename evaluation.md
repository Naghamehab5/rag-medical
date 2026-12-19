<!-- source: evaluation.md | synthetic demo document written for this repository | no third-party text -->
How the retriever is evaluated

The evaluation harness reads a JSONL file of questions, each with the id of the document that should answer it. For every question it runs a search, records the position of the expected document, and reports three numbers: hit at one, hit at three, and mean reciprocal rank. A question whose expected document never appears contributes zero to the reciprocal rank.

The harness also reports median and p95 retrieval latency, measured around the search call only. That excludes process start, model load and answer construction, which is deliberate: the number is meant to compare retrieval configurations, not to promise a request latency.

Because the harness measures document level hits, it cannot tell a good answer from a bad one inside the right document. A retriever can score perfectly while the extractive answer is a poor sentence. Answer quality needs a second evaluation with graded answers, which this repository does not have yet.

Evaluation runs against whatever corpus the index was built from. Numbers from different corpora are not comparable, so the corpus has to be named next to the number whenever a result is reported.
