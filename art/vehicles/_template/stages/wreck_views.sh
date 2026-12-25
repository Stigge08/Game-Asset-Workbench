#!/usr/bin/env bash
# Render the wreck's review views, the shots of vehicle.json side by side, one process each: wreck_views.sh <asset dir> <tag> [_final]
X="${3:-}"; S="$(cd "$(dirname "$0")" && pwd)"; cd "$1"; N=$(basename "$PWD"); L=$(mktemp -d)
r() { "$BLENDER" -b "source/$N$X.blend" --python-exit-code 1 --python "$S/wreck_render.py" -- . "$2" "$3" "$4" ship >"$L/$1" 2>&1 || tail -8 "$L/$1"; grep -E '^\[(settle|clear)' "$L/$1"; }
T=$2; i=0; while read -r on names; do i=$((i + 1)); r $i "$T" $on "$names" & done < <(node -p "require('./vehicle.json').wreck.shots.map((s) => s.join(' ')).join('\\n')"); wait
