"""Tests for nod.audio.player."""

import io
import sys
import wave
from unittest.mock import MagicMock

import numpy as np
import pytest

from nod.config import NodConfig


@pytest.fixture
def config():
    return NodConfig(sample_rate=16000, channels=1)


@pytest.fixture
def player(config):
    from nod.audio.player import AudioPlayer
    return AudioPlayer(config)


@pytest.fixture(autouse=True)
def mock_sd():
    """Provide a fresh sounddevice mock for each test."""
    mock = MagicMock()
    sys.modules["sounddevice"] = mock
    yield mock
    sys.modules["sounddevice"] = MagicMock()


def _make_wav(sample_rate=16000, channels=1, n_frames=1600) -> bytes:
    """Create minimal valid WAV bytes for testing."""
    audio = np.zeros(n_frames * channels, dtype=np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(audio.tobytes())
    return buf.getvalue()


class TestPlay:
    """AudioPlayer.play() tests."""

    def test_play_calls_sd_play(self, mock_sd, player):
        wav_bytes = _make_wav()
        player.play(wav_bytes)

        mock_sd.play.assert_called_once()
        args, kwargs = mock_sd.play.call_args
        audio_arg = args[0]
        assert isinstance(audio_arg, np.ndarray)
        assert audio_arg.dtype == np.int16
        assert kwargs["samplerate"] == 16000
        mock_sd.wait.assert_called_once()

    def test_play_stereo(self, mock_sd, player):
        wav_bytes = _make_wav(channels=2, n_frames=800)
        player.play(wav_bytes)

        args, _kwargs = mock_sd.play.call_args
        audio_arg = args[0]
        assert audio_arg.ndim == 2
        assert audio_arg.shape[1] == 2

    def test_play_empty_bytes(self, mock_sd, player):
        player.play(b"")
        mock_sd.play.assert_not_called()


class TestPlayTone:
    """AudioPlayer.play_tone() tests."""

    def test_play_tone_default(self, mock_sd, player):
        player.play_tone()

        mock_sd.play.assert_called_once()
        args, kwargs = mock_sd.play.call_args
        tone = args[0]
        assert isinstance(tone, np.ndarray)
        assert tone.dtype == np.float32
        # 0.2s at 16000 Hz = 3200 samples
        assert len(tone) == 3200
        assert kwargs["samplerate"] == 16000
        mock_sd.wait.assert_called_once()

    def test_play_tone_custom(self, mock_sd, player):
        player.play_tone(frequency=880, duration=0.5)

        args, kwargs = mock_sd.play.call_args
        tone = args[0]
        # 0.5s at 16000 Hz = 8000 samples
        assert len(tone) == 8000
        assert kwargs["samplerate"] == 16000

    def test_tone_amplitude(self, mock_sd, player):
        player.play_tone()
        tone = mock_sd.play.call_args[0][0]
        # Amplitude should be 0.5
        assert np.max(np.abs(tone)) <= 0.5 + 1e-6


class TestStop:
    """AudioPlayer.stop() tests."""

    def test_stop_calls_sd_stop(self, mock_sd, player):
        player.stop()
        mock_sd.stop.assert_called_once()


class TestWinsoundFallback:
    """Tests for winsound fallback when sounddevice is unavailable."""

    def test_play_uses_winsound(self, config):
        mock_ws = MagicMock()
        sys.modules["winsound"] = mock_ws

        from nod.audio.player import AudioPlayer
        p = AudioPlayer(config)
        p._sd_available = False  # Force winsound path

        wav = _make_wav()
        p.play(wav)

        mock_ws.PlaySound.assert_called_once_with(wav, mock_ws.SND_MEMORY)

    def test_play_tone_uses_winsound_beep(self, config):
        mock_ws = MagicMock()
        sys.modules["winsound"] = mock_ws

        from nod.audio.player import AudioPlayer
        p = AudioPlayer(config)
        p._sd_available = False

        p.play_tone(frequency=880, duration=0.3)

        mock_ws.Beep.assert_called_once_with(880, 300)

    def test_stop_is_noop_without_sounddevice(self, config):
        from nod.audio.player import AudioPlayer
        p = AudioPlayer(config)
        p._sd_available = False
        p.stop()  # Should not raise
