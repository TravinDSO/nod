# Claude Code Instructions

## Workflow Rules
- **Always run regression tests** (`python -m pytest tests/ -v`) after every code change
- **Update tests when necessary** — if source changes break tests, fix the tests as part of the same change
- Never leave the codebase in a state where tests fail

## Project Overview
- Portable voice RAG device for Raspberry Pi 5 (8GB)
- Python 3.11+, feature-aligned modules: audio/, rag/, llm/, hardware/
- Dev mode on Windows with keyboard/folder-watch fallbacks
- One class per file, ~150 line max
- pipeline.py is the only cross-module import file

## Key Patterns
- Lazy model loading everywhere (STT, TTS, LLM, embeddings)
- Lazy imports for native libs: sounddevice imported inside methods (not at module level) so app starts without PortAudio
- Threading lock in pipeline prevents concurrent Q&A and ingestion

## Testing
- 116 tests, all pass on Windows without any AI models installed
- Pre-mock native libs in conftest.py via `sys.modules[name] = MagicMock()` before source imports
- Direct model injection over @patch: for lazy-loaded models, set `obj._model = mock` directly
- For lazy imports (e.g., `import sounddevice as sd` inside a method), use `sys.modules["sounddevice"] = MagicMock()` in a fixture, not `@patch("module.sd")`
