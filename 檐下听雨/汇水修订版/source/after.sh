#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
test "$(find frames -name '*.png' -type f|wc -l)" -eq 264
.venv/bin/python source/validate_frame.py frames/*.png >logs/frame_check.log 2>&1
blender -b --factory-startup 檐下听雨_汇水修订版.blend --python-exit-code 1 -P source/finalize.py >logs/finalize.log 2>&1
bash source/finish.sh >logs/finish.log 2>&1
