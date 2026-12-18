#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
test "$(find frames -name '*.png' -type f |wc -l)" -eq 384
blender -b --factory-startup 檐下听雨_16秒.blend --python-exit-code 1 -P source/finalize.py >logs/readback.log 2>&1
.venv/bin/python source/grade.py >logs/grade.log 2>&1
ffmpeg -hide_banner -nostats -nostdin -i 檐下听雨_16秒.mp4 -af ebur128=peak=true -f null - 2>logs/loudness.log
.venv/bin/python source/verify.py >logs/verify.log 2>&1
