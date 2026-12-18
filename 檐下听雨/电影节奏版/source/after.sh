#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
test -s frames/264.png
.venv/bin/python source/validate_frame.py frames/*.png >logs/raw_frames.log 2>&1
.venv/bin/python source/track_lamp.py >logs/lamp.log 2>&1
bash source/encode.sh >logs/encode.log 2>&1
.venv/bin/python source/check.py >logs/verify.log 2>&1
blender -b --factory-startup 檐下听雨_电影节奏版.blend --python-exit-code 1 -P source/finish.py >logs/finish.log 2>&1
