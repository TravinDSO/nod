#!/bin/bash
set -e

echo "=== Nod Voice Assistant - Model Download ==="

MODELS_DIR="models"
mkdir -p "$MODELS_DIR"

# Qwen 2.5 1.5B Instruct Q4_K_M GGUF
echo "Downloading Qwen 2.5 1.5B Q4_K_M..."
if [ ! -f "$MODELS_DIR/qwen2.5-1.5b-instruct-q4_k_m.gguf" ]; then
    wget -O "$MODELS_DIR/qwen2.5-1.5b-instruct-q4_k_m.gguf" \
        "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf"
else
    echo "  Already downloaded, skipping."
fi

# Whisper tiny.en model for whisper.cpp
echo "Downloading Whisper tiny.en model..."
if [ ! -f "$MODELS_DIR/ggml-tiny.en.bin" ]; then
    wget -O "$MODELS_DIR/ggml-tiny.en.bin" \
        "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-tiny.en.bin"
else
    echo "  Already downloaded, skipping."
fi

# Piper TTS voice - en_US-lessac-medium
echo "Downloading Piper TTS voice (en_US-lessac-medium)..."
if [ ! -f "$MODELS_DIR/en_US-lessac-medium.onnx" ]; then
    wget -O "$MODELS_DIR/en_US-lessac-medium.onnx" \
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx"
    wget -O "$MODELS_DIR/en_US-lessac-medium.onnx.json" \
        "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json"
else
    echo "  Already downloaded, skipping."
fi

# Note: sentence-transformers will auto-download all-MiniLM-L6-v2 on first use
echo ""
echo "Note: The embedding model (all-MiniLM-L6-v2) will be downloaded"
echo "automatically by sentence-transformers on first use (~90MB)."

echo ""
echo "=== Model download complete ==="
echo "Models saved to: $MODELS_DIR/"
ls -lh "$MODELS_DIR/"
