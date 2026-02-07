"""Tests for nod.audio.recorder."""

import io
import sys
import wave
from unittest.mock import MagicMock

import numpy as np
import pytest

from nod.config import NodConfig


@pytest.fixture
def config():
    return NodConfig(sample_rate=16000, channels=1,
                     silence_threshold=0.03, silence_duration=1.5,
                     max_record_seconds=5)


@pytest.fixture
def recorder(config):
    from nod.audio.recorder import AudioRecorder
    return AudioRecorder(config)


@pytest.fixture(autouse=True)
def mock_sd():
    """Provide a fresh sounddevice mock for each test."""
    mock = MagicMock()
    sys.modules["sounddevice"] = mock
    yield mock
    sys.modules["sounddevice"] = MagicMock()


class TestStartStopRecording:
    """start_recording / stop_recording round-trip."""

    def test_returns_valid_wav(self, mock_sd, recorder):
        # Simulate InputStream that does nothing special
        mock_stream = MagicMock()
        mock_sd.InputStream.return_value = mock_stream

        recorder.start_recording()
        mock_stream.start.assert_called_once()

        # Manually inject a frame as the callback would
        frame = np.zeros((1600, 1), dtype=np.int16)
        recorder._frames.append(frame)

        wav_bytes = recorder.stop_recording()
        mock_stream.stop.assert_called_once()
        mock_stream.close.assert_called_once()

        assert len(wav_bytes) > 44  # WAV header is 44 bytes

        # Parse the WAV to verify format
        buf = io.BytesIO(wav_bytes)
        with wave.open(buf, "rb") as wf:
            assert wf.getframerate() == 16000
            assert wf.getnchannels() == 1
            assert wf.getsampwidth() == 2

    def test_empty_recording_returns_empty_bytes(self, mock_sd, recorder):
        mock_stream = MagicMock()
        mock_sd.InputStream.return_value = mock_stream

        recorder.start_recording()
        # Don't add any frames
        result = recorder.stop_recording()
        assert result == b""

    def test_stop_without_start(self, mock_sd, recorder):
        result = recorder.stop_recording()
        assert result == b""


class TestIsSilence:
    """_is_silence helper tests."""

    def test_silent_data(self, recorder):
        data = np.zeros((1600, 1), dtype=np.int16)
        assert recorder._is_silence(data) is True

    def test_loud_data(self, recorder):
        # Full-scale signal is way above 0.03 threshold
        data = np.full((1600, 1), 16000, dtype=np.int16)
        assert recorder._is_silence(data) is False

    def test_near_threshold(self, recorder):
        # RMS of constant value v: v/32768
        # threshold = 0.03 -> value = 0.03 * 32768 ~ 983
        # Just below threshold
        data = np.full((1600, 1), 900, dtype=np.int16)
        assert recorder._is_silence(data) is True

        # Just above threshold
        data = np.full((1600, 1), 1100, dtype=np.int16)
        assert recorder._is_silence(data) is False


class TestRecordUntilSilence:
    """record_until_silence stops on silence or max duration."""

    def test_stops_on_silence(self, mock_sd, recorder):
        mock_stream = MagicMock()
        mock_sd.InputStream.return_value = mock_stream

        # Return silent blocks every time
        silent_block = np.zeros((1600, 1), dtype=np.int16)
        mock_stream.read.return_value = (silent_block, False)

        wav_bytes = recorder.record_until_silence()
        assert len(wav_bytes) > 0
        mock_stream.stop.assert_called_once()
        mock_stream.close.assert_called_once()

    def test_returns_valid_wav(self, mock_sd, recorder):
        mock_stream = MagicMock()
        mock_sd.InputStream.return_value = mock_stream

        loud = np.full((1600, 1), 5000, dtype=np.int16)
        silent = np.zeros((1600, 1), dtype=np.int16)

        # 5 loud blocks then silent blocks
        blocks = [loud] * 5 + [silent] * 20
        mock_stream.read.side_effect = [(b, False) for b in blocks]

        wav_bytes = recorder.record_until_silence()
        buf = io.BytesIO(wav_bytes)
        with wave.open(buf, "rb") as wf:
            assert wf.getframerate() == 16000
            assert wf.getnchannels() == 1
            assert wf.getsampwidth() == 2
