#!/bin/bash
# The portable build does not require another version's images, audio, or camera.
set -eu
base=$(cd "$(dirname "$0")/.." && pwd)
if [ -z "${1:-}" ] || [ -e "$1" ]; then
    echo '请传入尚不存在的独立目录，例如 bash source/rebuild.sh ../汇水复现' >&2; exit 2
fi
mkdir -p "$1"
cd "$1"
mkdir -p cache/wind logs frames check preview 声部
cp -R "$base/source" .
cp "$base/檐下听雨_汇水修订版.blend" .
cp "$base/cache/wind/"*.pc2 cache/wind/
cp "$base/cache/"{rest?.npz,camera.npy,start.npz} cache/
cp "$base/check/原版机位.csv" check/
cp "$base/制作与复现.md" "$base/时间表.md" .
python3 -m venv .venv
.venv/bin/python -m pip install -r source/requirements.txt
bash source/flux.sh
.venv/bin/python source/balance.py > logs/particles.log
.venv/bin/python source/hydraulics.py > logs/balance.log
.venv/bin/python source/timing.py >logs/timing.log
bash source/skin.sh
blender -b --factory-startup --python-exit-code 1 -P source/abc.py >logs/abc.log 2>&1
.venv/bin/python source/sound.py >logs/audio.log
blender -b --factory-startup 檐下听雨_汇水修订版.blend --python-exit-code 1 -P source/finalize.py >logs/reload.log 2>&1
bash source/produce.sh 1
.venv/bin/python source/grade.py
