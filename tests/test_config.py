"""Tests for nod.config."""

import sys
from pathlib import Path

from nod.config import NodConfig, get_config, reset_config


class TestNodConfig:
    def test_default_values(self):
        config = NodConfig()
        assert config.sample_rate == 16000
        assert config.channels == 1
        assert config.silence_threshold == 0.03
        assert config.silence_duration == 1.5
        assert config.max_record_seconds == 30
        assert config.chunk_size == 512
        assert config.chunk_overlap == 50
        assert config.top_k == 3
        assert config.button_pin == 17
        assert config.led_pin == 27
        assert config.log_level == "INFO"
        assert config.embedding_model_name == "all-MiniLM-L6-v2"

    def test_dev_mode_detection(self):
        config = NodConfig()
        expected = sys.platform != "linux"
        assert config.dev_mode == expected

    def test_dev_mode_override(self):
        config = NodConfig(dev_mode=True)
        assert config.dev_mode is True
        config2 = NodConfig(dev_mode=False)
        assert config2.dev_mode is False

    def test_directories_resolved(self):
        config = NodConfig()
        assert config.chroma_persist_dir
        assert config.documents_dir
        assert config.usb_watch_dir

    def test_ensure_directories(self, tmp_path):
        config = NodConfig(
            base_dir=tmp_path,
            chroma_persist_dir=str(tmp_path / "chroma"),
            documents_dir=str(tmp_path / "docs"),
            usb_watch_dir=str(tmp_path / "usb"),
        )
        config.ensure_directories()
        assert Path(config.chroma_persist_dir).is_dir()
        assert Path(config.documents_dir).is_dir()
        assert Path(config.usb_watch_dir).is_dir()

    def test_model_paths_exist(self):
        config = NodConfig()
        assert config.llm_model_path
        assert config.whisper_model_path
        assert config.piper_model_path
        assert config.piper_config_path

    def test_base_dir_is_path(self):
        config = NodConfig()
        assert isinstance(config.base_dir, Path)

    def test_custom_base_dir(self, tmp_path):
        config = NodConfig(base_dir=tmp_path)
        assert config.base_dir == tmp_path
        assert str(tmp_path) in config.chroma_persist_dir


class TestGetConfig:
    def setup_method(self):
        reset_config()

    def teardown_method(self):
        reset_config()

    def test_returns_config(self):
        config = get_config()
        assert isinstance(config, NodConfig)

    def test_singleton(self):
        c1 = get_config()
        c2 = get_config()
        assert c1 is c2

    def test_reset(self):
        c1 = get_config()
        reset_config()
        c2 = get_config()
        assert c1 is not c2
