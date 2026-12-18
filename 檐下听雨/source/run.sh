set -e
clang++ -std=c++17 -O3 -ffast-math -mcpu=native source/flow.cpp -o cache/flow
time cache/flow > logs/flow.log
.venv/bin/python source/projection.py
.venv/bin/python source/flowstats.py
