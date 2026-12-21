#!/bin/zsh
# NEXUS website mock: static server on 127.0.0.1:8050 (separate from 8089). Start: screen -dmS nexus-site zsh ~/clawd/nexus_site/serve.sh
cd ~/clawd/nexus_site/site && exec ~/clawd/crypto_reversal_bot/.venv/bin/python3 -m http.server 8050 --bind 127.0.0.1
