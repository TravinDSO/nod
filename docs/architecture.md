# Nod Architecture

## System Overview

Nod is an offline, voice-driven Q&A assistant that runs on a Raspberry Pi 5. Users load documents via USB, then ask questions by pressing a button and speaking. The system retrieves relevant context from stored documents and generates a spoken answer.

## Core Pipelines

### Voice Q&A Pipeline

```
Button Press
    |
    v
Audio Recording (sounddevice, 16kHz)
    |
    v
Speech-to-Text (whisper.cpp tiny.en)
    |
    v
RAG Retrieval (ChromaDB + all-MiniLM-L6-v2)
    |
    v
LLM Generation (Qwen 2.5 1.5B Q4_K_M)
    |
    v
Text-to-Speech (Piper, en_US-lessac-medium)
    |
    v
Speaker Output (sounddevice or winsound, 22050Hz)
```

### Document Ingestion Pipeline

```
USB Insert (detected by udev / folder watch)
    |
    v
Document Scan (walk directory for supported files)
    |
    v
Text Extraction (.txt, .md, .pdf, .docx)
    |
    v
Chunking (RecursiveCharacterTextSplitter, 512 chars)
    |
    v
Embedding (all-MiniLM-L6-v2, 384 dimensions)
    |
    v
Store in ChromaDB (persistent, HNSW index)
```

## Module Responsibilities

| Module | Files | Responsibility |
|---|---|---|
| `nod/audio/` | `recorder.py`, `player.py`, `stt.py`, `tts.py` | Audio recording, playback, speech-to-text, text-to-speech |
| `nod/rag/` | `ingestor.py`, `chunker.py`, `embedder.py`, `retriever.py` | Document ingestion, text chunking, embedding, context retrieval |
| `nod/llm/` | `inference.py` | LLM loading and text generation |
| `nod/hardware/` | `button.py`, `usb_monitor.py`, `led.py` | GPIO button input, USB detection, LED status feedback |
| `nod/` | `pipeline.py`, `main.py`, `config.py` | Orchestration, entry point, configuration |

## Event-Driven Design

The main loop is event-driven and waits for two types of events:

1. **Button press** -- triggers the voice Q&A pipeline (record, transcribe, retrieve, generate, speak).
2. **Text input** -- in dev mode without PortAudio, typed questions skip STT and go straight to retrieval, generation, and speech.
3. **USB insert** -- triggers the document ingestion pipeline (scan, extract, chunk, embed, store).

There is no polling. The button uses GPIO edge detection (or keyboard listener in dev mode), and the USB monitor uses `pyudev` (or folder watching in dev mode).

## Threading Model

```
Main Thread                    Daemon Thread
-----------                    -------------
  |                               |
  |- Wait for button press        |- USB monitor loop
  |- Run Q&A pipeline             |- On USB event: ingest docs
  |- (locked during processing)   |- (locked during ingestion)
  |                               |
```

- The **main thread** handles the Q&A pipeline: recording, transcription, retrieval, generation, and playback.
- The **USB monitor** runs in a daemon thread and watches for USB storage devices.
- A `threading.Lock` prevents concurrent processing. If a Q&A query is running, USB ingestion waits (and vice versa). This avoids resource contention on the Pi's limited RAM and CPU.

## Pipeline Orchestration

`pipeline.py` is the single orchestration point. It is the **only file that imports across modules**. Individual modules do not import from each other. This keeps dependencies clean and makes testing straightforward -- each module can be tested in isolation with mocked inputs and outputs.

```
pipeline.py
    imports from -> audio/stt.py
    imports from -> audio/tts.py
    imports from -> audio/recorder.py
    imports from -> audio/player.py
    imports from -> rag/retriever.py
    imports from -> rag/ingestor.py
    imports from -> llm/inference.py
    imports from -> hardware/led.py
```

`main.py` imports `pipeline.py` and `hardware/` to wire up events to pipeline functions.
