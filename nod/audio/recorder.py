"""Audio recording with silence detection."""

import io
import logging
import wave

import numpy as np

from nod.config import NodConfig

logger = logging.getLogger(__name__)


class AudioRecorder:
    """Records audio from the microphone via sounddevice."""

    def __init__(self, config: NodConfig):
        self.config = config
        self._frames: list[np.ndarray] = []
        self._stream = None
        self._recording = False

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def start_recording(self) -> None:
        """Begin recording audio into an internal frame buffer."""
        import sounddevice as sd

        self._frames = []
        self._recording = True
        self._stream = sd.InputStream(
            samplerate=self.config.sample_rate,
            channels=self.config.channels,
            dtype="int16",
            callback=self._audio_callback,
        )
        self._stream.start()
        logger.info("Recording started (rate=%d, ch=%d)",
                     self.config.sample_rate, self.config.channels)

    def stop_recording(self) -> bytes:
        """Stop recording and return the captured audio as WAV bytes."""
        self._recording = False
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None
            logger.info("Recording stopped (%d frames captured)",
                         len(self._frames))

        if not self._frames:
            return b""

        return self._frames_to_wav(self._frames)

    def record_until_silence(self) -> bytes:
        """Record until silence is detected or max duration is reached.

        Silence is defined as audio below *silence_threshold* for at
        least *silence_duration* consecutive seconds.
        """
        import sounddevice as sd

        self._frames = []
        block_duration = 0.1  # seconds per read
        block_size = int(self.config.sample_rate * block_duration)
        silent_blocks = 0
        silent_blocks_needed = int(
            self.config.silence_duration / block_duration
        )
        max_blocks = int(self.config.max_record_seconds / block_duration)

        logger.info("Recording until silence (max %ds)",
                     self.config.max_record_seconds)

        stream = sd.InputStream(
            samplerate=self.config.sample_rate,
            channels=self.config.channels,
            dtype="int16",
            blocksize=block_size,
        )
        stream.start()
        try:
            for _ in range(max_blocks):
                data, _overflowed = stream.read(block_size)
                self._frames.append(data.copy())
                if self._is_silence(data):
                    silent_blocks += 1
                    if silent_blocks >= silent_blocks_needed:
                        logger.info("Silence detected, stopping")
                        break
                else:
                    silent_blocks = 0
        finally:
            stream.stop()
            stream.close()

        if not self._frames:
            return b""
        return self._frames_to_wav(self._frames)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _is_silence(self, data: np.ndarray) -> bool:
        """Return True if the RMS amplitude of *data* is below threshold."""
        float_data = data.astype(np.float32) / 32768.0
        rms = np.sqrt(np.mean(float_data ** 2))
        return bool(rms < self.config.silence_threshold)

    def _audio_callback(self, indata, frames, time_info, status) -> None:  # noqa: ARG002
        """sounddevice InputStream callback."""
        if self._recording:
            self._frames.append(indata.copy())

    def _frames_to_wav(self, frames: list[np.ndarray]) -> bytes:
        """Combine recorded frames into an in-memory WAV file."""
        audio = np.concatenate(frames, axis=0)
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(self.config.channels)
            wf.setsampwidth(2)  # 16-bit PCM
            wf.setframerate(self.config.sample_rate)
            wf.writeframes(audio.tobytes())
        return buf.getvalue()
