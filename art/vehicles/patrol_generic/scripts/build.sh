#!/usr/bin/env bash
# Build stage 01, then render every view in three processes side by side. BLENDER names the binary.
set -e
cd "$(dirname "$0")/.."
"$BLENDER" -b --factory-startup --python-exit-code 1 --python scripts/01_blockout.py -- . 2>&1 | grep -E "Error|Traceback|line |^\[" || true
r() { "$BLENDER" -b "source/$(basename "$PWD")_blockout.blend" --python-exit-code 1 --python scripts/render.py -- . 01_blockout "$1" >/tmp/render_$$_$2.log 2>&1 || { tail -5 /tmp/render_$$_$2.log; return 1; }; }
r right,front,hero 1 & r rear,top,rear34 2 & r corner,under 3 & wait
