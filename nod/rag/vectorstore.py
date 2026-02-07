"""ChromaDB vector store for the RAG pipeline."""

import hashlib
import logging
from typing import Optional

import chromadb

from nod.config import NodConfig

logger = logging.getLogger(__name__)

_COLLECTION_NAME = "nod_documents"


class VectorStore:
    """Thin wrapper around a ChromaDB persistent collection."""

    def __init__(
        self,
        config: NodConfig,
        embedding_function,
        client: Optional[chromadb.ClientAPI] = None,
    ) -> None:
        self._config = config
        self._embedding_function = embedding_function
        self._client = client or chromadb.PersistentClient(
            path=config.chroma_persist_dir
        )
        self._collection = self._client.get_or_create_collection(
            name=_COLLECTION_NAME,
            embedding_function=embedding_function,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info("VectorStore ready (collection='%s').", _COLLECTION_NAME)

    def add_documents(self, chunks: list[dict]) -> None:
        """Add *chunks* (list of ``{text, metadata}``) to the collection."""
        if not chunks:
            return
        ids = [
            hashlib.md5(c["text"].encode("utf-8")).hexdigest() for c in chunks
        ]
        documents = [c["text"] for c in chunks]
        metadatas = [c.get("metadata", {}) for c in chunks]
        self._collection.add(
            ids=ids, documents=documents, metadatas=metadatas
        )
        logger.info("Added %d document(s) to the store.", len(chunks))

    def query(self, text: str, top_k: Optional[int] = None) -> list[str]:
        """Return the *top_k* most relevant document strings for *text*."""
        n = top_k or self._config.top_k
        if self._collection.count() == 0:
            return []
        results = self._collection.query(query_texts=[text], n_results=n)
        docs = results.get("documents", [[]])[0]
        logger.debug("Query returned %d result(s).", len(docs))
        return docs

    def count(self) -> int:
        """Return the number of documents in the collection."""
        return self._collection.count()

    def clear(self) -> None:
        """Delete and recreate the collection."""
        self._client.delete_collection(_COLLECTION_NAME)
        self._collection = self._client.get_or_create_collection(
            name=_COLLECTION_NAME,
            embedding_function=self._embedding_function,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info("VectorStore cleared.")
