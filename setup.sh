#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")"
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
python -X utf8 -m pytest -q
python -X utf8 eval/check_hardcoding.py
