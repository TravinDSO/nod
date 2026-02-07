"""Tests for nod.pipeline — all sub-components are mocked."""

import threading
from unittest.mock import MagicMock, patch

import pytest

from nod.config import NodConfig


@pytest.fixture
def config(tmp_path):
    return NodConfig(
        base_dir=tmp_path,
        dev_mode=True,
        chroma_persist_dir=str(tmp_path / "chroma"),
        documents_dir=str(tmp_path / "docs"),
        usb_watch_dir=str(tmp_path / "usb"),
    )


@pytest.fixture
def pipeline(config):
    """Create a NodPipeline with every component mocked out."""
    with (
        patch("nod.pipeline.AudioRecorder"),
        patch("nod.pipeline.AudioPlayer"),
        patch("nod.pipeline.SpeechToText") as MockSTT,
        patch("nod.pipeline.TextToSpeech") as MockTTS,
        patch("nod.pipeline.LLMInference") as MockLLM,
        patch("nod.pipeline.NodEmbeddingFunction"),
        patch("nod.pipeline.VectorStore"),
        patch("nod.pipeline.DocumentChunker"),
        patch("nod.pipeline.DocumentIngestor"),
        patch("nod.pipeline.Retriever") as MockRetriever,
        patch("nod.pipeline.StatusLED"),
    ):
        from nod.pipeline import NodPipeline

        p = NodPipeline(config)
        yield p


class TestHandleQuestion:
    def test_full_flow_with_rag(self, pipeline):
        pipeline.stt.transcribe.return_value = "What is VCI?"
        pipeline.retriever.has_documents.return_value = True
        pipeline.retriever.retrieve.return_value = ["VCI is a research program."]
        pipeline.llm.generate_with_context.return_value = "VCI is a research program."
        pipeline.tts.synthesize.return_value = b"fake_wav"

        pipeline.handle_question(b"audio_data")

        pipeline.stt.transcribe.assert_called_once_with(b"audio_data")
        pipeline.retriever.has_documents.assert_called_once()
        pipeline.retriever.retrieve.assert_called_once_with("What is VCI?")
        pipeline.llm.generate_with_context.assert_called_once()
        pipeline.tts.synthesize.assert_called_once_with("VCI is a research program.")
        pipeline.player.play.assert_called_once_with(b"fake_wav")

    def test_flow_without_documents(self, pipeline):
        pipeline.stt.transcribe.return_value = "Hello"
        pipeline.retriever.has_documents.return_value = False
        pipeline.llm.generate.return_value = "Hi there!"
        pipeline.tts.synthesize.return_value = b"wav"

        pipeline.handle_question(b"audio")

        pipeline.llm.generate.assert_called_once_with("Hello")
        pipeline.llm.generate_with_context.assert_not_called()

    def test_empty_transcription(self, pipeline):
        pipeline.stt.transcribe.return_value = ""

        pipeline.handle_question(b"audio")

        pipeline.llm.generate.assert_not_called()
        pipeline.llm.generate_with_context.assert_not_called()
        pipeline.player.play_tone.assert_called()

    def test_led_feedback(self, pipeline):
        pipeline.stt.transcribe.return_value = "test"
        pipeline.retriever.has_documents.return_value = False
        pipeline.llm.generate.return_value = "answer"
        pipeline.tts.synthesize.return_value = b"wav"

        pipeline.handle_question(b"audio")

        pipeline.led.on.assert_called()
        pipeline.led.off.assert_called()

    def test_error_produces_spoken_error(self, pipeline):
        pipeline.stt.transcribe.side_effect = RuntimeError("boom")
        pipeline.tts.synthesize.return_value = b"error_wav"

        pipeline.handle_question(b"audio")

        # Should attempt to speak an error message
        pipeline.tts.synthesize.assert_called()

    def test_busy_lock_prevents_concurrent(self, pipeline):
        # Acquire the lock manually to simulate busy state
        pipeline._busy_lock.acquire()

        pipeline.handle_question(b"audio")

        # Should play a busy tone, not process
        pipeline.player.play_tone.assert_called()
        pipeline.stt.transcribe.assert_not_called()

        pipeline._busy_lock.release()


class TestHandleQuestionText:
    def test_full_flow_with_rag(self, pipeline):
        pipeline.retriever.has_documents.return_value = True
        pipeline.retriever.retrieve.return_value = ["VCI is a research program."]
        pipeline.llm.generate_with_context.return_value = "VCI is a research program."
        pipeline.tts.synthesize.return_value = b"fake_wav"

        pipeline.handle_question_text("What is VCI?")

        pipeline.retriever.has_documents.assert_called_once()
        pipeline.retriever.retrieve.assert_called_once_with("What is VCI?")
        pipeline.llm.generate_with_context.assert_called_once()
        pipeline.tts.synthesize.assert_called_once()
        pipeline.player.play.assert_called_once()

    def test_flow_without_documents(self, pipeline):
        pipeline.retriever.has_documents.return_value = False
        pipeline.llm.generate.return_value = "Hi there!"
        pipeline.tts.synthesize.return_value = b"wav"

        pipeline.handle_question_text("Hello")

        pipeline.llm.generate.assert_called_once_with("Hello")
        pipeline.llm.generate_with_context.assert_not_called()

    def test_empty_text(self, pipeline):
        pipeline.handle_question_text("")

        pipeline.llm.generate.assert_not_called()
        pipeline.llm.generate_with_context.assert_not_called()


class TestHandleUSBInsertion:
    def test_ingestion_flow(self, pipeline):
        pipeline.ingestor.ingest_directory.return_value = {
            "files_processed": 3,
            "chunks_added": 15,
            "errors": [],
        }
        pipeline.tts.synthesize.return_value = b"wav"

        pipeline.handle_usb_insertion("/media/usb")

        pipeline.ingestor.ingest_directory.assert_called_once_with("/media/usb")
        pipeline.tts.synthesize.assert_called()
        pipeline.player.play.assert_called()

    def test_led_blinks_during_ingestion(self, pipeline):
        pipeline.ingestor.ingest_directory.return_value = {
            "files_processed": 0,
            "chunks_added": 0,
            "errors": [],
        }
        pipeline.tts.synthesize.return_value = b"wav"

        pipeline.handle_usb_insertion("/path")

        pipeline.led.blink.assert_called()
        pipeline.led.off.assert_called()


class TestShutdown:
    def test_shutdown_unloads_all(self, pipeline):
        pipeline.shutdown()

        pipeline.stt.unload.assert_called_once()
        pipeline.tts.unload.assert_called_once()
        pipeline.llm.unload.assert_called_once()
        pipeline.embedder.unload.assert_called_once()
        pipeline.led.cleanup.assert_called_once()
