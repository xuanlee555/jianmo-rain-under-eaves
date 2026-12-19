# 檐下听雨

七个阶段的雨链场景、粒子解算、摄影与拟音。

## 使用方法

使用 Blender 5.3、Python 3.13、Clang C++17、Bash、FFmpeg 和 ffprobe。各版进入自身目录，按 `source/requirements.txt` 安装依赖。已保存的 `.blend` 可直接编辑，完整运动依赖外置缓存。制作说明描述了原始交付包，仓库只保留源码、必要输入及可用音轨。

- 初版、雨势版、电影节奏版可在版本目录执行 `bash source/rebuild.sh ../复现目录`，每次指定新的目录。
- 树影、汇水与十六秒版保留了树木初态、机位和所需声音输入。先执行 `python3 -m venv .venv`、`.venv/bin/python -m pip install -r source/requirements.txt` 和 `.venv/bin/python source/canopy.py wind 1.26 all` 生成 PC2。汇水与十六秒版再执行本版 `source/rebuild.sh` 并指定新目录。树影版从电影节奏版重建结果复制 `cache/Rain.abc` 到本版同一路径，再用 `bash source/standalone.sh` 重渲。
- 雨落精修版的可编辑底稿为 `source/雨庭底稿.blend`。保留 `preview/` 内的试验代码。源码快照时间为 2026-12-18 23:17:34 +0800。见下方流程，参数仍在调整。

### 雨落精修版的缓存重建顺序

在该版的独立副本内建好同上虚拟环境。以下为 macOS 上按源码默认参数整理的步骤，未跑完整解算，实际试验参数可能不同。

```bash
source .venv/bin/activate
mkdir -p cache/main logs frames check preview
export WATER_CASE=main CUT=A
for bin in solver ripple; do clang++ -O3 -std=c++17 source/$bin.cpp -o cache/$bin; done
for lib in splat film; do clang++ -O3 -std=c++17 -dynamiclib source/$lib.cpp -o cache/$lib.dylib; done
python source/canopy.py wind 1.26 all
cache/solver cache/main
python source/surface.py main
python source/pool_solve.py
python source/film_solve.py
python source/foley.py
blender -b --factory-startup -P source/write_cache.py
blender -b --factory-startup source/雨庭底稿.blend -P source/assemble.py
bash source/render_all.sh
python source/grade.py
bash source/encode.sh
```

`cache/` 只保留重建必需的初始数据或音频。解算产物、测试工程、参考照片、逐帧预览以及包含视频的旧迁移包均未纳入。

## 归档范围

雨落精修版为制作中的源码快照。水体和树影缓存须重算。不含视频、渲染帧序列、日志、虚拟环境、已安装的包和可再生缓存。

## 许可与素材

[MIT 许可](LICENSE)适用于本项目的原创代码。分发代码时请保留版权和许可全文。

雨链、庭院和树木由各版建模脚本生成，水流和树影依赖模拟。声音由程序拟音和混音生成。场景文件、模拟初态、缓存和独立音轨未另授 MIT 许可。参考照片未打包，旧版文档提到的完整缓存与成片需自行重建。

`vendor/blender/` 中的辅助脚本来自 [Scenario Blender](https://github.com/scenario-labs/skills/tree/main/skills/dcc/blender)，© 2026 Scenario Inc.，随附[原始 MIT 许可](vendor/blender/LICENSE)。
