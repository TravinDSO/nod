"""Text-to-speech using Piper."""

import io
import logging
import wave

from nod.config import NodConfig

logger = logging.getLogger(__name__)

# Piper default output format
_SAMPLE_RATE = 22050
_CHANNELS = 1
_SAMPWIDTH = 2  # 16-bit PCM


class TextToSpeech:
    """Piper-based text-to-speech with lazy voice loading."""

    def __init__(self, config: NodConfig):
        self._config = config
        self._voice = None

    def _ensure_voice(self):
        """Lazy-load the Piper voice if not already loaded."""
        if self._voice is not None:
            return
        from piper import PiperVoice

        logger.info(
            "Loading Piper voice from %s", self._config.piper_model_path
        )
        self._voice = PiperVoice.load(
            self._config.piper_model_path,
            config_path=self._config.piper_config_path,
        )
        logger.info("Piper voice loaded")

    def synthesize(self, text: str) -> bytes:
        """Synthesize text to WAV audio bytes.

        Args:
            text: The text to convert to speech.

        Returns:
            WAV file content as bytes, or empty bytes for empty text.
        """
        if not text or not text.strip():
            logger.debug("Empty text input, returning empty bytes")
            return b""

        self._ensure_voice()

        try:
            logger.debug("Synthesizing: %s", text[:80])
            pcm_chunks = []
            for chunk in self._voice.synthesize(text):
                pcm_chunks.append(chunk.audio_int16_bytes)
            pcm_data = b"".join(pcm_chunks)

            wav_buffer = io.BytesIO()
            with wave.open(wav_buffer, "wb") as wav_file:
                wav_file.setnchannels(_CHANNELS)
                wav_file.setsampwidth(_SAMPWIDTH)
                wav_file.setframerate(_SAMPLE_RATE)
                wav_file.writeframes(pcm_data)

            wav_bytes = wav_buffer.getvalue()
            logger.debug("Synthesized %d bytes of WAV audio", len(wav_bytes))
            return wav_bytes

        except Exception:
            logger.exception("Synthesis failed")
            return b""

    def unload(self):
        """Unload the voice to free memory."""
        if self._voice is not None:
            logger.info("Unloading Piper voice")
            self._voice = None
