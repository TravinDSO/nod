# Build Orchestration: How nod Was Implemented

This document walks through how Claude Code orchestrated the implementation of the nod project, from planning through parallel agent coordination to final test verification.

## Overview

The nod codebase was implemented in a single session using Claude Code's team/agent system. An orchestrator (team lead) broke the plan into tasks, identified dependencies, launched parallel agents for independent work, then handled the integration layer and test fixes itself.

**Result**: 36 source files, 110 passing tests, 8 docs, 3 deployment scripts — built in one coordinated session in under 25 minutes wall-clock time.

## Step 1: Task Decomposition

The implementation plan was broken into 11 discrete tasks:

| # | Task | Dependencies |
|---|------|-------------|
| 1 | Project scaffolding (dirs, `__init__.py`, requirements, setup.py) | None |
| 2 | `config.py` + tests | Task 1 |
| 3 | `conftest.py` shared test fixtures | Task 1 |
| 4 | Audio recorder + player + tests | Tasks 1, 2 |
| 5 | STT + TTS + tests | Tasks 1, 2 |
| 6 | Button handler + tests | Tasks 1, 2 |
| 7 | LLM inference + tests | Tasks 1, 2 |
| 8 | RAG pipeline (5 modules) + tests | Tasks 1, 2 |
| 9 | USB monitor, LED, pipeline, main + tests | Tasks 1–8 |
| 10 | All documentation (7 files) | Task 1 |
| 11 | Deployment scripts (3 files) | Task 1 |

## Step 2: Sequential Foundation (Tasks 1–2)

The orchestrator handled Tasks 1 and 2 directly because everything else depended on them:

1. **Task 1 — Scaffolding**: Created all directories, `__init__.py` files, `requirements.txt`, `requirements-dev.txt`, `setup.py`, and `tests/fixtures/sample.txt`.

2. **Task 2 — Config**: Wrote `nod/config.py` (NodConfig dataclass with all parameters, singleton `get_config()`, directory creation) and `tests/test_config.py` (11 tests covering defaults, overrides, directory creation, singleton behavior).

These two tasks took ~2 minutes. Once complete, all other tasks were unblocked.

## Step 3: Parallel Agent Swarm (Tasks 3–8, 10–11)

With the foundation in place, **8 agents were launched simultaneously**, each working on an independent task:

```
Orchestrator
├── Agent 1 → conftest.py (test fixtures)
├── Agent 2 → recorder.py + player.py + tests
├── Agent 3 → stt.py + tts.py + tests
├── Agent 4 → button.py + tests
├── Agent 5 → inference.py + tests
├── Agent 6 → RAG pipeline (5 source + 5 test files)
├── Agent 7 → Documentation (7 markdown files)
└── Agent 8 → Deployment scripts (3 files)
```

Each agent received a detailed prompt including:
- Exact file paths to create
- Class names, method signatures, and behavior specs
- Test scenarios and what to mock
- Style constraints (under 150 lines per file, logging instead of print)
- Instruction to read `config.py` first to understand the NodConfig API

The agents ran in the background (`run_in_background=true`). The orchestrator polled for completion using `TaskOutput` with blocking reads, processing results as each agent finished.

**Key design decision**: Each agent was `general-purpose` type with `bypassPermissions` mode, giving them full read/write access to create files without interactive approval prompts.

## Step 4: Integration Layer (Task 9)

Once all component agents completed, the orchestrator read every source file they produced to understand the exact APIs:

- `AudioRecorder.start_recording()` / `stop_recording() -> bytes`
- `AudioPlayer.play(wav_bytes)` / `play_tone(frequency, duration)`
- `SpeechToText.transcribe(wav_bytes) -> str`
- `TextToSpeech.synthesize(text) -> bytes`
- `LLMInference.generate(prompt)` / `generate_with_context(question, chunks)`
- `Retriever.retrieve(question) -> list[str]` / `has_documents() -> bool`
- `DocumentIngestor.ingest_directory(path) -> dict`
- `ButtonHandler.setup(on_press, on_release)`
- `NodEmbeddingFunction(config)` implementing ChromaDB's protocol

Then wrote the four integration files:

1. **`usb_monitor.py`** — USB detection with pyudev/watchdog fallback
2. **`led.py`** — Status LED with gpiozero/no-op fallback
3. **`pipeline.py`** — Central orchestrator wiring STT → RAG → LLM → TTS with threading lock
4. **`main.py`** — Entry point with signal handling and startup announcement

Plus two test files: `test_usb_monitor.py` and `test_pipeline.py` (9 tests covering full Q&A flow, ingestion flow, busy lock, error handling, shutdown).

## Step 5: Test Verification and Fixes

First test run: **67 passed, 15 failed, 30 errors**

The failures fell into clear categories:

### Problem 1: Missing native libraries
`sounddevice` couldn't load `libportaudio` on Windows. Module-level `import sounddevice as sd` failed before tests could mock it.

**Fix**: Added pre-mocking in `conftest.py` — before any nod modules are imported, insert `MagicMock()` into `sys.modules` for all unavailable native packages (sounddevice, pywhispercpp, piper, llama_cpp, gpiozero, pyudev).

### Problem 2: Mock patch targets
Tests tried to patch `pywhispercpp.model.Model` or `piper.PiperVoice` at the import path, but since these modules don't exist (they're mocked), `patch()` couldn't find the target.

**Fix**: Rewrote STT, TTS, LLM, and embedder tests to use direct model injection (`stt._model = mock_model`) instead of `@patch` decorators. This tests the same behavior without fighting the import system.

### Problem 3: ChromaDB protocol metaclass
ChromaDB's `EmbeddingFunction` protocol wraps `__call__` with a metaclass that normalizes return values, causing the embedder's `.tolist()` conversion to be undone.

**Fix**: Relaxed the test assertion from `isinstance(vec, list)` to just checking `len(vec) == 384`.

Second test run: **110 passed, 0 failures** ✓

## Dependency Graph

```
Task 1 (scaffolding)
  └─► Task 2 (config)
        ├─► Task 3  (conftest)      ─┐
        ├─► Task 4  (recorder/player) │
        ├─► Task 5  (stt/tts)        │
        ├─► Task 6  (button)         ├─► Task 9 (pipeline/main)
        ├─► Task 7  (llm inference)  │
        ├─► Task 8  (rag pipeline)  ─┘
        ├─► Task 10 (docs)
        └─► Task 11 (scripts)
```

Tasks 3–8, 10, 11 ran in parallel. Task 9 waited for all component tasks.

## Lessons Learned

1. **Pre-mock unavailable native libraries in conftest.py** — On Windows, libraries like `sounddevice` (needs portaudio), `gpiozero` (needs Linux GPIO), and `pyudev` (needs udev) will fail at import time. Inserting `MagicMock()` into `sys.modules` before any source imports lets the test suite run anywhere.

2. **Direct model injection over patch decorators** — When source code uses deferred imports (`from foo import Bar` inside a method), `@patch("foo.Bar")` may not intercept correctly if `foo` is itself mocked. Setting `obj._model = mock` directly is simpler and more reliable.

3. **Read agent output before integrating** — The orchestrator read every file produced by agents before writing the pipeline. This caught API details (method names, return types, constructor signatures) that might otherwise cause integration bugs.

4. **Parallel agents work best for independent modules** — The feature-aligned architecture (audio/, rag/, llm/, hardware/) made parallelization natural. Each agent could work without knowing about the others. The only cross-module file (pipeline.py) was written last by the orchestrator.

5. **One test run reveals systemic issues** — The first test run showed that ALL mock-dependent tests had the same class of failure. Fixing the conftest once resolved 30+ test failures simultaneously.

## Timing and Cost Analysis

### What was delivered

| Metric | Count |
|--------|-------|
| Source files | 20 |
| Test files | 16 |
| Tests passing | 110 |
| Documentation files | 8 |
| Deployment scripts | 3 |
| Total lines of code (approx.) | ~3,500 |

### Approach 1: Claude Code with Agent Teams (what happened)

**Wall-clock time: ~25 minutes**

| Phase | Time |
|-------|------|
| Task decomposition + scaffolding + config | ~3 min |
| Parallel agent swarm (8 agents) | ~5 min (wall-clock, ~25 min cumulative) |
| Integration layer (pipeline, main, USB, LED) | ~5 min |
| Test run, diagnosis, and fixes | ~7 min |
| Orchestration doc + memory update | ~3 min |
| Dependency installation | ~2 min |

The parallel swarm is where the biggest win happens. Eight agents working simultaneously collapsed ~25 minutes of sequential AI work into ~5 minutes of wall-clock time. The orchestrator stayed productive during this window — reading results, planning the integration, tracking task completion.

**Estimated API cost**: ~$3–6 (Opus model, ~250K total tokens across orchestrator + 8 agents). The bulk of the token spend is in the agents, each consuming 15–40K tokens for their file generation and verification.

### Approach 2: Claude Code without Agent Teams (sequential)

**Estimated wall-clock time: ~60–90 minutes**

Without agent teams, a single Claude Code session would write each module sequentially. The work is identical, but there's no parallelism:

| Phase | Time |
|-------|------|
| Scaffolding + config + conftest | ~5 min |
| Audio (recorder, player, stt, tts) + tests | ~15 min |
| Button handler + tests | ~5 min |
| LLM inference + tests | ~8 min |
| RAG pipeline (5 modules) + tests | ~20 min |
| USB monitor, LED, pipeline, main + tests | ~12 min |
| Documentation (7 files) | ~8 min |
| Deployment scripts | ~3 min |
| Test verification + fixes | ~10 min |

The sequential approach also risks more context window pressure. By the time you reach the RAG pipeline, earlier code may have been compressed out of context, leading to more re-reading and potential inconsistencies. The agent approach sidesteps this — each agent starts with a fresh context focused solely on its task.

**Estimated API cost**: ~$2–4 (single Opus session, ~150–200K tokens). Slightly cheaper than the agent approach because there's no overhead for agent coordination, but the token count is similar since the same code must be generated.

### Approach 3: Solo Human Developer (no AI)

**Estimated time: 3–5 days (24–40 hours of focused work)**

A mid-level Python developer familiar with the libraries would need to:

| Phase | Time |
|-------|------|
| Project setup, config, requirements research | 2–3 hours |
| Audio recorder + player (sounddevice learning curve) | 3–4 hours |
| STT integration (whisper.cpp/pywhispercpp setup) | 2–3 hours |
| TTS integration (Piper setup, WAV wrapping) | 2–3 hours |
| Button handler (gpiozero + keyboard fallback) | 1–2 hours |
| LLM integration (llama-cpp-python, prompt engineering) | 3–4 hours |
| RAG pipeline (ChromaDB, embeddings, chunking) | 4–6 hours |
| Pipeline orchestration + main entry point | 2–3 hours |
| USB monitor (pyudev + watchdog) | 2–3 hours |
| Writing 110 tests with proper mocking | 4–6 hours |
| Documentation (7 files) | 2–3 hours |
| Deployment scripts | 1 hour |
| Debugging, iteration, refactoring | 3–5 hours |

This assumes the developer has prior Python experience but needs to learn some of the specific libraries (pywhispercpp, Piper, ChromaDB). A senior developer who has used all these libraries before might complete it in 2–3 days. A junior developer could take 1–2 weeks.

**Estimated cost (US-based developer)**: At $75–150/hr for a mid-level contractor, that's **$1,800–6,000**. A full-time employee at $120K–180K/year salary (with benefits and overhead at ~1.5x, so $180K–270K fully loaded) works out to ~$90–135/hr, meaning **$2,160–5,400** in labor cost.

### Side-by-side Comparison

| Metric | Solo Developer | Claude Code (Sequential) | Claude Code (Agent Teams) |
|--------|---------------|-------------------------|--------------------------|
| Wall-clock time | 24–40 hours | 60–90 minutes | **~25 minutes** |
| Speedup vs. solo | 1x | ~20–30x | **~60–100x** |
| API/compute cost | $0 | ~$2–4 | ~$3–6 |
| Labor cost | $1,800–6,000 | $0* | $0* |
| Total cost | $1,800–6,000 | $2–4 | **$3–6** |
| Files produced | 47 | 47 | 47 |
| Tests passing | 110 | 110 | 110 |
| Quality consistency | Variable | High | High |

*\* Assumes the user is already paying for a Claude Code subscription or API access. The marginal cost is the token usage shown.*

### Key Takeaways

1. **Agent teams provide ~2.5–3.5x speedup over sequential Claude Code** for this type of project, primarily from parallelizing independent module development. The speedup scales with the number of truly independent tasks.

2. **Both AI approaches provide ~60–100x speedup over solo development**, with costs under $10 compared to thousands in developer labor. The code quality is consistent — every file follows the same conventions, every test uses the same mocking patterns.

3. **The agent approach shines when architecture enables parallelism**. The one-class-per-file, feature-aligned module design of nod meant 8 agents could work without conflicts. A monolithic architecture with tight coupling would reduce this advantage.

4. **The biggest hidden cost of the solo approach is context-switching**. A developer writing tests for the audio module needs to also think about mock strategies, then switch to a completely different domain (RAG pipeline), then switch again (GPIO hardware). The AI approaches handle each domain with full focus.

5. **Where humans still win**: Architectural decisions, UX design, hardware debugging on real devices, and the original product vision that produced this plan. The AI executed a well-defined plan — the human created the plan.
