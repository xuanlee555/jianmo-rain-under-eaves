set -eu
export MOVE=$1
mkdir -p "preview/$MOVE"
blender --factory-startup -b --python-exit-code 1 -P source/scene.py >logs/scene$MOVE.log 2>&1 || { tail -15 logs/scene$MOVE.log;exit 1; }
blender --factory-startup -b 檐下听雨_电影节奏版.blend --python-exit-code 1 -P source/render.py -- 30 4 "preview/$MOVE" "$2" > logs/previs$MOVE.log 2>&1 || tail logs/previs$MOVE.log
