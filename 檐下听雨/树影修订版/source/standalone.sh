#!/bin/bash
# Full-frame option for an extracted portable project with no first-cut renders.
set -eu
cd "$(dirname "$0")/.."
mkdir -p logs frames
for ((i=1;i<=264;i+=18));do
    end=$((i+18))
    if ((end>265));then end=265;fi
    blender -b --factory-startup 檐下听雨_树影修订版.blend --python-exit-code 1 -P source/render.py -- full "$i:$end" >logs/full_$i.log 2>&1
done
.venv/bin/python source/grade.py 檐下听雨_重渲.mp4
