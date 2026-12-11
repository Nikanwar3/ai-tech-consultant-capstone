"""Chroma-backed vector store. Embeddings are local (sentence-transformers),
so indexing and retrieval work with no API key."""
import hashlib

import chromadb
from chromadb.utils import embedding_functions

from app.chunker import Chunk
from app.config import settings

_embedder = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)

_client = chromadb.PersistentClient(path=settings.chroma_dir)
_collection = _client.get_or_create_collection(name="help_center", embedding_function=_embedder)


def _chunk_id(url: str, index: int) -> str:
    return hashlib.sha256(f"{url}::{index}".encode()).hexdigest()


def upsert_article_chunks(url: str, title: str, chunks: list[Chunk]) -> None:
    delete_article(url)  # replace fully: avoids orphaned chunks if chunk count shrinks
    if not chunks:
        return
    _collection.add(
        ids=[_chunk_id(url, i) for i in range(len(chunks))],
        documents=[c.text for c in chunks],
        metadatas=[{"url": url, "title": title} for _ in chunks],
    )


def delete_article(url: str) -> None:
    _collection.delete(where={"url": url})


def query(question: str, top_k: int = 5) -> list[dict]:
    result = _collection.query(query_texts=[question], n_results=top_k)
    if not result["ids"] or not result["ids"][0]:
        return []
    out = []
    for doc, meta, dist in zip(result["documents"][0], result["metadatas"][0], result["distances"][0]):
        out.append({"text": doc, "url": meta["url"], "title": meta["title"], "distance": dist})
    return out


def count() -> int:
    return _collection.count()


def indexed_urls() -> set[str]:
    data = _collection.get(include=["metadatas"])
    return {m["url"] for m in data["metadatas"]}
