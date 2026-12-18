#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
test "$(find frames -name '*.png' -type f | wc -l)" -eq 264
blender -b --factory-startup 檐下听雨_汇水修订版.blend --python-exit-code 1 -P source/finalize.py >logs/readback.log 2>&1
.venv/bin/python source/grade.py >logs/grade.log 2>&1
old="../树影修订版/檐下听雨_树影修订版.mp4"
new="檐下听雨_汇水修订版.mp4"
ffmpeg -v error -nostdin -y -i "$old" -i "$new" -filter_complex '[0:v][1:v]hstack=inputs=2[ab]' -map '[ab]' -map 1:a -c:v libx264 -preset medium -crf 13 -profile:v high -g 24 -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 -pix_fmt yuv420p -c:a copy -movflags +faststart '汇水对比_左旧右新.mp4'
ffmpeg -hide_banner -nostats -nostdin -i "$new" -af ebur128=peak=true -f null - 2>logs/loudness.log
.venv/bin/python source/verify.py >logs/verify.log 2>&1
