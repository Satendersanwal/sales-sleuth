"""Retrieval: split documents into chunks, embed them, and find the closest ones."""
import hashlib
import math
from pathlib import Path

from pymongo.errors import PyMongoError
from pymongo.operations import SearchIndexModel

from . import config

DOCS_DIR = Path(__file__).resolve().parent.parent / "data" / "docs"


class GeminiEmbedder:
    """Turns text into vectors. Documents and questions use different task types."""

    def __init__(self, api_key: str):
        from langchain_google_genai import GoogleGenerativeAIEmbeddings

        self._model = GoogleGenerativeAIEmbeddings(
            model=config.EMBEDDING_MODEL,
            google_api_key=api_key,
            output_dimensionality=config.EMBEDDING_DIMENSIONS,
        )

    def documents(self, texts: list[str]) -> list[list[float]]:
        return self._model.embed_documents(texts, task_type="RETRIEVAL_DOCUMENT")

    def query(self, text: str) -> list[float]:
        return self._model.embed_query(text, task_type="RETRIEVAL_QUERY")


def load_chunks(docs_dir: Path = DOCS_DIR) -> list[dict]:
    """One chunk per '##' section, each prefixed with the document title for context."""
    chunks = []
    for path in sorted(docs_dir.glob("*.md")):
        header, *sections = path.read_text(encoding="utf-8").split("\n## ")
        title = header.lstrip("# ").strip()
        for number, section in enumerate(sections):
            text = f"{title}\n{section.strip()}"
            chunks.append(
                {
                    "_id": f"{path.stem}#{number}",
                    "source": path.name,
                    "title": title,
                    "text": text,
                    "hash": hashlib.sha256(text.encode()).hexdigest(),
                }
            )
    return chunks


def index_documents(db, embedder, chunks: list[dict] | None = None) -> int:
    """Embed only new or changed chunks, and remove ones whose text no longer exists."""
    chunks = load_chunks() if chunks is None else chunks
    stored = {d["_id"]: d.get("hash") for d in db.documents.find({}, {"hash": 1})}
    changed = [c for c in chunks if stored.get(c["_id"]) != c["hash"]]
    if changed:
        vectors = embedder.documents([c["text"] for c in changed])
        for chunk, vector in zip(changed, vectors):
            db.documents.replace_one({"_id": chunk["_id"]}, {**chunk, "embedding": vector}, upsert=True)
    db.documents.delete_many({"_id": {"$nin": [c["_id"] for c in chunks]}})
    return len(changed)


def ensure_vector_index(db) -> None:
    """Create the Atlas Vector Search index if it isn't there yet."""
    try:
        if any(i["name"] == config.VECTOR_INDEX for i in db.documents.list_search_indexes()):
            return
        db.documents.create_search_index(
            SearchIndexModel(
                name=config.VECTOR_INDEX,
                type="vectorSearch",
                definition={
                    "fields": [
                        {
                            "type": "vector",
                            "path": "embedding",
                            "numDimensions": config.EMBEDDING_DIMENSIONS,
                            "similarity": "cosine",
                        }
                    ]
                },
            )
        )
    except (PyMongoError, NotImplementedError) as error:
        print(f"Vector index not created, using in-app search instead: {error}")


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    size = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / size if size else 0.0


def search(db, embedder, question: str, limit: int = 4) -> list[dict]:
    vector = embedder.query(question)
    try:
        matches = list(
            db.documents.aggregate(
                [
                    {
                        "$vectorSearch": {
                            "index": config.VECTOR_INDEX,
                            "path": "embedding",
                            "queryVector": vector,
                            "numCandidates": 50,
                            "limit": limit,
                        }
                    },
                    {"$project": {"_id": 0, "source": 1, "text": 1, "score": {"$meta": "vectorSearchScore"}}},
                ]
            )
        )
    except (PyMongoError, NotImplementedError):
        matches = []
    if not matches:
        # The Atlas index takes about a minute to build, and plain MongoDB has none.
        # With a handful of chunks, comparing them here is fast enough.
        scored = [
            {"source": d["source"], "text": d["text"], "score": _cosine(vector, d["embedding"])}
            for d in db.documents.find()
        ]
        matches = sorted(scored, key=lambda m: m["score"], reverse=True)[:limit]
    return [{**m, "score": round(m["score"], 3)} for m in matches]
