"""Document ingestion for the RAG pipeline."""

import logging
from pathlib import Path

from nod.rag.chunker import DocumentChunker
from nod.rag.vectorstore import VectorStore

logger = logging.getLogger(__name__)

_SUPPORTED_EXTENSIONS = {".txt", ".pdf", ".docx", ".md"}


class DocumentIngestor:
    """Scan a directory, extract text, chunk, and store in the vector DB."""

    def __init__(
        self, chunker: DocumentChunker, vectorstore: VectorStore
    ) -> None:
        self._chunker = chunker
        self._vectorstore = vectorstore

    def ingest_directory(self, path: str) -> dict:
        """Process all supported files under *path*.

        Returns a summary dict with keys
        ``files_processed``, ``chunks_added``, and ``errors``.
        """
        dir_path = Path(path)
        stats: dict = {"files_processed": 0, "chunks_added": 0, "errors": []}

        if not dir_path.is_dir():
            logger.warning("Directory does not exist: %s", path)
            return stats

        for filepath in sorted(dir_path.iterdir()):
            if filepath.suffix.lower() not in _SUPPORTED_EXTENSIONS:
                continue
            try:
                text = self._extract_text(str(filepath))
                if not text.strip():
                    continue
                chunks = self._chunker.chunk(
                    text, metadata={"source": filepath.name}
                )
                self._vectorstore.add_documents(chunks)
                stats["files_processed"] += 1
                stats["chunks_added"] += len(chunks)
            except Exception as exc:
                logger.error("Error processing %s: %s", filepath, exc)
                stats["errors"].append(str(filepath))

        logger.info(
            "Ingestion complete: %d files, %d chunks, %d errors.",
            stats["files_processed"],
            stats["chunks_added"],
            len(stats["errors"]),
        )
        return stats

    # ------------------------------------------------------------------
    # Text extraction helpers
    # ------------------------------------------------------------------

    def _extract_text(self, filepath: str) -> str:
        ext = Path(filepath).suffix.lower()
        extractors = {
            ".txt": self._extract_txt,
            ".pdf": self._extract_pdf,
            ".docx": self._extract_docx,
            ".md": self._extract_md,
        }
        extractor = extractors.get(ext)
        if extractor is None:
            return ""
        return extractor(filepath)

    @staticmethod
    def _extract_txt(path: str) -> str:
        return Path(path).read_text(encoding="utf-8")

    @staticmethod
    def _extract_pdf(path: str) -> str:
        import PyPDF2

        reader = PyPDF2.PdfReader(path)
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    @staticmethod
    def _extract_docx(path: str) -> str:
        import docx

        doc = docx.Document(path)
        return "\n".join(p.text for p in doc.paragraphs)

    @staticmethod
    def _extract_md(path: str) -> str:
        return Path(path).read_text(encoding="utf-8")
