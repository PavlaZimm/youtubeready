#!/bin/bash
# Setup script for YouTube Transcription App

set -e

echo "=========================================="
echo "  YouTube Transcription - Setup"
echo "=========================================="
echo ""

# Check Python version
python_version=$(python3 --version 2>&1 | cut -d' ' -f2 | cut -d'.' -f1,2)
echo "[1/4] Kontrola Python verze... $python_version"

# Check ffmpeg
echo "[2/4] Kontrola ffmpeg..."
if command -v ffmpeg &> /dev/null; then
    echo "      ffmpeg je nainstalován"
else
    echo "      CHYBA: ffmpeg není nainstalován!"
    echo ""
    echo "      Nainstalujte ffmpeg:"
    echo "        Ubuntu/Debian: sudo apt install ffmpeg"
    echo "        macOS:         brew install ffmpeg"
    echo "        Windows:       https://ffmpeg.org/download.html"
    echo ""
    exit 1
fi

# Create virtual environment
echo "[3/4] Vytvářím virtuální prostředí..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "      Virtuální prostředí vytvořeno"
else
    echo "      Virtuální prostředí již existuje"
fi

# Activate and install dependencies
echo "[4/4] Instaluji závislosti..."
source venv/bin/activate
pip install --upgrade pip -q
pip install -r requirements.txt -q

echo ""
echo "=========================================="
echo "  Setup dokončen!"
echo "=========================================="
echo ""
echo "Pro spuštění aplikace:"
echo ""
echo "  source venv/bin/activate"
echo "  python run.py"
echo ""
echo "Poté otevřete: http://localhost:8000"
echo ""
