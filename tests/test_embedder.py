"""Tests for nod.rag.embedder."""

from unittest.mock import MagicMock

import numpy as np
import pytest

from nod.config import NodConfig
from nod.rag.embedder import NodEmbeddingFunction


@pytest.fixture
def config():
    return NodConfig(embedding_model_name="all-MiniLM-L6-v2")


class TestNodEmbeddingFunction:
    def test_lazy_loading_model_is_none_initially(self, config):
        ef = NodEmbeddingFunction(config)
        assert ef._model is None

    def test_ensure_model_loads_on_first_call(self, config):
        mock_model = MagicMock()
        mock_model.encode.return_value = np.random.rand(2, 384).astype(
            np.float32
        )

        ef = NodEmbeddingFunction(config)
        assert ef._model is None

        # Inject mock model to simulate lazy loading
        ef._model = mock_model
        result = ef(["hello", "world"])

        assert len(result) == 2
        mock_model.encode.assert_called_once_with(["hello", "world"])

    def test_call_returns_embeddings(self, config):
        mock_model = MagicMock()
        fake_embeddings = np.random.rand(3, 384).astype(np.float32)
        mock_model.encode.return_value = fake_embeddings

        ef = NodEmbeddingFunction(config)
        ef._model = mock_model

        result = ef(["a", "b", "c"])

        assert len(result) == 3
        for vec in result:
            assert len(vec) == 384

    def test_model_loaded_only_once(self, config):
        mock_model = MagicMock()
        mock_model.encode.return_value = np.random.rand(1, 384).astype(
            np.float32
        )

        ef = NodEmbeddingFunction(config)
        ef._model = mock_model

        ef(["first"])
        ef(["second"])
        assert mock_model.encode.call_count == 2

    def test_unload_sets_model_to_none(self, config):
        ef = NodEmbeddingFunction(config)
        ef._model = MagicMock()
        ef.unload()
        assert ef._model is None
