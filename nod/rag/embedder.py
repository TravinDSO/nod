"""Embedding function for the RAG pipeline."""

import logging

from chromadb import Documents, EmbeddingFunction, Embeddings

from nod.config import NodConfig

logger = logging.getLogger(__name__)


class NodEmbeddingFunction(EmbeddingFunction):
    """Lazy-loading sentence-transformer embedding function for ChromaDB."""

    def __init__(self, config: NodConfig) -> None:
        self._model_name = config.embedding_model_name
        self._model = None

    def _ensure_model(self) -> None:
        """Lazy-load the SentenceTransformer model on first use."""
        if self._model is None:
            logger.info("Loading embedding model '%s' ...", self._model_name)
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self._model_name)
            logger.info("Embedding model loaded.")

    def __call__(self, input: Documents) -> Embeddings:
        """Encode *input* documents and return a list of float lists."""
        self._ensure_model()
        embeddings = self._model.encode(input)
        return [vec.tolist() for vec in embeddings]

    def unload(self) -> None:
        """Release the model from memory."""
        self._model = None
        logger.info("Embedding model unloaded.")
