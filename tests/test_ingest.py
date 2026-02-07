"""Tests for nod.rag.ingest."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from nod.config import NodConfig
from nod.rag.chunker import DocumentChunker
from nod.rag.ingest import DocumentIngestor


@pytest.fixture
def config():
    return NodConfig(chunk_size=200, chunk_overlap=20)


@pytest.fixture
def chunker(config):
    return DocumentChunker(config)


@pytest.fixture
def mock_vectorstore():
    vs = MagicMock()
    vs.add_documents = MagicMock()
    return vs


@pytest.fixture
def ingestor(chunker, mock_vectorstore):
    return DocumentIngestor(chunker, mock_vectorstore)


class TestExtractText:
    def test_extract_txt(self, ingestor, tmp_path):
        f = tmp_path / "hello.txt"
        f.write_text("Hello, world!", encoding="utf-8")
        assert ingestor._extract_txt(str(f)) == "Hello, world!"

    def test_extract_md(self, ingestor, tmp_path):
        f = tmp_path / "readme.md"
        f.write_text("# Title\nBody text.", encoding="utf-8")
        assert ingestor._extract_md(str(f)) == "# Title\nBody text."

    @patch("PyPDF2.PdfReader")
    def test_extract_pdf(self, mock_reader_cls, ingestor):
        page1, page2 = MagicMock(), MagicMock()
        page1.extract_text.return_value = "Page one."
        page2.extract_text.return_value = "Page two."
        mock_reader_cls.return_value.pages = [page1, page2]

        result = ingestor._extract_pdf("fake.pdf")
        assert result == "Page one.\nPage two."

    @patch("docx.Document")
    def test_extract_docx(self, mock_doc_cls, ingestor):
        p1, p2 = MagicMock(), MagicMock()
        p1.text = "Paragraph one."
        p2.text = "Paragraph two."
        mock_doc_cls.return_value.paragraphs = [p1, p2]

        result = ingestor._extract_docx("fake.docx")
        assert result == "Paragraph one.\nParagraph two."

    def test_unsupported_extension_returns_empty(self, ingestor):
        assert ingestor._extract_text("file.xyz") == ""


class TestIngestDirectory:
    def test_processes_txt_and_md_files(self, ingestor, tmp_path):
        (tmp_path / "a.txt").write_text("Text A.", encoding="utf-8")
        (tmp_path / "b.md").write_text("Text B.", encoding="utf-8")
        (tmp_path / "c.jpg").write_bytes(b"\x00")  # should be skipped

        stats = ingestor.ingest_directory(str(tmp_path))
        assert stats["files_processed"] == 2
        assert stats["chunks_added"] >= 2
        assert stats["errors"] == []

    def test_nonexistent_dir_returns_zeros(self, ingestor):
        stats = ingestor.ingest_directory("/nonexistent/path")
        assert stats["files_processed"] == 0
        assert stats["chunks_added"] == 0

    def test_errors_are_captured(self, ingestor, mock_vectorstore, tmp_path):
        (tmp_path / "bad.txt").write_text("data", encoding="utf-8")
        mock_vectorstore.add_documents.side_effect = RuntimeError("boom")

        stats = ingestor.ingest_directory(str(tmp_path))
        assert len(stats["errors"]) == 1

    def test_empty_files_skipped(self, ingestor, tmp_path):
        (tmp_path / "empty.txt").write_text("", encoding="utf-8")
        stats = ingestor.ingest_directory(str(tmp_path))
        assert stats["files_processed"] == 0
        assert stats["chunks_added"] == 0
