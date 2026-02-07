# macOS Development Setup

This guide walks through setting up nod for local development and testing on macOS.

## Prerequisites

- Python 3.11 or later
- Homebrew (for system dependencies)
- A microphone and speaker/headphones (for live testing)
- ~1.5GB disk space for models

## Step 1: Install System Dependencies

```bash
brew install portaudio libsndfile espeak-ng cmake
```

## Step 2: Create a Virtual Environment

```bash
cd nod
python3 -m venv venv
source venv/bin/activate
```

## Step 3: Install Python Dependencies

```bash
pip install -r requirements-dev.txt
```

**Note on llama-cpp-python**: This package compiles from source. Xcode Command Line Tools are required:

```bash
xcode-select --install
```

If the install still fails, try with the Metal GPU backend (recommended for Apple Silicon):

```bash
CMAKE_ARGS="-DGGML_METAL=on" pip install llama-cpp-python
```

## Step 4: Download Models

Create the models directory and download all four model files (~1.3GB total):

```bash
mkdir -p models && cd models

# Whisper tiny.en - speech recognition (~75MB)
curl -L -o ggml-tiny.en.bin https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-tiny.en.bin

# Piper TTS voice - text-to-speech (~100MB + config)
curl -L -o en_US-lessac-medium.onnx https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx
curl -L -o en_US-lessac-medium.onnx.json https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json

# Qwen 2.5 1.5B Q4 - language model (~1GB)
curl -L -o qwen2.5-1.5b-instruct-q4_k_m.gguf https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf

cd ..
```

The sentence-transformers embedding model (all-MiniLM-L6-v2, ~90MB) downloads automatically on first use.

## Step 5: Verify with Tests

Run the full test suite to confirm everything is wired correctly. This does not require models, audio hardware, or PortAudio:

```bash
python -m pytest tests/ -v
```

You should see all 110 tests pass in about 2 seconds.

## Step 6: Run Nod

```bash
python -m nod.main
```

On macOS, nod automatically starts in **dev mode**:

- **Spacebar** is your push-to-talk button (hold to record, release to process)
- **`data/usb_watch/`** is monitored for new files instead of USB drives
- **LED** is a no-op (status is logged to console instead)

### Using it

1. Wait for the "Nod is ready" spoken announcement (or startup tone)
2. Hold **spacebar** and speak your question into the microphone
3. Release **spacebar** — nod will transcribe, think, and speak the answer
4. To load documents, drop `.txt`, `.pdf`, `.docx`, or `.md` files into `data/usb_watch/`

### First run notes

- The first question will be slow as models lazy-load into memory
- Subsequent questions are faster since models stay loaded
- Total RAM usage is ~2.5GB with all models loaded
- On Apple Silicon Macs, LLM inference will be significantly faster than the Pi 5 estimates

## Troubleshooting

### `portaudio.h not found` during pip install

PortAudio is not installed. Run `brew install portaudio` and retry.

### `ModuleNotFoundError: No module named 'llama_cpp'`

llama-cpp-python failed to compile. Ensure Xcode Command Line Tools are installed (`xcode-select --install`) and retry.

### No audio input/output

- Check System Settings > Sound to verify your mic and speakers are selected
- macOS may prompt for microphone permission — allow it for Terminal/iTerm
- Try `python -c "import sounddevice; print(sounddevice.query_devices())"` to list devices

### `keyboard` library permission error

The `keyboard` library requires accessibility permissions on macOS. Go to System Settings > Privacy & Security > Accessibility and add your terminal application. Alternatively, run with `sudo`:

```bash
sudo python -m nod.main
```
