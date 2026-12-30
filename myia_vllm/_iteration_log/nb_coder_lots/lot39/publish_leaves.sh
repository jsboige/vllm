#!/usr/bin/env bash
# publish_leaves.sh : the five leaves of lot 39, one pubx call each (under ghapp.sh).
# The whole output of each call is kept in a log file; the last lines are shown.
set -u
PY=/d/cycle-sc21/venv-py/Scripts/python.exe
CFG=D:/vllm/.tmp/lot39_3012/lot39.json
PUBX=D:/vllm/.tmp/r81_2312/pub/pubx.py
LOG=D:/vllm/.tmp/lot39_3012/publish39.log
: > "$LOG"
for f in semantickernel00 gametheory11g langlands09 gol11 serre06; do
  echo "=== leaf $f" | tee -a "$LOG"
  $PY -I "$PUBX" "$CFG" leaf "D:/vllm/.tmp/lot39_3012/draft/$f.md" >> "$LOG" 2>&1
  echo "exit=$?" | tee -a "$LOG"
done
