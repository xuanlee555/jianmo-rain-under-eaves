#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
out="${1:-檐下听雨_雨势版.mp4}"
vf=$(cat source/grade.txt)
ffmpeg -hide_banner -loglevel warning -y -framerate 24 -start_number 1 -i 'frames/%03d.png' -i 檐下听雨.wav -map 0:v:0 -map 1:a:0 -vf "$vf" -c:v libx264 -profile:v high -preset slow -crf 15 -pix_fmt yuv420p -g 24 -bf 3 -color_primaries bt709 -colorspace bt709 -color_trc bt709 -color_range tv -c:a aac -ar 48000 -ac 2 -b:a 256k -movflags +faststart "$out"
