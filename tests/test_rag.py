from app.rag import index_documents, load_chunks, search


def test_every_chunk_keeps_its_document_title():
    chunks = load_chunks()
    assert len(chunks) > 10
    assert all(c["text"].startswith(c["title"]) for c in chunks)


def test_finds_the_relevant_document(db, embedder):
    top = search(db, embedder, "Wireless Earbuds out of stock supplier shipment")[0]
    assert top["source"] == "inventory-earbuds-stockout.md"


def test_unchanged_documents_are_not_embedded_again(db, embedder):
    assert index_documents(db, embedder) == 0
