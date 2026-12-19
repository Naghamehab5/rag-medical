<!-- source: chunking.md | synthetic demo document written for this repository | no third-party text -->
How the corpus is chunked

The chunker splits every document into sentences, then packs consecutive sentences into a chunk of at most 600 characters. A single sentence longer than the limit becomes its own chunk, so no chunk is ever dropped. The character limit is a setting, not a constant: RAG_CHUNK_MAX_CHARS overrides it at build time.

One sentence of overlap is kept between neighbouring chunks. Overlap exists because a fact can be split across a boundary, and a chunk that starts in the middle of a sentence is hard for a retriever to match. The overlap costs a small amount of duplicated text in the index and is worth it.

A trailing chunk shorter than the minimum length is merged into the chunk before it. Without that rule, the last paragraph of a short document would become a tiny chunk with too few words to match anything, and it would sit in the index as noise.

Chunks carry the document id, the document title and the source URL, so a retrieved chunk can always be traced back to the document it came from. The chunk id has the form document:index, which makes a chunk easy to find in the index file when debugging a bad answer.
