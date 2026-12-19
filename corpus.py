"""Load the WHO fact sheets and cut them into retrievable chunks."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

SOURCE_RE = re.compile(r"<!--\s*source:\s*(\S+)\s*\|.*?-->")
SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(])")


@dataclass
class Document:
    doc_id: str
    title: str
    text: str
    source_url: str = ""


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    title: str
    text: str
    source_url: str = ""


SMALL_WORDS = {"and", "of", "the", "in", "for", "to", "with"}


def prettify_title(slug: str) -> str:
    """'hepatitis-b' -> 'Hepatitis B', 'cardiovascular-diseases-(cvds)' -> '... (CVDS)'."""
    out = []
    for position, word in enumerate(slug.replace("_", "-").split("-")):
        if word.startswith("(") and word.endswith(")") and len(word) <= 7:
            out.append(word.upper())
        elif word in SMALL_WORDS and position:
            out.append(word)
        else:
            out.append(word[:1].upper() + word[1:])
    return " ".join(out)


# The demo documents sit in the same folder as README.md, which is not a corpus document.
NOT_CORPUS = {"readme.md"}


def load_documents(corpus_dir: Path) -> list[Document]:
    docs: list[Document] = []
    for path in sorted(Path(corpus_dir).glob("*.md")):
        if path.name.lower() in NOT_CORPUS:
            continue
        raw = path.read_text(encoding="utf-8")
        source = ""
        match = SOURCE_RE.search(raw)
        if match:
            source = match.group(1)
            raw = SOURCE_RE.sub("", raw, count=1)
        text = raw.strip()
        if not text:
            continue
        docs.append(
            Document(
                doc_id=path.stem,
                title=prettify_title(path.stem),
                text=text,
                source_url=source,
            )
        )
    return docs


def _sentences(text: str) -> list[str]:
    sentences: list[str] = []
    for paragraph in text.split("\n\n"):
        paragraph = " ".join(paragraph.split())
        if not paragraph:
            continue
        for sentence in SENTENCE_SPLIT.split(paragraph):
            sentence = sentence.strip()
            if sentence:
                sentences.append(sentence)
    return sentences


def chunk_document(
    doc: Document,
    max_chars: int = 600,
    min_chars: int = 120,
    overlap_sentences: int = 1,
) -> list[Chunk]:
    """Pack sentences into chunks of at most `max_chars`, keeping one sentence of overlap."""
    chunks: list[Chunk] = []
    current: list[str] = []

    def flush() -> None:
        if not current:
            return
        text = " ".join(current)
        chunks.append(
            Chunk(
                chunk_id=f"{doc.doc_id}:{len(chunks)}",
                doc_id=doc.doc_id,
                title=doc.title,
                text=text,
                source_url=doc.source_url,
            )
        )

    for sentence in _sentences(doc.text):
        if current and len(" ".join(current)) + len(sentence) + 1 > max_chars:
            flush()
            current = current[-overlap_sentences:] if overlap_sentences else []
        current.append(sentence)
    flush()

    # Merge a short trailing chunk back into its neighbour so no stub chunks are indexed.
    if len(chunks) > 1 and len(chunks[-1].text) < min_chars:
        last = chunks.pop()
        previous = chunks[-1]
        chunks[-1] = Chunk(
            chunk_id=previous.chunk_id,
            doc_id=previous.doc_id,
            title=previous.title,
            text=f"{previous.text} {last.text}",
            source_url=previous.source_url,
        )
    return chunks


def build_chunks(docs: list[Document], max_chars: int = 600, min_chars: int = 120) -> list[Chunk]:
    chunks: list[Chunk] = []
    for doc in docs:
        chunks.extend(chunk_document(doc, max_chars=max_chars, min_chars=min_chars))
    return chunks
