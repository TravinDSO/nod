"""Tests for nod.rag.vectorstore."""

from unittest.mock import MagicMock, patch

import pytest

from nod.config import NodConfig
from nod.rag.vectorstore import VectorStore


@pytest.fixture
def config(tmp_path):
    return NodConfig(
        base_dir=tmp_path, chroma_persist_dir=str(tmp_path / "chroma")
    )


@pytest.fixture
def mock_collection():
    coll = MagicMock()
    coll.count.return_value = 0
    coll.query.return_value = {"documents": [[]], "ids": [[]]}
    return coll


@pytest.fixture
def mock_client(mock_collection):
    client = MagicMock()
    client.get_or_create_collection.return_value = mock_collection
    return client


@pytest.fixture
def store(config, mock_client):
    ef = MagicMock()
    return VectorStore(config, embedding_function=ef, client=mock_client)


class TestVectorStore:
    def test_add_documents(self, store, mock_collection):
        chunks = [
            {"text": "hello world", "metadata": {"source": "a.txt"}},
            {"text": "foo bar", "metadata": {"source": "b.txt"}},
        ]
        store.add_documents(chunks)
        mock_collection.add.assert_called_once()
        call_kwargs = mock_collection.add.call_args
        assert len(call_kwargs.kwargs["ids"]) == 2
        assert call_kwargs.kwargs["documents"] == [
            "hello world",
            "foo bar",
        ]

    def test_add_empty_chunks_is_noop(self, store, mock_collection):
        store.add_documents([])
        mock_collection.add.assert_not_called()

    def test_query_returns_documents(self, store, mock_collection):
        mock_collection.count.return_value = 5
        mock_collection.query.return_value = {
            "documents": [["doc1", "doc2"]],
            "ids": [["id1", "id2"]],
        }
        results = store.query("test question", top_k=2)
        assert results == ["doc1", "doc2"]
        mock_collection.query.assert_called_once_with(
            query_texts=["test question"], n_results=2
        )

    def test_query_empty_store_returns_empty_list(self, store, mock_collection):
        mock_collection.count.return_value = 0
        results = store.query("anything")
        assert results == []
        mock_collection.query.assert_not_called()

    def test_count(self, store, mock_collection):
        mock_collection.count.return_value = 42
        assert store.count() == 42

    def test_clear_resets_collection(self, store, mock_client, mock_collection):
        store.clear()
        mock_client.delete_collection.assert_called_once_with("nod_documents")
        assert mock_client.get_or_create_collection.call_count == 2

    def test_query_uses_config_top_k(self, config, mock_client, mock_collection):
        config.top_k = 5
        mock_collection.count.return_value = 10
        mock_collection.query.return_value = {
            "documents": [["a", "b", "c", "d", "e"]]
        }
        ef = MagicMock()
        vs = VectorStore(config, embedding_function=ef, client=mock_client)
        vs.query("hello")
        mock_collection.query.assert_called_with(
            query_texts=["hello"], n_results=5
        )
