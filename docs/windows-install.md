# Windows Development Setup

This guide walks through setting up nod for local development and testing on Windows.

## Prerequisites

- Python 3.11 or later
- A microphone and speaker/headphones (for live testing)
- ~1.5GB disk space for models
- Git Bash or similar Unix-compatible shell (optional, for download script)

## Step 1: Create a Virtual Environment

```bash
cd nod
python -m venv venv
venv\Scripts\activate
```

## Step 2: Install Python Dependencies

```bash
pip install -r requirements-dev.txt
```

**Note on llama-cpp-python**: This package compiles from source on Windows and requires Visual Studio Build Tools with the "Desktop development with C++" workload. If the install fails:

1. Download [Visual Studio Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/)
2. Install with the "Desktop development with C++" workload selected
3. Retry `pip install llama-cpp-python`

Alternatively, check for pre-built wheels at https://github.com/abetlen/llama-cpp-python/releases

**Note on PortAudio**: The `sounddevice` package requires PortAudio. If you get a `cannot load library 'libportaudio'` error:

```bash
pip install sounddevice --force-reinstall
```

If that still fails, install PortAudio via conda (`conda install portaudio`) or download the PortAudio DLL manually and place it on your PATH.

## Step 3: Download Models

Create the models directory and download all four model files (~1.3GB total):

**PowerShell:**

```powershell
mkdir models
cd models

# Whisper tiny.en - speech recognition (~75MB)
Invoke-WebRequest -Uri "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-tiny.en.bin" -OutFile "ggml-tiny.en.bin"

# Piper TTS voice - text-to-speech (~100MB + config)
Invoke-WebRequest -Uri "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx" -OutFile "en_US-lessac-medium.onnx"
Invoke-WebRequest -Uri "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json" -OutFile "en_US-lessac-medium.onnx.json"

# Qwen 2.5 1.5B Q4 - language model (~1GB)
Invoke-WebRequest -Uri "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf" -OutFile "qwen2.5-1.5b-instruct-q4_k_m.gguf"

cd ..
```

**Git Bash / WSL:**

```bash
mkdir models && cd models

curl -L -o ggml-tiny.en.bin https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-tiny.en.bin
curl -L -o en_US-lessac-medium.onnx https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx
curl -L -o en_US-lessac-medium.onnx.json https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json
curl -L -o qwen2.5-1.5b-instruct-q4_k_m.gguf https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf

cd ..
```

The sentence-transformers embedding model (all-MiniLM-L6-v2, ~90MB) downloads automatically on first use.

## Step 4: Verify with Tests

Run the full test suite to confirm everything is wired correctly. This does not require models, audio hardware, or PortAudio:

```bash
python -m pytest tests/ -v
```

You should see all 116 tests pass in about 2 seconds.

## Step 5: Run Nod

```bash
python -m nod.main
```

On Windows, nod automatically starts in **dev mode**:

- **`data/usb_watch/`** is monitored for new files instead of USB drives
- **LED** is a no-op (status is logged to console instead)
- Input mode depends on audio driver availability (see below)

#### Push-to-talk mode (when PortAudio is available)

If `sounddevice` loads successfully, nod uses push-to-talk:

1. Wait for the "Nod is ready" spoken announcement (or startup tone)
2. Hold **spacebar** and speak your question into the microphone
3. Release **spacebar** — nod will transcribe, think, and speak the answer

#### Text input mode (ARM64 or no PortAudio)

If `sounddevice` cannot load (common on Windows ARM64 where no PortAudio DLL is shipped), nod falls back to **text input mode** with `winsound` for audio playback:

1. Wait for the "Nod is ready" announcement (played via `winsound`)
2. Type your question at the `>` prompt and press **Enter**
3. The answer is printed to the console and spoken aloud
4. Type `quit` to exit

### Loading documents

Drop `.txt`, `.pdf`, `.docx`, or `.md` files into `data/usb_watch/`

### First run notes

- The first question will be slow as models lazy-load into memory (LLM ~1.5GB, Whisper ~150MB, Piper ~100MB, embeddings ~200MB). In text input mode, Whisper is not loaded since STT is skipped.
- Subsequent questions are faster since models stay loaded
- Total RAM usage is ~2.5GB with all models loaded (~2GB in text input mode)

## Troubleshooting

### `cannot load library 'libportaudio'`

PortAudio is not installed or no DLL is available for your architecture. On **Windows ARM64**, the `sounddevice` package does not ship an ARM64 PortAudio DLL. Nod will automatically fall back to text input mode with `winsound` for playback. See the note in Step 2 above.

### `ModuleNotFoundError: No module named 'llama_cpp'`

llama-cpp-python failed to install. You need Visual Studio Build Tools. See the note in Step 2 above.

### `FileNotFoundError` for model files

Models haven't been downloaded. Run the curl commands in Step 3, or verify the files exist in the `models/` directory.

### No audio output

- Check that your speaker/headphones are set as the default output device in Windows Sound Settings
- Try `python -c "import sounddevice; print(sounddevice.query_devices())"` to see available audio devices

### No audio input

- Check that your microphone is set as the default input device in Windows Sound Settings
- Ensure your microphone is not muted
- Try `python -c "import sounddevice; print(sounddevice.query_devices())"` to verify the mic is detected

### Spacebar not detected

The `keyboard` library may require running the terminal as Administrator on some Windows configurations.
