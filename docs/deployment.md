# Deployment to Raspberry Pi

## Pi OS Setup

1. Flash **Raspberry Pi OS Lite (64-bit, Bookworm)** to a microSD card using Raspberry Pi Imager.
2. In the imager's advanced settings, configure:
   - Hostname: `nod`
   - Enable SSH with password or key authentication
   - Set username and password
   - Configure Wi-Fi (for initial setup; not needed at runtime)
3. Insert the microSD card and boot the Pi.
4. SSH in: `ssh your-user@nod.local`

### Initial Configuration

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y git python3-venv python3-pip libportaudio2 libopenblas-dev
```

`libportaudio2` is required by `sounddevice` for audio I/O. `libopenblas-dev` provides optimized math operations for model inference.

## Install Nod

### Clone the Repository

```bash
cd ~
git clone https://github.com/your-org/nod.git
cd nod
```

### Run the Install Script

```bash
chmod +x scripts/install.sh
./scripts/install.sh
```

This script:
- Creates a Python virtual environment at `venv/`
- Installs all dependencies from `requirements.txt`
- Creates the `data/` and `models/` directories

### Download Models

```bash
chmod +x scripts/download_models.sh
./scripts/download_models.sh
```

This downloads:
- Qwen 2.5 1.5B Q4_K_M GGUF (~1.0 GB)
- whisper.cpp tiny.en (~75 MB)
- Piper en_US-lessac-medium voice (~100 MB)
- all-MiniLM-L6-v2 (downloaded on first run by sentence-transformers, ~90 MB)

Total download: ~1.3 GB. Ensure sufficient disk space and a stable internet connection.

## Test Manually

```bash
source venv/bin/activate
python -m nod.main
```

Verify:
- The LED lights up briefly on startup (if connected)
- Press the button (or Enter key if no GPIO) and speak a test question
- The system should transcribe, retrieve context, generate, and speak an answer
- Press Ctrl+C to stop

## systemd Service

### Install the Service

```bash
sudo cp scripts/nod.service /etc/systemd/system/nod.service
sudo systemctl daemon-reload
sudo systemctl enable nod
sudo systemctl start nod
```

### Example Service File

The `scripts/nod.service` file:

```ini
[Unit]
Description=Nod Voice Assistant
After=multi-user.target

[Service]
Type=simple
User=your-user
WorkingDirectory=/home/your-user/nod
ExecStart=/home/your-user/nod/venv/bin/python -m nod.main
Restart=on-failure
RestartSec=5
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
```

Update `User` and `WorkingDirectory` to match your setup.

### Auto-Start on Boot

The `systemctl enable nod` command registers the service to start automatically on boot. After a reboot, Nod will start without manual intervention.

Verify after reboot:

```bash
sudo systemctl status nod
```

## Log Viewing

View live logs:

```bash
journalctl -u nod -f
```

View recent logs:

```bash
journalctl -u nod --since "10 minutes ago"
```

View logs from the last boot:

```bash
journalctl -u nod -b
```

## Troubleshooting

### Audio Device Issues

**Symptom:** "No input device" or "PortAudio error" on startup.

```bash
# Check if USB audio is detected
arecord -l
aplay -l

# Reinstall portaudio if needed
sudo apt install --reinstall libportaudio2

# Test recording manually
arecord -D plughw:1,0 -f S16_LE -r 16000 -d 3 test.wav
aplay test.wav
```

If the device index changed, update `AUDIO_INPUT_DEVICE` and `AUDIO_OUTPUT_DEVICE` in `nod/config.py`.

### Model Loading Failures

**Symptom:** Crash on startup with "file not found" or "mmap failed".

```bash
# Verify model files exist
ls -la models/llm/
ls -la models/whisper/
ls -la models/piper/

# Re-download if missing
./scripts/download_models.sh
```

### Out of Memory

**Symptom:** Process killed by OOM killer, or "Cannot allocate memory" errors.

```bash
# Check current memory usage
free -h

# Check if swap is enabled (not recommended but can help)
swapon --show

# Reduce LLM context window in config.py
# Or switch to a smaller LLM variant
```

The Pi 5 8 GB should have sufficient RAM for all models. If OOM occurs, check for other running processes consuming memory.

### Service Won't Start

```bash
# Check service status for error messages
sudo systemctl status nod

# Check if another instance is already running
pgrep -f "nod.main"

# Check file permissions
ls -la /home/your-user/nod/venv/bin/python
```

### USB Drive Not Detected

```bash
# Check if the drive appears as a block device
lsblk

# Check udev rules
udevadm monitor --subsystem-match=block

# Check if pyudev is installed
python -c "import pyudev; print('OK')"
```
