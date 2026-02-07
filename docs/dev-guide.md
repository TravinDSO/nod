# Developer Guide

## Dev Mode

Nod automatically detects the platform at startup. On non-Linux systems (Windows, macOS), it runs in **dev mode** with the following substitutions:

| Production (Linux/Pi) | Dev Mode (Windows/macOS) |
|---|---|
| GPIO button via `gpiozero` | Keyboard listener (hold SPACE to talk) |
| USB detection via `pyudev` | Folder watch on `data/usb_watch/` directory |
| Hardware LED via GPIO | Console log messages for LED state |
| Audio via ALSA/PulseAudio | sounddevice, or winsound fallback on Windows |

Dev mode lets you develop and test the full pipeline on your workstation without a Raspberry Pi. All other components (whisper.cpp, Piper, LLM, ChromaDB) run identically.

On **Windows ARM64** (or any system where PortAudio is unavailable), nod automatically switches to **text input mode**: you type questions at a `>` prompt instead of using push-to-talk, and audio playback uses the built-in `winsound` module.

## Setup

### Prerequisites

- Python 3.11+
- A C compiler (for whisper.cpp / llama-cpp-python build)
  - **Windows:** Install Visual Studio Build Tools
  - **macOS:** `xcode-select --install`
- `portaudio` for push-to-talk audio support (optional on Windows -- nod falls back to text input + winsound if unavailable)
  - **macOS:** `brew install portaudio`
  - **Windows x64:** installed automatically with the `sounddevice` pip package
  - **Windows ARM64:** no PortAudio DLL shipped; nod uses text input mode with `winsound` for playback

### Create Environment

```bash
python -m venv venv

# Linux / macOS
source venv/bin/activate

# Windows
venv\Scripts\activate

pip install -r requirements-dev.txt
```

`requirements-dev.txt` includes everything in `requirements.txt` plus development dependencies (`pytest`, `pytest-cov`, `ruff`, `mypy`).

### Download Models

```bash
# Linux / macOS
chmod +x scripts/download_models.sh
./scripts/download_models.sh

# Windows -- run manually or use the Python helper
python scripts/download_models.py
```

## Running

```bash
python -m nod.main
```

On non-Linux systems, Nod starts in dev mode automatically. If PortAudio is available:

```
[INFO] Ready! Press SPACE bar to talk. Ctrl+C to quit.
```

Hold **SPACE** to record, release to process. If PortAudio is unavailable (e.g. Windows ARM64):

```
[INFO] sounddevice unavailable -- using text input mode
Type your questions below. Enter 'quit' to exit.
>
```

Type your question and press **Enter**. Drop files into `data/usb_watch/` to trigger document ingestion.

## Testing

### Unit Tests

```bash
pytest tests/
```

Unit tests mock external dependencies (models, audio devices, GPIO) and test individual functions in isolation.

### Integration Tests

```bash
pytest tests/ -m integration
```

Integration tests run the full pipeline with real models. They require models to be downloaded first and take longer to execute. These are marked with `@pytest.mark.integration`.

### Test Coverage

```bash
pytest tests/ --cov=nod --cov-report=term-missing
```

### Linting and Type Checking

```bash
ruff check nod/
mypy nod/
```

## Project Conventions

### File Organization

- **One class per file.** Each `.py` file contains a single class or a small set of closely related functions.
- **Files under 150 lines.** If a file grows beyond 150 lines, consider splitting it. This keeps modules focused and readable.
- **Feature-aligned modules.** Code is organized by feature area, not by technical layer:
  - `nod/audio/` -- everything related to audio I/O and processing
  - `nod/rag/` -- everything related to document storage and retrieval
  - `nod/llm/` -- everything related to language model inference
  - `nod/hardware/` -- everything related to physical hardware interaction

### Import Rules

- **`pipeline.py` is the only cross-module importer.** Individual modules do not import from each other. For example, `audio/stt.py` does not import from `rag/retriever.py`.
- Within a module, files can import from sibling files (e.g., `audio/recorder.py` can import from `audio/stt.py`).

### Naming

- Files and directories: `snake_case`
- Classes: `PascalCase`
- Functions and variables: `snake_case`
- Constants: `UPPER_SNAKE_CASE`

## Adding New Document Types

To support a new file type (e.g., `.epub`, `.html`), extend the `DocumentIngestor` class in `nod/rag/ingestor.py`:

1. Add the extension to the supported types list:

```python
SUPPORTED_EXTENSIONS = {".txt", ".md", ".pdf", ".docx", ".epub"}  # add .epub
```

2. Add an extraction branch in `_extract_text`:

```python
def _extract_text(self, file_path: Path) -> str:
    ext = file_path.suffix.lower()
    if ext in (".txt", ".md"):
        return file_path.read_text(encoding="utf-8")
    elif ext == ".pdf":
        return self._extract_pdf(file_path)
    elif ext == ".docx":
        return self._extract_docx(file_path)
    elif ext == ".epub":
        return self._extract_epub(file_path)  # new method
    else:
        raise ValueError(f"Unsupported file type: {ext}")
```

3. Implement the extraction method:

```python
def _extract_epub(self, file_path: Path) -> str:
    import ebooklib
    from ebooklib import epub
    from bs4 import BeautifulSoup

    book = epub.read_epub(str(file_path))
    texts = []
    for item in book.get_items_of_type(ebooklib.ITEM_DOCUMENT):
        soup = BeautifulSoup(item.get_content(), "html.parser")
        texts.append(soup.get_text())
    return "\n\n".join(texts)
```

4. Add any new dependencies to `requirements.txt`.

5. Add a test in `tests/test_ingestor.py` with a sample file.
