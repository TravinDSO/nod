"""LLM inference using llama-cpp-python with ChatML format."""

import logging
from typing import Optional

from nod.config import NodConfig

logger = logging.getLogger(__name__)


class LLMInference:
    """Lazy-loaded LLM inference wrapper around llama-cpp-python."""

    def __init__(self, config: NodConfig) -> None:
        self._config = config
        self._model: Optional[object] = None

    # ------------------------------------------------------------------
    # Model lifecycle
    # ------------------------------------------------------------------

    def _ensure_model(self) -> None:
        """Lazy-load the Llama model on first use."""
        if self._model is not None:
            return

        logger.info("Loading LLM from %s", self._config.llm_model_path)
        from llama_cpp import Llama  # import deferred to keep startup fast

        self._model = Llama(
            model_path=self._config.llm_model_path,
            n_ctx=2048,
            n_threads=4,
            verbose=False,
        )
        logger.info("LLM loaded successfully")

    def unload(self) -> None:
        """Free the model from memory."""
        if self._model is not None:
            logger.info("Unloading LLM")
            del self._model
            self._model = None

    # ------------------------------------------------------------------
    # Generation
    # ------------------------------------------------------------------

    def generate(self, prompt: str, max_tokens: int = 256) -> str:
        """Generate a response for *prompt* using ChatML chat completion."""
        self._ensure_model()

        messages = [
            {"role": "system", "content": self._build_system_prompt()},
            {"role": "user", "content": prompt},
        ]

        logger.debug("Generating response (max_tokens=%d)", max_tokens)
        response = self._model.create_chat_completion(
            messages=messages,
            max_tokens=max_tokens,
            stop=["<|im_end|>"],
        )

        text: str = response["choices"][0]["message"]["content"]
        return text.strip()

    def generate_with_context(
        self, question: str, context_chunks: list[str]
    ) -> str:
        """Build a RAG prompt from *context_chunks* and generate an answer."""
        user_message = self._build_rag_prompt(question, context_chunks)
        return self.generate(user_message)

    # ------------------------------------------------------------------
    # Prompt helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _build_system_prompt() -> str:
        """Return the system prompt used for all generations."""
        return (
            "You are Nod, a helpful voice assistant. Answer questions "
            "concisely based on the provided context. If the context "
            "doesn't contain relevant information, say so and answer "
            "from your general knowledge."
        )

    @staticmethod
    def _build_rag_prompt(question: str, chunks: list[str]) -> str:
        """Format a RAG user prompt from context *chunks* and *question*."""
        context_block = "\n---\n".join(chunks)
        return (
            f"Context:\n---\n{context_block}\n---\n\n"
            f"Question: {question}\n\n"
            f"Answer based on the context above."
        )
