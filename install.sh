#!/usr/bin/env bash
set -euo pipefail

# ═══════════════════════════════════════════════════════════
# Hermes Custom Kit — 主人定制资产一键安装/恢复
# 像 Phoenix 不死鸟一样：独立打包、独立安装、升级后一键恢复
# ═══════════════════════════════════════════════════════════

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HERMES_DIR="${HERMES_HOME:-$HOME/.hermes}"
PLUGINS_DIR="$HERMES_DIR/plugins"
SCRIPTS_DIR="$HERMES_DIR/scripts"
MEMORIES_DIR="$HERMES_DIR/memories"

# 颜色
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# 参数
DRY_RUN=false
PLUGINS_ONLY=false
PATCHES_ONLY=false
NO_PATCHES=false
HERMES_SOURCE=""

# 解析参数
while [[ $# -gt 0 ]]; do
  case $1 in
    --dry-run)      DRY_RUN=true; shift ;;
    --plugins-only) PLUGINS_ONLY=true; shift ;;
    --patches-only) PATCHES_ONLY=true; shift ;;
    --no-patches)   NO_PATCHES=true; shift ;;
    --help|-h)
      echo "Usage: $0 [OPTIONS] [HERMES_SOURCE_DIR]"
      echo ""
      echo "Options:"
      echo "  --dry-run        Preview without executing"
      echo "  --plugins-only   Only install plugins"
      echo "  --patches-only   Only apply source patches"
      echo "  --no-patches     Skip source patches (pip-installed Hermes)"
      echo "  --help           Show this help"
      exit 0 ;;
    *) HERMES_SOURCE="$1"; shift ;;
  esac
done

echo -e "${BLUE}═══════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}  Hermes Custom Kit — 定制资产安装器${NC}"
echo -e "${BLUE}═══════════════════════════════════════════════════════${NC}"
echo ""

# 检测 Hermes
if [ ! -d "$HERMES_DIR" ]; then
  echo -e "${RED}❌ 未检测到 Hermes Agent ($HERMES_DIR 不存在)${NC}"
  echo "   请先安装 Hermes Agent，再运行本脚本。"
  exit 1
fi

echo -e "${GREEN}✓${NC} Hermes 目录: $HERMES_DIR"
echo -e "${GREEN}✓${NC} Kit 目录: $SCRIPT_DIR"
echo ""

if $DRY_RUN; then
  echo -e "${YELLOW}⚠ DRY RUN 模式 — 只预览不执行${NC}"
  echo ""
fi

TOTAL_STEPS=0
DONE_STEPS=0

# ═══ Step 1: 源码补丁（文件级覆盖） ═════════════════════
# 备份并覆盖单个文件。新增文件不备份。
# 用法: copy_patch_file <src> <dst>
copy_patch_file() {
  local src="$1"
  local dst="$2"
  local dname=$(basename "$src")

  if [ ! -f "$src" ]; then
    echo -e "   ${RED}✗${NC} $dname (源文件缺失: $src)"
    return 1
  fi

  if $DRY_RUN; then
    if [ -f "$dst" ]; then
      echo "   [DRY] would backup+overwrite: $dst"
    else
      echo "   [DRY] would create: $dst"
    fi
    return 0
  fi

  mkdir -p "$(dirname "$dst")"

  # 已存在则备份（.backup.时间戳）；新增则直接复制
  if [ -f "$dst" ]; then
    cp "$dst" "${dst}.backup.$(date +%Y%m%d%H%M%S)"
    cp "$src" "$dst"
    echo -e "   ${GREEN}✓${NC} $dname → $(realpath --relative-to="$source_dir" "$dst") (覆盖+备份)"
  else
    cp "$src" "$dst"
    echo -e "   ${GREEN}+${NC} $dname → $(realpath --relative-to="$source_dir" "$dst") (新增)"
  fi
  return 0
}

apply_patches() {
  if $NO_PATCHES || $PLUGINS_ONLY; then
    echo -e "${YELLOW}⏭  Step 1: 源码补丁 — 跳过${NC}"
    return
  fi

  local source_dir="$HERMES_SOURCE"
  if [ -z "$source_dir" ]; then
    # 自动检测
    for candidate in "$HOME/hermes-agent" "$HOME/.hermes/hermes-agent" "/opt/hermes-agent"; do
      if [ -d "$candidate/.git" ]; then
        source_dir="$candidate"
        break
      fi
    done
  fi

  if [ -z "$source_dir" ] || [ ! -d "$source_dir/.git" ]; then
    echo -e "${YELLOW}⏭  Step 1: 源码补丁 — 跳过（未找到 hermes-agent 源码目录）${NC}"
    echo "   如果是 pip 安装的 Hermes，这是正常的。"
    echo "   如需打补丁: $0 /path/to/hermes-agent"
    return
  fi

  echo -e "${BLUE}▸ Step 1: 源码补丁（文件级覆盖）${NC} ($source_dir)"
  local patch_dir="$SCRIPT_DIR/patches"
  local applied=0
  local failed=0

  if [ ! -d "$patch_dir" ]; then
    echo -e "   ${YELLOW}⚠${NC} 无 patches 目录，跳过"
    DONE_STEPS=$((DONE_STEPS + 1))
    return
  fi

  # 1. delegate_tool.py → tools/delegate_tool.py
  if copy_patch_file "$patch_dir/delegate_tool.py" "$source_dir/tools/delegate_tool.py"; then
    applied=$((applied + 1))
  else
    failed=$((failed + 1))
  fi

  # 2. claude-code 目录：只覆盖有改动的文件（claude_client.py + __init__.py）
  local cc_src="$patch_dir/model-providers/claude-code"
  local cc_dst="$source_dir/plugins/model-providers/claude-code"
  for fname in claude_client.py __init__.py; do
    if [ -f "$cc_src/$fname" ]; then
      if copy_patch_file "$cc_src/$fname" "$cc_dst/$fname"; then
        applied=$((applied + 1))
      else
        failed=$((failed + 1))
      fi
    fi
  done

  # 3. mogong 目录：新增目录，整体复制（排除测试/缓存）
  local mogong_src="$patch_dir/model-providers/mogong"
  local mogong_dst="$source_dir/plugins/model-providers/mogong"
  if [ -d "$mogong_src" ]; then
    if $DRY_RUN; then
      echo "   [DRY] would copy mogong/ → plugins/model-providers/mogong/"
      applied=$((applied + 1))
    else
      mkdir -p "$mogong_dst"
      rsync -a --exclude='__pycache__' --exclude='*.pyc' --exclude='test_*' \
        "$mogong_src/" "$mogong_dst/"
      echo -e "   ${GREEN}+${NC} mogong/ → plugins/model-providers/mogong/ (新增目录)"
      applied=$((applied + 1))
    fi
  fi

  echo -e "   ${GREEN}应用: $applied${NC} | 失败: $failed"
  DONE_STEPS=$((DONE_STEPS + 1))
}

# ═══ Step 2: 插件安装 ════════════════════════════════════
install_plugins() {
  if $PATCHES_ONLY; then
    echo -e "${YELLOW}⏭  Step 2: 插件安装 — 跳过${NC}"
    return
  fi

  echo -e "${BLUE}▸ Step 2: 插件安装${NC}"
  mkdir -p "$PLUGINS_DIR"
  local installed=0
  local backed_up=0

  for plugin_src in "$SCRIPT_DIR/plugins"/*/; do
    [ -d "$plugin_src" ] || continue
    local pname=$(basename "$plugin_src")
    local target="$PLUGINS_DIR/$pname"

    if $DRY_RUN; then
      echo "   [DRY] would install: $pname"
      installed=$((installed + 1))
      continue
    fi

    # 旧版备份
    if [ -d "$target" ]; then
      local backup="${target}.backup.$(date +%Y%m%d%H%M%S)"
      mv "$target" "$backup"
      echo -e "   ${YELLOW}↻${NC} $pname (backed up)"
      backed_up=$((backed_up + 1))
    fi

    # 复制（排除缓存）
    rsync -a --exclude='__pycache__' --exclude='*.pyc' \
      --exclude='*.db' --exclude='logs' --exclude='_backups' \
      "$plugin_src" "$target"
    echo -e "   ${GREEN}✓${NC} $pname"
    installed=$((installed + 1))
  done

  echo -e "   ${GREEN}安装: $installed${NC} | 备份: $backed_up"
  DONE_STEPS=$((DONE_STEPS + 1))
}

# ═══ Step 2b: npm 插件特殊安装 ═══════════════════════════
install_npm_plugin() {
  if $PATCHES_ONLY || $PLUGINS_ONLY; then return; fi
  local pkg="@memtensor/memos-local-plugin"
  local ver="2.0.5"
  local dst="$PLUGINS_DIR/memos-local-plugin"
  echo -e "${BLUE}▸ Step 2b: npm 插件${NC}"
  if $DRY_RUN; then
    echo "   [DRY] would npm install: ${pkg}@${ver}"
    return
  fi
  if ! command -v npm >/dev/null 2>&1; then
    echo -e "   ${YELLOW}⚠ npm not found, skipping ${pkg}${NC}"
    return
  fi
  mkdir -p "$dst"
  cd "$dst"
  npm init -y >/dev/null 2>&1 || true
  if npm install "${pkg}@${ver}" --silent 2>/dev/null; then
    local adapter="$dst/node_modules/@memtensor/memos-local-plugin/adapters/hermes/memos_provider/__init__.py"
    local memtensor_init="$PLUGINS_DIR/memtensor/__init__.py"
    if [ -f "$adapter" ]; then
      ln -sf "$adapter" "$memtensor_init" 2>/dev/null || true
      echo -e "   ${GREEN}✓${NC} memos-local-plugin@${ver} (npm + symlink)"
    else
      echo -e "   ${YELLOW}⚠ npm ok but adapter not found${NC}"
    fi
  else
    echo -e "   ${RED}✗ npm install failed for ${pkg}${NC}"
  fi
  cd "$SCRIPT_DIR"
}

# ═══ Step 3: 配置合并 ════════════════════════════════════
merge_config() {
  if $PATCHES_ONLY || $PLUGINS_ONLY; then
    echo -e "${YELLOW}⏭  Step 3: 配置合并 — 跳过${NC}"
    return
  fi

  echo -e "${BLUE}▸ Step 3: 配置合并${NC}"
  local ref="$SCRIPT_DIR/config/config.yaml.reference"
  local target="$HERMES_DIR/config.yaml"

  if [ ! -f "$ref" ]; then
    echo -e "   ${YELLOW}⚠${NC} 无配置参考文件"
    return
  fi

  if $DRY_RUN; then
    echo "   [DRY] would merge config (reference → $target)"
    DONE_STEPS=$((DONE_STEPS + 1))
    return
  fi

  # 备份当前配置
  if [ -f "$target" ]; then
    cp "$target" "${target}.backup.$(date +%Y%m%d%H%M%S)"
    echo -e "   ${YELLOW}↻${NC} config.yaml backed up"
  fi

  # 不直接覆盖——输出提示让用户手动合并
  echo -e "   ${GREEN}✓${NC} 配置参考已就绪: $ref"
  echo -e "   ${YELLOW}⚠${NC} 请手动对比合并关键配置段:"
  echo "      - custom_providers"
  echo "      - auxiliary (hallucination_check)"
  echo "      - delegation"
  echo "      - software_factory.roles"
  echo "      - plugins.enabled"
  echo "      - agent_capabilities"
  echo "      - modelVisibility"
  DONE_STEPS=$((DONE_STEPS + 1))
}

# ═══ Step 4: 脚本复制 ════════════════════════════════════
copy_scripts() {
  if $PATCHES_ONLY || $PLUGINS_ONLY; then
    echo -e "${YELLOW}⏭  Step 4: 脚本复制 — 跳过${NC}"
    return
  fi

  echo -e "${BLUE}▸ Step 4: 脚本复制${NC}"
  local src="$SCRIPT_DIR/scripts"
  local dst="$SCRIPTS_DIR"

  if [ ! -d "$src" ]; then
    echo -e "   ${YELLOW}⚠${NC} 无脚本目录"
    return
  fi

  local count=$(find "$src" -type f | wc -l)

  if $DRY_RUN; then
    echo "   [DRY] would copy $count scripts to $dst"
    DONE_STEPS=$((DONE_STEPS + 1))
    return
  fi

  mkdir -p "$dst"
  rsync -a "$src/" "$dst/"
  echo -e "   ${GREEN}✓${NC} $count 个脚本已复制"
  DONE_STEPS=$((DONE_STEPS + 1))
}

# ═══ Step 5: 记忆胶囊 ════════════════════════════════════
copy_memories() {
  if $PATCHES_ONLY || $PLUGINS_ONLY; then
    echo -e "${YELLOW}⏭  Step 5: 记忆胶囊 — 跳过${NC}"
    return
  fi

  echo -e "${BLUE}▸ Step 5: 记忆胶囊${NC}"
  local src="$SCRIPT_DIR/memories"
  local dst="$MEMORIES_DIR"

  if [ ! -d "$src" ]; then
    echo -e "   ${YELLOW}⚠${NC} 无记忆目录"
    return
  fi

  local total=$(find "$src" -name "*.md" | wc -l)
  local new=0

  if $DRY_RUN; then
    echo "   [DRY] would copy $total memory capsules to $dst"
    DONE_STEPS=$((DONE_STEPS + 1))
    return
  fi

  mkdir -p "$dst"
  for f in "$src"/*.md; do
    [ -f "$f" ] || continue
    local fname=$(basename "$f")
    if [ ! -f "$dst/$fname" ]; then
      cp "$f" "$dst/"
      new=$((new + 1))
    fi
  done
  echo -e "   ${GREEN}✓${NC} 新增 $new / 共 $total 条记忆胶囊（已存在的不覆盖）"
  DONE_STEPS=$((DONE_STEPS + 1))
}

# ═══ Step 6: SOUL.md ═════════════════════════════════════
install_soul() {
  if $PATCHES_ONLY || $PLUGINS_ONLY; then
    echo -e "${YELLOW}⏭  Step 6: SOUL.md — 跳过${NC}"
    return
  fi

  echo -e "${BLUE}▸ Step 6: SOUL.md${NC}"
  local src="$SCRIPT_DIR/config/SOUL.md"
  local dst="$HERMES_DIR/SOUL.md"

  if [ ! -f "$src" ]; then
    echo -e "   ${YELLOW}⚠${NC} 无 SOUL.md"
    return
  fi

  if $DRY_RUN; then
    echo "   [DRY] would install SOUL.md"
    DONE_STEPS=$((DONE_STEPS + 1))
    return
  fi

  if [ -f "$dst" ]; then
    cp "$dst" "${dst}.backup.$(date +%Y%m%d%H%M%S)"
    echo -e "   ${YELLOW}↻${NC} 旧版已备份"
  fi
  cp "$src" "$dst"
  echo -e "   ${GREEN}✓${NC} SOUL.md 已安装"
  DONE_STEPS=$((DONE_STEPS + 1))
}

# ═══ Step 7: WSL 适配器 ══════════════════════════════════
install_wsl_adapters() {
  if $PATCHES_ONLY || $PLUGINS_ONLY; then
    echo -e "${YELLOW}⏭  Step 7: WSL 适配器 — 跳过${NC}"
    return
  fi

  # 只在 WSL 环境安装
  if [ ! -f "/proc/version" ] || ! grep -qi "microsoft\|wsl" /proc/version 2>/dev/null; then
    echo -e "${YELLOW}⏭  Step 7: WSL 适配器 — 跳过（非 WSL 环境）${NC}"
    return
  fi

  echo -e "${BLUE}▸ Step 7: WSL 适配器${NC}"
  local src="$SCRIPT_DIR/wsl-adapters"
  local count=0

  if [ ! -d "$src" ]; then
    echo -e "   ${YELLOW}⚠${NC} 无 WSL 适配器目录"
    return
  fi

  for f in "$src"/*; do
    [ -f "$f" ] || continue
    local fname=$(basename "$f")
    local dst="$HOME/$fname"

    if $DRY_RUN; then
      echo "   [DRY] would install: $fname"
      count=$((count + 1))
      continue
    fi

    cp "$f" "$dst"
    chmod +x "$dst" 2>/dev/null
    echo -e "   ${GREEN}✓${NC} $fname"
    count=$((count + 1))
  done

  echo -e "   ${GREEN}✓${NC} $count 个适配器已安装到 $HOME"
  DONE_STEPS=$((DONE_STEPS + 1))
}

# ═══ 执行 ════════════════════════════════════════════════
TOTAL_STEPS=7
apply_patches
echo ""
install_plugins
install_npm_plugin
echo ""
merge_config
echo ""
copy_scripts
echo ""
copy_memories
echo ""
install_soul
echo ""
install_wsl_adapters

# ═══ 总结 ════════════════════════════════════════════════
echo ""
echo -e "${BLUE}═══════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}  ✓ 安装完成 ($DONE_STEPS/$TOTAL_STEPS steps)${NC}"
echo -e "${BLUE}═══════════════════════════════════════════════════════${NC}"
echo ""
echo "下一步:"
echo "  1. 手动对比 config.yaml.reference 合并配置段"
echo "  2. 重启 Hermes: hermes restart"
echo "  3. 验证: hermes phoenix-status"
echo ""
if ! $DRY_RUN && [ $DONE_STEPS -gt 0 ]; then
  echo -e "${YELLOW}⚠ 配置合并需手动完成 — 见 Step 3 的提示${NC}"
fi
