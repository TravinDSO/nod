"""Tests for nod.rag.retriever."""

from unittest.mock import MagicMock

import pytest

from nod.config import NodConfig
from nod.rag.retriever import Retriever


@pytest.fixture
def config():
    return NodConfig(top_k=3)


@pytest.fixture
def mock_vectorstore():
    return MagicMock()


@pytest.fixture
def retriever(mock_vectorstore, config):
    return Retriever(mock_vectorstore, config)


class TestRetriever:
    def test_retrieve_delegates_to_vectorstore(
        self, retriever, mock_vectorstore
    ):
        mock_vectorstore.query.return_value = ["doc1", "doc2", "doc3"]
        results = retriever.retrieve("What is nod?")
        mock_vectorstore.query.assert_called_once_with("What is nod?", 3)
        assert results == ["doc1", "doc2", "doc3"]

    def test_retrieve_uses_config_top_k(self, mock_vectorstore):
        config = NodConfig(top_k=5)
        r = Retriever(mock_vectorstore, config)
        mock_vectorstore.query.return_value = ["a", "b", "c", "d", "e"]
        r.retrieve("question")
        mock_vectorstore.query.assert_called_once_with("question", 5)

    def test_has_documents_true(self, retriever, mock_vectorstore):
        mock_vectorstore.count.return_value = 10
        assert retriever.has_documents() is True

    def test_has_documents_false(self, retriever, mock_vectorstore):
        mock_vectorstore.count.return_value = 0
        assert retriever.has_documents() is False

    def test_retrieve_returns_empty_for_empty_store(
        self, retriever, mock_vectorstore
    ):
        mock_vectorstore.query.return_value = []
        results = retriever.retrieve("anything")
        assert results == []
