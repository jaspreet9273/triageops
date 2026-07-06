#!/usr/bin/env bash
set -e

python3 -m venv .venv
source .venv/bin/activate

pip install --upgrade pip
pip install -r requirements.txt

if [ ! -f .env ]; then
    cp .env.example .env
    echo "Created .env from .env.example. Update DATABASE_URL and OLLAMA_MODEL before running."
fi

echo "Setup complete. Activate the venv with: source .venv/bin/activate"
