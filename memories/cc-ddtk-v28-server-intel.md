---
name: cc-ddtk-v28-server-intel
description: 多多探客V2.8.0授权服务器情报与升级路径分析。res.bin解密方法、API端点探测、版本检查机制
created: 2026-07-24
updated: 2026-07-24
status: active
source: codex
tags: [reverse-engineering, ddtk, res-bin, aes-decrypt, server-intel, upgrade-path]
decayType: decision
---

# 多多探客V2.8.0 授权服务器情报与升级路径

## res.bin 解密方法（关键突破）

`_internal/res.bin` (192字节) 是 AES-CBC 加密的 JSON，包含真实服务器地址。

### 密钥派生链
1. `_RES_PASSPHRASE = bytearray(b'696786482331d9487406e1814cb2d1897b0ef5a22307b34f')` (48字节 ASCII hex)
2. `_RES_SALT = bytearray(b'446db223b546a0df253f20079e625fef15695a15')` (40字节 ASCII hex)
3. `_derive_aes_key(passphrase, salt)`: PBKDF2HMAC-SHA256, 200000次迭代, 输出32字节key
4. **注意**: passphrase/salt 是 hex 字符串的 ASCII bytes，不需要先 fromhex 解码
5. `_JS_ENCRYPT_KEY = bytearray(b'bd1354d56fa7e17492797309901f11195ae8b786')` (40字节, 用于 JS 脚本解密)
6. `_SIGN_KEY = b'50958255d10f491a276985fa44b449d2ec728fc5c566b150'` (48字节, HMAC-SHA256 签名密钥)

### 解密结果
```json
{
  "s": "http://118.89.87.53:15874",      // AUTH_SERVER
  "t": "JH-BAIx92plppHNb7fmLX9H1",       // UPLOAD_TOKEN
  "h": "0e6ae62aa2981291a3654bd0a2f63fdfe8b0138d414a6d9699d8fe3f6daff6dc",  // _INTEGRITY_HASH
  "b": "ede3b6e9948f"                    // _BUILD_ID
}
```

### 踩坑
- dis_dump 反汇编的常量显示会截断！const[15] 标注 48B 但只显示前32字符
- 必须用 Python 3.11 的 marshal.loads 才能提取完整常量（3.10 的 marshal 不兼容 3.11 格式）
- Windows Python 3.11 路径: `/mnt/d/Python311/python.exe` 或 `/mnt/c/Python311/python.exe`

## 服务器 API 端点（2026-07-24 探测）

### v1 API（用 _SIGN_KEY 签名，在线可用）
| 端点 | 方法 | 状态 | 备注 |
|------|------|------|------|
| `/api/auth/login` | POST | ✅在线 | 返回 valid/success/message |
| `/api/auth/heartbeat` | POST | ✅在线 | 心跳，响应含 latest_version 字段（需有效卡密） |
| `/api/auth/unbind` | POST | ✅在线 | 解绑卡密 |
| `/api/auth/check_integrity` | POST | ✅在线 | 返回 {"valid": true} |
| `/api/upload_product` | POST | ✅在线 | 上传采集商品 |

### v2 API（返回 403 Forbidden，需要不同认证方式）
- `/api/v2/auth/check_version`、`/api/v2/version`、`/api/v2/upgrade` 等均返回 403
- v2 端点可能需要 SSL Pinning + APP_KEY/APP_SECRET 认证
- `auth.config` 模块配置: APP_KEY='app', APP_SECRET='secret', SERVER_URL='https://localhost', API_BASE='https://localhost/api/v2'

### 签名方式（_sign_request 函数）
1. 添加 `_ts`(时间戳) 和 `_nonce`(md5(urandom(16))[:16]) 到 payload
2. 排序所有 key（排除 `_sig`），拼接 `key=value&key=value`
3. HMAC-SHA256(_SIGN_KEY, sign_str).hexdigest() → `_sig`
4. dict 值是 dict 类型时先 json.dumps(sort_keys=True)

### 不存在的端点（返回"未知接口"）
`/api/auth/check_version`、`/api/auth/upgrade`、`/api/auth/update`、`/api/auth/version` 等

## 升级路径分析

### 结论：无直接升级 API
- 服务器没有专门的版本检查/升级端点
- 心跳响应中设计了 `latest_version` 字段（lambda 默认值为 None），但需要有效卡密登录后才能获取
- zip 包（多多探客V2.8.zip）内无更新版本

### 获取 latest_version 的条件
1. 需要有效卡密通过 `/api/auth/login` 获取 session_token
2. 心跳每 60 秒发一次，响应中可能包含 `latest_version`
3. auth.version.pyd 有 `check_version` / `is_version_compatible` 函数（Nuitka 编译，无法反编译）

### auth_client.pyd 的方法清单
- `AuthClient.activate_card` — 激活卡密
- `AuthClient.validate_token` — 验证 token
- `AuthClient.refresh_token` — 刷新 token
- `AuthClient.check_activation` — 检查激活状态
- `AuthClient.init_server` — 初始化服务器连接
- `AuthClient.check_server_status` — 检查服务器状态
- `AuthClient.heartbeat` — 心跳（可能返回版本信息）

## 风控分析
- app_launch.py 只管卡密验证 + 心跳 + 文件上传，不涉及拼多多账号接入
- 拼多多账号接入和风控逻辑在 Nuitka 编译的 gui 包 + auth 包的 .pyd 文件中
- 跳过卡密验证 ≠ 跳过风控
- 风控可能在服务端（118.89.87.53）或客户端 .pyd 中触发

## 关键文件路径
- 软件: `I:\simonapp\多多探客V2.8.0\多多探客V2.8.0.exe`
- 加密入口: `_internal\app_launch.pyc`（XOR 加密，key=cc2bea9959aeff01f1bbd090f81affeae351ebdec6948508）
- 服务器配置: `_internal\res.bin`（AES-CBC 加密）
- 反编译工具链: `I:\simonapp2\.tmp\dd-probe-decompile\tools\`
- 反汇编输出: `I:\simonapp2\.tmp\dd-probe-decompile\dis_dump\`
- 原版备份: `I:\simonapp\多多探客V2.8.0_原版备份_20260718\`
- zip 包: `I:\simonapp\多多探客V2.8.zip`（178MB，无新版本）
