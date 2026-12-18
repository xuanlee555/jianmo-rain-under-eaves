#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
dest="preview/${1:-previs}"
mkdir -p "$dest"
blender --factory-startup -b 檐下听雨_汇水修订版.blend --python-exit-code 1 -P source/render.py -- 33 6 "$dest" "${2:-121:265:3}" >"logs/previs_${1:-previs}.log" 2>&1
