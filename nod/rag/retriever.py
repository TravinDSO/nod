"""Retriever for the RAG pipeline."""

import logging

from nod.config import NodConfig
from nod.rag.vectorstore import VectorStore

logger = logging.getLogger(__name__)


class Retriever:
    """High-level retrieval interface over a VectorStore."""

    def __init__(self, vectorstore: VectorStore, config: NodConfig) -> None:
        self._vectorstore = vectorstore
        self._config = config

    def retrieve(self, question: str) -> list[str]:
        """Return the most relevant documents for *question*."""
        docs = self._vectorstore.query(question, self._config.top_k)
        logger.debug("Retrieved %d document(s) for question.", len(docs))
        return docs

    def has_documents(self) -> bool:
        """Return ``True`` if the vector store contains any documents."""
        return self._vectorstore.count() > 0
