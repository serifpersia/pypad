#!/bin/bash

if [ "$EUID" -ne 0 ]; then
  echo "[ERROR] Please run this script with sudo (e.g., sudo ./run.sh)"
  echo "        Administrative privileges are required to inject mouse controls globally."
  exit 1
fi

if [ -d "venv" ]; then
  echo "[STATUS] Activating virtual environment..."
  source venv/bin/activate
else
  echo "[STATUS] No virtual environment found. Running on system python..."
fi

echo "[STATUS] Starting pypad..."
python3 server.py
