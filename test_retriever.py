from retriever import Index, build_index


def make_corpus(tmp_path):
    (tmp_path / "malaria.md").write_text(
        "Malaria is a life-threatening disease spread to people by some types of mosquito. "
        "Symptoms include fever, chills and headache. Children under five are most at risk. " * 3
    )
    (tmp_path / "diabetes.md").write_text(
        "Diabetes is a chronic disease that occurs when the pancreas does not produce enough insulin. "
        "Symptoms include excessive thirst and blurred vision. " * 3
    )
    (tmp_path / "stroke.md").write_text(
        "A stroke happens when the blood supply to part of the brain is interrupted. "
        "Warning signs include sudden weakness of the face, arm or leg. " * 3
    )
    return tmp_path


def test_tfidf_retrieval_finds_the_right_document(tmp_path):
    index = build_index(corpus_dir=make_corpus(tmp_path), backend_name="tfidf", max_chars=400, min_chars=100)
    hits = index.search("which mosquito spreads malaria", top_k=3)
    assert hits[0].chunk.doc_id == "malaria"
    assert hits[0].score > 0


def test_index_roundtrip(tmp_path):
    index = build_index(corpus_dir=make_corpus(tmp_path), backend_name="tfidf", max_chars=400, min_chars=100)
    index.save(tmp_path / "index")
    reloaded = Index.load(tmp_path / "index")
    assert reloaded.backend_name == "tfidf"
    assert [hit.chunk.chunk_id for hit in reloaded.search("stroke warning signs", 3)] == [
        hit.chunk.chunk_id for hit in index.search("stroke warning signs", 3)
    ]
