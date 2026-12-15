# 服务器执行

若一台机器只用于对话和调度，在该机用户主目录的 `.config/blender-cinema/execution.json` 保存 `{"mode":"remote-only"}`。可选的 `"host"` 字段仅填写用户选定的 SSH 别名。此文件留在调度机。无配置时遵循当前任务约束。`render.py` 在 remote-only 主机上会在导入 bpy 之前退出。整个 Skill 依赖执行者遵循位置约束，脚本检查仅覆盖随附的渲染入口。

## 任务交接

1. 根据用户指定的目标或现有项目配置选定工作机，不按别名猜测。没有目标时准备好项目目录、输入清单、待运行命令和预期输出。避免在本地启动 Blender 检查。
2. 在允许使用的服务器查询 Blender 版本、可用设备、显存、磁盘、调度限制和进程占用。遵守分配的设备范围。优先选择已有的调度器。需要新装软件或付费资源时明确范围。
3. 在独立的项目版本目录同步本次需要的脚本、工程、授权资产及缓存。使用相对路径，核验哈希。排除凭据、用户配置、无关工程和私有资料。只在工作机执行 [运行步骤](run.md)。
4. 一帧通过后再提交批次。每个进程选择单卡。分配互斥帧段，记录机器、进程、帧段、版本与失败状态。在服务端跑审片图与编码。只传回用于审核或交付的文件。中断后先确认现有任务状态，再补缺帧。对外说明哪些动作已完成，哪些仅准备好。

## 服务器端示例

以下是进入已选定的 Linux 工作机，并切换到已同步的项目目录之后的命令。假设 `scripts` 与 `work` 位于当前目录。使用 NVIDIA 驱动时先核对 `nvidia-smi`。RTX 可测 OptiX，其他兼容 GPU 可测 CUDA。以实际可见设备和小样判断。

```sh
blender --version
df -h .
blender -b --factory-startup --python-exit-code 1 -P scripts/audit.py -- work/scene.blend work/check.json
blender -b --factory-startup --python-exit-code 1 -P scripts/render.py -- work/scene.blend work/review --device OPTIX --index 0 --frames 1 --scale 25 --samples 8
```

若工作机或下载链路失效，保留远端日志与清单，汇报状态。切换目标前确认相关输入可传给新目标。
