#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
for ((i=${1:-1}; i<=264;i+=18));do
    end=$((i+18))
    if ((end>265));then end=265;fi
    logfile="logs/prod_$(printf '%03d' "$i").log"
    echo "Cy 24 spp $i..$((end-1))"
    blender -b --factory-startup 檐下听雨_树影修订版.blend --python-exit-code 1 -P source/render.py -- top "$i:$end" >"$logfile" 2>&1 || { tail -20 "$logfile"; exit 1; }
    tail -6 "$logfile"
done
