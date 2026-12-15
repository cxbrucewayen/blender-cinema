# 执行指南

以下命令均在选定的制作主机上运行。调度机遵循 [远程执行](remote.md)。命令中的 `scripts/`、`assets/` 相对于本 Skill 目录。从项目目录调用时将它们换成绝对路径。所有输出放进项目目录。以下示例从 Skill 目录演示，`work` 是用户选择的项目路径。使用 Blender 4.5 LTS 或兼容 bpy、Python 3.9+、FFmpeg 和 ffprobe。只有 `sheet.py` 需要 Pillow。查看工具帮助用 Python 加脚本路径和 `--help`。

## 从零自检

```sh
blender -b --factory-startup --python-exit-code 1 -P assets/tide/scene.py -- work/tide.blend
python assets/tide/score.py work/tide.wav
python scripts/cues.py work/cues.csv --audio work/tide.wav --bpm 120 --fps 24 --offset 0
blender -b --factory-startup --python-exit-code 1 -P scripts/render.py -- work/tide.blend work/v1 --frames 1,25,49,96 --device CPU --scale 50 --samples 12
python scripts/sheet.py work/v1 --frames 1,25,49,96 --output work/frames.jpg
```

Blender CLI 不在路径时，先找本地可执行文件或已有 bpy 环境。有 uv 和网络时可采用 Python 3.11 加 bpy 4.5。将上面两条 Blender 命令分别换成下列形式。源文件已存在时跳过相应创建步骤。

```sh
uv run --no-project --python 3.11 --with "bpy==4.5.*" --with "numpy<2" python assets/tide/scene.py work/tide.blend
uv run --no-project --python 3.11 --with "bpy==4.5.*" --with "numpy<2" python scripts/render.py work/tide.blend work/v1 --frames 1,25,49,96 --device CPU --scale 50 --samples 12
```

## 真实项目

用 `blender -b --factory-startup --python-exit-code 1 -P scripts/audit.py -- work/tide.blend work/audit.json` 检查相机标记、帧率和外部文件。实际输出路径可能含个人目录，报告保留在本地。另查 UDIM、图片序列完整性和模拟缓存。

把 `work/tide.blend` 换成创作得到的工程，使用已保存的活动场景、相机和相机标记。输入应是受信任、可独立打开的单视图工程。检查外部依赖、模拟烘焙、插件、合成器文件输出和序列编辑器。脚本载入时关闭文件内自动运行脚本。先复制工程再改动依赖。渲染脚本只在内存设置 Cycles、PNG RGB 8 位、采样上限和输出比例。色彩管理、降噪、景深、帧率与快门由源场景决定。需要线性调色素材时另建 OpenEXR 工作流并保留线性母版。

CPU 是保守默认值。有可用设备时可选 OPTIX、CUDA、HIP、METAL 或 ONEAPI。`--index 0` 指所选后端可见设备的序号。先渲染一帧核对日志，目标设备缺失会报错。检查实际显存，在大场景里保留峰值余量。远程与多卡按执行位置和预算选择。

渲染前、中、后三个代表帧，分开记录首次初始化和稳态耗时。分别估算各类镜头的中位帧耗时乘帧数，另计场景加载、传输和编码。以实际帧文件大小估算磁盘。Blender 帧号从 1 起的正整数区间，含末帧。对照上轮可用 `python scripts/sheet.py work/v1 work/v2 --frames 1,25,49 --output work/compare.jpg`，图上每行依次对应传入目录。

## 续渲与多卡

同一目录沿用相同工程、Blender 版本、采样、比例和后端。工具核验文件哈希与每帧收据，重算缺失或已损坏的 PNG。外部贴图与缓存不会自动进入工程哈希，更改后换输出目录并更新 `--revision`。镜头表有不同工程时按镜头分别输出，再按剪辑表组合。

获准使用多卡时，先由一个进程完成首帧和清单，再给不同设备分配互不重叠的帧区间。独立进程使用各自的 `--index`。每块卡须独立容纳场景，并检查主机内存。状态依赖模拟要先烘焙。在多主机上保持 Blender 版本、贴图、字体、缓存、工程哈希和路径一致。提前检查磁盘与传输开销。这里提供单进程执行器，调度交给宿主环境。

## 完成示例与验收

```sh
blender -b --factory-startup --python-exit-code 1 -P scripts/render.py -- work/tide.blend work/v1 --frames 1-96 --device CPU --scale 50 --samples 12
python scripts/assemble.py work/v1 work/preview.mp4 --last 96 --audio work/tide.wav
ffmpeg -hide_banner -i work/preview.mp4 -af ebur128=peak=true -f null -
```

`assemble.py` 使用渲染清单帧率，核对目标区间每帧收据，再生成 H.264 审片版。可省略音频。`--audio` 使用从工程第 1 帧起算的最终混音，`--first` 自动偏移声音，短音轨补静音、长音轨裁到画面长度。合成后核验帧数、帧率和音轨时长，奇数画幅补到偶数。另行检查首尾、切点、重复帧、编码色偏及实际听感。
