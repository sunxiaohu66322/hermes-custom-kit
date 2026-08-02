---
name: sentinel-v2-restart-gateway-iron-rule
description: 哨兵二号铁律—不杀gateway
created: 2026-07-05
tags: [iron-rule, sentinel-v2, gateway]
decayType: invariant
---

# 铁律：auto_repair不能杀gateway

## 规则
auto_repair/鲁班提示词不能含：
- restart_gateway/hermes gateway restart
- systemctl restart hermes-gateway
- 任何杀gateway操作

## 原因
gateway挂着所有AI会话。杀gateway=全系统中断。

## 历史教训
一号log_check在gateway.log搜"plugin|hook|register"，
关键词不出现→判定异常→restart_gateway
→杀gateway→ECONNREFUSED 127.0.0.1:18765
→2分钟后再杀→无限循环。

## 适用
二号luban_repair.py提示词须含此铁律。
技能失败应告警人工，不杀gateway。

## 相关
cc-sentinel-restart-gateway-rule.md
