"""Audio playback utilities."""

import io
import logging
import sys
import wave

import numpy as np

from nod.config import NodConfig

logger = logging.getLogger(__name__)


class AudioPlayer:
    """Plays WAV audio and simple notification tones.

    Uses sounddevice when available; falls back to winsound on Windows
    (e.g. ARM64 where no PortAudio DLL is shipped).
    """

    def __init__(self, config: NodConfig):
        self.config = config
        self._sd_available: bool | None = None

    # ------------------------------------------------------------------
    # Sounddevice availability check (lazy, cached)
    # ------------------------------------------------------------------

    def _check_sounddevice(self) -> bool:
        if self._sd_available is None:
            try:
                import sounddevice  # noqa: F401
                self._sd_available = True
            except OSError:
                self._sd_available = False
                logger.info(
                    "sounddevice unavailable -- using winsound fallback"
                )
        return self._sd_available

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def play(self, wav_bytes: bytes) -> None:
        """Play in-memory WAV data through the default output device."""
        if not wav_bytes:
            logger.warning("play() called with empty audio data")
            return

        if self._check_sounddevice():
            self._play_sd(wav_bytes)
        elif sys.platform == "win32":
            self._play_winsound(wav_bytes)
        else:
            logger.warning("No audio backend available -- cannot play")

    def play_tone(self, frequency: float = 440.0, duration: float = 0.2) -> None:
        """Generate and play a sine-wave tone for notifications."""
        if self._check_sounddevice():
            self._play_tone_sd(frequency, duration)
        elif sys.platform == "win32":
            self._play_tone_winsound(frequency, duration)
        else:
            logger.warning("No audio backend available -- cannot play tone")

    def stop(self) -> None:
        """Stop any current playback immediately."""
        if self._check_sounddevice():
            import sounddevice as sd
            sd.stop()
        logger.info("Playback stopped")

    # ------------------------------------------------------------------
    # sounddevice backend
    # ------------------------------------------------------------------

    def _play_sd(self, wav_bytes: bytes) -> None:
        import sounddevice as sd

        buf = io.BytesIO(wav_bytes)
        with wave.open(buf, "rb") as wf:
            sample_rate = wf.getframerate()
            channels = wf.getnchannels()
            sampwidth = wf.getsampwidth()
            raw = wf.readframes(wf.getnframes())

        dtype = {1: np.int8, 2: np.int16, 4: np.int32}.get(sampwidth, np.int16)
        audio = np.frombuffer(raw, dtype=dtype)

        if channels > 1:
            audio = audio.reshape(-1, channels)

        logger.info("Playing audio (%d samples, rate=%d)", len(audio), sample_rate)
        sd.play(audio, samplerate=sample_rate)
        sd.wait()

    def _play_tone_sd(self, frequency: float, duration: float) -> None:
        import sounddevice as sd

        t = np.linspace(
            0, duration, int(self.config.sample_rate * duration), endpoint=False
        )
        tone = (np.sin(2 * np.pi * frequency * t) * 0.5).astype(np.float32)
        logger.info("Playing tone (freq=%.0f Hz, dur=%.2fs)", frequency, duration)
        sd.play(tone, samplerate=self.config.sample_rate)
        sd.wait()

    # ------------------------------------------------------------------
    # winsound backend (Windows fallback)
    # ------------------------------------------------------------------

    def _play_winsound(self, wav_bytes: bytes) -> None:
        import winsound
        logger.info("Playing audio via winsound (%d bytes)", len(wav_bytes))
        winsound.PlaySound(wav_bytes, winsound.SND_MEMORY)

    def _play_tone_winsound(self, frequency: float, duration: float) -> None:
        import winsound
        logger.info(
            "Playing tone via winsound (freq=%.0f Hz, dur=%.2fs)",
            frequency, duration,
        )
        winsound.Beep(int(frequency), int(duration * 1000))
