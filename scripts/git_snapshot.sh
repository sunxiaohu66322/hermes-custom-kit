#!/bin/bash
# Git快照脚本 — 纠偏监督系统的第四层（安全网）
# 对指定目录做git snapshot或tar增量备份

set -euo pipefail

SNAPSHOT_DIR="$HOME/.hermes/course-correct/snapshots"
mkdir -p "$SNAPSHOT_DIR"

TIMESTAMP=$(date +%Y%m%d_%H%M%S)

# Git仓库列表（1号Linux）
GIT_REPOS=(
    "$HOME/.hermes/hermes-agent"
    "$HOME/.hermes/scripts"
)

# 非Git目录列表（用tar备份）
TAR_DIRS=(
    "$HOME/.hermes/skills"
)

# 1. Git仓库快照
for repo in "${GIT_REPOS[@]}"; do
    if [ -d "$repo/.git" ]; then
        repo_name=$(basename "$repo")
        echo "[$TIMESTAMP] Git snapshot: $repo_name"
        cd "$repo"
        git add -A 2>/dev/null || true
        git commit -m "auto-snapshot $TIMESTAMP" --allow-empty 2>/dev/null || true
    fi
done

# 2. 非Git目录tar备份（增量）
for dir in "${TAR_DIRS[@]}"; do
    if [ -d "$dir" ]; then
        dir_name=$(basename "$dir")
        echo "[$TIMESTAMP] Tar snapshot: $dir_name"
        tar --create \
            --file "$SNAPSHOT_DIR/${dir_name}_${TIMESTAMP}.tar" \
            --listed-incremental="$SNAPSHOT_DIR/${dir_name}.snar" \
            --gzip \
            "$dir" 2>/dev/null || true
    fi
done

# 3. 清理旧快照（保留最近10个tar文件）
cd "$SNAPSHOT_DIR"
ls -t *.tar.gz 2>/dev/null | tail -n +11 | xargs -r rm -f

echo "[$TIMESTAMP] Snapshot complete"
