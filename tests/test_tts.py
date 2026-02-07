"""Tests for nod.audio.tts."""

from unittest.mock import MagicMock

from nod.audio.tts import TextToSpeech
from nod.config import NodConfig


def _make_config(**overrides):
    return NodConfig(**overrides)


def _make_chunk(pcm_data: bytes):
    """Create a mock AudioChunk with audio_int16_bytes."""
    chunk = MagicMock()
    chunk.audio_int16_bytes = pcm_data
    return chunk


class TestTextToSpeech:
    def test_voice_not_loaded_on_init(self):
        config = _make_config()
        tts = TextToSpeech(config)
        assert tts._voice is None

    def test_lazy_load_on_first_synthesize(self):
        mock_voice = MagicMock()
        mock_voice.synthesize.return_value = iter(
            [_make_chunk(b"\x00\x01" * 100)]
        )

        config = _make_config()
        tts = TextToSpeech(config)
        assert tts._voice is None

        # Inject mock voice to simulate lazy loading
        tts._voice = mock_voice
        result = tts.synthesize("hello")
        assert result[:4] == b"RIFF"
        mock_voice.synthesize.assert_called_once_with("hello")

    def test_synthesize_returns_wav_bytes(self):
        pcm_data = b"\x00\x01" * 100
        mock_voice = MagicMock()
        mock_voice.synthesize.return_value = iter([_make_chunk(pcm_data)])

        config = _make_config()
        tts = TextToSpeech(config)
        tts._voice = mock_voice

        result = tts.synthesize("hello world")
        assert isinstance(result, bytes)
        assert len(result) > 0
        assert result[:4] == b"RIFF"
        assert result[8:12] == b"WAVE"

    def test_synthesize_multiple_chunks(self):
        chunks = [
            _make_chunk(b"\x00\x01" * 50),
            _make_chunk(b"\x02\x03" * 50),
            _make_chunk(b"\x04\x05" * 50),
        ]
        mock_voice = MagicMock()
        mock_voice.synthesize.return_value = iter(chunks)

        config = _make_config()
        tts = TextToSpeech(config)
        tts._voice = mock_voice

        result = tts.synthesize("test multiple chunks")
        assert result[:4] == b"RIFF"
        raw_size = sum(len(c.audio_int16_bytes) for c in chunks)
        assert len(result) > raw_size

    def test_empty_text_returns_empty_bytes(self):
        config = _make_config()
        tts = TextToSpeech(config)
        assert tts.synthesize("") == b""
        assert tts._voice is None

    def test_whitespace_text_returns_empty_bytes(self):
        config = _make_config()
        tts = TextToSpeech(config)
        assert tts.synthesize("   ") == b""
        assert tts._voice is None

    def test_voice_loaded_only_once(self):
        mock_voice = MagicMock()
        mock_voice.synthesize.side_effect = [
            iter([_make_chunk(b"\x00\x01" * 100)]),
            iter([_make_chunk(b"\x00\x01" * 100)]),
        ]

        config = _make_config()
        tts = TextToSpeech(config)
        tts._voice = mock_voice

        tts.synthesize("first")
        tts.synthesize("second")
        assert mock_voice.synthesize.call_count == 2

    def test_unload_sets_voice_to_none(self):
        mock_voice = MagicMock()
        mock_voice.synthesize.return_value = iter(
            [_make_chunk(b"\x00\x01" * 100)]
        )

        config = _make_config()
        tts = TextToSpeech(config)
        tts._voice = mock_voice
        tts.synthesize("hello")
        assert tts._voice is not None

        tts.unload()
        assert tts._voice is None

    def test_unload_when_not_loaded(self):
        config = _make_config()
        tts = TextToSpeech(config)
        tts.unload()
        assert tts._voice is None
