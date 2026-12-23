#!/usr/bin/env bash
# Render the wreck's review views, three processes side by side: wreck_views.sh <asset dir> <tag>
S="$(cd "$(dirname "$0")" && pwd)"; cd "$1"; N=$(basename "$PWD"); L=$(mktemp -d)
r() { "$BLENDER" -b "source/$N.blend" --python-exit-code 1 --python "$S/wreck_render.py" -- . "$2" "$3" "$4" >"$L/$1" 2>&1 || tail -8 "$L/$1"; grep -E '^\[(settle|clear)' "$L/$1"; }
r 1 "$2" off hero,rear34,blast,low,engine & r 2 "$2" off hero_l,top,cab,parts,rim & r 3 "$2" on hero,rear34,right,roof & wait
