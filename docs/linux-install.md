# Linux / Raspberry Pi Setup

This guide covers setting up nod on Linux (Ubuntu/Debian) and Raspberry Pi OS. On a Pi, nod runs in production mode with GPIO button and USB detection. On desktop Linux, it runs in dev mode with keyboard and folder-watch fallbacks.

## Prerequisites

- Python 3.11 or later
- A microphone and speaker/headphones
- ~1.5GB disk space for models
- Raspberry Pi 5 with 8GB RAM (for production deployment)

## Option A: Scripted Install (Recommended)

The install script handles system dependencies, virtual environment, and Python packages:

```bash
cd nod
bash scripts/install.sh
bash scripts/download_models.sh
```

Then skip to [Step 4: Verify with Tests](#step-4-verify-with-tests).

## Option B: Manual Install

### Step 1: Install System Dependencies

**Ubuntu/Debian/Raspberry Pi OS:**

```bash
sudo apt-get update
sudo apt-get install -y \
    portaudio19-dev \
    libsndfile1 \
    libudev-dev \
    python3-dev \
    python3-venv \
    espeak-ng \
    libespeak-ng-dev \
    cmake \
    build-essential
```

**Fedora/RHEL:**

```bash
sudo dnf install -y \
    portaudio-devel \
    libsndfile-devel \
    systemd-devel \
    python3-devel \
    espeak-ng \
    cmake \
    gcc-c++
```

### Step 2: Create a Virtual Environment

```bash
cd nod
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Python Dependencies

```bash
pip install --upgrade pip
pip install -r requirements-dev.txt
```

On Raspberry Pi, llama-cpp-python may take several minutes to compile. This is normal.

### Step 3b: Download Models

```bash
bash scripts/download_models.sh
```

Or download manually:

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

## Step 4: Verify with Tests

```bash
source venv/bin/activate
python -m pytest tests/ -v
```

All 110 tests should pass in about 2 seconds.

## Step 5: Run Nod

```bash
python -m nod.main
```

### On Desktop Linux (dev mode)

Nod detects it's not on a Pi and enables dev mode:

- **Spacebar** for push-to-talk
- **`data/usb_watch/`** for document ingestion
- **LED** is a no-op

**Note**: The `keyboard` library requires root on Linux:

```bash
sudo venv/bin/python -m nod.main
```

### On Raspberry Pi (production mode)

Nod uses real hardware:

- **GPIO17** button for push-to-talk (wire between GPIO17 and GND)
- **GPIO27** LED for status (wire with 330 ohm resistor between GPIO27 and GND)
- **pyudev** monitors for USB drive insertions (auto-mounts via udisksctl)

## Step 6: Raspberry Pi Service (Optional)

Install nod as a systemd service so it starts automatically on boot:

```bash
sudo cp scripts/nod.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable nod
sudo systemctl start nod
```

### Managing the service

```bash
sudo systemctl status nod       # Check status
sudo systemctl stop nod         # Stop
sudo systemctl restart nod      # Restart
journalctl -u nod -f            # View live logs
journalctl -u nod --since today # View today's logs
```

### Editing the service

If your install path isn't `/home/pi/nod`, edit the service file:

```bash
sudo systemctl edit nod
```

Override `WorkingDirectory` and `ExecStart` to match your paths.

## Troubleshooting

### `ALSA` errors on startup

ALSA warnings like `Unknown PCM` or `Invalid card number` are usually harmless. They indicate unused audio configurations. If audio actually doesn't work, check your device:

```bash
arecord -l    # List recording devices
aplay -l      # List playback devices
python -c "import sounddevice; print(sounddevice.query_devices())"
```

### No audio on Raspberry Pi

- Ensure your USB mic/speaker is plugged in before starting nod
- Check `alsamixer` to verify volumes are not muted
- Try setting the default device: `echo "defaults.pcm.card 1" >> ~/.asoundrc`

### USB drive not detected

- Check that udisksctl is available: `which udisksctl`
- Verify pyudev can see devices: `python -c "import pyudev; print(pyudev.Context().list_devices(subsystem='block'))"`
- Check system logs: `journalctl -f` while inserting the drive

### Out of memory on Pi

- Ensure you have the 8GB Pi 5 model
- Close other applications before running nod
- The systemd service has a 7GB memory limit — all models together use ~2.5GB, leaving headroom

### Service fails to start

```bash
journalctl -u nod -n 50    # Check recent logs for errors
```

Common causes: wrong paths in the service file, missing models, permission issues.
