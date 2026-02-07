"""Document chunking for the RAG pipeline."""

import logging
from typing import Optional

from langchain_text_splitters import RecursiveCharacterTextSplitter

from nod.config import NodConfig

logger = logging.getLogger(__name__)


class DocumentChunker:
    """Split text into overlapping chunks for embedding and retrieval."""

    def __init__(self, config: NodConfig) -> None:
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.chunk_size,
            chunk_overlap=config.chunk_overlap,
        )
        logger.info(
            "DocumentChunker initialised (chunk_size=%d, overlap=%d)",
            config.chunk_size,
            config.chunk_overlap,
        )

    def chunk(
        self, text: str, metadata: Optional[dict] = None
    ) -> list[dict]:
        """Split *text* into chunks and attach *metadata* to each one.

        Returns a list of dicts with keys ``text`` and ``metadata``.
        An empty or whitespace-only string returns an empty list.
        """
        if not text or not text.strip():
            return []

        pieces = self._splitter.split_text(text)
        meta = metadata or {}
        chunks = [{"text": piece, "metadata": dict(meta)} for piece in pieces]
        logger.debug("Produced %d chunk(s)", len(chunks))
        return chunks
