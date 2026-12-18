set -e
clang++ -std=c++17 -O3 -ffast-math -mcpu=native -shared source/splat.cpp -o cache/splat.dylib
.venv/bin/python source/surface.py > logs/surface.log
blender -b --factory-startup --python-exit-code 1 -P source/abc.py >logs/abc.log 2>&1
