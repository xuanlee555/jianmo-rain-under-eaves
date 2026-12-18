set -eu
test -s frames/192.png
bash source/encode.sh >logs/encode.log 2>&1
.venv/bin/python source/check.py >logs/verify.log 2>&1
blender -b --factory-startup 檐下听雨_雨势版.blend --python-exit-code 1 -P source/finish.py >logs/finish.log 2>&1
