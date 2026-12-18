#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
mkdir -p frames logs
export skip=1
for ((i=${1:-124};i<=384;i+=16));do
    j=$((i+16))
    if ((j>385));then j=385;fi
    chunk=logs/full_$(printf '%03d' "$i").log
    echo "Render $i to $((j-1))"
    blender -b --factory-startup 檐下听雨_16秒.blend --python-exit-code 1 -P source/render.py -- 100 24 frames "$i:$j" >"$chunk" 2>&1 || {
        tail -20 "$chunk"
        exit 1
    }
    tail -5 "$chunk"
done
