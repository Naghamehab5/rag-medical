<!-- source: citations.md | synthetic demo document written for this repository | no third-party text -->
Citations and source tracking

Every answer carries a list of citations, one per document rather than one per chunk. Three chunks from the same document produce a single citation entry, because a reader wants to know which document to open, not how many passages were used. Each citation holds the document id, the human readable title, the source URL and the retrieval score.

The source URL travels with the text from the moment the corpus is fetched. The fetch script writes it into an HTML comment at the top of each saved file, and the loader reads it back and strips it from the body, so the URL is never indexed as text but is always available for the response.

Titles are derived from the file name, with hyphens turned into spaces and acronyms in brackets upper cased. That keeps the index independent of any metadata file: adding a document means adding one markdown file, and the title follows from its name.

Citation scores are rounded to four decimals. They are useful for comparing chunks within one response, and misleading if compared across responses with different backends or a different corpus.
