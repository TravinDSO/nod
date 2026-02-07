# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Run all tests (no models or hardware needed)
python -m pytest tests/ -v

# Run a single test file
python -m pytest tests/test_tts.py -v

# Run a single test
python -m pytest tests/test_pipeline.py::TestHandleQuestion::test_full_flow_with_rag -v

# Run with coverage
python -m pytest tests/ --cov=nod

# Run the app
python -m nod.main
```

## Workflow Rules

- **Always run `python -m pytest tests/ -v` after every code change**
- If source changes break tests, fix the tests as part of the same change
- Never leave the codebase in a state where tests fail

## Architecture

**Nod** is a portable offline voice RAG assistant for Raspberry Pi 5 (8GB). Python 3.11+.

### Module boundaries

Four feature modules (`nod/audio/`, `nod/rag/`, `nod/llm/`, `nod/hardware/`) plus three root files:

- **`pipeline.py`** is the **only** file that imports across modules. Individual modules never import from each other. This is the central design rule.
- **`main.py`** imports pipeline + hardware to wire events to pipeline methods.
- **`config.py`** holds all parameters in a singleton `NodConfig` dataclass.

### Two runtime flows

1. **Q&A**: button press → `AudioRecorder` → `SpeechToText` → `Retriever` → `LLMInference` → `TextToSpeech` → `AudioPlayer`
2. **Ingestion**: USB insert → `DocumentIngestor` → `DocumentChunker` → `VectorStore`

A `threading.Lock` in pipeline prevents these from running concurrently.

### Dev mode

On non-Linux (Windows/macOS), nod auto-enables dev mode: keyboard replaces GPIO, folder-watch replaces USB detection, LED is no-op. On Windows ARM64 where PortAudio is unavailable, nod further falls back to **text input mode** (type questions at `>` prompt) with `winsound` for playback.

### Key patterns

- **One class per file, ~150 line max.**
- **Lazy model loading**: STT, TTS, LLM, and embeddings all load on first use, not at init. To test, inject mocks directly: `obj._model = mock_model` or `obj._voice = mock_voice`.
- **Lazy imports for native libs**: `sounddevice`, `piper`, `pywhispercpp`, `llama_cpp`, `gpiozero`, `pyudev` are imported inside methods (not at module level) so the app starts without them installed.
- **AudioPlayer dual backend**: tries sounddevice first, falls back to winsound on Windows when PortAudio is missing.

## Testing patterns

- **Pre-mock native libs in `conftest.py`**: `sys.modules[name] = MagicMock()` for sounddevice, pywhispercpp, piper, llama_cpp, gpiozero, pyudev, sentence_transformers — done before any source imports.
- **Direct model injection over `@patch`**: for lazy-loaded models, set `obj._model = mock` directly rather than patching import paths.
- **`sys.modules` mock for lazy imports**: when a module is imported inside a method (e.g., `import sounddevice as sd`), use `sys.modules["sounddevice"] = MagicMock()` in a fixture, not `@patch("module.sd")`.
- **Pipeline tests** use `@patch` on pipeline's imported class names (e.g., `patch("nod.pipeline.AudioRecorder")`) since pipeline is the cross-module importer.
- 116 tests, all pass on Windows without AI models or hardware.
