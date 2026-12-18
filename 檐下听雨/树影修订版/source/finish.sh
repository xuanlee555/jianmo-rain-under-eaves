#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
test "$(find cache/top -name '*.png' -type f | wc -l)" -eq 264
blender -b --factory-startup 檐下听雨_树影修订版.blend --python-exit-code 1 -P source/finalize.py >logs/readback.log 2>&1
bash source/encode.sh >logs/encode.log 2>&1
.venv/bin/python source/track.py >logs/measurement.log 2>&1
.venv/bin/python source/verify.py >logs/verify.log 2>&1
