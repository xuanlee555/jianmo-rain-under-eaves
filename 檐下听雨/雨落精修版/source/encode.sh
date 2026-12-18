#!/bin/bash
# A common 16-bit RGB source for both the editorial master and the bounded H.264 print.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p logs cache
rgb=cache/graded.mkv
master='檐下听雨_雨落精修版_母版.mov'
print='檐下听雨_雨落精修版.mp4'
wav='檐下听雨.wav'
[ -s "$rgb" ] || { echo '缺少调色帧，请先运行 source/grade.py' >&2; exit 2; }
vfilter='scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int'
common=(-nostdin -y -hide_banner -loglevel warning)
colors=(-color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv)
metadata=(-metadata 'title=檐下听雨 · 雨落精修版' -metadata 'comment=单一 108 mm 镜头 · 24 fps')
ffmpeg "${common[@]}" -i "$rgb" -i "$wav" -map 0:v:0 -map 1:a:0 -vf "$vfilter,format=yuv422p10le" \
    -c:v prores_ks -profile:v 3 -vendor apl0 -threads 5 -pix_fmt yuv422p10le "${colors[@]}" \
    -c:a pcm_s24le -ar 48000 -ac 2 -movflags +faststart "${metadata[@]}" "$master"
for bitrate in 17400k 16400k 14900k; do
    flags=(-vf "$vfilter,format=yuv420p" -c:v libx264 -preset slow -threads 5 -pix_fmt yuv420p -profile:v high -level:v 4.1
      -b:v "$bitrate" -maxrate 27M -bufsize 39M -g 48 -keyint_min 24 -bf 4 -refs 3 -passlogfile cache/h264 "${colors[@]}")
    ffmpeg "${common[@]}" -i "$rgb" -map 0:v:0 "${flags[@]}" -pass 1 -an -f null -
    ffmpeg "${common[@]}" -i "$rgb" -i "$wav" -map 0:v:0 -map 1:a:0 "${flags[@]}" -pass 2 -c:a aac -b:a 320k -ar 48000 -ac 2 \
      -movflags +faststart "${metadata[@]}" "$print"
    bytes=$(wc -c < "$print")
    if [ "$bytes" -lt 49000000 ]; then
        echo "H.264 $bytes bytes. Video target $bitrate."
        break
    fi
done
[ "$bytes" -lt 49000000 ]
for clip in "$print" "$master"; do
    ffmpeg -nostdin -v error -xerror -i "$clip" -map 0:v:0 -map 0:a:0 -f null -
done
