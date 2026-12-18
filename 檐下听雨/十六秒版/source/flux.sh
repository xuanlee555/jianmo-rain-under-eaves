set -eu
clang++ -std=c++17 -O3 -ffast-math -mcpu=native source/flow.cpp -o cache/flow
cache/flow >logs/flow.log
