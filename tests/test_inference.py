"""Tests for nod.llm.inference."""

from unittest.mock import MagicMock

import pytest

from nod.config import NodConfig
from nod.llm.inference import LLMInference

# Reusable fake completion payload
_FAKE_RESPONSE = {
    "choices": [{"message": {"content": "test response"}}]
}


@pytest.fixture()
def config(tmp_path):
    return NodConfig(base_dir=tmp_path, llm_model_path="models/fake.gguf")


@pytest.fixture()
def llm_with_mock(config):
    """Return (LLMInference, mock_model) with model pre-injected."""
    llm = LLMInference(config)
    mock_model = MagicMock()
    mock_model.create_chat_completion.return_value = _FAKE_RESPONSE
    llm._model = mock_model
    return llm, mock_model


class TestLazyLoading:
    def test_model_is_none_before_generate(self, config):
        llm = LLMInference(config)
        assert llm._model is None

    def test_unload_sets_model_to_none(self, llm_with_mock):
        llm, _ = llm_with_mock
        assert llm._model is not None
        llm.unload()
        assert llm._model is None


class TestGenerate:
    def test_returns_stripped_text(self, llm_with_mock):
        llm, _ = llm_with_mock
        result = llm.generate("What is Nod?")
        assert result == "test response"

    def test_passes_correct_messages(self, llm_with_mock):
        llm, mock_model = llm_with_mock
        llm.generate("What is Nod?")

        call_kwargs = mock_model.create_chat_completion.call_args
        messages = call_kwargs.kwargs["messages"]

        assert len(messages) == 2
        assert messages[0]["role"] == "system"
        assert messages[1]["role"] == "user"
        assert messages[1]["content"] == "What is Nod?"

    def test_passes_stop_and_max_tokens(self, llm_with_mock):
        llm, mock_model = llm_with_mock
        llm.generate("hi", max_tokens=100)

        call_kwargs = mock_model.create_chat_completion.call_args
        assert call_kwargs.kwargs["stop"] == ["<|im_end|>"]
        assert call_kwargs.kwargs["max_tokens"] == 100


class TestGenerateWithContext:
    def test_includes_context_chunks(self, llm_with_mock):
        llm, mock_model = llm_with_mock
        chunks = ["chunk one", "chunk two"]
        llm.generate_with_context("What is Nod?", chunks)

        call_kwargs = mock_model.create_chat_completion.call_args
        user_content = call_kwargs.kwargs["messages"][1]["content"]

        assert "chunk one" in user_content
        assert "chunk two" in user_content
        assert "What is Nod?" in user_content


class TestPromptHelpers:
    def test_build_system_prompt(self):
        prompt = LLMInference._build_system_prompt()
        assert "Nod" in prompt
        assert "voice assistant" in prompt
        assert "context" in prompt

    def test_build_rag_prompt_format(self):
        prompt = LLMInference._build_rag_prompt(
            "What is X?", ["alpha", "beta"]
        )
        assert prompt.startswith("Context:\n---\n")
        assert "alpha\n---\nbeta" in prompt
        assert "Question: What is X?" in prompt
        assert "Answer based on the context above." in prompt
