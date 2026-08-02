## [mp4-faststart] MP4视频在浏览器/File Browser中无法播放的修复

- 触发: MP4视频在File Browser/网页中打不开，但本地播放器能播
- 判断: MP4的moov atom在文件尾部或缺失，浏览器无法流式播放
- 行动: 用ffmpeg两步法修复：
  1. `ffmpeg -y -i "H:/path/file.mp4" -c copy -f mp4 "H:/path/_step1.mp4"`
  2. `ffmpeg -y -i "H:/path/_step1.mp4" -c copy -f mp4 -movflags +faststart "H:/path/_step2.mp4"`
  3. 验证输出文件前8KB有moov atom，然后替换原文件
- 避坑: 
  - ❌ `-movflags +faststart` 一步法 → 对无moov文件不生效，moov仍在尾部
  - ❌ 输出文件用 `.fstmp` 后缀 → ffmpeg不识别格式，需加 `-f mp4` 或用 `.mp4` 后缀
  - ❌ 临时文件输出到子目录 → 验证步骤路径拼接出错，用同目录 `.tmp.mp4`
  - WSL中ffmpeg路径: `/mnt/d/SimonApp/tools/ffmpeg/bin/ffmpeg.exe`
  - Windows路径用正斜杠: `H:/AV/7-22/file.mp4`
- 详情->: /mnt/j/SimonApp/AI-Workspace/archive/20260801_av_fix/
