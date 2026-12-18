#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
out="${1:-檐下听雨_电影节奏版.mp4}"
.venv/bin/python source/grade.py "$out"
ffmpeg -hide_banner -nostats -nostdin -i "$out" -af ebur128=peak=true -f null - 2>logs/成片响度.log
