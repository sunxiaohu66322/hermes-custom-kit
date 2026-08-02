#!/usr/bin/env bash
set -euo pipefail

# Hermes Custom Kit - Uninstall Script
HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
PLUGINS_DIR="$HERMES_HOME/plugins"
HERMES_AGENT_DIR="${1:-/home/simon/hermes-agent}"

echo "Hermes Custom Kit Uninstall"
echo "============================"

# Step 1: Disable custom plugins
echo ""
echo "[1/3] Disabling custom plugins..."
PLUGIN_LIST="
anti-loop-breaker api-gateway-guard compounding-log course-correct
course-correct-windows dispatch-guard error-deep-memory memory-panorama
memos-local-plugin memtensor phoenix-v7 search-router skill-distillation
skill-usage-notifier task-tree-sync tokenjuice-compress voice-correction
"
disabled_count=0
for plugin in $PLUGIN_LIST; do
  if [ -d "$PLUGINS_DIR/$plugin" ]; then
    mv "$PLUGINS_DIR/$plugin" "$PLUGINS_DIR/${plugin}.disabled.$(date +%Y%m%d%H%M%S)" 2>/dev/null && echo "  [OK] $plugin disabled" && disabled_count=$((disabled_count + 1))
  fi
done
echo "  Total: $disabled_count plugins disabled"

# Step 2: Revert source patches
echo ""
echo "[2/3] Reverting source patches..."
if [ -d "$HERMES_AGENT_DIR/.git" ]; then
  cd "$HERMES_AGENT_DIR"
  BRANCH=$(git branch --show-current 2>/dev/null || echo "detached")
  if [ "$BRANCH" = "custom/ai-factory" ]; then
    echo "  On custom/ai-factory branch. To revert: git checkout main"
  else
    echo "  Not on custom/ai-factory branch. Manual revert needed."
  fi
else
  echo "  [SKIP] No git repo at $HERMES_AGENT_DIR"
fi

# Step 3: Config cleanup
echo ""
echo "[3/3] Config cleanup..."
echo "  Custom config sections remain in $HERMES_HOME/config.yaml"
echo "  Manual cleanup needed for: custom_providers, agent_capabilities, modelVisibility"
echo ""
echo "Uninstall complete."
echo "Note: Memories, scripts, and SOUL.md are NOT removed."
