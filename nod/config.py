"""Configuration for the nod voice assistant."""

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path


def _default_dev_mode() -> bool:
    return sys.platform != "linux"


def _default_base_dir() -> Path:
    return Path(__file__).parent.parent


@dataclass
class NodConfig:
    """All configuration parameters for nod."""

    # Base directory (project root)
    base_dir: Path = field(default_factory=_default_base_dir)

    # Dev mode: use keyboard/folder-watch fallbacks instead of GPIO/pyudev
    dev_mode: bool = field(default_factory=_default_dev_mode)

    # Model paths
    llm_model_path: str = "models/qwen2.5-1.5b-instruct-q4_k_m.gguf"
    whisper_model_path: str = "models/ggml-tiny.en.bin"
    piper_model_path: str = "models/en_US-lessac-medium.onnx"
    piper_config_path: str = "models/en_US-lessac-medium.onnx.json"
    embedding_model_name: str = "all-MiniLM-L6-v2"

    # Audio settings
    sample_rate: int = 16000
    channels: int = 1
    silence_threshold: float = 0.03
    silence_duration: float = 1.5
    max_record_seconds: int = 30

    # RAG settings
    chunk_size: int = 512
    chunk_overlap: int = 50
    top_k: int = 3

    # GPIO pins
    button_pin: int = 17
    led_pin: int = 27

    # Directories (relative to base_dir, resolved in __post_init__)
    chroma_persist_dir: str = ""
    documents_dir: str = ""
    usb_watch_dir: str = ""

    # Logging
    log_level: str = "INFO"

    def __post_init__(self):
        self.base_dir = Path(self.base_dir)
        if not self.chroma_persist_dir:
            self.chroma_persist_dir = str(self.base_dir / "data" / "chroma")
        if not self.documents_dir:
            self.documents_dir = str(self.base_dir / "data" / "documents")
        if not self.usb_watch_dir:
            self.usb_watch_dir = str(self.base_dir / "data" / "usb_watch")

    def ensure_directories(self):
        """Create all required directories."""
        for dir_path in [
            self.chroma_persist_dir,
            self.documents_dir,
            self.usb_watch_dir,
        ]:
            os.makedirs(dir_path, exist_ok=True)


_config_instance = None


def get_config(**overrides) -> NodConfig:
    """Return a singleton NodConfig, creating it on first call."""
    global _config_instance
    if _config_instance is None:
        _config_instance = NodConfig(**overrides)
    return _config_instance


def reset_config():
    """Reset the singleton (useful for testing)."""
    global _config_instance
    _config_instance = None
