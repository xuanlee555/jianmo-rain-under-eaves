#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
mkdir -p cache logs preview frames check
.venv/bin/python source/canopy.py wind 1.26 all >logs/wind.log
.venv/bin/python source/metrics.py wind >logs/wind_metrics.log
blender -b --factory-startup ../电影节奏版/檐下听雨_电影节奏版.blend --python-exit-code 1 -P source/install.py -- wind > logs/install.log 2>&1
