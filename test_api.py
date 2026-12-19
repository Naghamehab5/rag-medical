from fastapi.testclient import TestClient

from main import create_app
from retriever import build_index


def test_ask_endpoint_returns_answer_and_citations(tmp_path):
    (tmp_path / "asthma.md").write_text(
        "Asthma is a major noncommunicable disease affecting children and adults. "
        "Inhaled medication can control asthma symptoms and allow people to lead a normal life. " * 3
    )
    index = build_index(corpus_dir=tmp_path, backend_name="tfidf", max_chars=400, min_chars=100)
    client = TestClient(create_app(index=index))

    health = client.get("/health").json()
    assert health["status"] == "ok"
    assert health["documents"] == 1

    response = client.post("/ask", json={"question": "Can inhaled medication control asthma?"})
    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "extractive"
    assert body["citations"][0]["doc_id"] == "asthma"
    assert body["answer"]


def test_ask_rejects_empty_question():
    client = TestClient(create_app(index=None))
    assert client.post("/ask", json={"question": "  "}).status_code == 422
