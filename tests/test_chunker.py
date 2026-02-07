"""Tests for nod.rag.chunker."""

from nod.config import NodConfig
from nod.rag.chunker import DocumentChunker


def _make_chunker(chunk_size=100, chunk_overlap=20):
    config = NodConfig(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    return DocumentChunker(config)


class TestDocumentChunker:
    def test_empty_text_returns_empty_list(self):
        chunker = _make_chunker()
        assert chunker.chunk("") == []
        assert chunker.chunk("   ") == []

    def test_chunks_respect_size_limit(self):
        chunker = _make_chunker(chunk_size=100, chunk_overlap=20)
        text = "word " * 200  # ~1000 chars
        chunks = chunker.chunk(text)
        assert len(chunks) > 1
        for c in chunks:
            assert len(c["text"]) <= 100

    def test_overlap_produces_shared_text(self):
        chunker = _make_chunker(chunk_size=60, chunk_overlap=20)
        text = "abcdefghij " * 20  # ~220 chars
        chunks = chunker.chunk(text)
        assert len(chunks) >= 2
        # Consecutive chunks should share some content
        for i in range(len(chunks) - 1):
            tail = chunks[i]["text"][-20:]
            assert tail in chunks[i + 1]["text"]

    def test_metadata_propagates(self):
        chunker = _make_chunker(chunk_size=50, chunk_overlap=10)
        text = "hello world " * 20
        meta = {"source": "test.txt", "page": 1}
        chunks = chunker.chunk(text, metadata=meta)
        assert len(chunks) >= 1
        for c in chunks:
            assert c["metadata"]["source"] == "test.txt"
            assert c["metadata"]["page"] == 1

    def test_default_metadata_is_empty_dict(self):
        chunker = _make_chunker()
        chunks = chunker.chunk("Some short text that fits in one chunk.")
        assert len(chunks) == 1
        assert chunks[0]["metadata"] == {}

    def test_single_chunk_for_short_text(self):
        chunker = _make_chunker(chunk_size=500)
        text = "A short sentence."
        chunks = chunker.chunk(text)
        assert len(chunks) == 1
        assert chunks[0]["text"] == text
