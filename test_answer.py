from answer import citations, extractive_answer
from corpus import Chunk
from retriever import Hit


def make_hits():
    return [
        Hit(
            chunk=Chunk(
                chunk_id="malaria:0",
                doc_id="malaria",
                title="Malaria",
                text=(
                    "Malaria is a life-threatening disease spread to people by mosquito bites. "
                    "Symptoms of malaria include fever and chills. "
                    "Children under five are the group most affected."
                ),
                source_url="https://example.org/malaria",
            ),
            score=0.81,
        ),
        Hit(
            chunk=Chunk(
                chunk_id="malaria:1",
                doc_id="malaria",
                title="Malaria",
                text="Malaria can be prevented with insecticide-treated nets.",
                source_url="https://example.org/malaria",
            ),
            score=0.42,
        ),
    ]


def test_extractive_answer_uses_matching_sentence():
    text = extractive_answer("What are the symptoms of malaria?", make_hits(), max_sentences=2)
    assert "fever" in text.lower()
    assert "insecticide" not in text.lower()


def test_citations_are_deduplicated_by_document():
    rows = citations(make_hits())
    assert len(rows) == 1
    assert rows[0]["doc_id"] == "malaria"
    assert rows[0]["source_url"] == "https://example.org/malaria"


def test_unanswerable_question_says_so():
    text = extractive_answer("Who won the 1998 world cup?", make_hits())
    assert text.startswith("No passage")
