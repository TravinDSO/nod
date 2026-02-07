"""Orchestrates the full Q&A and document ingestion flows."""

import logging
import threading

from nod.audio.player import AudioPlayer
from nod.audio.recorder import AudioRecorder
from nod.audio.stt import SpeechToText
from nod.audio.tts import TextToSpeech
from nod.config import NodConfig
from nod.hardware.led import StatusLED
from nod.llm.inference import LLMInference
from nod.rag.chunker import DocumentChunker
from nod.rag.embedder import NodEmbeddingFunction
from nod.rag.ingest import DocumentIngestor
from nod.rag.retriever import Retriever
from nod.rag.vectorstore import VectorStore

logger = logging.getLogger(__name__)


class NodPipeline:
    """Central orchestrator for nod's voice-RAG pipeline.

    Two main flows:
    * **handle_question** — STT → retrieval → LLM → TTS → playback
    * **handle_usb_insertion** — scan dir → ingest → TTS announcement

    A threading lock prevents both flows from running concurrently.
    """

    def __init__(self, config: NodConfig) -> None:
        self._config = config
        self._busy_lock = threading.Lock()

        # Audio
        self.recorder = AudioRecorder(config)
        self.player = AudioPlayer(config)
        self.stt = SpeechToText(config)
        self.tts = TextToSpeech(config)

        # LLM
        self.llm = LLMInference(config)

        # RAG
        self.embedder = NodEmbeddingFunction(config)
        self.vectorstore = VectorStore(config, self.embedder)
        self.chunker = DocumentChunker(config)
        self.ingestor = DocumentIngestor(self.chunker, self.vectorstore)
        self.retriever = Retriever(self.vectorstore, config)

        # Hardware
        self.led = StatusLED(config)

    # ------------------------------------------------------------------
    # Q&A flow
    # ------------------------------------------------------------------

    def handle_question(self, wav_bytes: bytes) -> None:
        """Process a spoken question end-to-end."""
        if not self._busy_lock.acquire(blocking=False):
            logger.warning("Pipeline busy -- ignoring request")
            self.player.play_tone(frequency=300, duration=0.3)
            return

        try:
            self.led.on()

            # 1. Transcribe
            text = self.stt.transcribe(wav_bytes)
            if not text:
                logger.info("No speech detected")
                self.player.play_tone(frequency=200, duration=0.2)
                return
            logger.info("Question: %s", text)

            # 2. Generate answer (with or without RAG context)
            if self.retriever.has_documents():
                chunks = self.retriever.retrieve(text)
                logger.info("Retrieved %d context chunk(s)", len(chunks))
                response = self.llm.generate_with_context(text, chunks)
            else:
                response = self.llm.generate(text)
            logger.info("Answer: %s", response[:120])

            # 3. Speak the answer
            audio = self.tts.synthesize(response)
            self.player.play(audio)

        except Exception:
            logger.exception("Error in Q&A pipeline")
            self._speak_error("Sorry, something went wrong.")

        finally:
            self.led.off()
            self._busy_lock.release()

    def handle_question_text(self, text: str) -> None:
        """Process a typed question end-to-end (skips STT)."""
        if not self._busy_lock.acquire(blocking=False):
            logger.warning("Pipeline busy -- ignoring request")
            return

        try:
            self.led.on()

            if not text:
                logger.info("Empty question")
                return
            logger.info("Question: %s", text)

            if self.retriever.has_documents():
                chunks = self.retriever.retrieve(text)
                logger.info("Retrieved %d context chunk(s)", len(chunks))
                response = self.llm.generate_with_context(text, chunks)
            else:
                response = self.llm.generate(text)
            logger.info("Answer: %s", response[:120])

            print(f"\nAnswer: {response}\n")

            audio = self.tts.synthesize(response)
            self.player.play(audio)

        except Exception:
            logger.exception("Error in Q&A pipeline")
            self._speak_error("Sorry, something went wrong.")

        finally:
            self.led.off()
            self._busy_lock.release()

    # ------------------------------------------------------------------
    # Ingestion flow
    # ------------------------------------------------------------------

    def handle_usb_insertion(self, path: str) -> None:
        """Ingest documents from the given directory."""
        if not self._busy_lock.acquire(blocking=False):
            logger.warning("Pipeline busy -- deferring ingestion")
            return

        try:
            self.led.blink()
            logger.info("Ingesting documents from %s", path)

            stats = self.ingestor.ingest_directory(path)
            msg = (
                f"Ingested {stats['files_processed']} files "
                f"with {stats['chunks_added']} chunks."
            )
            logger.info(msg)

            audio = self.tts.synthesize(msg)
            self.player.play(audio)

        except Exception:
            logger.exception("Error during ingestion")
            self._speak_error("Sorry, document ingestion failed.")

        finally:
            self.led.off()
            self._busy_lock.release()

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def shutdown(self) -> None:
        """Unload all models and release resources."""
        logger.info("Shutting down pipeline")
        self.stt.unload()
        self.tts.unload()
        self.llm.unload()
        self.embedder.unload()
        self.led.cleanup()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _speak_error(self, message: str) -> None:
        """Try to speak an error message; swallow exceptions."""
        try:
            audio = self.tts.synthesize(message)
            self.player.play(audio)
        except Exception:
            logger.exception("Failed to speak error message")
