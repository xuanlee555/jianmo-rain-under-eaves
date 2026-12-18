set -e
blender --factory-startup -b --python-exit-code 1 -P source/scene.py > logs/scene.log 2>&1 || { tail -20 logs/scene.log; exit 1; }
blender --factory-startup -b 檐下听雨_雨势版.blend --python-exit-code 1 -P source/render.py -- "${1:-40}" "${2:-6}" preview "${3:-6,15,25,74,169,191}" > logs/preview.log 2>&1 || tail logs/preview.log
tail logs/preview.log
