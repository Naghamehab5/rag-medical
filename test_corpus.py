from corpus import Document, build_chunks, chunk_document, load_documents, prettify_title


def test_prettify_title_handles_acronyms():
    assert prettify_title("hepatitis-b") == "Hepatitis B"
    assert prettify_title("dengue-and-severe-dengue") == "Dengue and Severe Dengue"
    assert prettify_title("cardiovascular-diseases-(cvds)") == "Cardiovascular Diseases (CVDS)"


def test_chunks_respect_max_chars_and_are_unique():
    text = "\n\n".join(
        "Sentence number %d talks about a health topic in some detail for testing purposes." % i
        for i in range(20)
    )
    doc = Document(doc_id="demo", title="Demo", text=text)
    chunks = chunk_document(doc, max_chars=300, min_chars=50)
    assert len(chunks) > 1
    assert all(len(chunk.text) <= 320 for chunk in chunks)
    assert len({chunk.chunk_id for chunk in chunks}) == len(chunks)


def test_load_documents_reads_source_comment(tmp_path):
    (tmp_path / "asthma.md").write_text(
        "<!-- source: https://example.org/asthma | WHO fact sheet | CC BY-NC-SA 3.0 IGO -->\n\n"
        "Asthma is a chronic lung disease. It affects children and adults.\n"
    )
    docs = load_documents(tmp_path)
    assert len(docs) == 1
    assert docs[0].doc_id == "asthma"
    assert docs[0].source_url == "https://example.org/asthma"
    assert "source:" not in docs[0].text


def test_build_chunks_covers_every_document(tmp_path):
    for name in ("one", "two"):
        (tmp_path / f"{name}.md").write_text(f"{name.title()} has a body of text about health. " * 10)
    chunks = build_chunks(load_documents(tmp_path), max_chars=400, min_chars=100)
    assert {chunk.doc_id for chunk in chunks} == {"one", "two"}
