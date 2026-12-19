<!-- source: retrieval.md | synthetic demo document written for this repository | no third-party text -->
How retrieval works

The retriever has two interchangeable backends behind one interface. The first builds sentence embeddings with a sentence-transformers model and compares the question vector with the chunk vectors by cosine similarity. The second is TF-IDF over word unigrams and bigrams, which needs no model download and runs in milliseconds.

The backend setting is RAG_BACKEND, and its default value is auto. In auto mode the service tries to load the embedding model first, and falls back to TF-IDF when the package is missing or the model cannot be downloaded. That fallback is why the service always starts, even on a machine with no model cache and no network.

Every search returns the top k chunks with their scores. The default k is four, and a request can ask for anything from one to ten. Scores from the two backends are not comparable with each other: an embedding score is a cosine similarity in a dense space, and a TF-IDF score is a sparse lexical overlap, so a threshold tuned on one backend means nothing on the other.

The index is a pickled file holding the chunk list and the fitted backend state. Loading it is fast, and building it from the corpus takes about half a second for a few hundred chunks with TF-IDF, or half a minute with embeddings on a laptop CPU.
