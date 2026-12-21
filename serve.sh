#!/bin/zsh
# NEXUS website: static server for ./site on 127.0.0.1:8050 (separate from 8089). Start: screen -dmS nexus-site zsh <repo>/serve.sh
# Paths are relative to this script's own directory. Python: the trading stack's venv next to this repo if present, else python3
# (http.server is in the standard library). Override with NEXUS_PY.
DIR="${0:A:h}"
PY="${NEXUS_PY:-$DIR/../crypto_reversal_bot/.venv/bin/python3}"
[[ -x "$PY" ]] || PY=python3
cd "$DIR/site" && exec "$PY" -m http.server 8050 --bind 127.0.0.1
