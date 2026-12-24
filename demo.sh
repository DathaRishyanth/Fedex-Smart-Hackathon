#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
if [ -d .venv ]; then . .venv/bin/activate; fi
exec python3 -X utf8 run_ollama_cpu_v6.py "${1:-examples/clock}" --model "${2:-qwen3:4b}" --out "out/demo-$(date +%Y%m%d-%H%M%S)-$$"
