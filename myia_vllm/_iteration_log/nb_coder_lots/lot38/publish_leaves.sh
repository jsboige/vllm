#!/usr/bin/env bash
# publish_leaves.sh : the five leaves of lot 38, one pubx call each (under ghapp.sh)
set -u
PY=/d/cycle-sc21/venv-py/Scripts/python.exe
CFG=D:/vllm/.tmp/lot38_3012/lot38.json
PUBX=D:/vllm/.tmp/r81_2312/pub/pubx.py
for f in complexity03q informationtheory04 gol08 serre05 echelles09; do
  echo "=== leaf $f"
  $PY -I "$PUBX" "$CFG" leaf "D:/vllm/.tmp/lot38_3012/draft/$f.md" 2>&1 | tail -n 3
done
