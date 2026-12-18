#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
test "$(find frames -name '*.png' -type f|wc -l)" -eq 384
.venv/bin/python source/validate_frame.py frames/*.png >logs/frame_check.log 2>&1
bash source/finish.sh >logs/finish.log 2>&1
