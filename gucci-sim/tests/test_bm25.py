from gucci_sim.memory.retriever import BM25Index


def test_bm25_basic_search():
    index = BM25Index()
    index.add_document("1", "the cat sat on the mat")
    index.add_document("2", "the dog ran in the park")
    assert len(index.doc_freqs) == 2

    results = index.search("cat mat")
    assert len(results) >= 1
    assert results[0]["index"] == 0


def test_bm25_empty_returns_empty():
    index = BM25Index()
    assert index.search("anything") == []


def test_bm25_bulk_add():
    index = BM25Index()
    index.bulk_add([
        ("1", "the cat sat on the mat"),
        ("2", "the dog ran in the park"),
        ("3", "a bird flew over the tree"),
    ])
    assert len(index.doc_freqs) == 3

    cat_results = index.search("cat")
    assert len(cat_results) >= 1
    assert cat_results[0]["index"] == 0


def test_bm25_scoring_order():
    index = BM25Index()
    docs = [
        ("1", "cat cat cat dog"),
        ("2", "cat mouse bird"),
        ("3", "dog dog dog dog"),
    ]
    index.bulk_add(docs)

    results = index.search("cat")
    assert len(results) >= 2
    assert results[0]["index"] == 0


def test_bm25_no_match():
    index = BM25Index()
    index.add_document("1", "cat dog bird")
    results = index.search("elephant")
    assert results == []


def test_bm25_incremental_idf_stable():
    index = BM25Index()
    index.add_document("1", "cat cat")
    first_idf = dict(index.idf)
    index.add_document("2", "cat dog")
    second_idf = dict(index.idf)
    assert "cat" in first_idf
    assert "cat" in second_idf
    assert "dog" not in first_idf
    assert "dog" in second_idf
