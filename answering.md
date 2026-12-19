<!-- source: answering.md | synthetic demo document written for this repository | no third-party text -->
How an answer is produced

There are two answering modes. The extractive mode needs no API key: it splits the retrieved chunks into sentences, scores each sentence by how many question words it contains, and returns the best few in reading order. The wording therefore comes from the corpus, which keeps the answer traceable but can read like a list of fragments.

The optional LLM mode sends the same chunks to a chat model with instructions to answer only from the supplied context and to cite the numbered sources it used. It runs only when an API key is configured. If the request fails for any reason, the service falls back to extractive mode and the response says so in its mode field.

Sentences that start mid-thought, which happens at a chunk boundary, are kept as a fallback but are not chosen while a complete sentence matches the question. This small rule removes most of the awkward fragments from extractive answers.

When no sentence in the retrieved chunks shares a word with the question, the service returns a fixed sentence saying that no passage answers the question. Returning nothing at all would be worse: a caller cannot tell an empty answer apart from a failed request.
