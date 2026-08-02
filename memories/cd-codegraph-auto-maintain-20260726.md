---
name: cd-codegraph-auto-maintain
description: "CodeGraph 自动维护体系——哨兵每30分钟扫描Obsidian+建索引+同步ports.json"
created: 2026-07-26
updated: 2026-07-26
status: active
source: user_directive
tags: [codegraph, sentinel, obsidian, auto-maintain, port-registry, iron-rule]
decayType: derived
---

# CodeGraph 自动维护体系

## 核心闭环(每30分钟自动跑)

```
scan-103.timer(已有) → 扫103端口写registry.db
codegraph-daemon.timer(新建) → 
  ① SSH到103跑scan_all_projects.py刷新inventory(91个项目)
  ② 检查每个项目的.codegraph/codegraph.db是否存在
  ③ 给缺索引的项目跑codegraph init建索引
  ④ 把codegraph_path同步到ports.json(端口说明文件)
  ⑤ 生成报告codegraph_status.json
```

## 关键组件位置

| 组件 | 位置 | 作用 |
|------|------|------|
| scan_all_projects.py | 103: I:\.hermes\scripts\memory\ | 扫Obsidian归档目录生成inventory(91项目) |
| codegraph_daemon.py | 101: /home/simon/.hermes/sentinel-hub-v2/ | 主守护脚本,SSH到103操作 |
| codegraph-daemon.timer | 101: systemd | 每30分钟触发 |
| codegraph_status.json | 101: /home/simon/.hermes/sentinel-hub-v2/ | 索引状态报告 |
| ports.json | 101: /home/simon/SimonApp/port-registry/ | 端口说明文件(已加codegraph_path字段) |
| /api/resolve?port=XXX | 101: 9123哨兵新端点 | 输端口→返回项目+codegraph路径 |
| /api/ports | 101: 9123哨兵新端点 | 列所有监听端口+对应项目 |

## 101→103 SSH连接

- 用户名: simon (不是Administrator!)
- 命令: ssh simon@192.168.0.101
- 密码: 123456 (已配id_rsa免密)
- 哨兵代码里用sshpass+密码连103 Windows: sshpass -p 123456 ssh Administrator@192.168.0.103
- 103 Windows的codegraph命令路径: I:\codegraph\current\bin\codegraph.cmd

## 实测结果(2026-07-26 01:28)

- inventory: 91个项目(从Obsidian 498个.md提取,过滤假项目后)
- 真项目(有代码的目录): 43个
- 已索引: 43/43 (100%)
- 缺索引: 0
- ports.json同步: 3个端口匹配到codegraph_path

## 扫描器优化记录

- v1(鲁班): 226个项目(含69个假项目:文档/配置文件被当项目)
- v2: 150个项目(过滤了部分假项目)
- v3(最终): 91个项目(加了路径存在性验证+目录检查)
- 过滤逻辑: path必须是真实存在的目录 + 目录里有代码文件(.py/.js/.ts等)

## 错记忆清理

- 哨兵端口是9123(不是8765/8766,那是光盾RPA)
- CodeGraph是完整的(72/82项目已索引,不是"简易型")
- /api/codegraph返回false是因为哨兵自己cwd没.codegraph,不是全局没索引
- 101用户名是simon(不是Administrator,那是103 Windows的用户)
