"""Speech-to-text using pywhispercpp."""

import logging
import os
import tempfile

from nod.config import NodConfig

logger = logging.getLogger(__name__)


class SpeechToText:
    """Whisper-based speech-to-text with lazy model loading."""

    def __init__(self, config: NodConfig):
        self._config = config
        self._model = None

    def _ensure_model(self):
        """Lazy-load the Whisper model if not already loaded."""
        if self._model is not None:
            return
        from pywhispercpp.model import Model

        model_path = self._config.whisper_model_path
        logger.info("Loading Whisper model from %s", model_path)
        self._model = Model(model_path)
        logger.info("Whisper model loaded")

    def transcribe(self, wav_bytes: bytes) -> str:
        """Transcribe WAV audio bytes to text.

        Args:
            wav_bytes: Raw WAV file content.

        Returns:
            Transcribed text, or empty string on failure.
        """
        if not wav_bytes:
            logger.debug("Empty audio input, returning empty string")
            return ""

        self._ensure_model()

        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                suffix=".wav", delete=False
            ) as tmp:
                tmp_path = tmp.name
                tmp.write(wav_bytes)

            logger.debug("Transcribing audio from temp file %s", tmp_path)
            segments = self._model.transcribe(tmp_path)
            text = " ".join(segment.text for segment in segments).strip()
            logger.debug("Transcription result: %s", text)
            return text

        except Exception:
            logger.exception("Transcription failed")
            return ""

        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.unlink(tmp_path)
                except OSError:
                    logger.warning("Failed to delete temp file %s", tmp_path)

    def unload(self):
        """Unload the model to free memory."""
        if self._model is not None:
            logger.info("Unloading Whisper model")
            self._model = None
