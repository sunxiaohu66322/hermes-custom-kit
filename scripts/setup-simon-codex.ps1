# Simon 账户下首次部署 Codex + 复制 admin 关键配置的脚本
# 主人: 在 Simon 账户下首次登录后, 打开 PowerShell, 跑这个脚本
# 执行方式: powershell -ExecutionPolicy Bypass -File I:\.hermes\scripts\setup-simon-codex.ps1

$ErrorActionPreference = 'Stop'
$Username = $env:USERNAME
Write-Host "=== 当前账户: $Username ===" -ForegroundColor Cyan

if ($Username -ne 'Simon') {
    Write-Host "⚠ 此脚本必须在 Simon 账户下运行 (当前: $Username)" -ForegroundColor Red
    exit 1
}

# 1. 确认 C:\Users\Simon\.codex 还不存在
$simonCodex = Join-Path $env:USERPROFILE '.codex'
if (Test-Path $simonCodex) {
    Write-Host "⚠ $simonCodex 已存在, 跳过创建" -ForegroundColor Yellow
} else {
    New-Item -ItemType SymbolicLink -Path $simonCodex -Target 'I:\.codex' -Force | Out-Null
    Write-Host "✅ 符号链接已创建: $simonCodex -> I:\.codex" -ForegroundColor Green
}

# 2. 检查 auth.json
$authFile = Join-Path $simonCodex 'auth.json'
if (Test-Path $authFile) {
    Write-Host "✅ auth.json 已存在, 跳过写入" -ForegroundColor Green
} else {
    $authJson = @{
        OPENAI_API_KEY = 'PROXY_MANAGED'
    } | ConvertTo-Json -Compress
    [System.IO.File]::WriteAllText($authFile, $authJson, [System.Text.UTF8Encoding]::new($false))
    Write-Host "✅ auth.json 已写入 (PROXY_MANAGED - 走 CC Switch 代理)" -ForegroundColor Green
}

# 3. 设置关键环境变量 (User 级)
Write-Host ''
Write-Host '=== 设置环境变量 ===' -ForegroundColor Cyan
$envVars = @{
    'CODEX_HOME'      = 'I:\.codex'
    'CODEX_LOG_LEVEL' = 'debug'
    'MINIMAX_BASE_URL' = 'https://api.minimaxi.com/anthropic'
}
# 注意: OPENAI_API_KEY 不写, 留给 CC Switch 代理 (避免泄露)
foreach ($name in $envVars.Keys) {
    [Environment]::SetEnvironmentVariable($name, $envVars[$name], 'User')
    Write-Host "  ✅ $name = $($envVars[$name])" -ForegroundColor Green
}

# 4. 复制关键配置文件到 Simon 主目录
Write-Host ''
Write-Host '=== 复制 .ssh / .gitconfig / .npmrc / .pypirc 等 ===' -ForegroundColor Cyan
$srcHome = 'C:\Users\Administrator'
$dstHome = $env:USERPROFILE

$copyItems = @(
    @{ Path = '.ssh'; Type = 'dir' },
    @{ Path = '.gitconfig'; Type = 'file' },
    @{ Path = '.git-credentials'; Type = 'file' },
    @{ Path = '.npmrc'; Type = 'file' },
    @{ Path = '.pypirc'; Type = 'file' },
    @{ Path = '.cargo'; Type = 'dir' },
    @{ Path = '.uv'; Type = 'dir' },
    @{ Path = '.pip'; Type = 'dir' },
    @{ Path = '.claude'; Type = 'dir' },
    @{ Path = '.azure'; Type = 'dir' },
    @{ Path = '.aws'; Type = 'dir' }
)
foreach ($item in $copyItems) {
    $src = Join-Path $srcHome $item.Path
    $dst = Join-Path $dstHome $item.Path
    if (-not (Test-Path $src)) {
        Write-Host "  [SKIP] $($item.Path) (admin 下不存在)" -ForegroundColor Gray
        continue
    }
    if (Test-Path $dst) {
        Write-Host "  [SKIP] $($item.Path) (已存在)" -ForegroundColor Yellow
        continue
    }
    try {
        if ($item.Type -eq 'file') {
            Copy-Item -Path $src -Destination $dst -Force
        } else {
            # 符号链接整个目录 (避免重复存储, 实时同步)
            New-Item -ItemType SymbolicLink -Path $dst -Target $src -Force | Out-Null
        }
        Write-Host "  [OK] $($item.Path) → $($item.Type)" -ForegroundColor Green
    } catch {
        Write-Host "  [FAIL] $($item.Path): $_" -ForegroundColor Red
    }
}

# 5. AppData\Roaming 关键应用配置 (符号链接, 实时同步)
Write-Host ''
Write-Host '=== AppData\Roaming 关键配置 (符号链接) ===' -ForegroundColor Cyan
$srcRoaming = 'C:\Users\Administrator\AppData\Roaming'
$dstRoaming = Join-Path $env:APPDATA ''

# 这些是 Simon 跑 Codex/开发常用, 主人也用, 实时同步
$roamingItems = @(
    'Code',
    'Claude',
    'obsidian',
    'npm',
    'pip',
    'uv',
    'NuGet',
    'ProjectMeta'
)
foreach ($item in $roamingItems) {
    $src = Join-Path $srcRoaming $item
    $dst = Join-Path $dstRoaming $item
    if (-not (Test-Path $src)) {
        Write-Host "  [SKIP] ${item} (admin 下不存在)" -ForegroundColor Gray
        continue
    }
    if (Test-Path $dst) {
        Write-Host "  [SKIP] ${item} (已存在)" -ForegroundColor Yellow
        continue
    }
    try {
        New-Item -ItemType SymbolicLink -Path $dst -Target $src -Force | Out-Null
        Write-Host "  [OK] ${item} → 符号链接" -ForegroundColor Green
    } catch {
        Write-Host "  [FAIL] ${item}: $_" -ForegroundColor Red
    }
}

# 6. 验证
Write-Host ''
Write-Host '=== 验证 ===' -ForegroundColor Cyan
Write-Host "USERPROFILE = $env:USERPROFILE"
Write-Host "CODEX_HOME = $env:CODEX_HOME"
Write-Host "config.toml 存在: $(Test-Path (Join-Path $simonCodex 'config.toml'))"
Write-Host "auth.json 存在: $(Test-Path $authFile)"
Write-Host ".codex 符号链接: $([bool](Get-Item $simonCodex -ErrorAction SilentlyContinue).LinkType -eq 'SymbolicLink')"
Write-Host "AppData\Roaming 符号链接数: $((Get-ChildItem $dstRoaming -Force -ErrorAction SilentlyContinue | Where-Object { (Get-Item $_.FullName -ErrorAction SilentlyContinue).LinkType -eq 'SymbolicLink' }).Count)"
Write-Host ''
Write-Host "✅ 全部完成. 现在可以:" -ForegroundColor Green
Write-Host "   1. 启动 Codex Desktop (桌面上双击 'Codex Desktop (Simon).lnk' 或运行 I:\launch-codex.bat)" -ForegroundColor White
Write-Host "   2. 启动 Tabbit (桌面有 Tabbit.lnk)" -ForegroundColor White
Write-Host "   3. 跑 CC Switch (CC Switch.lnk, 但启动后需要在 admin 跑过才能用)" -ForegroundColor White
Write-Host ""
Write-Host "⚠ 沙箱弹窗: 因为 Simon 是普通管理员 (非 SID -500), 应该不会再卡" -ForegroundColor Yellow