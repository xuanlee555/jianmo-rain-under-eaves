set -eu
clang++ -std=c++17 -O3 -ffast-math -mcpu=native -shared source/splat.cpp -o cache/splat.dylib
.venv/bin/python source/surface.py > logs/surface.log
