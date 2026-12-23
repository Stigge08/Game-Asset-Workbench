#!/usr/bin/env bash
# Stage 07: paint the sheets side by side, then build the textured .blend. Usage: textures.sh [bake] [half]
#   bake   redo the UVs and data bakes first (needed after any geometry change)
# ASSET_DIR names another asset built with these scripts (a wreck has one sheet and its own painter).
S="$(cd "$(dirname "$0")" && (pwd -W 2>/dev/null || pwd))"; cd "${ASSET_DIR:-$S/..}"; n=$(basename "$PWD"); t=$(mktemp -d)
b() { "$BLENDER" -b "${@:2}" >"$t/$1" 2>&1 || { grep -vE "INFO|Info" "$t/$1" | tail -8; echo "failed: $1"; exit 1; }; grep -E "^\[" "$t/$1" | grep -v INFO || true; }
case " $* " in *" bake "*) b bake source/$n.blend --python-exit-code 1 --python "$S/uv_bake.py" -- . ;; esac
if grep -q '"wreck"' vehicle.json; then b burnt --python-exit-code 1 --python "$S/paint_wreck.py" -- .
else b ext --python-exit-code 1 --python "$S/paint.py" -- . ext "$@" & b int --python-exit-code 1 --python "$S/paint.py" -- . int "$@" & wait; fi
b blend source/${n}_uv.blend --python-exit-code 1 --python "$S/export.py" -- . preview
