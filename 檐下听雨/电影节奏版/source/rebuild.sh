#!/bin/bash
# Create an independent render folder; an existing destination is never overwritten.
set -eu
base=$(cd "$(dirname "$0")/.." && pwd)
if [ -z "${1:-}" ] || [ -e "$1" ]; then
    echo '请传入尚不存在的复现目录，例如 bash source/rebuild.sh ../雨链复现' >&2
    exit 2
fi
mkdir -p "$1"
cd "$1"
mkdir -p cache logs preview frames check
cp -R "$base/source" .
if [ -f "$base/制作与复现.md" ]; then cp "$base/制作与复现.md" .; fi
if [ -f "$base/时间表.md" ]; then cp "$base/时间表.md" .; fi
python3 -m venv .venv
.venv/bin/python -m pip install -r source/requirements.txt
bash source/run.sh
bash source/cache.sh
.venv/bin/python source/sound.py
blender --factory-startup -b --python-exit-code 1 -P source/scene.py > logs/scene.log 2>&1
blender --factory-startup -b 檐下听雨_电影节奏版.blend --python-exit-code 1 -P source/finish.py > logs/finish.log 2>&1
bash source/production.sh
bash source/encode.sh
.venv/bin/python source/check.py
