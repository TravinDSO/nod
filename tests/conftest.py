"""Shared pytest fixtures for the nod test suite."""

import math
import struct
import sys
import wave
import io
from pathlib import Path
from unittest.mock import MagicMock

import pytest

# ---------------------------------------------------------------------------
# Pre-mock unavailable native modules so source files can be imported.
# These mocks are only used when the real packages are not installed.
# ---------------------------------------------------------------------------

for _mod_name in [
    "sounddevice",
    "pywhispercpp", "pywhispercpp.model",
    "piper",
    "llama_cpp",
    "gpiozero",
    "pyudev",
    "sentence_transformers",
]:
    if _mod_name not in sys.modules:
        sys.modules[_mod_name] = MagicMock()

from nod.config import NodConfig, reset_config


# ---------------------------------------------------------------------------
# Configuration fixture
# ---------------------------------------------------------------------------

@pytest.fixture()
def test_config(tmp_path: Path) -> NodConfig:
    """Return a NodConfig rooted in a temporary directory with dev_mode on.

    The three data sub-directories (chroma, documents, usb_watch) are
    automatically resolved under *tmp_path* by NodConfig.__post_init__,
    and ``ensure_directories`` is called so they exist on disk.
    The global config singleton is reset before and after to avoid leaking
    state between tests.
    """
    reset_config()
    config = NodConfig(base_dir=tmp_path, dev_mode=True)
    config.ensure_directories()
    yield config
    reset_config()


# ---------------------------------------------------------------------------
# Synthetic audio fixture
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def sample_wav_bytes() -> bytes:
    """Generate a 1-second 440 Hz sine-wave WAV file as raw bytes.

    Parameters baked in:
      - sample rate : 16 000 Hz
      - channels    : 1  (mono)
      - sample width: 2  bytes (16-bit signed PCM)
      - duration    : 1  second
      - frequency   : 440 Hz (concert A)
    """
    sample_rate = 16_000
    num_channels = 1
    sample_width = 2  # bytes (16-bit)
    duration_s = 1.0
    frequency_hz = 440.0

    num_samples = int(sample_rate * duration_s)
    max_amplitude = (2 ** (sample_width * 8 - 1)) - 1  # 32767 for 16-bit

    # Build raw PCM samples using struct (no numpy dependency).
    raw_samples = b"".join(
        struct.pack(
            "<h",
            int(max_amplitude * math.sin(2.0 * math.pi * frequency_hz * i / sample_rate)),
        )
        for i in range(num_samples)
    )

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(num_channels)
        wf.setsampwidth(sample_width)
        wf.setframerate(sample_rate)
        wf.writeframes(raw_samples)

    return buf.getvalue()


# ---------------------------------------------------------------------------
# Sample text file fixture
# ---------------------------------------------------------------------------

_SAMPLE_TEXT = (
    "Nod is a lightweight, offline voice assistant designed for the "
    "Raspberry Pi. It listens for a wake word, transcribes speech with "
    "Whisper, retrieves relevant context from local documents using RAG, "
    "generates a response with a small language model, and speaks the "
    "answer back through Piper TTS."
)


@pytest.fixture()
def sample_text_file(tmp_path: Path) -> Path:
    """Create a temporary .txt file containing sample text and return its path."""
    filepath = tmp_path / "sample.txt"
    filepath.write_text(_SAMPLE_TEXT, encoding="utf-8")
    return filepath


# ---------------------------------------------------------------------------
# Temporary documents directory fixture
# ---------------------------------------------------------------------------

_DOC_CONTENTS = {
    "readme.md": (
        "# Project Nod\n\n"
        "Nod is an offline voice assistant that runs entirely on a "
        "Raspberry Pi. It combines speech recognition, retrieval-augmented "
        "generation, and text-to-speech into a single portable device.\n"
    ),
    "faq.txt": (
        "Q: Does Nod require an internet connection?\n"
        "A: No. All models run locally on the device.\n\n"
        "Q: What language model does Nod use?\n"
        "A: Nod uses a quantised Qwen 2.5 1.5B model via llama.cpp.\n"
    ),
    "notes.md": (
        "## Development Notes\n\n"
        "- Whisper tiny.en is used for fast transcription.\n"
        "- Piper provides low-latency neural TTS.\n"
        "- ChromaDB stores document embeddings for RAG retrieval.\n"
    ),
    "hardware.txt": (
        "The recommended hardware setup is a Raspberry Pi 4 (4 GB) with "
        "a ReSpeaker USB microphone and a 3.5 mm speaker. A momentary "
        "push-button on GPIO 17 triggers recording.\n"
    ),
}


@pytest.fixture()
def temp_documents_dir(tmp_path: Path) -> Path:
    """Create a temporary directory populated with sample .txt and .md files.

    Returns the Path to the directory.  The directory contains:
      - readme.md
      - faq.txt
      - notes.md
      - hardware.txt
    """
    docs_dir = tmp_path / "documents"
    docs_dir.mkdir()
    for filename, content in _DOC_CONTENTS.items():
        (docs_dir / filename).write_text(content, encoding="utf-8")
    return docs_dir
