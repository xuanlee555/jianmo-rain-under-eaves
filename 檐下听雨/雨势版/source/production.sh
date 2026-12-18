#!/bin/bash
set -e
cd "$(dirname "$0")/.."
mkdir -p frames logs
skip=1 blender -b --factory-startup 檐下听雨_雨势版.blend --python-exit-code 1 -P source/render.py -- 100 18 frames '1:193' > logs/render.log 2>&1
