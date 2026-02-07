# nod

A portable, offline voice-powered RAG assistant that runs on a Raspberry Pi 5.

Push a button, ask a question, get a spoken answer — no internet required. Load documents from a USB drive and nod will use them to ground its answers with real information.

## How It Works

```
Push Button → Speak Question → STT → RAG Retrieval → LLM → TTS → Speaker
```

1. Press the push-to-talk button (or spacebar in dev mode)
2. Speak your question into the microphone
3. Whisper.cpp transcribes your speech to text
4. ChromaDB searches your loaded documents for relevant context
5. Qwen 2.5 1.5B generates an answer using that context
6. Piper TTS speaks the answer through the speaker

Insert a USB drive with documents (.txt, .pdf, .docx, .md) and nod automatically ingests them into its vector database.

## Hardware

| Component | Choice |
|-----------|--------|
| Board | Raspberry Pi 5, 8GB RAM |
| Battery | PiSugar 3 Plus (~4-5 hours) |
| Audio | USB microphone + speaker |
| Button | Momentary push button on GPIO17 |
| Storage | 32GB+ microSD |

## Software Stack

| Component | Library | Model |
|-----------|---------|-------|
| LLM | llama-cpp-python | Qwen 2.5 1.5B Q4_K_M |
| Speech-to-Text | pywhispercpp | whisper.cpp tiny.en |
| Text-to-Speech | Piper TTS | en_US-lessac-medium |
| Embeddings | sentence-transformers | all-MiniLM-L6-v2 |
| Vector DB | ChromaDB | — |
| Document parsing | PyPDF2, python-docx | — |

All models run locally. Total RAM usage: ~2.5GB of 8GB available.

## Installation

Follow the guide for your platform:

- **[Windows](docs/windows-install.md)** — Dev mode with PowerShell, keyboard fallback
- **[macOS](docs/macos-install.md)** — Dev mode with Homebrew, keyboard fallback
- **[Linux / Raspberry Pi](docs/linux-install.md)** — Dev mode on desktop, production mode on Pi with GPIO and USB

Each guide covers system dependencies, Python setup, model downloads, and running nod.

## Project Structure

```
nod/
├── audio/          # Recording, playback, STT, TTS
│   ├── recorder.py     # Mic recording (push-to-talk + silence detection)
│   ├── player.py       # Speaker playback + notification tones
│   ├── stt.py          # Whisper.cpp speech-to-text
│   └── tts.py          # Piper text-to-speech
├── rag/            # Document ingestion and retrieval
│   ├── chunker.py      # Text chunking (512 chars, 50 overlap)
│   ├── embedder.py     # Sentence-transformer embeddings
│   ├── vectorstore.py  # ChromaDB wrapper
│   ├── ingest.py       # File parsing (.txt, .pdf, .docx, .md)
│   └── retriever.py    # RAG retrieval (top-k=3)
├── llm/            # Language model
│   └── inference.py    # Qwen 2.5 via llama-cpp-python (ChatML)
├── hardware/       # Device interfaces
│   ├── button.py       # GPIO button / keyboard fallback
│   ├── usb_monitor.py  # USB detection / folder-watch fallback
│   └── led.py          # Status LED / no-op fallback
├── config.py       # All configuration parameters
├── pipeline.py     # Orchestrates Q&A and ingestion flows
└── main.py         # Entry point and event loop
```

## Dev Mode

On Windows/Mac, nod automatically enables dev mode:
- **Keyboard** replaces GPIO button (press spacebar to talk)
- **Folder watch** replaces USB detection (drop files in `data/usb_watch/`)
- **LED** becomes a no-op (just logs)

## Testing

```bash
# Run all 110 unit tests (no models or hardware needed)
pytest tests/

# Run with coverage
pytest tests/ --cov=nod

# Run integration tests (requires models downloaded)
pytest tests/ -m integration
```

Tests mock all hardware and AI model dependencies, so the full suite runs on any machine in ~2 seconds.

## Performance (Pi 5 Estimates)

| Step | Time |
|------|------|
| Speech-to-text (5s audio) | ~2-3s |
| Embedding + search | ~0.5s |
| LLM generation (128 tokens) | ~12s |
| Text-to-speech (2-3 sentences) | ~1-2s |
| **Total per question** | **~15-18s** |

## Documentation

**Setup:**
- [Windows Install](docs/windows-install.md) — Windows dev setup with PowerShell
- [macOS Install](docs/macos-install.md) — macOS dev setup with Homebrew
- [Linux / Pi Install](docs/linux-install.md) — Linux dev and Pi production setup

**Reference:**
- [Architecture](docs/architecture.md) — System design, data flow, threading model
- [Hardware](docs/hardware.md) — Pi setup, GPIO wiring, battery, audio
- [Models](docs/models.md) — Model choices, RAM/latency budgets, alternatives
- [Audio Pipeline](docs/audio-pipeline.md) — STT/TTS config, silence detection
- [RAG Pipeline](docs/rag-pipeline.md) — Ingestion, chunking, retrieval
- [Deployment](docs/deployment.md) — Pi OS setup, systemd, troubleshooting
- [Dev Guide](docs/dev-guide.md) — Dev mode, testing, conventions

**About:**
- [Build Orchestration](docs/build-orchestration.md) — How this project was built with AI agent teams
- [Executive Summary](docs/executive-summary.md) — Non-technical overview and cost analysis

## How This Project Was Built

This entire codebase — 47 files, ~3,500 lines, 110 tests — was implemented in **under 25 minutes** by Claude Code using an agent team of 8 parallel AI workers. See [Build Orchestration](docs/build-orchestration.md) for the full story, including a cost comparison: ~$5 in AI compute vs. $2,000-6,000 in developer labor for equivalent work.

## License

MIT
