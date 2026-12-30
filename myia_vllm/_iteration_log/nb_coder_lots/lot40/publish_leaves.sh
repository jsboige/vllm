#!/usr/bin/env bash
# publish_leaves.sh : the lot and its leaves of lot 40, one pubx call each (under ghapp.sh).
# The whole output of each call is kept in a log file.
set -u
PY=/d/cycle-sc21/venv-py/Scripts/python.exe
CFG=D:/vllm/.tmp/lot40_3012/lot40.json
PUBX=D:/vllm/.tmp/r81_2312/pub/pubx.py
LOG=D:/vllm/.tmp/lot40_3012/publish40.log
: > "$LOG"
$PY -I "$PUBX" "$CFG" parent >> "$LOG" 2>&1
echo "exit=$?" >> "$LOG"
for f in serre23 lean19; do
  echo "=== leaf $f" >> "$LOG"
  $PY -I "$PUBX" "$CFG" leaf "D:/vllm/.tmp/lot40_3012/draft/$f.md" >> "$LOG" 2>&1
  echo "exit=$?" >> "$LOG"
done
echo "=== done" >> "$LOG"
