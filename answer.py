"""Turn retrieved chunks into an answer with citations.

Two modes:
- extractive (default): pick the sentences in the top chunks that overlap the
  question most. No API key, no hallucination, but the wording is WHO's.
- llm (optional): ask a chat model to answer using only the retrieved chunks.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request

import config
from retriever import Hit

STOPWORDS = {
    "the", "and", "for", "are", "was", "were", "what", "which", "who", "how", "why",
    "when", "does", "did", "with", "from", "that", "this", "these", "those", "there",
    "their", "them", "have", "has", "had", "can", "could", "should", "would", "will",
    "about", "into", "than", "then", "also", "more", "most", "much", "many", "some",
    "any", "all", "not", "but", "you", "your", "his", "her", "its", "our", "they",
    "between", "during", "after", "before", "over", "under", "such", "may", "might",
}
SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def tokens(text: str) -> set[str]:
    return {word for word in re.findall(r"[a-z0-9]+", text.lower()) if len(word) > 2 and word not in STOPWORDS}


def extractive_answer(question: str, hits: list[Hit], max_sentences: int = 3) -> str:
    """Pick the best-overlapping sentences from the retrieved chunks, in reading order."""
    query = tokens(question)
    scored: list[tuple[float, int, str]] = []
    fallback: list[tuple[float, int, str]] = []
    for rank, hit in enumerate(hits):
        rank_bonus = 1.0 / (1 + rank)
        for sentence in SENTENCE_SPLIT.split(hit.chunk.text):
            sentence = sentence.strip()
            if len(sentence) < 30:
                continue
            overlap = len(query & tokens(sentence))
            if overlap == 0:
                continue
            row = (overlap + rank_bonus, len(scored), sentence)
            # Sentences that start mid-thought (a chunk boundary) read badly; keep
            # them only as a fallback when nothing complete matches.
            if sentence[0].isupper() or sentence[0].isdigit():
                scored.append(row)
            else:
                fallback.append(row)
    scored = scored or fallback
    if not scored:
        return "No passage in the corpus answers that question."
    scored.sort(key=lambda row: (-row[0], row[1]))
    chosen: list[tuple[float, int, str]] = []
    seen: set[str] = set()
    for row in scored:
        key = row[2].lower()
        if key in seen:
            continue  # overlapping chunks repeat sentences
        seen.add(key)
        chosen.append(row)
        if len(chosen) == max_sentences:
            break
    chosen.sort(key=lambda row: row[1])
    return " ".join(sentence for _, _, sentence in chosen)


def citations(hits: list[Hit], limit: int = 3) -> list[dict]:
    seen: set[str] = set()
    out: list[dict] = []
    for hit in hits:
        if hit.chunk.doc_id in seen:
            continue
        seen.add(hit.chunk.doc_id)
        out.append(
            {
                "doc_id": hit.chunk.doc_id,
                "title": hit.chunk.title,
                "source_url": hit.chunk.source_url,
                "score": round(hit.score, 4),
            }
        )
        if len(out) >= limit:
            break
    return out


def _context_block(hits: list[Hit]) -> str:
    lines = []
    for number, hit in enumerate(hits, start=1):
        lines.append(f"[{number}] {hit.chunk.title}: {hit.chunk.text}")
    return "\n\n".join(lines)


def llm_answer(question: str, hits: list[Hit], api_key: str = "", model: str = "") -> str | None:
    """Answer with a chat model, restricted to the retrieved chunks. None on any failure."""
    api_key = api_key or config.OPENAI_API_KEY
    if not api_key:
        return None
    payload = {
        "model": model or config.OPENAI_MODEL,
        "temperature": 0,
        "messages": [
            {
                "role": "system",
                "content": (
                    "Answer only from the numbered context. If the context does not contain "
                    "the answer, say so. Cite the sources you used as [1], [2]."
                ),
            },
            {"role": "user", "content": f"Context:\n{_context_block(hits)}\n\nQuestion: {question}"},
        ],
    }
    request = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = json.loads(response.read().decode("utf-8"))
        return body["choices"][0]["message"]["content"].strip()
    except (urllib.error.URLError, KeyError, json.JSONDecodeError, TimeoutError) as exc:
        print(f"[answer] LLM mode failed ({exc}), falling back to extractive")
        return None


def answer(question: str, hits: list[Hit], max_sentences: int = config.MAX_SENTENCES) -> tuple[str, str]:
    """Return (answer_text, mode)."""
    generated = llm_answer(question, hits)
    if generated:
        return generated, "llm"
    return extractive_answer(question, hits, max_sentences=max_sentences), "extractive"
