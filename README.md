# Blender Cinema

用 Codex 和 Blender 制作可编辑的电影 CG 与音乐 MV。从一张参考图或一首歌开始，设计镜头，在真实三维场景里布光、运镜，用代表帧和带声试片检查结果。

**[观看原创短片《潮汐信号》](https://github.com/cxbrucewayen/blender-cinema/raw/refs/heads/main/examples/tide-signal.mp4)** · [查看 Skill](skills/blender-cinema/SKILL.md) · [复现实验](skills/blender-cinema/references/run.md) · [English](#english)

![潮汐信号的两次试渲染。上排是第一版，下排修改了天空、机位和反射。](examples/compare.jpg)

上排是首轮试渲染。天空灰白，第三镜光环接近出框。下排修正了天空纹理的方向，拉开相机与光环的距离，并调整水面。第 25 帧切到水面，第 49 帧随第二小节强拍拉回全景。这个 4 秒示例有 96 帧、三台摄影机和原创合成立体声配乐。场景、音频和预览都可以从仓库里的代码重建。

## 安装

在 Codex 对话里发送下面这句话。

> 用 $skill-installer 安装 https://github.com/cxbrucewayen/blender-cinema/tree/main/skills/blender-cinema

也可以下载仓库，将 `skills/blender-cinema` 整个文件夹放入 `$CODEX_HOME/skills/`，默认位置是 `~/.codex/skills/`。下一轮对话使用 `$blender-cinema`。只需安装技能目录，仓库的示例视频与测试可单独下载。

## 直接开始

### 还原实景

> $blender-cinema 根据我上传的三张雨后街景，做 8 秒的夜港短片。用第一张校准透视，第二张补建筑侧面，第三张留作验收。渡船靠岸时，让灯光扫过潮湿的绳索。先看灰模、另一个机位和灯光经过前后的对比。交付工程、试片和仍属推断的细节。

### 为音乐设计镜头

> $blender-cinema 用我的歌曲做一段 16 秒竖屏 MV。先确定首拍、歌词转折与留白。让同一个物件在三个段落里改变状态，在副歌第一拍揭示它的全貌。给我带声音的动态分镜、逐帧时间表和可编辑的 Blender 工程。

### 诊断已有工程

> $blender-cinema 这段动画看起来像游戏。抽查指定镜头的高光、遮挡和惯性，按时间码指出最先暴露的问题。保持机位和曝光一致，只改最重要的两项，用画面对比说明结果。

## 工作方式

| 阶段 | 制作决定 | 配套材料 |
| --- | --- | --- |
| 场景 | 参考图分工，真实尺度，摄影机匹配，空间与光照因果 | [世界与摄影](skills/blender-cinema/references/world.md) |
| 叙事 | 从动作、段落和歌词安排镜头，确定切点与留白 | [镜头表](skills/blender-cinema/assets/shots.csv) · [MV 与声音](skills/blender-cinema/references/music.md) |
| 审片 | 对照前后版本，检查几何、材质和运动，明确停止条件 | [审片与返工](skills/blender-cinema/references/review.md) |
| 执行 | 工程检查，渲染，校验续帧，审片图和带声合成 | [脚本说明](skills/blender-cinema/references/run.md) · [服务器执行](skills/blender-cinema/references/remote.md) |

创作与评审由使用 Skill 的智能体完成。脚本负责能复核的制作步骤。`cues.py` 从音频提取候选起音，给定 BPM 和首拍时生成节拍表。`audit.py` 检查相机标记与外部依赖。`render.py` 按帧区间执行单设备 Cycles 渲染，校验收据后续渲。`sheet.py` 生成逐版画面对照。`assemble.py` 先检查缺帧、文件哈希和顺序，再生成 H.264 审片版并验证时长。大型项目可接入现有的农场调度器。

### 环境

制作端可用 Blender 4.5 LTS 命令行，或 Python 3.11 配合 bpy 4.5。音画合成需要 FFmpeg 和 ffprobe，对照图需要 Pillow。示例用 bpy 4.5.17、OptiX、24 fps 和 50% 渲染比例验证过。正式交付请按项目决定分辨率、采样和母版格式。运行自带测试用 `python -m unittest discover -s tests -v`。

如果笔记本只用来调度，在该机的 `~/.config/blender-cinema/execution.json` 写入 `{"mode":"remote-only"}`。在对话里指定工作机。服务器设置与 SSH 凭据留在本地。没有可用服务器时，技能会先准备任务包。该设置只约束本 Skill，其他程序仍按各自配置运行。

## English

**Blender Cinema** is a Codex skill for directing editable CG films and music videos. It combines shot planning, spatial reconstruction, lighting, music cues, visual review and verified preview delivery. Production instructions are in Chinese. Ask Codex to work in your language.

Install with `$skill-installer` from [skills/blender-cinema](https://github.com/cxbrucewayen/blender-cinema/tree/main/skills/blender-cinema), then try this prompt.

> $blender-cinema Turn my photos into a six-second harbor shot. Match the camera, show the change in reflections as a ferry arrives, check a second angle, and deliver an editable scene and a short review cut.

The [run guide](skills/blender-cinema/references/run.md) includes CLI commands to rebuild the original Tide Signal example using Blender 4.5 LTS or bpy, FFmpeg, ffprobe and Pillow. Camera cuts are on frames 25 and 49. The [remote guide](skills/blender-cinema/references/remote.md) covers orchestration-only clients and per-device frame ranges.

## 来源与许可

制作思路受到 [紅Kylian 的镰仓创作分享](https://www.bilibili.com/video/BV1wkCmzwEGU/#reply323113860929) 和 [数字生命卡兹克的《清明上河图》实验](https://x.com/Khazix0918/status/2131535183144996911) 启发。这里是独立实现。示例的几何、画面和音乐由本项目的脚本生成。

[MIT License](LICENSE) · 使用外部地图、摄影、音乐、字体和三维资产时，按各自许可处理。
