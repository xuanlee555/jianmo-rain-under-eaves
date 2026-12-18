#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
old="../电影节奏版/檐下听雨_电影节奏版.mp4"
new="檐下听雨_树影修订版.mp4"
.venv/bin/python source/assemble.py >logs/region.log 2>&1
.venv/bin/python source/grade.py "$new" >logs/grade.log 2>&1
ffmpeg -nostdin -y -v error -i "$old" -i "$new" -filter_complex '[0:v]crop=672:504:0:0[before];[1:v]crop=672:504:0:0[after];[before][after]hstack=inputs=2[out]' -map '[out]' -map 0:a:0 -c:v libx264 -preset slow -crf 12 -g 24 -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv -c:a copy -movflags faststart "树冠动态对比_左旧右新.mp4"
