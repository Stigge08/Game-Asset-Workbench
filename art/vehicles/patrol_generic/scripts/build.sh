#!/usr/bin/env bash
# Build stage 01, then render every view in three processes side by side. BLENDER names the binary.
set -e
cd "$(dirname "$0")/.."
"$BLENDER" -b --factory-startup --python-exit-code 1 --python scripts/build_vehicle.py -- . 2>&1 | grep -E "Error|Traceback|line |^\[" || true
r() { "$BLENDER" -b "source/$(basename "$PWD").blend" --python-exit-code 1 --python scripts/render.py -- . 04_exterior "$1" >/tmp/render_$$_$2.log 2>&1 || { tail -5 /tmp/render_$$_$2.log; return 1; }; }
r right,front,hero,corner 1 & r rear,top,rear34,wheel 2 & r cab,under,dash 3 & r door,engine 4 & wait
