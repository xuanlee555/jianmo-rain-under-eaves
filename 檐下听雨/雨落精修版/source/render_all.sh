#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
BLENDER="${BLENDER:-blender}"
first=${1:-1}
last=${2:-504}
pct=${3:-100}
samples=${4:-80}
dest=${5:-frames}
title=${6:-檐下听雨_雨落精修版.blend}
chunk=${CHUNK:-24}
mkdir -p "$dest" logs
export SKIP=1
for ((begin=first;begin<=last;begin+=chunk)); do
    stop=$((begin+chunk))
    if (( stop>last+1 )); then stop=$((last+1)); fi
    tag="logs/$(basename "$dest")_$(printf '%03d' "$begin")"
    echo "Rendering $begin–$((stop-1)) at $pct% / $samples"
    for attempt in 1 2; do
        log="${tag}_$attempt.log"
        if "$BLENDER" -b --factory-startup "$title" --python-exit-code 1 -P source/render.py -- "$pct" "$samples" "$dest" "$begin:$stop" >"$log" 2>&1; then
            if grep -Eq 'Failed to load|No such file|does not exist|Traceback|render error|CUDA error|GPU error' "$log"; then
                echo "Asset or render failure. Inspect $log" >&2;exit 1
            fi
            tail -4 "$log";break
        fi
        tail -12 "$log"
        if ((attempt==2)); then exit 2; fi
    done
done
