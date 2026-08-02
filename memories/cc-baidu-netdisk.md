---
name: cc-baidu-netdisk
description: 百度网盘 MCP 操作规则
created: 2026-05-30
updated: 2026-06-08
decayType: invariant
status: active
source: claude_code
tags: [baidu, netdisk, mcp, rules]
---

## 铁律：网盘文件操作权限

**规则**：百度网盘 MCP 服务可以：
- ✅ **下载**文件（从网盘到服务器）
- ✅ **上传**文件（从服务器到网盘）
- ❌ **不能修改**网盘文件
- ❌ **不能删除**网盘文件

**为什么**：网盘是用户的数据存储，MCP 只是传输工具，不应有破坏性操作权限。

## 分享链接下载规范

**规则**：MCP 必须支持通过百度网盘分享链接下载文件。

**处理流程**：
1. 从分享链接提取 `shareid` 和 `surl`
2. 通过分享链接 API 获取文件列表和下载链接
3. 下载文件到指定本地路径
4. 支持递归下载整个目录
