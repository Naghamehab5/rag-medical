<!-- source: configuration.md | synthetic demo document written for this repository | no third-party text -->
Configuration and running the service

All settings are environment variables read in one module, so nothing depends on a config file being in the right place. The corpus directory, the index directory, the backend choice, the embedding model name, the default number of retrieved chunks and the maximum number of answer sentences can each be overridden without touching code.

The service is a FastAPI application with two endpoints. The health endpoint reports the backend in use, the number of indexed chunks and the number of distinct documents. The ask endpoint takes a question and an optional number of chunks, and returns the answer, the mode, the citations and the request latency in milliseconds.

Tests run offline in about a second. They build a three document corpus in a temporary folder, so they exercise the loader, the chunker, the retriever, the answer builder and the API without any network access or model download.

The repository deliberately does not commit a built index. The index is a build artifact: it embeds the corpus, and a stale index next to a changed corpus is the most common way to get confusing results.
