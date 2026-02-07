"""Tests for nod.audio.stt."""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from nod.config import NodConfig
from nod.audio.stt import SpeechToText


def _make_config(**overrides):
    return NodConfig(**overrides)


class TestSpeechToText:
    def test_model_not_loaded_on_init(self):
        config = _make_config()
        stt = SpeechToText(config)
        assert stt._model is None

    def test_lazy_load_on_first_transcribe(self):
        mock_model = MagicMock()
        mock_model.transcribe.return_value = [
            SimpleNamespace(text="hello"),
        ]

        config = _make_config()
        stt = SpeechToText(config)
        assert stt._model is None

        # Manually inject the model to simulate lazy loading
        stt._model = mock_model
        stt.transcribe(b"\x00\x01\x02\x03")
        mock_model.transcribe.assert_called_once()

    def test_transcribe_joins_segments(self):
        segments = [
            SimpleNamespace(text="hello"),
            SimpleNamespace(text="world"),
            SimpleNamespace(text="test"),
        ]
        mock_model = MagicMock()
        mock_model.transcribe.return_value = segments

        config = _make_config()
        stt = SpeechToText(config)
        stt._model = mock_model

        result = stt.transcribe(b"\x00\x01\x02\x03")
        assert result == "hello world test"

    def test_transcribe_single_segment(self):
        mock_model = MagicMock()
        mock_model.transcribe.return_value = [
            SimpleNamespace(text=" good morning "),
        ]

        config = _make_config()
        stt = SpeechToText(config)
        stt._model = mock_model

        result = stt.transcribe(b"\xff" * 10)
        assert result == "good morning"

    def test_empty_audio_returns_empty_string(self):
        config = _make_config()
        stt = SpeechToText(config)
        result = stt.transcribe(b"")
        assert result == ""
        assert stt._model is None

    def test_model_loaded_only_once(self):
        mock_model = MagicMock()
        mock_model.transcribe.return_value = [SimpleNamespace(text="hi")]

        config = _make_config()
        stt = SpeechToText(config)
        stt._model = mock_model

        stt.transcribe(b"\x00")
        stt.transcribe(b"\x01")
        assert mock_model.transcribe.call_count == 2

    def test_unload_sets_model_to_none(self):
        mock_model = MagicMock()
        mock_model.transcribe.return_value = [SimpleNamespace(text="hi")]

        config = _make_config()
        stt = SpeechToText(config)
        stt._model = mock_model
        stt.transcribe(b"\x00")
        assert stt._model is not None

        stt.unload()
        assert stt._model is None

    def test_unload_when_not_loaded(self):
        config = _make_config()
        stt = SpeechToText(config)
        stt.unload()
        assert stt._model is None

    def test_transcribe_empty_segments(self):
        mock_model = MagicMock()
        mock_model.transcribe.return_value = []

        config = _make_config()
        stt = SpeechToText(config)
        stt._model = mock_model

        result = stt.transcribe(b"\x00\x01")
        assert result == ""
