#!/usr/bin/env bash
# decay_scan_cron.sh — 每天凌晨3点跑衰减扫描+健康检查+自动上下放+digest生成
# v2.1: 接通自动链 (l1_demote + l2_promote) + generate_digest
set -euo pipefail
SCRIPTS_DIR="/home/simon/.hermes/scripts/memory"
cd "$SCRIPTS_DIR"

echo "=== $(date '+%Y-%m-%d %H:%M:%S') v2.1 衰减扫描+健康检查+自动链 ==="

# 1. 衰减扫描
python3 "$SCRIPTS_DIR/decay_scan.py" --report 2>&1 || true

# 2. 健康检查
python3 "$SCRIPTS_DIR/health_check.py" --json 2>&1 || true

# 3. v2.1: 自动L1->L2下放 (weight<0.01才自动移trash, 不碰铁律文件)
echo "--- v2.1: L1->L2 自动下放 ---"
python3 "$SCRIPTS_DIR/l1_demote.py" --auto 2>&1 || true

# 4. v2.1: 自动L2->L1提炼 (从Memos traces提取候选进pending/)
echo "--- v2.1: L2->L1 自动提炼 ---"
python3 "$SCRIPTS_DIR/l2_promote.py" --days 7 2>&1 || true

# 5. v2.1: 生成memory_digest.md轻量摘要
echo "--- v2.1: 生成 memory_digest ---"
python3 "$SCRIPTS_DIR/generate_digest.py" 2>&1 || true

# 6. 如果有归档候选超过20个,通知主人
ARCHIVE_COUNT=$(python3 -c "
import sys; sys.path.insert(0, '$SCRIPTS_DIR')
from decay import scan_capsules, ARCHIVE_THRESHOLD
from pathlib import Path
results = scan_capsules(Path('/home/simon/.hermes/memories'))
print(sum(1 for r in results if r[3] < ARCHIVE_THRESHOLD))
" 2>/dev/null || echo "0")

if [ "$ARCHIVE_COUNT" -gt 20 ]; then
    echo "WARN: $ARCHIVE_COUNT capsules need archival review"
fi

echo "=== v2.1 完成 ==="
