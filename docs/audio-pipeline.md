# Audio Pipeline

## Overview

The audio pipeline handles four tasks: recording user speech, transcribing it to text (STT), synthesizing response text to speech (TTS), and playing the audio back. All audio processing is offline.

## whisper.cpp Setup

### Model Download

The `scripts/download_models.sh` script downloads the whisper tiny.en model automatically. To download manually:

```bash
mkdir -p models/whisper
wget -O models/whisper/tiny.en.bin \
  https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-tiny.en.bin
```

### Usage with pywhispercpp

Nod uses `pywhispercpp` to interface with whisper.cpp:

```python
from pywhispercpp.model import Model

model = Model("models/whisper/tiny.en.bin", n_threads=4)
segments = model.transcribe("recorded_audio.wav")
text = " ".join(segment.text for segment in segments)
```

Key parameters:
- `n_threads=4` -- uses all four Pi 5 cores for transcription
- Input must be 16kHz mono WAV
- The model stays loaded in memory between calls to avoid reload latency

## Piper TTS

### Voice Model Download

Download the Piper voice model and config:

```bash
mkdir -p models/piper
wget -O models/piper/en_US-lessac-medium.onnx \
  https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx
wget -O models/piper/en_US-lessac-medium.onnx.json \
  https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json
```

### Synthesis Pipeline

```python
from piper import PiperVoice

voice = PiperVoice.load("models/piper/en_US-lessac-medium.onnx")
for chunk in voice.synthesize("Hello, this is the answer."):
    pcm_data = chunk.audio_int16_bytes  # raw 16-bit PCM
```

Piper outputs raw PCM audio at 22050 Hz, 16-bit mono. The `TextToSpeech` class collects all chunks, wraps them in a WAV header, and passes the result to the player.

## Audio Playback

Nod uses `sounddevice` for audio I/O when PortAudio is available. On **Windows ARM64** (where no PortAudio DLL is shipped with sounddevice), the player automatically falls back to the built-in `winsound` module for playback. The `winsound` fallback supports:

- `PlaySound(wav_bytes, SND_MEMORY)` for WAV playback
- `Beep(frequency, duration_ms)` for notification tones

## Audio Device Configuration

When sounddevice is available, Nod uses it for all audio I/O.

### Listing Devices

```python
import sounddevice as sd
print(sd.query_devices())
```

This prints all available audio devices with their index numbers. Look for your USB mic (input) and speaker (output).

### Selecting Devices

Set devices in `nod/config.py` or via environment variables:

```python
# config.py
AUDIO_INPUT_DEVICE = None   # None = system default, or set device index
AUDIO_OUTPUT_DEVICE = None  # None = system default, or set device index
```

To find the right index, run `python -m sounddevice` and note the index of your USB audio input and output devices.

### Common Issues

- **"No input device"** -- no USB mic detected. Check `arecord -l`.
- **"PortAudio error"** -- install `libportaudio2`: `sudo apt install libportaudio2`.
- **Wrong device selected** -- explicitly set the device index in config.

## Sample Rates

| Stage | Sample Rate | Format |
|---|---|---|
| Recording (microphone) | 16,000 Hz | 16-bit mono PCM |
| STT input (whisper.cpp) | 16,000 Hz | 16-bit mono WAV |
| TTS output (Piper) | 22,050 Hz | 16-bit mono PCM |
| Playback (speaker) | 22,050 Hz | 16-bit mono PCM |

Recording at 16 kHz matches whisper.cpp's expected input format and avoids unnecessary resampling. Piper outputs at 22,050 Hz which is its native rate.

## Silence Detection

Recording stops automatically when the user finishes speaking, using amplitude-based silence detection.

### Parameters

```python
SILENCE_THRESHOLD = 0.03    # RMS amplitude threshold (0.0 to 1.0)
SILENCE_DURATION = 1.5      # Seconds of silence before stopping
SAMPLE_RATE = 16000         # Recording sample rate
CHUNK_SIZE = 1024           # Samples per analysis frame
```

### How It Works

1. Recording begins when the button is pressed.
2. Audio is captured in chunks of `CHUNK_SIZE` samples.
3. For each chunk, the RMS (root mean square) amplitude is calculated.
4. If the RMS falls below `SILENCE_THRESHOLD` for `SILENCE_DURATION` consecutive seconds, recording stops.
5. The recorded audio is saved as a 16 kHz mono WAV file for whisper.cpp.

### Tuning Tips

- **Too sensitive (cuts off speech):** Increase `SILENCE_DURATION` to 2.0 or raise `SILENCE_THRESHOLD` slightly.
- **Not stopping (keeps recording silence):** Lower `SILENCE_THRESHOLD` to 0.02 or reduce `SILENCE_DURATION` to 1.0.
- **Noisy environment:** Raise `SILENCE_THRESHOLD` to 0.05-0.08. Consider using a directional microphone.
- The threshold is normalized to the range 0.0-1.0 where 1.0 is the maximum amplitude for the sample format.
- Test with `python -m nod.audio.recorder` which prints real-time RMS values so you can see your environment's noise floor.
