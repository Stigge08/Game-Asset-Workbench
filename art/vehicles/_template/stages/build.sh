#!/usr/bin/env bash
# Build the shape, then render its views in up to four processes side by side. BLENDER names the binary.
# Usage: build.sh <asset dir> <render tag> [view,view ...]   (one argument per process)
set -e
S="$(cd "$(dirname "$0")" && (pwd -W 2>/dev/null || pwd))"; cd "$1"; n=$(basename "$PWD"); tag=$2; t=$(mktemp -d); shift 2
"$BLENDER" -b --factory-startup --python-exit-code 1 --python "$(node "$S/model_dir.mjs" .)/build_vehicle.py" -- . >"$t/build" 2>&1 || { tail -15 "$t/build"; exit 1; }
grep -E "^\[" "$t/build" || true
i=0; for v in "$@"; do i=$((i + 1)); { "$BLENDER" -b "source/$n.blend" --python-exit-code 1 --python "$S/render.py" -- . "$tag" "$v" >"$t/r$i" 2>&1 || { echo "failed: $v"; tail -8 "$t/r$i"; }; } & done; wait
