#!/bin/bash
# Richup AI — Quick Start Script

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Check/create venv
if [ ! -d "venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv venv
  venv/bin/pip install fastapi uvicorn python-multipart pydantic -q
  echo "Done."
fi

echo ""
echo "  ██████╗ ██╗ ██████╗██╗  ██╗██╗   ██╗██████╗      █████╗ ██╗"
echo "  ██╔══██╗██║██╔════╝██║  ██║██║   ██║██╔══██╗    ██╔══██╗██║"
echo "  ██████╔╝██║██║     ███████║██║   ██║██████╔╝    ███████║██║"
echo "  ██╔══██╗██║██║     ██╔══██║██║   ██║██╔═══╝     ██╔══██║██║"
echo "  ██║  ██║██║╚██████╗██║  ██║╚██████╔╝██║         ██║  ██║██║"
echo "  ╚═╝  ╚═╝╚═╝ ╚═════╝╚═╝  ╚═╝ ╚═════╝ ╚═╝         ╚═╝  ╚═╝╚═╝"
echo ""
echo "  🎲 Starting AI Monopoly Game Server..."
echo "  📌 Open: http://localhost:8000"
echo ""

cd backend
exec ../venv/bin/uvicorn main:app --port 8000 --reload
