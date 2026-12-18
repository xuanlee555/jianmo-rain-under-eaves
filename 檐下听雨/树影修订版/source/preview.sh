#!/bin/bash
set -eu
for name in light firm; do
    blender -b --factory-startup preview/"$name".blend --python-exit-code 1 -P source/render.py -- "$name" >logs/"$name".log 2>&1
    ffmpeg -v error -y -framerate 12 -pattern_type glob -i "preview/$name/*.png" -an -vf 'pad=ceil(iw/2)*2:ceil(ih/2)*2' -pix_fmt yuv420p -c:v libx264 -crf 13 "preview/$name.mp4"
done
ffmpeg -v error -y -i preview/light.mp4 -i preview/firm.mp4 -filter_complex 'hstack=inputs=2' -pix_fmt yuv420p -c:v libx264 -crf 12 preview/轻左重右.mp4
