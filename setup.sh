#!/bin/bash
echo "============================================================"
echo "  Argus | Ticketing System — Setup"
echo "============================================================"
echo

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] Python3 not found. Install Python 3.10+ and try again."
    exit 1
fi

echo "[1/2] Installing dependencies..."
pip3 install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "[ERROR] Failed to install dependencies."
    exit 1
fi

echo
echo "[2/2] Starting Argus server..."
echo
python3 run_server.py
