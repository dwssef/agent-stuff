---
name: video-frame-overview
description: 为本地或 SSH 远程视频生成带原片时间戳的视频抽帧总览图。适用于批量制作视频速览图，或对指定时间段重新抽帧。
---

# 视频抽帧总览

1. 确定源文件或目录和输出位置。目录默认只查当前层；要处理子目录时加 `--recursive`。按文件出图，保留不同分辨率或编码版本。
2. 在视频所在机器运行 [抽帧脚本](scripts/generate.py)。需 Python 3、Pillow、`ffprobe` 和 `ffmpeg`。示例中的脚本路径相对于 skill 目录。

   ```bash
   python3 scripts/generate.py "/path/to/video-or-directory" --output "/path/to/overview"
   python3 scripts/generate.py "/path/to/video.mp4" --start 2:00 --end 3:00 --output "/path/to/segment-overview"
   ```

   默认将全片等分为 10 段，取每段中点。指定起止时间时对该区间应用同一规则，图上仍标原片时间。每个视频生成一张 5×2 JPG，整批附 `manifest.json`。输出目录使用新目录或空目录。
3. SSH 场景先核对主机、源路径和依赖。在远端用户可写位置创建独立临时目录，只传脚本，在远端读取视频并生成结果，再把输出目录拷回。原片始终留在源路径。若缺依赖，优先复用已有环境；需要安装时说明缺项。
4. 核对 manifest 中成功和失败的文件数、每张图的 10 个时间点，以及 JPG 是否可打开。将总览图位置交给用户自行查看，并明确列出未成功处理的文件。等距抽帧可能跳过短暂事件；需要细看时对指定时间段另出一张。
