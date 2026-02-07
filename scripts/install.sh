#!/bin/bash
set -e

echo "=== Nod Voice Assistant - Installation ==="

# Install system dependencies
echo "Installing system dependencies..."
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

# Create virtual environment
echo "Creating Python virtual environment..."
python3 -m venv venv

# Activate and install Python dependencies
echo "Installing Python dependencies..."
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

echo ""
echo "=== Installation complete ==="
echo "Activate the venv: source venv/bin/activate"
echo "Next: run scripts/download_models.sh to fetch model files"
